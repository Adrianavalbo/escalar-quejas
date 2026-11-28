"""Paso 4. Analisis complementario SIN reentrenar ni cambiar el modelo final.

Uso:  python src/analizar.py

Carga modelos/clasificador.joblib (corrida 1, 27-nov-2026) y calcula lo que pide la rubrica:
- matriz de confusion y costo esperado por 1000 casos (modelo final y baselines);
- efecto de la calibracion sobre el costo: el mismo modelo SIN calibrar, con su propio umbral
  elegido en validacion por costo (comparacion, no cambia el modelo entregado);
- analisis de capacidad SOLO con validacion (consideracion de produccion, no se aplica en prueba);
- los 20 errores de prueba mas informativos, para clasificarlos a mano.
"""
import json
import sys
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import entrenar as E  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REP = E.REP


def main():
    m = E.cargar()
    va, te = m[m.split == "val"], m[m.split == "test"]
    paq = joblib.load(E.MODELOS / "clasificador.joblib")
    modelo, umbral = paq["modelo"], paq["umbral"]
    yv, yt = va.y.values, te.y.values

    p_va, p_te = modelo.predict_proba(va.x), modelo.predict_proba(te.x)
    r_va, r_te = modelo.base.predict_proba(va.x)[:, 1], modelo.base.predict_proba(te.x)[:, 1]

    # --- efecto de la calibracion sobre el costo ---
    u_raw = E.mejor_umbral(yv, r_va)
    cal = {"calibrada": E.metricas(yt, p_te, umbral),
           "sin_calibrar_umbral_por_costo_en_val": E.metricas(yt, r_te, u_raw),
           "sin_calibrar_umbral_0.5": E.metricas(yt, r_te, 0.5),
           "ece_calibrada": round(E.ece(yt, p_te), 3), "ece_sin_calibrar": round(E.ece(yt, r_te), 3)}

    # --- costo por 1000 casos ---
    marca = te.tags.notna().astype(float).values
    kw = te.texto.str.contains(E.KEYWORDS, case=False, regex=True).astype(float).values
    filas = [("Red densa calibrada (final)", p_te, umbral), ("Red densa sin calibrar, umbral 0.5", r_te, 0.5),
             ("Red densa sin calibrar, umbral por costo", r_te, u_raw),
             ("Regla palabras clave", kw, 0.5), ("Regla marca mayor/militar", marca, 0.5),
             ("Escalar todo", np.ones(len(te)), 0.5), ("No escalar nada (mayoritaria)", np.zeros(len(te)), 0.5)]
    tabla = []
    for nombre, p, u in filas:
        mt = E.metricas(yt, p, u)
        tabla.append({"modelo": nombre, "umbral": mt["umbral"], "VP": mt["vp"], "FP": mt["fp"], "FN": mt["fn"],
                      "VN": mt["vn"], "recall": mt["recall"], "precision": mt["precision"],
                      "pct_escalado": mt["pct_escalado"], "costo_por_1000": round(mt["costo_por_queja"] * 1000)})
    tabla = pd.DataFrame(tabla)
    tabla.to_csv(REP / "tabla_costos.csv", index=False)
    print(tabla.to_string(index=False))

    # --- capacidad (solo validacion) ---
    cap = []
    for c in [0.25, 0.35, 0.45]:
        u = float(np.quantile(p_va, 1 - c))
        mt = E.metricas(yv, p_va, u)
        cap.append({"capacidad": c, "umbral_val": round(u, 3), "recall_val": mt["recall"],
                    "precision_val": mt["precision"], "costo_por_1000_val": round(mt["costo_por_queja"] * 1000)})
    mt = E.metricas(yv, p_va, umbral)
    cap.append({"capacidad": "sin limite (final)", "umbral_val": umbral, "recall_val": mt["recall"],
                "precision_val": mt["precision"], "costo_por_1000_val": round(mt["costo_por_queja"] * 1000)})
    cap = pd.DataFrame(cap)
    cap.to_csv(REP / "capacidad_validacion.csv", index=False)
    print(cap.to_string(index=False))

    # --- matriz de confusion ---
    mt = E.metricas(yt, p_te, umbral)
    mat = np.array([[mt["vn"], mt["fp"]], [mt["fn"], mt["vp"]]])
    fig, ax = plt.subplots(figsize=(4, 3.5))
    ax.imshow(mat, cmap="Blues")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, mat[i, j], ha="center", va="center", fontsize=14,
                    color="white" if mat[i, j] > mat.max() / 2 else "black")
    ax.set_xticks([0, 1], ["NO ESCALAR", "ESCALAR"]), ax.set_yticks([0, 1], ["NO ESCALAR", "ESCALAR"])
    ax.set_xlabel("prediccion"), ax.set_ylabel("etiqueta real")
    ax.set_title(f"Prueba, umbral {umbral:.2f}")
    fig.tight_layout(), fig.savefig(REP / "matriz_confusion.png", dpi=150)

    # --- 20 errores mas informativos: todos los FN + los FP con mayor confianza ---
    err = te.assign(prob=p_te.round(3), pred=(p_te >= umbral).astype(int))
    err = err[err.pred != err.y]
    fn, fp = err[err.y == 1], err[err.y == 0].nlargest(20 - len(err[err.y == 1]), "prob")
    sel = pd.concat([fn, fp])
    sel = sel.assign(tipo=np.where(sel.y == 1, "FN", "FP"), categoria="", hipotesis="")
    sel[["id", "tipo", "prob", "producto", "issue", "tags", "segunda_pasada", "categoria", "hipotesis", "texto"]] \
        .to_csv(REP / "errores_20.csv", index=False)

    (REP / "analisis.json").write_text(json.dumps({"umbral_final": umbral, "calibracion_vs_costo": cal},
                                                  indent=2, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(cal, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
