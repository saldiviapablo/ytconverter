@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

cd /d "%~dp0"

echo ==================================================
echo Extractor de Transcripciones de YouTube (Windows)
echo ==================================================
echo.

set "PYTHON_CMD="

py -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if !ERRORLEVEL! equ 0 (
    set "PYTHON_CMD=py"
    echo [OK] Se detecto el lanzador py compatible con Python 3.10+.
) else (
    python -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if !ERRORLEVEL! equ 0 (
        set "PYTHON_CMD=python"
        echo [OK] Se detecto el comando python compatible con Python 3.10+.
    )
)

if not defined PYTHON_CMD (
    echo.
    echo ERROR: No se encontro una instalacion valida de Python 3.10 o superior.
    echo.
    echo Por favor, instala Python para Windows desde https://www.python.org/
    echo IMPORTANTE: Durante la instalacion, marca la casilla "Add Python to PATH".
    echo.
    pause
    exit /b 1
)

set "VENV_PYTHON=.venv\Scripts\python.exe"

set "VENV_OK=1"
if not exist "%VENV_PYTHON%" (
    set "VENV_OK=0"
) else (
    "%VENV_PYTHON%" -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
    if !ERRORLEVEL! neq 0 set "VENV_OK=0"
    
    "%VENV_PYTHON%" -c "import streamlit, youtube_transcript_api, yt_dlp" >nul 2>&1
    if !ERRORLEVEL! neq 0 set "VENV_OK=0"
    
    "%VENV_PYTHON%" -m pip check >nul 2>&1
    if !ERRORLEVEL! neq 0 set "VENV_OK=0"
)

if !VENV_OK! equ 0 (
    echo.
    echo [INFO] Creando o reparando el entorno virtual (.venv)...
    if not exist ".venv" (
        "%PYTHON_CMD%" -m venv .venv
        if !ERRORLEVEL! neq 0 (
            echo.
            echo ERROR: Fallo la creacion del entorno virtual .venv.
            pause
            exit /b 1
        )
    )
    
    echo [INFO] Actualizando pip e instalando dependencias desde requirements.txt...
    "%VENV_PYTHON%" -m pip install --upgrade pip
    "%VENV_PYTHON%" -m pip install -r requirements.txt
    if !ERRORLEVEL! neq 0 (
        echo.
        echo ERROR: Fallo la instalacion de las dependencias requeridas.
        pause
        exit /b 1
    )
    
    echo [INFO] Verificando la instalacion...
    "%VENV_PYTHON%" -c "import streamlit, youtube_transcript_api, yt_dlp" >nul 2>&1
    if !ERRORLEVEL! neq 0 (
        echo.
        echo ERROR: La verificacion post-instalacion de las librerias fallo.
        pause
        exit /b 1
    )
    echo [OK] Entorno virtual verificado correctamente.
) else (
    echo [OK] Entorno virtual (.venv) verificado y listo.
)

if not exist "transcripciones" (
    mkdir "transcripciones" >nul 2>&1
)

echo.
echo Iniciando aplicacion web en Streamlit...
echo Presiona Ctrl+C en esta consola para detener la aplicacion.
echo.

"%VENV_PYTHON%" -m streamlit run app.py

if !ERRORLEVEL! neq 0 (
    echo.
    echo ERROR: La aplicacion Streamlit finalizo con un codigo de error.
    pause
    exit /b !ERRORLEVEL!
)

endlocal
