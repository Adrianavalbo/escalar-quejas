"""Paso 1. Muestrea quejas reales de la Consumer Complaint Database de la CFPB (dominio publico, CC0).

La descarga oficial (files.consumerfinance.gov) ya no incluye la narrativa del consumidor
(se verifico el 2026-11-24), asi que se usa la copia publica en Hugging Face, config "has-text":
  https://huggingface.co/datasets/BEE-spoke-data/consumer-finance-complaints  (2015-03 a 2024-02)
Los archivos se leen por rangos HTTP: no se guarda nada grande en disco.

Uso:  python src/muestrear.py

Decisiones (documentadas en el PDF):
- Ventana 2021-03 a 2024-01 (35 meses), mismo numero de quejas por mes -> split temporal posible.
- Narrativas de 300 a 1500 caracteres: etiquetables en < 1 min.
- Se eliminan casi-duplicados (cartas plantilla) por sus primeros 200 caracteres normalizados.
- "Credit reporting" domina la base; se limita al 35 % del pool para tener variedad.
- Orden aleatorio del pool: si se etiqueta solo una parte, sigue cubriendo todo el periodo.
"""
import functools
import io
import re
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

RAIZ = Path(__file__).resolve().parents[1]
SALIDA = RAIZ / "data" / "pool.csv"
BASE = ("https://huggingface.co/datasets/BEE-spoke-data/consumer-finance-complaints/"
        "resolve/refs%2Fconvert%2Fparquet/has-text/train/{:04d}.parquet")
N_ARCHIVOS = 3
SEMILLA = 42
POR_MES = 23
INICIO, FIN = "2021-03-01", "2024-02-01"
MIN_LEN, MAX_LEN = 300, 1500
TOPE_CREDIT_REPORTING = 0.35
SOBREMUESTRA = 4  # candidatos por plaza, para cubrir filtros de longitud y duplicados


class HTTPArchivo(io.RawIOBase):
    """Archivo remoto de solo lectura con seek (HTTP Range)."""

    def __init__(self, url):
        self.url, self.pos = url, 0
        with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
            self.tam = int(r.headers["Content-Length"])

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = {0: off, 1: self.pos + off, 2: self.tam + off}[whence]
        return self.pos

    def readinto(self, b):
        if self.pos >= self.tam or len(b) == 0:
            return 0
        fin = min(self.pos + len(b), self.tam) - 1
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{fin}"})
        for intento in range(4):
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    datos = r.read()
                break
            except OSError:
                if intento == 3:
                    raise
        b[: len(datos)] = datos
        self.pos += len(datos)
        return len(datos)


@functools.lru_cache(maxsize=None)
def abrir(i):
    return pq.ParquetFile(io.BufferedReader(HTTPArchivo(BASE.format(i)), 4 << 20))


def norm(t: str) -> str:
    return re.sub(r"[^a-z]", "", t.lower())[:200]


def main() -> None:
    # 1) indice ligero: fecha y producto de cada fila, con su archivo y grupo
    indice = []
    for i in range(N_ARCHIVOS):
        pf = abrir(i)
        for g in range(pf.metadata.num_row_groups):
            t = pf.read_row_group(g, columns=["Date received", "Product"]).to_pandas()
            t["archivo"], t["grupo"], t["fila"] = i, g, np.arange(len(t))
            indice.append(t)
        print(f"indice archivo {i}: listo")
    ind = pd.concat(indice, ignore_index=True)
    ind.columns = ["fecha", "producto", "archivo", "grupo", "fila"]
    ind["fecha"] = pd.to_datetime(ind["fecha"])
    ind = ind[(ind.fecha >= INICIO) & (ind.fecha < FIN)].copy()
    ind["mes"] = ind.fecha.dt.to_period("M").astype(str)
    ind["es_cr"] = ind.producto.str.startswith("Credit reporting")

    # 2) candidatos por mes (sobremuestreados), respetando el tope de credit reporting
    n_cr = int(round(POR_MES * TOPE_CREDIT_REPORTING))
    cand = []
    for _, g in ind.groupby("mes"):
        a = g[g.es_cr].sample(min(n_cr * SOBREMUESTRA, int(g.es_cr.sum())), random_state=SEMILLA)
        b = g[~g.es_cr].sample(min((POR_MES - n_cr) * SOBREMUESTRA, int((~g.es_cr).sum())),
                               random_state=SEMILLA)
        cand.append(pd.concat([a, b]))
    cand = pd.concat(cand)

    # 3) leer el texto solo de los grupos que contienen candidatos
    cols = ["Date received", "Product", "Issue", "Consumer complaint narrative", "Tags", "Complaint ID"]
    filas = []
    for (i, g), sub in cand.groupby(["archivo", "grupo"]):
        t = abrir(i).read_row_group(int(g), columns=cols).to_pandas().iloc[sub.fila.values]
        filas.append(t)
    df = pd.concat(filas, ignore_index=True)
    df.columns = ["fecha", "producto", "issue", "texto", "tags", "id"]
    df["fecha"] = pd.to_datetime(df.fecha)
    df["mes"] = df.fecha.dt.to_period("M").astype(str)
    df["texto"] = df.texto.str.strip()
    df = df[df.texto.str.len().between(MIN_LEN, MAX_LEN)]
    df = df.assign(clave=df.texto.map(norm)).drop_duplicates("clave")
    df["es_cr"] = df.producto.str.startswith("Credit reporting")

    # 4) plazas finales por mes
    elegidos = []
    for _, g in df.groupby("mes"):
        a = g[g.es_cr].sample(min(n_cr, int(g.es_cr.sum())), random_state=SEMILLA)
        b = g[~g.es_cr].sample(min(POR_MES - len(a), int((~g.es_cr).sum())), random_state=SEMILLA)
        elegidos.append(pd.concat([a, b]))
    pool = pd.concat(elegidos).sample(frac=1, random_state=SEMILLA).reset_index(drop=True)
    pool["fecha"] = pool.fecha.dt.date.astype(str)
    pool["id"] = pool["id"].astype(str)
    pool = pool[["id", "fecha", "producto", "issue", "tags", "texto"]]
    SALIDA.parent.mkdir(exist_ok=True)
    pool.to_csv(SALIDA, index=False)
    print(f"pool: {len(pool)} quejas, {pool.fecha.min()} a {pool.fecha.max()}")
    print(pool.producto.value_counts().to_string())


if __name__ == "__main__":
    main()
