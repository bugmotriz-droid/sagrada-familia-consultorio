@echo off
chcp 65001 >nul
title Diagnostico de Instalacion - Sagrada Familia
color 1F

echo ===============================================================================
echo     CENTRO MEDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
echo             DIAGNOSTICO DE INSTALACION DEL SISTEMA CLINICO
echo ===============================================================================
echo.

cd /d "%~dp0\.."

echo [1/5] Verificando instalacion de Python 3...
if exist "windows\python_embed\python.exe" (
    echo       [OK] Motor Python portatil integrado detectado (windows\python_embed).
    set "CHK_PY=windows\python_embed\python.exe"
) else (
    python --version >nul 2>&1
    if %errorlevel% equ 0 (
        for /f "tokens=*" %%v in ('python --version') do echo       [OK] Python detectado: %%v
        set "CHK_PY=python"
    ) else (
        py -3 --version >nul 2>&1
        if %errorlevel% equ 0 (
            for /f "tokens=*" %%v in ('py -3 --version') do echo       [OK] Python detectado: %%v
            set "CHK_PY=py -3"
        ) else (
            echo       [!] AVISO: Python no instalado en sistema, pero no es problema si existe python_embed.
        )
    )
)

echo.
echo [2/5] Verificando entorno virtual (backend\venv)...
if exist "backend\venv\Scripts\python.exe" (
    echo       [OK] Entorno virtual configurado correctamente.
) else (
    echo       [!] FALTA: La carpeta backend\venv no existe todavia.
    echo           Solucion: Ejecute 'instalar_windows.bat'.
)

echo.
echo [3/5] Verificando librerias medicas instaladas...
if exist "backend\venv\Scripts\python.exe" (
    backend\venv\Scripts\python.exe -c "import fastapi, reportlab, uvicorn; print('      [OK] FastAPI, ReportLab y Uvicorn listos.')" 2>nul
    if %errorlevel% neq 0 (
        echo       [!] Faltan algunas librerias. Ejecute: backend\venv\Scripts\pip.exe install -r backend\requirements.txt
    )
) else (
    echo       [i] Se comprobara una vez creado el entorno virtual.
)

echo.
echo [4/5] Verificando base de datos clinica SQLite...
if exist "backend\sagrada_familia.db" (
    echo       [OK] Base de datos 'sagrada_familia.db' encontrada.
) else (
    echo       [!] Base de datos aun no creada. Se generara al correr el instalador.
)

echo.
echo [5/5] Verificando interfaz web (frontend\www)...
if exist "frontend\www\index.html" (
    echo       [OK] Interfaz web pre-compilada encontrada y lista.
) else (
    echo       [!] No se encontro frontend\www\index.html.
)

echo.
echo ===============================================================================
echo  ¿Desea ejecutar la instalacion automatica ahora mismo? (S/N)
echo ===============================================================================
set /p runinst="> "
if /i "%runinst%"=="s" (
    call instalar_windows.bat
)

echo.
pause
