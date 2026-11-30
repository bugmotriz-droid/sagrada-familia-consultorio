#!/bin/bash
# ===============================================================================
#   CENTRO MÉDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
#   SCRIPT DE ARRANQUE LOCAL (MAC / LINUX)
# ===============================================================================

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
cd "$DIR"

# Detectar IP Local en red Wi-Fi
LOCAL_IP=$(ipconfig getifaddr en0 2>/dev/null || ipconfig getifaddr en1 2>/dev/null || hostname -I 2>/dev/null | awk '{print $1}' || echo "127.0.0.1")

echo "==============================================================================="
echo "   🏥 CENTRO MÉDICO INTEGRAL SAGRADA FAMILIA - COATEPEC"
echo "   SISTEMA CLÍNICO LOCAL (EXPEDIENTE, RECETAS Y CITAS)"
echo "==============================================================================="
echo ""
echo "[*] Iniciando servidor FastAPI con frontend integrado en puerto 8000..."

cd backend
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Iniciar servidor en segundo plano
uvicorn app.main:app --host 0.0.0.0 --port 8000 &
PID=$!

sleep 2

echo ""
echo "==============================================================================="
echo "   ✅ ¡SISTEMA EN FUNCIONAMIENTO!"
echo "==============================================================================="
echo ""
echo "   💻 COMPUTADORA PRINCIPAL: http://localhost:8000"
echo "   📱 TABLETS Y CELULARES (MISMO WI-FI): http://$LOCAL_IP:8000"
echo ""
echo "   Presiona CTRL+C para detener el sistema."
echo "==============================================================================="

# Abrir navegador
if which open > /dev/null; then
    open "http://localhost:8000"
elif which xdg-open > /dev/null; then
    xdg-open "http://localhost:8000"
fi

wait $PID
