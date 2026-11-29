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

# ---------------- tema claro / oscuro ----------------
PALETAS = {
    "claro": dict(bg="#F4F6FA", surface="#FFFFFF", surface2="#EEF2F7", text="#1A2230", muted="#5F6B7C",
                  border="#DDE3EB", primary="#3366CC", hero1="#1F3A5F", hero2="#3366CC", herotext="#FFFFFF",
                  heromuted="#D6E2F2", track="#E3E8EF", shadow="0 1px 3px rgba(16,24,40,.07)",
                  esc="#C62828", esc_bg="#FDECEA", no="#1B7F4B", no_bg="#E8F5EE", rev="#A35F00", rev_bg="#FFF4E0"),
    "oscuro": dict(bg="#0F141B", surface="#18202B", surface2="#212B38", text="#E6EBF2", muted="#9AA6B6",
                   border="#2C3846", primary="#7AA2F7", hero1="#16263D", hero2="#24406B", herotext="#F2F6FC",
                   heromuted="#AFC3DD", track="#2A3441", shadow="0 1px 3px rgba(0,0,0,.4)",
                   esc="#FF6B6B", esc_bg="#3A1F22", no="#4CD38A", no_bg="#16301F", rev="#F5B04C", rev_bg="#3A2D14"),
}
if "oscuro" not in st.session_state:
    try:
        st.session_state.oscuro = st.context.theme.type == "dark"
    except Exception:
        st.session_state.oscuro = False

_, col_tema = st.columns([5, 1.25])
col_tema.toggle("🌙 Oscuro", key="oscuro")
C = PALETAS["oscuro" if st.session_state.oscuro else "claro"]

st.markdown(f"""
<style>
  :root {{ {''.join(f'--{k}:{v};' for k, v in C.items())} }}
  .stApp {{ background: var(--bg); color: var(--text); }}
  /* la barra superior de Streamlit es transparente pero captura clics: solo sus botones reciben el puntero */
  [data-testid="stHeader"] {{ background: transparent; pointer-events: none; }}
  [data-testid="stHeader"] [data-testid="stToolbar"], [data-testid="stHeader"] button,
  [data-testid="stHeader"] a {{ pointer-events: auto; }}
  .block-container {{ padding-top: 3.6rem; max-width: 860px; }}
  .stApp [data-testid="stMarkdownContainer"] li, .stApp [data-testid="stMarkdownContainer"] p,
  .stApp [data-testid="stWidgetLabel"] p, .stApp label p {{ color: var(--text); }}
  [data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {{ color: var(--muted) !important; }}
  textarea {{ background: var(--surface) !important; color: var(--text) !important;
              border: 1px solid var(--border) !important; border-radius: 12px !important; font-size: .95rem !important; }}
  textarea::placeholder {{ color: var(--muted) !important; opacity: .8; }}
  [data-testid="stTextArea"] > div {{ border: none !important; background: transparent !important; }}
  [data-testid="stExpander"] details {{ background: var(--surface); border: 1px solid var(--border); border-radius: 12px; }}
  [data-testid="stExpander"] summary, [data-testid="stExpander"] summary p {{ color: var(--text); font-weight: 600; }}
  div.stButton > button {{ border-radius: 10px; font-weight: 650; padding: .55rem 1.1rem; }}
  div.stButton > button[kind="primary"], div.stButton > button[kind="primary"] p {{ color: #FFFFFF !important; }}
  div.stButton > button[kind="secondary"] {{ background: var(--surface); color: var(--text); border: 1px solid var(--border); }}
  div.stButton > button[kind="secondary"]:hover {{ border-color: var(--primary); color: var(--primary); }}

  .hero {{ background: linear-gradient(135deg, var(--hero1) 0%, var(--hero2) 100%); border-radius: 18px;
           padding: 26px 28px 22px; margin-bottom: 20px; }}
  .hero .kicker {{ color: var(--heromuted) !important; font-size: .78rem; letter-spacing: .12em; text-transform: uppercase;
                   font-weight: 700; margin-bottom: 6px; }}
  .stApp .hero h1 {{ color: var(--herotext) !important; font-size: 1.75rem; line-height: 1.2; margin: 0 0 10px; padding: 0; }}
  .stApp .hero .sub {{ color: var(--heromuted) !important; font-size: 1rem; line-height: 1.55; margin: 0; max-width: 620px; }}
  .chips {{ margin-top: 16px; display: flex; flex-wrap: wrap; gap: 8px; }}
  .stApp .chip {{ background: rgba(255,255,255,.13); color: var(--herotext) !important; border: 1px solid rgba(255,255,255,.18);
           border-radius: 999px; padding: 4px 12px; font-size: .78rem; }}

  .pasos {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin: 0 0 22px; }}
  .paso {{ background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 14px 16px;
           box-shadow: var(--shadow); }}
  .paso .n {{ display: inline-flex; align-items: center; justify-content: center; width: 26px; height: 26px;
              border-radius: 50%; background: var(--surface2); color: var(--primary); font-weight: 800;
              font-size: .85rem; margin-bottom: 8px; }}
  .paso .t {{ font-weight: 700; color: var(--text); font-size: .95rem; margin-bottom: 3px; }}
  .paso .d {{ color: var(--muted); font-size: .84rem; line-height: 1.45; }}

  .leyenda {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px; margin: 4px 0 6px; }}
  .ley {{ border-radius: 12px; padding: 10px 12px; border: 1px solid var(--border); background: var(--surface); }}
  .ley .h {{ font-weight: 800; font-size: .88rem; }}
  .ley .d {{ color: var(--muted); font-size: .78rem; line-height: 1.35; margin-top: 2px; }}
  .titulo {{ font-weight: 750; font-size: 1.02rem; color: var(--text); margin: 6px 0 8px; }}

  .res {{ border-radius: 18px; padding: 22px 24px; margin-top: 10px; background: var(--rbg);
          border: 2px solid var(--rc); box-shadow: var(--shadow); }}
  .res .top {{ display: flex; align-items: center; gap: 16px; }}
  .res .ico {{ width: 58px; height: 58px; border-radius: 50%; background: var(--rc); color: #fff; flex: none;
               display: flex; align-items: center; justify-content: center; font-size: 1.7rem; font-weight: 800; }}
  .res .etq {{ font-size: .74rem; letter-spacing: .12em; text-transform: uppercase; color: var(--rc); font-weight: 800; }}
  .res .clase {{ font-size: 2rem; font-weight: 850; color: var(--rc); line-height: 1.1; }}
  .res .accion {{ color: var(--text); font-size: 1rem; margin-top: 4px; }}
  .res .porque {{ color: var(--text); font-size: .9rem; margin-top: 14px; padding-top: 12px;
                  border-top: 1px dashed var(--border); line-height: 1.5; }}
  .barra {{ position: relative; height: 18px; border-radius: 999px; background: var(--track); margin: 34px 0 6px; overflow: visible; }}
  .zona {{ position: absolute; top: 0; bottom: 0; right: 0; border-radius: 0 999px 999px 0;
           background: repeating-linear-gradient(45deg, transparent 0 6px, rgba(127,127,127,.10) 6px 12px); }}
  .relleno {{ position: absolute; left: 0; top: 0; bottom: 0; border-radius: 999px; background: var(--rc); }}
  .marca {{ position: absolute; top: -8px; bottom: -8px; width: 3px; background: var(--text); border-radius: 2px; }}
  .marca span {{ position: absolute; top: -24px; left: 50%; transform: translateX(-50%); white-space: nowrap;
                 font-size: .74rem; color: var(--text); font-weight: 700; background: var(--surface);
                 border: 1px solid var(--border); border-radius: 6px; padding: 1px 6px; }}
  .escala {{ display: flex; justify-content: space-between; font-size: .72rem; color: var(--muted); }}
  .stats {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 14px; }}
  .stat {{ background: var(--surface); border: 1px solid var(--border); border-radius: 14px; padding: 12px 16px;
           box-shadow: var(--shadow); }}
  .stat .k {{ font-size: .72rem; color: var(--muted); text-transform: uppercase; letter-spacing: .06em; font-weight: 700; }}
  .stat .v {{ font-size: 1.55rem; font-weight: 800; color: var(--text); margin-top: 2px; }}
  .nota {{ font-size: .84rem; color: var(--muted); margin-top: 12px; }}
  .pie {{ font-size: .78rem; color: var(--muted); text-align: center; margin: 30px 0 10px; }}

  @media (max-width: 640px) {{
    .pasos, .leyenda, .stats {{ grid-template-columns: 1fr; }}
    .hero h1 {{ font-size: 1.4rem; }}
    .res .clase {{ font-size: 1.6rem; }}
  }}
</style>
""", unsafe_allow_html=True)

# ---------------- encabezado ----------------
st.markdown("""
<div class="hero">
  <div class="kicker">Clasificador de urgencia · quejas financieras</div>
  <h1>🚦 ¿Escalar esta queja a una persona hoy?</h1>
  <p class="sub">Analiza la queja de un consumidor y decide si debe atenderse el mismo día
     o si puede esperar la respuesta habitual.</p>
  <div class="chips">
    <span class="chip">TF-IDF + red densa</span>
    <span class="chip">Probabilidad calibrada</span>
    <span class="chip">Umbral por costo</span>
    <span class="chip">Sin modelos de lenguaje</span>
  </div>
</div>
<div class="pasos">
  <div class="paso"><div class="n">1</div><div class="t">Pega la queja</div>
    <div class="d">El texto completo del consumidor, en inglés.</div></div>
  <div class="paso"><div class="n">2</div><div class="t">Presiona Decidir</div>
    <div class="d">El modelo estima la probabilidad de que sea urgente.</div></div>
  <div class="paso"><div class="n">3</div><div class="t">Revisa el resultado</div>
    <div class="d">Si la probabilidad supera el umbral, va a la fila prioritaria.</div></div>
</div>
""", unsafe_allow_html=True)

try:
    _, UMBRAL, _ = cargar()
except Exception as ex:  # el modelo no esta: mensaje claro en vez de una traza
    st.error(f"No se pudo cargar el modelo ({ex}). Ejecuta primero src/entrenar.py.")
    st.stop()


def limpiar_texto():
    st.session_state.texto = ""
    st.session_state.pop("resultado", None)


# ---------------- entrada ----------------
texto = st.text_area("Texto de la queja", key="texto", height=200,
                     placeholder="I am writing because my bank froze my account and I cannot pay rent...")
n_pal = len(texto.split())
st.caption(f"{n_pal} palabras · {len(texto)} caracteres · mínimo {MIN_PALABRAS} palabras para decidir")

c1, c2, _ = st.columns([1.2, 1, 3])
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

# ---------------- resultado ----------------
r = st.session_state.get("resultado")
if r:
    prob, umbral = r["probabilidad"], r["umbral"]
    if r["rechazo"]:
        rc, rbg, ico, etq = C["rev"], C["rev_bg"], "?", "La app no decide"
        clase, accion = "REVISIÓN HUMANA", "Envía este caso a una persona del equipo."
        porque = f"<b>Motivo:</b> {html.escape(r['rechazo'])}"
    elif r["clase"] == "ESCALAR":
        rc, rbg, ico, etq = C["esc"], C["esc_bg"], "!", "Resultado"
        clase, accion = "ESCALAR", "Fila prioritaria: atender <b>hoy</b>."
        porque = (f"<b>Por qué:</b> la probabilidad de urgencia ({prob:.0%}) está <b>por encima</b> del umbral "
                  f"({umbral:.0%}). Dejar sin atender un caso urgente cuesta 5 veces más que atender antes uno "
                  f"que no lo era, por eso el umbral es bajo.")
    else:
        rc, rbg, ico, etq = C["no"], C["no_bg"], "✓", "Resultado"
        clase, accion = "NO ESCALAR", "Fila normal: respuesta habitual (unos 10 días)."
        porque = (f"<b>Por qué:</b> la probabilidad de urgencia ({prob:.0%}) está <b>por debajo</b> del umbral "
                  f"({umbral:.0%}).")

    barra = ""
    if prob is not None:
        barra = (f'<div class="barra"><div class="zona" style="left:{umbral * 100:.1f}%"></div>'
                 f'<div class="relleno" style="width:{max(prob * 100, 1.5):.1f}%;'
                 f'{"background:var(--muted);opacity:.55" if r["rechazo"] else ""}"></div>'
                 f'<div class="marca" style="left:calc({umbral * 100:.1f}% - 1px)"><span>umbral {umbral:.0%}</span>'
                 f'</div></div><div class="escala"><span>0 %</span><span>50 %</span><span>100 %</span></div>')
    nota = ""
    if r["rechazo"] and prob is not None:
        nota = (f'<div class="nota">Como referencia, el modelo habría dicho <b>{r["clase_modelo"]}</b> '
                f'({prob:.0%}), pero la entrada no se parece a los datos de entrenamiento, así que ese número '
                f'no es confiable.</div>')
    p_txt = "—" if prob is None else f"{prob:.0%}"

    st.markdown(f"""
    <div class="res" style="--rc:{rc}; --rbg:{rbg}">
      <div class="top">
        <div class="ico">{ico}</div>
        <div><div class="etq">{etq}</div><div class="clase">{clase}</div><div class="accion">{accion}</div></div>
      </div>
      {barra}
      <div class="porque">{porque}</div>
      {nota}
    </div>
    <div class="stats">
      <div class="stat"><div class="k">Probabilidad de urgencia</div><div class="v">{p_txt}</div></div>
      <div class="stat"><div class="k">Umbral aplicado</div><div class="v">{umbral:.0%}</div></div>
      <div class="stat"><div class="k">Tiempo de respuesta</div><div class="v">{r['ms']:.0f} ms</div></div>
    </div>
    """, unsafe_allow_html=True)
else:
    st.markdown(f"""
    <div class="titulo">Posibles resultados</div>
    <div class="leyenda">
      <div class="ley"><div class="h" style="color:{C['esc']}">● ESCALAR</div>
        <div class="d">Probabilidad ≥ {UMBRAL:.0%}. Fila prioritaria, atender hoy.</div></div>
      <div class="ley"><div class="h" style="color:{C['no']}">● NO ESCALAR</div>
        <div class="d">Probabilidad &lt; {UMBRAL:.0%}. Fila normal.</div></div>
      <div class="ley"><div class="h" style="color:{C['rev']}">● REVISIÓN HUMANA</div>
        <div class="d">Texto vacío, muy corto, en otro idioma o fuera de tema.</div></div>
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
