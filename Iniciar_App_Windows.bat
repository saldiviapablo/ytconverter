@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==================================================
echo Extractor de Transcripciones de YouTube (Windows)
echo ==================================================
echo.

set "PYTHON_CMD="

py -c "import sys" >nul 2>&1
if not errorlevel 1 set "PYTHON_CMD=py"

if "%PYTHON_CMD%"=="" (
    python -c "import sys" >nul 2>&1
    if not errorlevel 1 set "PYTHON_CMD=python"
)

if "%PYTHON_CMD%"=="" goto NO_PYTHON

set "VENV_PYTHON=.venv\Scripts\python.exe"

if not exist "%VENV_PYTHON%" goto CREATE_VENV

"%VENV_PYTHON%" -c "import sys" >nul 2>&1
if errorlevel 1 goto REPAIR_VENV

"%VENV_PYTHON%" -c "import streamlit" >nul 2>&1
if errorlevel 1 goto REPAIR_VENV

"%VENV_PYTHON%" -c "import youtube_transcript_api" >nul 2>&1
if errorlevel 1 goto REPAIR_VENV

"%VENV_PYTHON%" -c "import yt_dlp" >nul 2>&1
if errorlevel 1 goto REPAIR_VENV

"%VENV_PYTHON%" -m pip check >nul 2>&1
if errorlevel 1 goto REPAIR_VENV

echo [OK] Entorno virtual (.venv) verificado y listo.
goto RUN_APP

:CREATE_VENV
echo.
echo [INFO] Creando el entorno virtual (.venv)...
"%PYTHON_CMD%" -m venv .venv
if errorlevel 1 goto VENV_FAIL
goto INSTALL_DEPS

:REPAIR_VENV
echo.
echo [INFO] Reparando el entorno virtual (.venv)...

:INSTALL_DEPS
echo [INFO] Actualizando pip e instalando dependencias desde requirements.txt...
"%VENV_PYTHON%" -m pip install --upgrade pip
"%VENV_PYTHON%" -m pip install -r requirements.txt
if errorlevel 1 goto DEPS_FAIL

echo [INFO] Verificando la instalacion...
"%VENV_PYTHON%" -c "import streamlit" >nul 2>&1
if errorlevel 1 goto VERIFY_FAIL

"%VENV_PYTHON%" -c "import youtube_transcript_api" >nul 2>&1
if errorlevel 1 goto VERIFY_FAIL

"%VENV_PYTHON%" -c "import yt_dlp" >nul 2>&1
if errorlevel 1 goto VERIFY_FAIL

echo [OK] Entorno virtual verificado correctamente.

:RUN_APP
if not exist "transcripciones" mkdir "transcripciones" >nul 2>&1

echo.
echo Iniciando aplicacion web en Streamlit...
echo Presiona Ctrl+C en esta consola para detener la aplicacion.
echo.

"%VENV_PYTHON%" -m streamlit run app.py
if errorlevel 1 goto APP_FAIL
exit /b 0

:NO_PYTHON
echo.
echo ERROR: No se encontro una instalacion valida de Python.
echo Por favor, instala Python para Windows desde https://www.python.org/
echo IMPORTANTE: Durante la instalacion, marca la casilla "Add Python to PATH".
pause
exit /b 1

:VENV_FAIL
echo.
echo ERROR: Fallo la creacion del entorno virtual .venv.
pause
exit /b 1

:DEPS_FAIL
echo.
echo ERROR: Fallo la instalacion de las dependencias requeridas.
pause
exit /b 1

:VERIFY_FAIL
echo.
echo ERROR: La verificacion post-instalacion de las librerias fallo.
pause
exit /b 1

:APP_FAIL
echo.
echo ERROR: La aplicacion Streamlit finalizo con un codigo de error.
pause
exit /b 1
