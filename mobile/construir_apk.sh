#!/bin/bash
# ===============================================================================
#   CENTRO MÉDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
#   SCRIPT DE COMPILACIÓN DE APK ANDROID (TABLETS Y CELULARES)
# ===============================================================================

set -e

DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" >/dev/null 2>&1 && pwd )"
ROOT_DIR="$(dirname "$DIR")"

echo "==============================================================================="
echo "   📱 COMPILADOR DE APK ANDROID PARA TABLETS Y CELULARES"
echo "   Sagrada Familia - Centro Médico Integral"
echo "==============================================================================="
echo ""

cd "$ROOT_DIR/frontend"

# 1. Compilar bundle de Angular
echo "[1/3] Compilando frontend Ionic / Angular..."
npm run build

# 2. Sincronizar assets con el proyecto nativo Android
echo "[2/3] Sincronizando assets con Capacitor Android..."
npx cap sync android

# 3. Compilar APK con Gradle
echo "[3/3] Generando APK en frontend/android..."
cd android

if [ -f "gradlew" ]; then
    chmod +x gradlew
    ./gradlew assembleDebug
    
    APK_PATH="app/build/outputs/apk/debug/app-debug.apk"
    if [ -f "$APK_PATH" ]; then
        echo ""
        echo "==============================================================================="
        echo "   ✅ ¡APK GENERADO EXITOSAMENTE!"
        echo "==============================================================================="
        echo "   Ubicación del APK: frontend/android/$APK_PATH"
        echo ""
        echo "   Para instalar en su Tablet o Celular Android:"
        echo "   1. Conecte su Tablet por USB o envíe el archivo 'app-debug.apk'."
        echo "   2. Abra el archivo en su dispositivo y presione 'Instalar'."
        echo "==============================================================================="
    fi
else
    echo "[!] No se encontró el wrapper de Gradle. Abra el proyecto con Android Studio:"
    echo "    npx cap open android"
fi
