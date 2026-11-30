@echo off
chcp 65001 >nul
title Sagrada Familia - Compilar APK Android
color 1F

echo ===============================================================================
echo    📱 COMPILADOR DE APK ANDROID PARA TABLETS Y CELULARES
echo    Sagrada Familia - Centro Medico Integral
echo ===============================================================================
echo.

cd /d "%~dp0\..\frontend"

echo [1/3] Compilando frontend Ionic / Angular...
call npm run build
if %errorlevel% neq 0 (
    echo [!] Error al compilar el frontend. Verifique que Node.js este instalado.
    pause
    exit /b 1
)

echo [2/3] Sincronizando assets con Capacitor Android...
call npx cap sync android

echo [3/3] Generando APK en frontend/android...
cd android

if exist "gradlew.bat" (
    call gradlew.bat assembleDebug
    
    if exist "app\build\outputs\apk\debug\app-debug.apk" (
        echo.
        echo ===============================================================================
        echo    ✅ ¡APK GENERADO EXITOSAMENTE!
        echo ===============================================================================
        echo    Ubicacion del APK: frontend\android\app\build\outputs\apk\debug\app-debug.apk
        echo.
        echo    Para instalar en su Tablet o Celular Android:
        echo    1. Conecte su Tablet por cable USB o envie el archivo 'app-debug.apk'.
        echo    2. Abra el archivo en su dispositivo y presione 'Instalar'.
        echo ===============================================================================
    )
) else (
    echo [!] No se encontro el wrapper de Gradle. Abra el proyecto con Android Studio:
    echo     call npx cap open android
)

echo.
pause
