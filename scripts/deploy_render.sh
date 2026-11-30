#!/bin/bash
# Script para desplegar automáticamente a Render
echo "🚀 Disparando despliegue en Render..."
RESPONSE=$(curl -s -X POST "https://api.render.com/deploy/srv-dc702j29lscs73bnu0jg?key=a4i2kFGfKGc")
echo "Respuesta de Render: $RESPONSE"
