"""Prediccion de un caso nuevo, con control de entradas fuera de dominio. La usan la app y el script OOD."""
import re
import sys
from functools import lru_cache
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

sys.path.insert(0, str(Path(__file__).resolve().parent))
from comun import limpiar  # noqa: E402  (tambien necesario para cargar el modelo)

RAIZ = Path(__file__).resolve().parents[1]
MIN_PALABRAS = 15          # menos que esto no alcanza para juzgar urgencia
MIN_INGLES = 0.20          # fraccion minima de palabras funcionales en ingles
MIN_COBERTURA = 0.50       # fraccion minima de palabras que el modelo conoce


@lru_cache(maxsize=1)
def cargar():
    paq = joblib.load(RAIZ / "modelos" / "clasificador.joblib")
    vocab = set(paq["modelo"].base.named_steps["tfidfvectorizer"].vocabulary_)
    return paq["modelo"], paq["umbral"], vocab


def evaluar(texto) -> dict:
    """Devuelve clase, probabilidad, umbral y, si aplica, el motivo de rechazo."""
    modelo, umbral, vocab = cargar()
    texto = "" if texto is None else str(texto)
    # las marcas de anonimizacion de la CFPB (XXXX) no cuentan como palabras
    palabras = [p for p in re.findall(r"[a-zA-Z]+", texto.lower()) if not re.fullmatch(r"x{2,}", p)]
    res = {"umbral": umbral, "probabilidad": None, "clase": None, "rechazo": None,
           "n_palabras": len(palabras)}
    if not texto.strip():
        res["rechazo"] = "Texto vacío."
        return res
    if palabras:
        res["probabilidad"] = float(modelo.predict_proba([limpiar(texto)])[0])
        res["clase_modelo"] = "ESCALAR" if res["probabilidad"] >= umbral else "NO ESCALAR"
    ingles = sum(p in ENGLISH_STOP_WORDS for p in palabras) / max(len(palabras), 1)
    cobertura = sum(p in vocab for p in palabras) / max(len(palabras), 1)
    res.update(fraccion_ingles=round(ingles, 2), cobertura_vocabulario=round(cobertura, 2))
    if len(palabras) < MIN_PALABRAS:
        res["rechazo"] = f"Texto muy corto ({len(palabras)} palabras; mínimo {MIN_PALABRAS})."
    elif ingles < MIN_INGLES:
        res["rechazo"] = "No parece estar en inglés; el modelo solo se entrenó con quejas en inglés."
    elif cobertura < MIN_COBERTURA:
        res["rechazo"] = "Usa vocabulario que el modelo casi no conoce; no parece una queja financiera."
    else:
        res["clase"] = res["clase_modelo"]
    return res
