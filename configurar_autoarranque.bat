@echo off
chcp 65001 >nul
title Sagrada Familia - Configurar Auto-Arranque con Windows
color 1F

echo ===============================================================================
echo   CENTRO MEDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
echo      CONFIGURACION DE ARRANQUE AUTOMATICO AL ENCENDER WINDOWS
echo ===============================================================================
echo.

set "STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SHORTCUT_PATH=%STARTUP_FOLDER%\SagradaFamilia_Servidor.lnk"
set "TARGET_VBS=%~dp0windows\iniciar_segundo_plano.vbs"

if not exist "%TARGET_VBS%" (
    set "TARGET_VBS=%~dp0iniciar_segundo_plano.vbs"
)

echo [*] Configurando inicio automatico en segundo plano...

powershell -Command "$ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%SHORTCUT_PATH%'); $s.TargetPath = 'wscript.exe'; $s.Arguments = '\"%TARGET_VBS%\"'; $s.WorkingDirectory = '%~dp0'; $s.Description = 'Servidor Clinico Sagrada Familia'; $s.Save()" >nul 2>&1

if exist "%SHORTCUT_PATH%" (
    echo.
    echo ===============================================================================
    echo   [OK] ¡CONFIGURADO EXITOSAMENTE!
    echo ===============================================================================
    echo.
    echo  Ahora, cada vez que encienda la computadora:
    echo   1. El sistema clinico arrancara AUTOMATICAMENTE en segundo plano.
    echo   2. No tendra que hacer doble clic en nada.
    echo   3. Las Tablets y Celulares podran conectarse inmediatamente.
    echo   4. No habra ventanas negras estorbando en la pantalla.
    echo.
    echo  (Para acceder desde esta computadora, simplemente abra en su navegador:
    echo   👉 http://localhost:8000 )
    echo.
) else (
    echo [!] Hubo un detalle al crear el acceso en la carpeta de inicio de Windows.
)

pause
