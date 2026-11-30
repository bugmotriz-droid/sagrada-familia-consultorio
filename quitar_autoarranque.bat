@echo off
chcp 65001 >nul
title Sagrada Familia - Quitar Auto-Arranque de Windows
color 0C

echo ===============================================================================
echo   CENTRO MEDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
echo             DESACTIVAR ARRANQUE AUTOMATICO DE WINDOWS
echo ===============================================================================
echo.

set "STARTUP_FOLDER=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"
set "SHORTCUT_PATH=%STARTUP_FOLDER%\SagradaFamilia_Servidor.lnk"

if exist "%SHORTCUT_PATH%" (
    del "%SHORTCUT_PATH%" >nul 2>&1
    echo [OK] El arranque automatico ha sido desactivado con exito.
    echo A partir de ahora podra iniciar el sistema manualmente con 'iniciar_sistema.bat'.
) else (
    echo [*] El arranque automatico no estaba configurado previamente.
)

echo.
pause
