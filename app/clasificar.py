"""App final: pega una queja y obtén ESCALAR / NO ESCALAR, la probabilidad y el umbral.

Uso:  doble clic en "Abrir app.bat"   o   .venv\\Scripts\\python.exe -m streamlit run app\\clasificar.py
"""
import html
import sys
import time
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from predecir import MIN_PALABRAS, cargar, evaluar  # noqa: E402

st.set_page_config(page_title="¿Escalar esta queja?", page_icon="🚦", layout="centered")

st.markdown("""
<style>
  .block-container {padding-top: 2.2rem; max-width: 820px;}
  .hero {background: linear-gradient(135deg, #1F3A5F 0%, #2B5C8A 100%); color: #fff;
         border-radius: 16px; padding: 22px 26px; margin-bottom: 18px;}
  .hero h1 {color: #fff; font-size: 1.65rem; margin: 0 0 6px 0; padding: 0;}
  .hero p {color: #D9E4F0; margin: 0; font-size: .95rem; line-height: 1.45;}
  .chips {margin-top: 12px;}
  .chip {display: inline-block; background: rgba(255,255,255,.14); color: #fff; border-radius: 999px;
         padding: 3px 11px; font-size: .78rem; margin: 0 6px 6px 0;}
  .card {background: #fff; border: 1px solid #E3E7ED; border-radius: 14px; padding: 18px 22px;
         box-shadow: 0 1px 3px rgba(16,24,40,.06); margin-top: 6px;}
  .res {border-left: 8px solid var(--c); background: var(--bg);}
  .res .etq {font-size: .78rem; letter-spacing: .08em; text-transform: uppercase; color: var(--c);
             font-weight: 700;}
  .res .clase {font-size: 1.9rem; font-weight: 800; color: var(--c); margin: 2px 0 4px 0;}
  .res .desc {color: #3A4556; font-size: .95rem;}
  .stats {display: flex; gap: 12px; margin-top: 14px; flex-wrap: wrap;}
  .stat {flex: 1 1 150px; background: #fff; border: 1px solid #E3E7ED; border-radius: 12px; padding: 10px 14px;}
  .stat .k {font-size: .75rem; color: #6B7686; text-transform: uppercase; letter-spacing: .05em;}
  .stat .v {font-size: 1.45rem; font-weight: 700; color: #1C2430;}
  .barra {position: relative; height: 16px; border-radius: 999px; background: #E9EDF2; margin: 22px 0 6px 0;}
  .relleno {position: absolute; left: 0; top: 0; bottom: 0; border-radius: 999px; background: var(--c);}
  .marca {position: absolute; top: -7px; bottom: -7px; width: 3px; background: #1C2430; border-radius: 2px;}
  .marca span {position: absolute; top: -20px; left: 50%; transform: translateX(-50%); white-space: nowrap;
               font-size: .72rem; color: #1C2430; font-weight: 600;}
  .escala {display: flex; justify-content: space-between; font-size: .72rem; color: #6B7686;}
  .nota {font-size: .82rem; color: #5A6575; margin-top: 10px;}
  .pie {font-size: .78rem; color: #7A8494; text-align: center; margin-top: 28px;}
  div.stButton > button {border-radius: 10px; font-weight: 600; padding: .5rem 1.2rem;}
</style>
""", unsafe_allow_html=True)

st.markdown("""
<div class="hero">
  <h1>🚦 ¿Escalar esta queja a una persona hoy?</h1>
  <p>Pega el texto de una queja de un consumidor sobre un producto financiero (en inglés).
     La app decide si va a la <b>fila prioritaria</b> (atención el mismo día) o a la <b>fila normal</b>
     (respuesta en unos 10 días).</p>
  <div class="chips"><span class="chip">TF-IDF + red densa</span><span class="chip">Probabilidad calibrada</span>
  <span class="chip">Umbral por costo (FN = 5 · FP = 1)</span><span class="chip">Sin modelos de lenguaje</span></div>
</div>
""", unsafe_allow_html=True)

try:
    cargar()
except Exception as ex:  # el modelo no esta: mensaje claro en vez de una traza
    st.error(f"No se pudo cargar el modelo ({ex}). Ejecuta primero src/entrenar.py.")
    st.stop()


def limpiar_texto():
    st.session_state.texto = ""
    st.session_state.pop("resultado", None)


texto = st.text_area("Texto de la queja", key="texto", height=210,
                     placeholder="I am writing because my bank froze my account and I cannot pay rent...")
n_pal = len(texto.split())
st.caption(f"{n_pal} palabras · {len(texto)} caracteres · mínimo {MIN_PALABRAS} palabras para decidir")

c1, c2, _ = st.columns([1.1, 1, 3])
decidir = c1.button("Decidir", type="primary", use_container_width=True)
c2.button("Limpiar", on_click=limpiar_texto, use_container_width=True)

if decidir:
    t0 = time.perf_counter()
    try:
        r = evaluar(texto)
    except Exception as ex:
        st.error(f"No se pudo procesar el texto ({type(ex).__name__}). Envíalo a revisión humana.")
        st.stop()
    r["ms"] = (time.perf_counter() - t0) * 1000
    st.session_state.resultado = r

r = st.session_state.get("resultado")
if r:
    prob, umbral = r["probabilidad"], r["umbral"]
    if r["rechazo"]:
        c, bg, etq = "#B26A00", "#FFF7E8", "No decido"
        clase, desc = "REVISIÓN HUMANA", html.escape(r["rechazo"])
    elif r["clase"] == "ESCALAR":
        c, bg, etq = "#C0392B", "#FDF1EF", "Resultado"
        clase, desc = "🔴 ESCALAR", "Fila prioritaria: atender hoy."
    else:
        c, bg, etq = "#1E8449", "#EFF8F2", "Resultado"
        clase, desc = "🟢 NO ESCALAR", "Fila normal: puede esperar la respuesta habitual."

    p_txt = "—" if prob is None else f"{prob:.0%}"
    barra = ""
    if prob is not None:
        barra = (f'<div class="barra"><div class="relleno" style="width:{prob * 100:.1f}%"></div>'
                 f'<div class="marca" style="left:calc({umbral * 100:.1f}% - 1px)"><span>umbral {umbral:.0%}</span>'
                 f'</div></div><div class="escala"><span>0 %</span><span>50 %</span><span>100 %</span></div>')
    nota = ""
    if r["rechazo"] and prob is not None:
        nota = (f'<div class="nota">Como referencia, el modelo habría dicho <b>{r["clase_modelo"]}</b>, pero la '
                f'entrada no se parece a los datos de entrenamiento, así que ese número no es confiable.</div>')

    st.markdown(f"""
    <div class="card res" style="--c:{c}; --bg:{bg}">
      <div class="etq">{etq}</div>
      <div class="clase">{clase}</div>
      <div class="desc">{desc}</div>
      {barra}
      {nota}
    </div>
    <div class="stats">
      <div class="stat"><div class="k">Probabilidad de urgencia</div><div class="v">{p_txt}</div></div>
      <div class="stat"><div class="k">Umbral aplicado</div><div class="v">{umbral:.0%}</div></div>
      <div class="stat"><div class="k">Tiempo de respuesta</div><div class="v">{r['ms']:.0f} ms</div></div>
    </div>
    """, unsafe_allow_html=True)

st.write("")
with st.expander("¿Cómo decide?"):
    st.markdown(
        "- **Modelo:** TF-IDF + red neuronal densa, entrenado desde cero con 284 quejas reales de la CFPB "
        "(2021-03 a 2022-08), etiquetadas a mano por una sola persona.\n"
        "- **Probabilidad calibrada** (Platt). El umbral minimiza el costo esperado suponiendo que "
        "**dejar sin atender un caso urgente cuesta 5 veces más** que atender antes uno que no lo era. "
        "Por eso el umbral es bajo y la app escala con facilidad.\n"
        "- **Revisión humana** si el texto está vacío, es muy corto, no está en inglés o usa vocabulario que el "
        "modelo no conoce.\n"
        "- **No la uses** con textos en otro idioma, mensajes que no sean quejas financieras, ni para decidir "
        "sin revisión humana en casos legales o de salud.")

st.markdown('<div class="pie">Práctica 1 · Inteligencia Artificial · Adriana Arisbet Valdez Bojorquez</div>',
            unsafe_allow_html=True)
