@echo off
chcp 65001 >nul
title Sagrada Familia - Importador Masivo de Recetas Word
color 1F

echo ===============================================================================
echo   CENTRO MEDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
echo        MIGRACION AUTOMATICA DE RECETAS EN MICROSOFT WORD (.docx)
echo ===============================================================================
echo.

cd /d "%~dp0"

if not exist "backend\venv\Scripts\python.exe" (
    echo [!] No se encontro el entorno virtual configurado.
    echo [*] Ejecute primero 'instalar_windows.bat'.
    pause
    exit /b 1
)

backend\venv\Scripts\python.exe importar_recetas_word.py

echo.
pause
