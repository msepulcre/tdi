#!/bin/sh
set -eu
cd "$(dirname "$0")"

# Finder puede iniciar Terminal sin las rutas de Python de una sesión interactiva.
export PATH="/Library/Frameworks/Python.framework/Versions/3.12/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
python_venv=".venv/bin/python"

if [ ! -x "$python_venv" ]; then
    for candidate in python3.12 python3; do
        if "$candidate" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))' >/dev/null 2>&1; then
            "$candidate" -m venv .venv
            break
        fi
    done
fi

if ! "$python_venv" -c 'import sys; sys.exit(sys.version_info[:2] != (3, 12))' >/dev/null 2>&1; then
    printf '%s\n' 'Se necesita Python 3.12 para abrir el simulador.' \
        'https://www.python.org/downloads/release/python-31210/' \
        'Si .venv existe y usa otro Python, cambia su nombre y vuelve a abrir el script.' >&2
    exit 1
fi

if ! "$python_venv" comprobar_entorno.py >/dev/null 2>&1; then
    printf '%s\n' 'Instalando los paquetes del proyecto. Este paso requiere Internet.'
    "$python_venv" -m pip install -r requirements-proyecto-final.txt
    "$python_venv" comprobar_entorno.py
fi

printf '%s\n' 'Mantén abierta esta ventana mientras uses el simulador.'
exec "$python_venv" -m streamlit run app_proyecto_final.py --server.address 127.0.0.1 \
    --server.headless false --browser.gatherUsageStats false
