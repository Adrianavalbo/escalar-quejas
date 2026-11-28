@echo off
chcp 65001 >nul
title Clasificador de quejas - no cierres esta ventana mientras uses la app
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Primera vez en esta computadora: instalando lo necesario, tarda unos minutos...
    where py >nul 2>nul && (py -3 -m venv .venv) || (python -m venv .venv)
    if not exist ".venv\Scripts\python.exe" (
        echo.
        echo No se encontro Python. Instala Python 3.11 o superior desde python.org y vuelve a abrir este archivo.
        pause
        exit /b 1
    )
    ".venv\Scripts\python.exe" -m pip install -q -r requirements.txt
)

if not exist "modelos\clasificador.joblib" (
    echo Falta el modelo modelos\clasificador.joblib. Copia la carpeta completa del proyecto.
    pause
    exit /b 1
)

echo.
echo  La app se abrira en tu navegador en unos segundos.
echo  Para apagarla, cierra esta ventana.
echo.
".venv\Scripts\python.exe" -m streamlit run app\clasificar.py --server.headless false --browser.gatherUsageStats false
pause
