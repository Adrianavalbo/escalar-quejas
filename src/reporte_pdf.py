"""Paso 6. Arma el PDF del reporte: portada (reporte/pdf/portada_practica1.pdf) + cuerpo con cifras leidas de reporte/.

Uso:  python src/reporte_pdf.py
"""
import json
from pathlib import Path

import pandas as pd
from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (Image, KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

RAIZ = Path(__file__).resolve().parents[1]
REP, DATA = RAIZ / "reporte", RAIZ / "data"
SALIDA = REP / "pdf" / "Practica1_ValdezBojorquez.pdf"

for nombre, archivo in [("Arial", "arial.ttf"), ("Arial-B", "arialbd.ttf"), ("Arial-I", "ariali.ttf")]:
    pdfmetrics.registerFont(TTFont(nombre, f"C:/Windows/Fonts/{archivo}"))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="Arial-B", italic="Arial-I")

ss = getSampleStyleSheet()
P = ParagraphStyle("p", parent=ss["Normal"], fontName="Arial", fontSize=9.5, leading=12.6,
                   alignment=TA_JUSTIFY, spaceAfter=4)
H1 = ParagraphStyle("h1", parent=P, fontName="Arial-B", fontSize=12.5, leading=15, spaceBefore=8,
                    spaceAfter=4, textColor=colors.HexColor("#1F3A5F"), alignment=0)
H2 = ParagraphStyle("h2", parent=H1, fontSize=10.5, leading=13, spaceBefore=5, spaceAfter=2)
CELDA = ParagraphStyle("c", parent=P, fontSize=7.8, leading=9.4, alignment=0, spaceAfter=0)
CAP = ParagraphStyle("cap", parent=P, fontName="Arial-I", fontSize=8, leading=10, alignment=1,
                     textColor=colors.HexColor("#444444"))


def tabla(filas, anchos, encabezado=True):
    datos = [[Paragraph(str(c), CELDA) for c in f] for f in filas]
    t = Table(datos, colWidths=[a * cm for a in anchos], repeatRows=1 if encabezado else 0)
    estilo = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#B0B7C3")),
              ("VALIGN", (0, 0), (-1, -1), "TOP"),
              ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if encabezado:
        estilo += [("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E4EAF2"))]
    t.setStyle(TableStyle(estilo))
    return t


def pct(x):
    return f"{x * 100:.0f} %"


def main():
    met = json.loads((REP / "metricas.json").read_text(encoding="utf-8"))
    ana = json.loads((REP / "analisis.json").read_text(encoding="utf-8"))
    corr = json.loads((REP / "prueba_etiquetas_corregidas.json").read_text(encoding="utf-8"))
    costos = pd.read_csv(REP / "tabla_costos.csv")
    cap = pd.read_csv(REP / "capacidad_validacion.csv")
    err = pd.read_csv(REP / "errores_20.csv", dtype={"id": str}).fillna("")
    ood = pd.read_csv(REP / "fuera_de_dominio.csv")
    bq = pd.read_csv(REP / "busqueda_hiperparametros.csv")
    e1 = pd.read_csv(DATA / "etiquetas_respaldo_551.csv", dtype={"id": str})
    ef = pd.read_csv(DATA / "etiquetas.csv", dtype={"id": str})
    dud = pd.read_csv(DATA / "dudosos_primera_pasada.csv", dtype={"id": str})
    s2 = ef[ef.id.isin(dud.id)]
    sp, fin = met["splits"], met["prueba"]["red_densa_calibrada"]
    cal = ana["calibracion_vs_costo"]
    u = ana["umbral_final"]
    n_util = int((ef.etiqueta != "DUDOSO").sum())
    n_esc = int((ef.etiqueta == "ESCALAR").sum())
    h1 = e1.segundos.clip(upper=120).sum() / 3600
    h2 = s2.segundos.clip(upper=120).sum() / 3600
    c1000 = dict(zip(costos.modelo, costos.costo_por_1000))
    oc, cc = corr["oficial"], corr["con_4_etiquetas_corregidas"]

    h = []
    # ---------------- 1. Caso ----------------
    h += [Paragraph("1. Caso elegido y costo de cada tipo de error", H1), Paragraph(
        "<b>Problema.</b> Un equipo de atención recibe cientos de quejas de consumidores sobre productos financieros "
        "(tarjetas, cuentas, hipotecas, cobranza, reportes de crédito). Hay dos filas: la <b>prioritaria</b>, donde "
        "una persona atiende la queja el mismo día, y la <b>normal</b>, con respuesta en unos 10 días. La aplicación "
        "lee el texto de una queja nueva y decide <b>ESCALAR</b> (fila prioritaria) o <b>NO ESCALAR</b>, con su "
        "probabilidad y el umbral aplicado. Dominio: lenguaje, con un clasificador entrenado desde cero "
        "(TF-IDF + red densa), sin modelos de lenguaje ni servicios preentrenados.", P), Paragraph(
        "<b>Pregunta de etiquetado:</b> <i>si esta queja espera 10 días en la fila normal, ¿la persona sufre un daño "
        "serio o irreversible?</i> Se escala si se cumple al menos uno de seis criterios: pérdida inminente de "
        "vivienda o bienes (E1), sin acceso a su dinero para necesidades básicas (E2), fraude sin resolver con "
        "dinero perdido (E3), persona vulnerable (E4), acoso o amenazas del cobrador (E5) o un plazo cercano con "
        "consecuencia grave, como un juicio o un embargo de salario (E6).", P), Paragraph(
        f"<b>Costos.</b> Falso negativo (FN, una queja urgente que se va a la fila normal) = <b>5</b>; falso positivo "
        f"(FP, una queja no urgente atendida el mismo día) = <b>1</b>. Un FP cuesta unos 15 minutos de una persona "
        f"del equipo. Un FN deja a alguien 10 días con un embargo, una cuenta congelada o un cobrador acosándolo, y "
        f"prolongar una respuesta financiera puede generar más cargos, atrasos en otros pagos y registros negativos "
        f"en el historial crediticio, daños difíciles de revertir. El 5:1 se fijó antes de ver la prueba. Con "
        f"probabilidades calibradas, el umbral teórico de mínimo costo es 1/(1+5) = 0.167; el elegido en "
        f"validación fue <b>{u:.2f}</b>.", P)]

    # ---------------- 2. Datos ----------------
    h += [Paragraph("2. Datos y etiquetado", H1), Paragraph(
        "<b>Fuente.</b> Consumer Complaint Database de la CFPB (Estados Unidos), de dominio público (CC0). Los textos "
        "son quejas reales escritas por consumidores, que la propia CFPB anonimiza (nombres, cuentas y fechas "
        "aparecen como XXXX). La descarga oficial ya no incluye la narrativa (verificado el 24-nov-2026: el CSV solo "
        "trae categorías), por lo que se usó la copia pública <i>BEE-spoke-data/consumer-finance-complaints</i> "
        "(Hugging Face, configuración <i>has-text</i>, 2015-03 a 2024-02). Cada queja conserva su Complaint ID "
        "oficial, verificable en el buscador de la CFPB. No se guardan las columnas de empresa, estado ni código "
        "postal. Para reproducir sin los datos reales, <i>src/muestra_sintetica.py</i> genera archivos con la misma "
        "estructura y textos inventados.", P), Paragraph(
        "<b>Muestreo.</b> Se eligieron 805 quejas de 2021-03 a 2024-01, unas 23 por mes, para permitir un split "
        "temporal. Solo textos de 300 a 1,500 caracteres, para que cada uno se lea en menos de un minuto; se quitaron "
        "las cartas plantilla casi idénticas, y las de reporte de crédito, que dominan la base, se limitaron al 35 %. "
        "El orden de etiquetado fue aleatorio.", P), Paragraph(
        f"<b>Quién y cómo etiquetó.</b> <b>Una sola persona, la autora</b>, del 25 al 27 de noviembre de 2026, con una "
        f"app propia que muestra una queja a la vez, ofrece ESCALAR / NO ESCALAR / Dudoso y registra los segundos de "
        f"cada decisión. Primera pasada: {len(e1)} quejas, mediana de {e1.segundos.median():.0f} s por queja "
        f"(percentil 90: {e1.segundos.quantile(.9):.0f} s). Segunda pasada sobre los {len(dud)} Dudoso: "
        f"{len(s2)} revisados, mediana de {s2.segundos.median():.0f} s. <b>Tiempo total: unas {h1 + h2:.1f} horas</b> "
        f"(sumando los segundos con un tope de 120 s por queja, para no contar pausas; sin tope suman "
        f"{e1.segundos.sum() / 3600 + s2.segundos.sum() / 3600:.1f} h). Resultado: <b>{n_util} ejemplos útiles</b> "
        f"({n_esc} ESCALAR, {n_util - n_esc} NO ESCALAR, es decir {n_esc / n_util:.0%} positivos) y 1 Dudoso "
        f"excluido.", P), Paragraph(
        "<b>Control de consistencia.</b> Cada 50 a 150 etiquetas se revisó el balance por producto. Se detectaron dos "
        "derivas: disputas plantilla del reporte de crédito marcadas ESCALAR y deudas en cobranza \"que no son mías\" "
        "sin dinero perdido marcadas ESCALAR. La guía se aclaró una vez (regla 5, tras 150 etiquetas: E3 exige dinero "
        "perdido) y las 40 etiquetas afectadas se volvieron a etiquetar con el criterio ya fijo. <b>Límite:</b> con una "
        "sola etiquetadora no hay acuerdo entre personas que medir; el techo de la aplicación es su criterio.", P)]

    h += [tabla([["Split (temporal)", "Fechas", "n", "ESCALAR", "Uso"],
                 ["Entrenamiento", f"{sp['train']['desde']} a {sp['train']['hasta']}", sp["train"]["n"],
                  sp["train"]["escalar"], "Ajustar pesos"],
                 ["Validación", f"{sp['val']['desde']} a {sp['val']['hasta']}", sp["val"]["n"], sp["val"]["escalar"],
                  "Hiperparámetros, calibración, umbral"],
                 ["Prueba", f"{sp['test']['desde']} a {sp['test']['hasta']}", sp["test"]["n"], sp["test"]["escalar"],
                  "Una sola corrida final"]], [3, 4.6, 1.2, 1.7, 5.5]), Spacer(1, 4)]

    # ---------------- 3. Decisiones ----------------
    mejor = bq.iloc[0]
    h += [Paragraph("3. Decisiones tomadas y alternativas descartadas", H1),
          tabla([["Decisión", "Cifra que la sostiene", "Alternativa descartada y por qué"],
                 ["Split temporal en tres tramos", "284 / 126 / 139 quejas",
                  "Split aleatorio: mezcla periodos y sobreestima el desempeño en quejas futuras."],
                 ["TF-IDF de palabras y pares (1-2), mín. 2 documentos", "~20 mil términos máx.",
                  "Embeddings con LSTM: con 284 ejemplos de entrenamiento no hay datos para aprenderlos."],
                 [f"Red densa {tuple(int(c) for c in mejor.capas.strip('()').strip(',').split(','))}, "
                  f"alpha = {mejor.alpha:g}",
                  f"PR-AUC en validación {mejor.pr_auc_val:.3f} (12 combinaciones, 3 semillas; peor: {bq.pr_auc_val.min():.3f})",
                  "Menos regularización (alpha 0.0001-0.01): PR-AUC 0.63-0.67, sobreajuste. Más neuronas (64 o 128): "
                  "no mejoran (0.698-0.699)."],
                 ["Elegir hiperparámetros por PR-AUC", f"Positivos = {n_esc / n_util:.0%}",
                  "Exactitud: premia no escalar nada."],
                 ["Calibración de Platt en validación", f"ECE {cal['ece_sin_calibrar']} → {cal['ece_calibrada']}",
                  "Isotónica: con 126 ejemplos de validación (42 positivos) tiene riesgo alto de sobreajuste; "
                  "Platt solo ajusta 2 parámetros."],
                 ["Umbral por costo mínimo en validación (5:1)", f"umbral {u:.2f}",
                  "Umbral 0.5 o por F1: ignora que un FN cuesta 5 veces más."],
                 ["Sin límite de capacidad", f"Costo por 1000 en validación: {int(cap.iloc[-1].costo_por_1000_val)} sin "
                  f"límite contra {int(cap[cap.capacidad == '0.35'].costo_por_1000_val.iloc[0])} con un límite del 35 %",
                  "Limitar la fila prioritaria al 35 %: deja pasar el 43 % de los urgentes y cuesta más del doble."],
                 ["Red densa como modelo final", f"Costo por 1000: red {c1000['Red densa calibrada (final)']}, "
                  f"regresión logística {round(met['prueba']['regresion_logistica_calibrada']['costo_por_queja'] * 1000)}",
                  "Regresión logística: equivalente (PR-AUC 0.751 contra 0.750); se reporta como comparación."],
                 ["Filtro de entradas fuera de dominio", "0 rechazos en 410 quejas de entrenamiento y validación",
                  "Sin filtro: el modelo dice ESCALAR en las 7 entradas fuera de dominio que llega a puntuar (de 10)."],
                 ["Entrenar con los 73 Dudoso resueltos en la segunda pasada", "549 en lugar de 476 ejemplos",
                  "Solo la primera pasada: menos datos; en su lugar se reportan aparte."]],
                [4.6, 5.0, 6.4])]

    # ---------------- 4. Evaluacion ----------------
    h += [Paragraph("4. Evaluación con cifras (prueba, corrida única)", H1), Paragraph(
        f"El modelo final se corrió una sola vez sobre prueba (27-nov-2026). Cómputo total de búsqueda, "
        f"entrenamiento y evaluación: unos 7 minutos en CPU. La tabla compara con baselines triviales; el costo "
        f"usa FN = 5 y FP = 1.", P)]
    filas = [["Modelo", "Umbral", "VP", "FP", "FN", "VN", "Recall", "Precisión", "% escalado", "Costo / 1000"]]
    for _, r in costos.iterrows():
        filas.append([r.modelo, r.umbral, r.VP, r.FP, r.FN, r.VN, r.recall, r.precision, r.pct_escalado,
                      f"<b>{r.costo_por_1000}</b>"])
    h += [tabla(filas, [4.6, 1.4, 0.9, 0.9, 0.9, 0.9, 1.3, 1.7, 1.7, 1.7]), Spacer(1, 4), Paragraph(
        f"<b>Lectura.</b> El modelo final cuesta <b>{c1000['Red densa calibrada (final)']} por cada 1000 quejas</b>, "
        f"contra {c1000['Escalar todo']} de escalar todo (la mejor regla trivial) y "
        f"{c1000['No escalar nada (mayoritaria)']} de la clase mayoritaria. Detecta {fin['vp']} de 50 urgentes "
        f"(recall {fin['recall']}) a cambio de escalar el {fin['pct_escalado']:.0f} % de las quejas. Las reglas de "
        f"palabras clave y de la marca \"adulto mayor / militar\" son peores que escalar todo: la urgencia no está en "
        f"palabras sueltas. PR-AUC {fin['pr_auc']} y ROC-AUC {fin['roc_auc']}: el modelo ordena bien, pero no separa "
        f"con suficiente confianza, así que con un costo de 5:1 conviene un umbral bajo.", P)]
    h += [KeepTogether([Table([[Image(str(REP / "matriz_confusion.png"), 5.4 * cm, 4.7 * cm),
                                Image(str(REP / "costo_vs_umbral.png"), 7.6 * cm, 5.3 * cm)]]),
                        Paragraph("Figura 1. Matriz de confusión en prueba y costo por queja según el umbral "
                                  "(la línea punteada es el umbral elegido en validación).", CAP)])]
    h += [Paragraph("Calibración", H2), Paragraph(
        f"<b>Antes:</b> la red sin calibrar subestima la urgencia (ECE {cal['ece_sin_calibrar']}, Brier "
        f"{cal['sin_calibrar_umbral_0.5']['brier']}). <b>Corrección:</b> Platt ajustado en validación. <b>Después:</b> "
        f"ECE {cal['ece_calibrada']}, Brier {cal['calibrada']['brier']}. <b>Efecto sobre el costo:</b> con el umbral "
        f"ingenuo de 0.5, la red sin calibrar escala solo el 14 % y cuesta "
        f"{c1000['Red densa sin calibrar, umbral 0.5']} por cada 1000; calibrada, con su umbral por costo, cuesta "
        f"{c1000['Red densa calibrada (final)']}. Si a la red sin calibrar se le busca su propio umbral por costo "
        f"(0.16), el costo es el mismo ({c1000['Red densa sin calibrar, umbral por costo']}), porque Platt conserva el "
        f"orden. Lo que aporta la calibración es que la probabilidad que ve el usuario signifique algo y que el umbral "
        f"elegido (0.14) quede cerca del teórico (0.167). <b>Conclusión:</b> calibrada, la probabilidad <b>sirve para "
        f"decidir</b>, no solo para ordenar, con la reserva de que la prueba tiene 139 casos y la curva usa grupos "
        f"pequeños.", P),
          KeepTogether([Image(str(REP / "calibracion.png"), 6.2 * cm, 6.2 * cm),
                        Paragraph("Figura 2. Curva de fiabilidad en prueba, antes y después de Platt.", CAP)])]
    sub = met["prueba_por_pasada"]
    h += [Paragraph("Casos que fueron Dudoso", H2), Paragraph(
        f"En los {sub['segunda_pasada_ex_dudosos']['n']} casos de prueba que fueron Dudoso en la primera pasada, el "
        f"modelo apenas distingue (ROC-AUC {sub['segunda_pasada_ex_dudosos']['roc_auc']}, contra "
        f"{sub['primera_pasada']['roc_auc']} en el resto). Es evidencia de que ahí la etiqueta misma es ambigua.", P)]

    # ---------------- 5. Errores ----------------
    h += [Paragraph("5. Análisis de errores: los 20 más informativos", H1), Paragraph(
        f"En prueba hay 50 errores (2 FN, 48 FP). Se tomaron los <b>2 FN</b> y los <b>18 FP</b> con mayor probabilidad "
        f"(los más confiados y, por eso, los más informativos). La autora validó caso por caso la categoría y la "
        f"hipótesis propuestas: 16 se confirmaron tal cual y "
        f"<b>4 resultaron errores de etiqueta</b>, casos donde el modelo acertó.", P)]
    grupos = []
    for catg, g in err.groupby("categoria", sort=False):
        ids = ", ".join(f"{r.id} ({r.tipo})" for r in g.itertuples())
        grupos.append([f"<b>{catg}</b> ({len(g)})", ids, g.hipotesis.iloc[0]])
    orden = {"Etiqueta ambigua o posiblemente incorrecta": 0, "Vocabulario de urgencia sin daño": 1,
             "Queja de servicio con tono enojado": 2, "Señal de urgencia expresada con cifras": 3}
    grupos.sort(key=lambda f: orden.get(f[0].split("</b>")[0][3:], 9))
    hip = {"Etiqueta ambigua o posiblemente incorrecta":
           "El criterio de la guía queda en la frontera: el riesgo está implícito (modificación de hipoteca, temor a "
           "caer en impago) o la etiquetadora aplicó un criterio que la guía no tiene (monto menor a US$100). "
           "4 son errores de etiqueta confirmados (ver abajo).",
           "Vocabulario de urgencia sin daño":
           "\"identity theft\", \"fraud\" y \"frozen\" aparecen en muchos ESCALAR. El modelo aprende la frase y no la "
           "condición de la regla 5 (dinero perdido), que casi nunca se escribe explícitamente.",
           "Queja de servicio con tono enojado":
           "Textos largos, insistentes y enojados (\"multiple times\", \"misled\", \"rude\") sobre bonos, comisiones o "
           "pagos mal aplicados. La bolsa de palabras confunde frustración con urgencia; no hay daño en 10 días.",
           "Señal de urgencia expresada con cifras":
           "Caso 7581470: 115-120 llamadas al día. La limpieza convierte todo número en _num_, así que el modelo no ve "
           "la intensidad, y tras la regla 5 el vocabulario de cobranza quedó asociado a NO ESCALAR."}
    filas = [["Tipo de falla (n)", "Casos (id, tipo)", "Hipótesis de la causa"]]
    for g in grupos:
        filas.append([g[0], g[1], hip[g[0].split("</b>")[0][3:]]])
    h += [tabla(filas, [3.6, 5.2, 7.2]), Spacer(1, 4)]
    rev = err[err.revision_autora != ""]
    h += [Paragraph(
        "<b>Errores de etiqueta confirmados.</b> " + "; ".join(
            f"<b>{r.id}</b>: {r.revision_autora.split(': ', 1)[1].rstrip('.')}" for r in rev.itertuples()) + ".", P),
        Paragraph(
            f"<b>Corrección declarada.</b> El resultado oficial es el de la corrida 1 y no se modifica. Solo como "
            f"referencia: con esas 4 etiquetas de prueba corregidas, el recall pasaría de {oc['recall']} a "
            f"{cc['recall']}, la precisión de {oc['precision']} a {cc['precision']} y el costo de "
            f"{round(oc['costo_por_queja'] * 1000)} a {round(cc['costo_por_queja'] * 1000)} por cada 1000. No se "
            f"reentrenó ni se cambió el umbral.", P)]

    # ---------------- 6. Fuera de dominio ----------------
    h += [Paragraph("6. Entradas fuera de dominio", H1), Paragraph(
        "La aplicación rechaza y pide revisión humana si el texto está vacío, tiene menos de 15 palabras, tiene menos "
        "del 20 % de palabras funcionales del inglés o menos del 50 % de palabras que el modelo conoce. Los límites "
        "se fijaron con entrenamiento y validación (mínimos observados: 0.20 y 0.56). El filtro rechaza 0 de las 139 "
        "quejas de prueba. Respuesta esperada en los 10 casos: rechazar y enviar a revisión humana.", P)]
    filas = [["Entrada", "Qué responde la app", "Modelo sin filtro", "¿Correcto?"]]
    for r in ood.itertuples():
        filas.append([r.entrada, r.responde, r.modelo_sin_filtro, "Sí" if r.correcto else "<b>No</b>"])
    h += [tabla(filas, [3.3, 7.3, 3.0, 2.0]), Spacer(1, 4), Paragraph(
        f"<b>Resultado: {int(ood.correcto.sum())} de 10 rechazadas.</b> La reseña de un teléfono pasa el filtro "
        f"(es inglés con vocabulario de queja) y sale ESCALAR (36 %): el filtro detecta idioma y vocabulario, pero no "
        f"el tema. Las letras al azar se rechazan con un motivo impreciso (\"no parece inglés\"). Sin el filtro, el "
        f"modelo diría ESCALAR en todos los casos que puntúa, porque con un umbral de {u:.2f} casi cualquier texto lo "
        f"supera. Tiempo de respuesta: 1 a 15 ms por caso (200 ms la primera vez, al cargar el modelo) y 50 ms con un "
        f"texto de 90 mil caracteres.", P)]

    # ---------------- 7. Produccion ----------------
    h += [Paragraph("7. Qué invalidaría la aplicación en producción y cuándo no usarla", H1), Paragraph(
        f"<b>Capacidad del equipo.</b> La aplicación escala el {fin['pct_escalado']:.0f} % de las quejas. Si el equipo "
        f"no puede atender ese volumen el mismo día, el supuesto de 5:1 deja de describir el costo real y hay que "
        f"redefinir el costo o la capacidad con datos de operación, y volver a elegir el umbral en un conjunto nuevo.", P),
        Paragraph(
            "<b>Cambio de distribución.</b> Los datos terminan en 2024-01. Una ola de cartas plantilla, un cambio en "
            "la mezcla de productos, nuevas formas de fraude o quejas escritas por plantillas automáticas cambian el "
            "vocabulario. <b>Señal de alarma:</b> si el porcentaje escalado en un mes se aleja más de 10 puntos del "
            "69 %, o si más del 5 % de las entradas se rechazan, hay que volver a etiquetar una muestra y reentrenar.", P),
        Paragraph(
            "<b>Criterio de una sola persona.</b> Las etiquetas reflejan la guía tal como la aplicó una etiquetadora, "
            "con 4 errores confirmados entre los 20 casos revisados. Si el equipo usa otro criterio de urgencia (por "
            "ejemplo, que todo robo de identidad es urgente), el modelo queda inválido.", P),
        Paragraph(
            "<b>No usarla</b> con textos en otro idioma (por ejemplo, quejas en español: se rechazan, no se juzgan), "
            "con mensajes que no son quejas financieras (el filtro no detecta el tema), como única decisión en casos "
            "con amenazas legales o de salud explícitas (deben escalarse siempre por regla), ni para decidir quién "
            "<i>no</i> recibe atención: un NO ESCALAR solo significa la fila normal.", P),
        Paragraph(
            "<b>Declaraciones.</b> (1) La fuente es una copia de terceros de la base oficial. (2) Etiquetó una sola "
            "persona. (3) La guía se aclaró una vez durante el etiquetado y las etiquetas afectadas se rehicieron "
            "antes de entrenar. (4) La prueba se corrió una sola vez; el análisis posterior (capacidad, filtro, "
            "errores) se hizo sin reentrenar ni cambiar el umbral, y los límites del filtro se fijaron con "
            "entrenamiento y validación. La idea de limitar la fila prioritaria al 35 % se planteó <b>después</b> de "
            "ver la corrida 1; no se aplicó, se mantuvo el resultado original y la cifra que la descarta es de "
            "validación. (5) Las 4 etiquetas de prueba corregidas se reportan aparte y no cambian el resultado "
            "oficial. (6) Se usó un asistente de IA (Claude) para programar y redactar; el modelo entregado no usa "
            "ningún LLM, y las etiquetas, los criterios de la guía y la validación de los errores son de la autora.",
            P)]

    # ---------------- 8. Guia y aplicacion ----------------
    h += [PageBreak(), Paragraph("8. Guía de etiquetado y la aplicación", H1), Paragraph(
        "Criterios con los que se etiquetaron las 549 quejas (archivo <i>data/guia_etiquetado.md</i>). Basta con que "
        "se cumpla uno para ESCALAR; si no se cumple ninguno, la queja va a la fila normal.", P),
          tabla([["Criterio", "Cuándo aplica", "Señales típicas en el texto (inglés)"],
                 ["E1", "Pérdida inminente o en curso de vivienda, vehículo o bienes",
                  "foreclosure, sale date, eviction, repossess, tow"],
                 ["E2", "Sin acceso a su dinero ahora y sin poder cubrir necesidades",
                  "account frozen, funds held, can't pay rent, food, medicine"],
                 ["E3", "Fraude o cargos no autorizados sin resolver, <b>con dinero perdido</b>",
                  "scam, stolen, unauthorized, drained my account"],
                 ["E4", "Persona vulnerable afectada", "elderly, disabled, hospital, veteran, domestic violence"],
                 ["E5", "Acoso o amenazas del acreedor o cobrador", "threatened arrest, calls at work, harassment"],
                 ["E6", "Plazo cercano con consecuencia grave", "court date, garnishment, deadline"],
                 ["NO", "Disputas plantilla del reporte de crédito, mal servicio, comisiones pequeñas, problemas "
                        "resueltos o pasados, solicitudes de información, deuda \"que no es mía\" sin dinero perdido "
                        "(regla 5)", "inaccurate, 15 USC 1681, please explain, on hold"]],
                [1.4, 7.6, 7.0]), Spacer(1, 4), Paragraph(
        "<b>Reglas de desempate:</b> juzgar solo con el texto; una amenaza vaga del consumidor (\"I will sue\") no es "
        "E5; si el daño ocurrió hace meses y solo pide corrección, es NO ESCALAR; ante una duda de más de unos 20 s, "
        "Dudoso (excluido del entrenamiento).", P), Paragraph(
        "<b>La aplicación.</b> Quien la usa pega el texto y presiona Decidir; no programa ni reentrena nada. Se abre "
        "con doble clic en <i>Abrir app.bat</i>, que instala lo necesario la primera vez. Muestra la clase, la "
        "probabilidad calibrada, el umbral aplicado y el tiempo de respuesta, y explica por qué decidió. Código, "
        "datos y resultados: <b>github.com/adrianavalbo/escalar-quejas</b>.", P)]
    from reportlab.lib.utils import ImageReader

    def img(ruta, ancho_cm):
        w, hh = ImageReader(str(ruta)).getSize()
        return Image(str(ruta), ancho_cm * cm, ancho_cm * cm * hh / w)

    h += [KeepTogether([Table([[img(REP / "app_escalar.png", 8.2), img(REP / "app_rechazo.png", 8.2)]],
                              style=[("VALIGN", (0, 0), (-1, -1), "TOP")]),
                        Paragraph("Figura 3. La aplicación con una queja nueva que nunca se usó en el desarrollo "
                                  "(izquierda: ESCALAR, 32 % frente a un umbral de 14 %) y con una entrada fuera de "
                                  "dominio en español (derecha: la app no decide y pide revisión humana).", CAP)])]

    doc = SimpleDocTemplate(str(REP / "pdf" / "_cuerpo.pdf"), pagesize=letter, leftMargin=2 * cm, rightMargin=2 * cm,
                            topMargin=1.8 * cm, bottomMargin=1.8 * cm,
                            title="Práctica 1: ¿Escalar esta queja a una persona hoy?",
                            author="Adriana Arisbet Valdez Bojorquez")

    def pie(canvas, d):
        canvas.setFont("Arial", 8)
        canvas.drawRightString(letter[0] - 2 * cm, 1.1 * cm, f"{d.page + 1}")
        canvas.drawString(2 * cm, 1.1 * cm, "Práctica 1 · Valdez Bojorquez Adriana Arisbet")

    doc.build(h, onFirstPage=pie, onLaterPages=pie)
    w = PdfWriter()
    for f in [REP / "pdf" / "portada_practica1.pdf", REP / "pdf" / "_cuerpo.pdf"]:
        for pg in PdfReader(str(f)).pages:
            w.add_page(pg)
    with open(SALIDA, "wb") as fh:
        w.write(fh)
    print(f"{SALIDA}: {len(w.pages)} páginas")


if __name__ == "__main__":
    main()
