@echo off
chcp 65001 >nul
title Compilador de SagradaFamilia.exe
color 1F

echo ===============================================================================
echo     CENTRO MÉDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
echo         GENERADOR DEL EJECUTABLE NATIVO: SagradaFamilia.exe
echo ===============================================================================
echo.

cd /d "%~dp0\.."

:: 1. Buscar compilador C# nativo de Windows (csc.exe)
set "CSC="
if exist "%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe" (
    set "CSC=%SystemRoot%\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
) else if exist "%SystemRoot%\Microsoft.NET\Framework\v4.0.30319\csc.exe" (
    set "CSC=%SystemRoot%\Microsoft.NET\Framework\v4.0.30319\csc.exe"
)

if "%CSC%"=="" (
    echo [!] No se encontró csc.exe en el sistema .NET Framework.
    pause
    exit /b 1
)

echo [*] Compilador C# detectado en:
echo     %CSC%
echo.

echo [*] Compilando SagradaFamilia.exe con icono oficial y sin consola...

set "ICON_PARAM="
if exist "windows\sagrada_familia.ico" (
    set "ICON_PARAM=/win32icon:windows\sagrada_familia.ico"
)

"%CSC%" /target:winexe /optimize+ %ICON_PARAM% /reference:System.Windows.Forms.dll,System.dll /out:SagradaFamilia.exe windows\SagradaFamilia.cs

if %errorlevel% equ 0 (
    echo.
    echo ===============================================================================
    echo   ¡EJECUTABLE SagradaFamilia.exe CREADO EXITOSAMENTE!
    echo ===============================================================================
    echo.
    echo  Ubicación: %cd%\SagradaFamilia.exe
    echo  Características:
    echo    - Tipo: Aplicación de Windows (.exe nativo)
    echo    - Icono: Cruz Médica Sagrada Familia
    echo    - Ventana: 100%% oculta en segundo plano (sin pantallas negras)
    echo    - Navegador: Abre automáticamente http://localhost:8000
    echo.
) else (
    echo [!] Ocurrió un error durante la compilación.
)

pause
