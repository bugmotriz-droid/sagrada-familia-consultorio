#!/usr/bin/env bash
# Iniciar Frontend Ionic / Angular de Sagrada Familia
cd "$(dirname "$0")/frontend" || exit
echo "Iniciando Frontend Ionic Angular en http://localhost:8100..."
export HOME=/tmp
npm start -- --port 8100
