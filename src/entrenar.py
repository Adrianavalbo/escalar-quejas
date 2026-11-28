"""Paso 3. Entrena, calibra y evalua el clasificador ESCALAR / NO ESCALAR.

Uso:  python src/entrenar.py

Diseno (documentado en el PDF):
- Split temporal: train 2021-03..2022-08, validacion 2022-09..2023-04, prueba 2023-05..2024-01.
  La prueba solo se usa una vez, al final.
- Modelo: TF-IDF (palabras 1-2) + red densa (MLPClassifier). Sin modelos preentrenados.
  Hiperparametros elegidos en validacion por PR-AUC (la clase positiva es minoritaria).
- Comparacion: clase mayoritaria, regla de la marca "Older American / Servicemember",
  regla de palabras clave de la guia, y regresion logistica sobre el mismo TF-IDF.
- Calibracion: Platt (sigmoide) ajustada en validacion.
- Umbral: minimiza el costo esperado en validacion con costo(FN)=5, costo(FP)=1
  (dejar en la fila normal a alguien urgente cuesta 5 veces mas que atender antes a alguien que no lo era).
- Las 73 quejas decididas en la segunda pasada (antes "Dudoso") se entrenan, pero se reportan aparte.
"""
import json
import re
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, brier_score_loss, confusion_matrix,
                             f1_score, precision_score, recall_score, roc_auc_score)
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline

from comun import Calibrado, limpiar

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
DATA, MODELOS, REP = RAIZ / "data", RAIZ / "modelos", RAIZ / "reporte"
SEMILLA = 42
C_FN, C_FP = 5.0, 1.0
CORTE_VAL, CORTE_TEST = "2022-09-01", "2023-05-01"

KEYWORDS = r"foreclos|evict|repossess|garnish|frozen|freez|locked|funds? (are |were )?held|stolen|scam|" \
           r"unauthori[sz]ed|identity theft|elderly|disab|cancer|hospital|harass|threat|jail|arrest|" \
           r"court date|sale date|homeless"


def cargar():
    e = pd.read_csv(DATA / "etiquetas.csv", dtype={"id": str})
    p = pd.read_csv(DATA / "pool.csv", dtype={"id": str})
    d = pd.read_csv(DATA / "dudosos_primera_pasada.csv", dtype={"id": str})
    m = e[e.etiqueta != "DUDOSO"].merge(p, on="id")
    m["y"] = (m.etiqueta == "ESCALAR").astype(int)
    m["segunda_pasada"] = m.id.isin(d.id)
    m["x"] = m.texto.map(limpiar)
    m["split"] = np.where(m.fecha < CORTE_VAL, "train", np.where(m.fecha < CORTE_TEST, "val", "test"))
    return m


def costo(y, pred):
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return (C_FN * fn + C_FP * fp) / len(y)


def metricas(y, prob, umbral):
    pred = (prob >= umbral).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {"n": int(len(y)), "umbral": round(float(umbral), 3),
            "recall": round(recall_score(y, pred, zero_division=0), 3),
            "precision": round(precision_score(y, pred, zero_division=0), 3),
            "f1": round(f1_score(y, pred, zero_division=0), 3),
            "pr_auc": round(average_precision_score(y, prob), 3) if len(set(y)) > 1 else None,
            "roc_auc": round(roc_auc_score(y, prob), 3) if len(set(y)) > 1 else None,
            "brier": round(brier_score_loss(y, prob), 3),
            "costo_por_queja": round(costo(y, pred), 3),
            "pct_escalado": round(pred.mean() * 100, 1),
            "vp": int(tp), "fp": int(fp), "fn": int(fn), "vn": int(tn)}


def ece(y, prob, bins=10):
    cortes = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(prob, cortes) - 1, 0, bins - 1)
    return float(sum(abs(y[idx == b].mean() - prob[idx == b].mean()) * (idx == b).mean()
                     for b in range(bins) if (idx == b).any()))


def mejor_umbral(y, prob):
    grid = np.linspace(0.01, 0.99, 99)
    costos = [costo(y, (prob >= u).astype(int)) for u in grid]
    return float(grid[int(np.argmin(costos))])


def tfidf():
    return TfidfVectorizer(ngram_range=(1, 2), min_df=2, max_df=0.9, sublinear_tf=True, max_features=20000)


def main():
    MODELOS.mkdir(exist_ok=True)
    REP.mkdir(exist_ok=True)
    m = cargar()
    tr, va, te = (m[m.split == s] for s in ("train", "val", "test"))
    print({s: (len(g), int(g.y.sum())) for s, g in m.groupby("split")})

    # --- busqueda de hiperparametros en validacion ---
    busqueda = []
    for capas in [(32,), (64,), (128,)]:
        for alpha in [1e-4, 1e-2, 1e-1, 1.0]:
            probs = []
            for s in range(3):  # promedio de 3 semillas: con 284 ejemplos la red es inestable
                mod = make_pipeline(tfidf(), MLPClassifier(hidden_layer_sizes=capas, alpha=alpha, max_iter=300,
                                                           random_state=SEMILLA + s))
                mod.fit(tr.x, tr.y)
                probs.append(mod.predict_proba(va.x)[:, 1])
            busqueda.append({"capas": capas, "alpha": alpha,
                             "pr_auc_val": average_precision_score(va.y, np.mean(probs, 0)),
                             "pr_auc_std": float(np.std([average_precision_score(va.y, p) for p in probs]))})
    bq = pd.DataFrame(busqueda).sort_values("pr_auc_val", ascending=False)
    bq.to_csv(REP / "busqueda_hiperparametros.csv", index=False)
    print(bq.head(5).to_string(index=False))
    mejor = bq.iloc[0]

    red = make_pipeline(tfidf(), MLPClassifier(hidden_layer_sizes=tuple(mejor.capas), alpha=mejor.alpha,
                                               max_iter=300, random_state=SEMILLA))
    red.fit(tr.x, tr.y)
    logreg = make_pipeline(tfidf(), LogisticRegression(C=10, class_weight="balanced", max_iter=2000))
    logreg.fit(tr.x, tr.y)

    # --- calibracion y umbral en validacion ---
    def platt_de(modelo):
        p = np.clip(modelo.predict_proba(va.x)[:, 1], 1e-6, 1 - 1e-6)
        return LogisticRegression(C=1e6).fit(np.log(p / (1 - p)).reshape(-1, 1), va.y)

    red_cal = Calibrado(red, platt_de(red))
    log_cal = Calibrado(logreg, platt_de(logreg))
    p_va = red_cal.predict_proba(va.x)
    umbral = mejor_umbral(va.y.values, p_va)

    # --- evaluacion final en prueba (una sola vez) ---
    p_te_raw = red.predict_proba(te.x)[:, 1]
    p_te = red_cal.predict_proba(te.x)
    p_log = log_cal.predict_proba(te.x)
    u_log = mejor_umbral(va.y.values, log_cal.predict_proba(va.x))
    marca = te.tags.notna().astype(float).values
    kw = te.texto.str.contains(KEYWORDS, case=False, regex=True).astype(float).values

    res = {
        "red_densa_calibrada": metricas(te.y.values, p_te, umbral),
        "red_densa_sin_calibrar_umbral_0.5": metricas(te.y.values, p_te_raw, 0.5),
        "regresion_logistica_calibrada": metricas(te.y.values, p_log, u_log),
        "regla_palabras_clave": metricas(te.y.values, kw, 0.5),
        "regla_marca_mayor_o_militar": metricas(te.y.values, marca, 0.5),
        "escalar_todo": metricas(te.y.values, np.ones(len(te)), 0.5),
        "no_escalar_nada": metricas(te.y.values, np.zeros(len(te)), 0.5),
    }
    seg = te.segunda_pasada.values
    res_sub = {"primera_pasada": metricas(te.y.values[~seg], p_te[~seg], umbral),
               "segunda_pasada_ex_dudosos": metricas(te.y.values[seg], p_te[seg], umbral)}
    sens = []
    for cfn in [2, 5, 10]:
        grid = np.linspace(0.01, 0.99, 99)
        cv = [((cfn * ((p_va < u) & (va.y == 1)).sum()) + ((p_va >= u) & (va.y == 0)).sum()) / len(va) for u in grid]
        u = grid[int(np.argmin(cv))]
        mt = metricas(te.y.values, p_te, u)
        sens.append({"costo_fn": cfn, "umbral": round(float(u), 2), "recall": mt["recall"],
                     "precision": mt["precision"], "pct_escalado": mt["pct_escalado"]})
    calib = {"ece_sin_calibrar": round(ece(te.y.values, p_te_raw), 3), "ece_calibrada": round(ece(te.y.values, p_te), 3),
             "brier_sin_calibrar": round(brier_score_loss(te.y, p_te_raw), 3),
             "brier_calibrada": round(brier_score_loss(te.y, p_te), 3)}

    salida = {"splits": {s: {"n": int(len(g)), "escalar": int(g.y.sum()), "desde": g.fecha.min(), "hasta": g.fecha.max()}
                         for s, g in m.groupby("split")},
              "hiperparametros": {"capas": list(mejor.capas), "alpha": float(mejor.alpha)},
              "costos": {"fn": C_FN, "fp": C_FP}, "prueba": res, "prueba_por_pasada": res_sub,
              "sensibilidad_costo": sens, "calibracion": calib}
    (REP / "metricas.json").write_text(json.dumps(salida, indent=2, ensure_ascii=False), encoding="utf-8")

    # --- graficas ---
    fig, ax = plt.subplots(figsize=(4.5, 4.5))
    for p, nombre in [(p_te_raw, "sin calibrar"), (p_te, "calibrada (Platt)")]:
        cortes = np.linspace(0, 1, 6)
        idx = np.clip(np.digitize(p, cortes) - 1, 0, 4)
        xs = [p[idx == b].mean() for b in range(5) if (idx == b).sum() >= 3]
        ys = [te.y.values[idx == b].mean() for b in range(5) if (idx == b).sum() >= 3]
        ax.plot(xs, ys, "o-", label=nombre)
    ax.plot([0, 1], [0, 1], "--", color="gray", lw=1)
    ax.set_xlabel("probabilidad predicha"), ax.set_ylabel("fraccion real de ESCALAR"), ax.legend()
    ax.set_title("Curva de calibracion (prueba)")
    fig.tight_layout(), fig.savefig(REP / "calibracion.png", dpi=150)

    fig, ax = plt.subplots(figsize=(5, 3.5))
    grid = np.linspace(0.01, 0.99, 99)
    ax.plot(grid, [costo(va.y.values, (p_va >= u).astype(int)) for u in grid], label="validacion")
    ax.plot(grid, [costo(te.y.values, (p_te >= u).astype(int)) for u in grid], label="prueba")
    ax.axvline(umbral, color="gray", ls="--", lw=1)
    ax.set_xlabel("umbral"), ax.set_ylabel("costo por queja (FN=5, FP=1)"), ax.legend()
    fig.tight_layout(), fig.savefig(REP / "costo_vs_umbral.png", dpi=150)

    # --- errores de prueba para el analisis ---
    err = te.assign(prob=p_te.round(3), pred=(p_te >= umbral).astype(int))
    err = err[err.pred != err.y]
    err["tipo"] = np.where(err.y == 1, "FN (urgente no escalada)", "FP (escalada sin ser urgente)")
    err[["id", "fecha", "tipo", "prob", "producto", "issue", "tags", "segunda_pasada", "texto"]] \
        .sort_values(["tipo", "prob"]).to_csv(REP / "errores_prueba.csv", index=False)

    vec, mlp = red.named_steps["tfidfvectorizer"], logreg.named_steps["logisticregression"]
    coef = pd.Series(mlp.coef_[0], index=logreg.named_steps["tfidfvectorizer"].get_feature_names_out())
    pd.DataFrame({"hacia_escalar": coef.nlargest(25).index, "hacia_no_escalar": coef.nsmallest(25).index}) \
        .to_csv(REP / "palabras_influyentes_logreg.csv", index=False)

    joblib.dump({"modelo": red_cal, "umbral": umbral, "costos": {"fn": C_FN, "fp": C_FP}}, MODELOS / "clasificador.joblib")
    print(json.dumps({k: salida[k] for k in ("prueba", "prueba_por_pasada", "sensibilidad_costo", "calibracion")},
                     indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
