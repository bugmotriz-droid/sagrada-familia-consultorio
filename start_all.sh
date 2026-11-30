#!/usr/bin/env bash
# Iniciar ambos servicios en paralelo
echo "=== Sistema Clínico Inteligente Sagrada Familia ==="
echo "Iniciando Backend FastAPI (Puerto 8000)..."
./start_backend.sh &
BACKEND_PID=$!

echo "Iniciando Frontend Ionic/Angular (Puerto 8100)..."
./start_frontend.sh &
FRONTEND_PID=$!

trap "kill $BACKEND_PID $FRONTEND_PID" SIGINT SIGTERM
wait
