#!/usr/bin/env bash
# Iniciar backend FastAPI de Sagrada Familia
cd "$(dirname "$0")/backend" || exit
if [ ! -d "venv" ]; then
    echo "Creando entorno virtual..."
    python3 -m venv venv
    venv/bin/pip install -r requirements.txt
fi

echo "Inicializando base de datos y datos de prueba..."
venv/bin/python -m app.seed

echo "Iniciando servidor backend FastAPI en http://localhost:8000 (Docs: http://localhost:8000/docs)..."
venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
