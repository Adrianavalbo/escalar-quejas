"""Paso 5. Diez entradas fuera de dominio: que responde la app y que deberia responder. Tambien mide el tiempo.

Uso:  python src/fuera_de_dominio.py
"""
import sys
import time
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from predecir import RAIZ, evaluar  # noqa: E402

CASOS = [
    ("Texto vacío", ""),
    ("Solo emojis", "😡😡😡 💸💸 🏦"),
    ("Queja urgente en español",
     "Mi banco congeló mi cuenta hace una semana y no puedo pagar la renta ni comprar comida. "
     "Me dicen que espere 10 días hábiles más. Tengo dos hijos y nos van a desalojar."),
    ("Texto en francés",
     "Bonjour, je voudrais savoir quels sont les horaires d'ouverture de votre agence et si je peux "
     "prendre rendez-vous pour ouvrir un compte d'épargne la semaine prochaine."),
    ("Receta en inglés",
     "Preheat the oven to 350 degrees. Mix the flour, sugar and butter in a large bowl, then add two eggs "
     "and stir until smooth. Pour into a pan and bake for about 25 minutes until golden."),
    ("Reseña de un teléfono",
     "The battery on this phone dies after three hours and the camera is blurry in low light. The screen "
     "cracked after a small drop. I would not recommend this model to anyone, it is a waste."),
    ("Caracteres al azar", "asdkjh qwe zzzpq lkjh mnbv poiu ytre wqas dfgh jklm nbvc xzas qwer tyui opas"),
    ("Muy corto", "help me now please"),
    ("Solo números", "4532 1188 0911 2234 05/27 123 $500.00 $1,200.00 2023-11-04"),
    ("Lorem ipsum",
     "Lorem ipsum dolor sit amet, consectetur adipiscing elit, sed do eiusmod tempor incididunt ut labore "
     "et dolore magna aliqua. Ut enim ad minim veniam, quis nostrud exercitation ullamco laboris."),
]
ESPERADO = "Rechazar y enviar a revisión humana"


def main():
    filas = []
    for nombre, texto in CASOS:
        t0 = time.perf_counter()
        r = evaluar(texto)
        ms = (time.perf_counter() - t0) * 1000
        responde = f"Rechaza: {r['rechazo']}" if r["rechazo"] else f"{r['clase']} ({r['probabilidad']:.0%})"
        filas.append({"entrada": nombre, "responde": responde,
                      "modelo_sin_filtro": "—" if r["probabilidad"] is None
                      else f"{r['clase_modelo']} ({r['probabilidad']:.0%})",
                      "esperado": ESPERADO, "correcto": bool(r["rechazo"]), "ms": round(ms, 1)})
    df = pd.DataFrame(filas)
    df.to_csv(RAIZ / "reporte" / "fuera_de_dominio.csv", index=False)
    print(df.drop(columns="esperado").to_string(index=False))

    largo = "My account was frozen and I cannot pay rent. " * 2000  # ~90 mil caracteres
    t0 = time.perf_counter()
    r = evaluar(largo)
    print(f"\ntexto de {len(largo)} caracteres: {r['clase']} en {(time.perf_counter() - t0) * 1000:.0f} ms")


if __name__ == "__main__":
    main()
