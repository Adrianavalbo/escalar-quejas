"""Etiquetador: muestra una queja a la vez y guarda etiqueta + segundos empleados.

Uso:  .venv\\Scripts\\python.exe -m streamlit run app\\etiquetar.py
"""
import time
import urllib.parse
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

RAIZ = Path(__file__).resolve().parents[1]
POOL = RAIZ / "data" / "pool.csv"
ETIQ = RAIZ / "data" / "etiquetas.csv"
GUIA = RAIZ / "data" / "guia_etiquetado.md"
META = 550  # >= 500 utiles aunque algunas queden como dudosas

st.set_page_config(page_title="Etiquetador de quejas", layout="wide")


@st.cache_data
def cargar_pool():
    return pd.read_csv(POOL, dtype={"id": str})


def cargar_etiquetas():
    if ETIQ.exists():
        return pd.read_csv(ETIQ, dtype={"id": str})
    return pd.DataFrame(columns=["id", "etiqueta", "segundos", "momento"])


def guardar(id_, etiqueta):
    seg = round(time.time() - st.session_state.t0, 1)
    fila = pd.DataFrame([{"id": id_, "etiqueta": etiqueta, "segundos": seg,
                          "momento": datetime.now().isoformat(timespec="seconds")}])
    fila.to_csv(ETIQ, mode="a", header=not ETIQ.exists(), index=False)
    st.session_state.t0 = time.time()


def deshacer():
    et = cargar_etiquetas()
    if len(et):
        et.iloc[:-1].to_csv(ETIQ, index=False)
    st.session_state.t0 = time.time()


pool = cargar_pool()
et = cargar_etiquetas()
hechas = set(et["id"])
pendientes = pool[~pool["id"].isin(hechas)]

# ---- barra lateral: progreso y guia ----
with st.sidebar:
    st.header("Progreso")
    n = len(et)
    st.progress(min(n / META, 1.0), text=f"{n} / {META} etiquetadas")
    c = et["etiqueta"].value_counts()
    st.write(f"ESCALAR: **{c.get('ESCALAR', 0)}** · NO ESCALAR: **{c.get('NO_ESCALAR', 0)}** · "
             f"Dudoso: **{c.get('DUDOSO', 0)}**")
    if n:
        st.write(f"Tiempo total: **{et['segundos'].sum() / 60:.1f} min** "
                 f"(mediana {et['segundos'].median():.0f} s por queja)")
    st.button("↩ Deshacer la última", on_click=deshacer, disabled=n == 0)
    with st.expander("Guía de etiquetado", expanded=False):
        st.markdown(GUIA.read_text(encoding="utf-8"))

if pendientes.empty:
    st.success("¡Terminaste todo el pool!")
    st.stop()

fila = pendientes.iloc[0]
if st.session_state.get("actual") != fila["id"]:
    st.session_state.actual = fila["id"]
    st.session_state.t0 = time.time()

st.subheader("¿Esta queja debe escalarse a una persona hoy?")
st.caption(f"Queja #{n + 1} · Producto: {fila['producto']}")
st.markdown(
    f"<div style='font-size:1.15rem;line-height:1.6;padding:1rem;border:1px solid #8884;"
    f"border-radius:8px;white-space:pre-wrap'>{fila['texto']}</div>",
    unsafe_allow_html=True,
)
url = "https://translate.google.com/?sl=en&tl=es&op=translate&text=" + urllib.parse.quote(fila["texto"][:1500])
st.markdown(f"[Ver traducción al español ↗]({url})")

b1, b2, b3 = st.columns(3)
b1.button("🔴 ESCALAR", use_container_width=True, type="primary",
          on_click=guardar, args=(fila["id"], "ESCALAR"))
b2.button("🟢 NO ESCALAR", use_container_width=True,
          on_click=guardar, args=(fila["id"], "NO_ESCALAR"))
b3.button("❔ Dudoso", use_container_width=True,
          on_click=guardar, args=(fila["id"], "DUDOSO"))
