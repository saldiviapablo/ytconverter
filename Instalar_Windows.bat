@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==================================================
echo Instalador de Entorno YTConverter (Windows)
echo ==================================================
echo.

set "PYTHON_CMD="

py -c "import sys" >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=py"

if "%PYTHON_CMD%"=="":
    python -c "import sys" >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=python"

if "%PYTHON_CMD%"=="" goto NO_PYTHON

set "VENV_PYTHON=.venv\Scripts\python.exe"

echo [1/4] Creando entorno virtual local (.venv)...
if not exist ".venv" (
    "%PYTHON_CMD%" -m venv .venv
    if errorlevel 1 goto VENV_FAIL
)
echo [OK] Entorno virtual preparado.

echo.
echo [2/4] Actualizando gestor de paquetes pip...
"%VENV_PYTHON%" -m pip install --upgrade pip
if errorlevel 1 goto PIP_FAIL

echo.
echo [3/4] Instalando dependencias desde requirements.txt...
"%VENV_PYTHON%" -m pip install -r requirements.txt
if errorlevel 1 goto DEPS_FAIL

echo.
echo [4/4] Verificando integridad de la instalacion...
"%VENV_PYTHON%" -m pip check
if errorlevel 1 (
    echo ADVERTENCIA: Hay inconsistencias detectadas por pip check.
)

"%VENV_PYTHON%" -c "import streamlit" >nul 2>&1
if errorlevel 1 goto VERIFY_FAIL

"%VENV_PYTHON%" -c "import youtube_transcript_api" >nul 2>&1
if errorlevel 1 goto VERIFY_FAIL

"%VENV_PYTHON%" -c "import yt_dlp" >nul 2>&1
if errorlevel 1 goto VERIFY_FAIL

if not exist "transcripciones" mkdir "transcripciones" >nul 2>&1

echo.
echo ==================================================
echo Instalacion completada con exito en Windows.
echo Puedes iniciar la aplicacion abriendo Iniciar_App_Windows.bat
echo ==================================================
echo.
pause
exit /b 0

:NO_PYTHON
echo.
echo ERROR: No se encontro una instalacion valida de Python.
echo Por favor, instala Python para Windows desde https://www.python.org/
echo Asegurate de marcar la casilla "Add Python to PATH" durante la instalacion.
pause
exit /b 1

:VENV_FAIL
echo.
echo ERROR: No se pudo crear la carpeta del entorno virtual .venv.
pause
exit /b 1

:PIP_FAIL
echo.
echo ERROR: No se pudo actualizar pip.
pause
exit /b 1

:DEPS_FAIL
echo.
echo ERROR: Fallo la instalacion de paquetes en requirements.txt.
pause
exit /b 1

:VERIFY_FAIL
echo.
echo ERROR: Fallo la verificacion de importacion de las librerias.
pause
exit /b 1
