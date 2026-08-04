@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

cd /d "%~dp0"

echo ==================================================
echo Instalador de Entorno YTConverter (Windows)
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
    echo Asegurate de marcar la casilla "Add Python to PATH" durante la instalacion.
    echo.
    pause
    exit /b 1
)

set "VENV_PYTHON=.venv\Scripts\python.exe"

echo.
echo [1/4] Creando entorno virtual local (.venv)...
if not exist ".venv" (
    "%PYTHON_CMD%" -m venv .venv
    if !ERRORLEVEL! neq 0 (
        echo ERROR: No se pudo crear la carpeta del entorno virtual .venv.
        pause
        exit /b 1
    )
)
echo [OK] Entorno virtual preparado.

echo.
echo [2/4] Actualizando gestor de paquetes pip...
"%VENV_PYTHON%" -m pip install --upgrade pip
if !ERRORLEVEL! neq 0 (
    echo ERROR: No se pudo actualizar pip.
    pause
    exit /b 1
)

echo.
echo [3/4] Instalando dependencias desde requirements.txt...
"%VENV_PYTHON%" -m pip install -r requirements.txt
if !ERRORLEVEL! neq 0 (
    echo ERROR: Fallo la instalacion de paquetes en requirements.txt.
    pause
    exit /b 1
)

echo.
echo [4/4] Verificando integridad de la instalacion...
"%VENV_PYTHON%" -m pip check
if !ERRORLEVEL! neq 0 (
    echo ADVERTENCIA: Hay inconsistencias detectadas por pip check.
)

"%VENV_PYTHON%" -c "import streamlit, youtube_transcript_api, yt_dlp"
if !ERRORLEVEL! neq 0 (
    echo ERROR: Fallo la verificacion de importacion de las librerias.
    pause
    exit /b 1
)

if not exist "transcripciones" (
    mkdir "transcripciones" >nul 2>&1
)

echo.
echo ==================================================
echo Instalacion completada con exito en Windows.
echo Puedes iniciar la aplicacion abriendo Iniciar_App_Windows.bat
echo ==================================================
echo.
pause
endlocal
