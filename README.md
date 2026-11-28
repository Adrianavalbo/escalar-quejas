# Práctica 1: ¿escalar esta queja a una persona hoy?

Clasificador de texto entrenado desde cero (TF-IDF + red densa, sin LLM ni modelos preentrenados). Recibe una queja de un consumidor y devuelve ESCALAR o NO ESCALAR, con su probabilidad y el umbral aplicado.

## Datos

- **Fuente:** Consumer Complaint Database de la CFPB (EE. UU.), dominio público (CC0). La descarga oficial ya no incluye el texto de las quejas (verificado el 24-nov-2026), así que se usa la copia pública con texto en https://huggingface.co/datasets/BEE-spoke-data/consumer-finance-complaints (config `has-text`, 2015-03 a 2024-02). Ventana usada: 2021-03 a 2024-01.
- La CFPB ya anonimiza los textos (`XXXX`). No se guardan las columnas de empresa, estado ni código postal (los textos pueden mencionar empresas, no personas).
- **Etiquetas:** puestas a mano, una por una, por una sola persona (la autora), con la guía [data/guia_etiquetado.md](data/guia_etiquetado.md). La app etiquetadora registra los segundos de cada caso en `data/etiquetas.csv`.

## Usar la app sin programar

Doble clic en **`Abrir app.bat`**. Se abre en el navegador; se pega una queja (en inglés) y se presiona **Decidir**. Para apagarla, se cierra la ventana negra. En otra computadora con Python 3.11 o superior, la primera vez instala lo necesario sola (unos minutos).

## Pasos

```
# 1. Muestrear el pool (una vez)
.venv\Scripts\python.exe src\muestrear.py

# 2. Etiquetar (se puede pausar y continuar)
.venv\Scripts\python.exe -m streamlit run app\etiquetar.py

# 3. Entrenar, calibrar y evaluar (corre la prueba UNA sola vez; ya se corrió el 27-nov-2026)
.venv\Scripts\python.exe src\entrenar.py

# 4. Análisis sin reentrenar: costo por 1000 casos, calibración vs. costo, capacidad, 20 errores
.venv\Scripts\python.exe src\analizar.py

# 5. Diez entradas fuera de dominio y tiempo de respuesta
.venv\Scripts\python.exe src\fuera_de_dominio.py

# 6. App final
.venv\Scripts\python.exe -m streamlit run app\clasificar.py

# 7. PDF del reporte (portada + cuerpo con cifras leídas de reporte/)
.venv\Scripts\python.exe src\reporte_pdf.py
```

Resultados en `reporte/` y modelo en `modelos/clasificador.joblib`.

## Reproducir sin los datos reales

`src\muestra_sintetica.py` genera en `data/muestra_sintetica/` archivos con la misma estructura (`pool.csv`, `etiquetas.csv`, `dudosos_primera_pasada.csv`) y textos inventados. Copie esos archivos a la carpeta `data/` de una copia del proyecto y corra los pasos 3 a 6. Los números no se parecen a los reales.
