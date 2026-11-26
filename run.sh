#!/usr/bin/env bash
# ==============================================================================
# AI Researcher Atlas — Local Launcher (Linux / macOS)
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_DIR="$SCRIPT_DIR/.venv"
PYTHON_BIN="$VENV_DIR/bin/python"
STREAMLIT_BIN="$VENV_DIR/bin/streamlit"

if [ ! -f "$STREAMLIT_BIN" ]; then
    echo "Tworzenie lokalnego środowiska wirtualnego (.venv) i instalacja zależności..."
    if command -v uv >/dev/null 2>&1; then
        uv venv "$VENV_DIR"
        uv pip install --python "$PYTHON_BIN" -r "$SCRIPT_DIR/requirements.txt"
    else
        python3 -m venv "$VENV_DIR"
        "$PYTHON_BIN" -m pip install --upgrade pip
        "$PYTHON_BIN" -m pip install -r "$SCRIPT_DIR/requirements.txt"
    fi
fi

DB_ARG="${1:-}"
if [ -n "$DB_ARG" ]; then
    export RESEARCHER_DB_PATH="$("$PYTHON_BIN" -c 'import os, sys; print(os.path.abspath(sys.argv[1]))' "$DB_ARG")"
    echo "Używana baza danych: $RESEARCHER_DB_PATH"
fi

PORT="${PORT:-8501}"
echo "======================================================================"
echo " AI Researcher Atlas — Dashboard Analityczny"
echo "======================================================================"
echo " Adres lokalny: http://localhost:${PORT}"
echo " Naciśnij Ctrl+C, aby zatrzymać."
echo "======================================================================"

exec "$STREAMLIT_BIN" run "$SCRIPT_DIR/app.py" \
    --server.port="$PORT" \
    --browser.gatherUsageStats=false
