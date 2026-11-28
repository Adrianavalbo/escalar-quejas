"""Genera data/muestra_sintetica/ con la misma estructura que pool.csv, etiquetas.csv y dudosos_primera_pasada.csv,
pero con textos inventados. Sirve para correr el pipeline sin los datos reales.

Uso:  python src/muestra_sintetica.py   (luego copie los archivos a data/ en una carpeta aparte)
"""
from pathlib import Path

import numpy as np
import pandas as pd

RAIZ = Path(__file__).resolve().parents[1]
SAL = RAIZ / "data" / "muestra_sintetica"
rng = np.random.default_rng(0)

URGENTE = ["My bank froze my account and I cannot pay rent or buy food.",
           "The servicer scheduled a foreclosure sale date next week.",
           "Someone stole my identity and drained {$2400.00} from my checking account.",
           "The collector calls me 40 times a day and threatened me with jail.",
           "My wages will be garnished on Friday for a debt that is not mine."]
NORMAL = ["I disputed an inaccurate late payment on my credit report under 15 USC 1681.",
          "Customer service kept me on hold and never answered my email.",
          "I was charged a {$35.00} fee that I would like explained.",
          "I would like information about why my credit limit was lowered.",
          "The company applied my extra payment to interest instead of principal."]
RELLENO = ("I contacted the company several times by phone and by mail on XX/XX/XXXX. "
           "Each time they told me to wait and that someone would review the account. "
           "I am asking the CFPB to help me get a clear answer from them. ")
PRODUCTOS = ["Debt collection", "Checking or savings account", "Mortgage",
             "Credit reporting, credit repair services, or other personal consumer reports"]


def main(n=120):
    SAL.mkdir(parents=True, exist_ok=True)
    fechas = pd.date_range("2021-03-01", "2024-01-31", periods=n)
    y = rng.random(n) < 0.33
    filas = [{"id": str(9000000 + i), "fecha": str(fechas[i].date()), "producto": rng.choice(PRODUCTOS),
              "issue": "Synthetic issue", "tags": rng.choice([np.nan, "Older American", "Servicemember"], p=[.8, .1, .1]),
              "texto": (rng.choice(URGENTE) if y[i] else rng.choice(NORMAL)) + " " + RELLENO * 2}
             for i in range(n)]
    pool = pd.DataFrame(filas)
    pool["tags"] = pool.tags.replace("nan", np.nan)
    pool.to_csv(SAL / "pool.csv", index=False)
    et = pd.DataFrame({"id": pool.id, "etiqueta": np.where(y, "ESCALAR", "NO_ESCALAR"),
                       "segundos": rng.normal(29, 8, n).round(1).clip(3), "momento": "2026-11-26T12:00:00"})
    et.to_csv(SAL / "etiquetas.csv", index=False)
    et.sample(10, random_state=0)[["id", "etiqueta", "segundos", "momento"]].assign(etiqueta="DUDOSO") \
        .to_csv(SAL / "dudosos_primera_pasada.csv", index=False)
    print(f"muestra sintética: {n} filas en {SAL}")


if __name__ == "__main__":
    main()
