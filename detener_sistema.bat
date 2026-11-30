@echo off
chcp 65001 >nul
title Detener Sistema Sagrada Familia
color 0C

echo ===============================================================================
echo   DETENIENDO SERVIDOR CLINICO SAGRADA FAMILIA...
echo ===============================================================================

for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000 ^| findstr LISTENING 2^>nul') do (
    echo Deteniendo proceso PID: %%a...
    taskkill /F /PID %%a >nul 2>&1
)

echo [OK] El servidor clinico ha sido detenido de forma segura.
timeout /t 2 >nul
exit /b 0
