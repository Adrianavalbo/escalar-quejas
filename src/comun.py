"""Piezas compartidas por el entrenamiento y la app (deben importarse para cargar el modelo)."""
import re

import numpy as np


def limpiar(t: str) -> str:
    t = t.lower()
    t = re.sub(r"\{\$[\d,\.]+\}", " _monto_ ", t)
    t = re.sub(r"x{2,}(/x{2,})*", " ", t)
    t = re.sub(r"\d+", " _num_ ", t)
    return t


class Calibrado:
    """Modelo base + Platt (sigmoide sobre el logit), ajustado en validacion."""

    def __init__(self, base, platt):
        self.base, self.platt = base, platt

    def predict_proba(self, textos):
        p = np.clip(self.base.predict_proba(textos)[:, 1], 1e-6, 1 - 1e-6)
        z = np.log(p / (1 - p)).reshape(-1, 1)
        return self.platt.predict_proba(z)[:, 1]
