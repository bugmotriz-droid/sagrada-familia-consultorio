#!/bin/bash
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

if [ -d "backend/venv" ]; then
    backend/venv/bin/python importar_recetas_word.py
else
    python3 importar_recetas_word.py
fi
