@echo off
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
set "VENV_DIR=%SCRIPT_DIR%.venv"
set "PYTHON_BIN=%VENV_DIR%\Scripts\python.exe"
set "STREAMLIT_BIN=%VENV_DIR%\Scripts\streamlit.exe"

if not exist "%STREAMLIT_BIN%" (
    echo Tworzenie lokalnego srodowiska wirtualnego (.venv^) i instalacja zaleznosci...
    where uv >nul 2>nul
    if !errorlevel!==0 (
        uv venv "%VENV_DIR%"
        if errorlevel 1 exit /b 1
        uv pip install --python "%PYTHON_BIN%" -r "%SCRIPT_DIR%requirements.txt"
        if errorlevel 1 exit /b 1
    ) else (
        where py >nul 2>nul
        if !errorlevel!==0 (
            py -3 -m venv "%VENV_DIR%"
        ) else (
            python -m venv "%VENV_DIR%"
        )
        if errorlevel 1 exit /b 1
        "%PYTHON_BIN%" -m pip install --upgrade pip
        "%PYTHON_BIN%" -m pip install -r "%SCRIPT_DIR%requirements.txt"
        if errorlevel 1 exit /b 1
    )
)

if not "%~1"=="" (
    set "RESEARCHER_DB_PATH=%~f1"
    echo Uzywana baza danych: !RESEARCHER_DB_PATH!
)

if not defined PORT set "PORT=8501"
echo ======================================================================
echo  AI Researcher Atlas - Dashboard Analityczny
echo ======================================================================
echo  Adres lokalny: http://localhost:%PORT%
echo  Nacisnij Ctrl+C, aby zatrzymac.
echo ======================================================================

"%STREAMLIT_BIN%" run "%SCRIPT_DIR%app.py" --server.port=%PORT% --browser.gatherUsageStats=false
