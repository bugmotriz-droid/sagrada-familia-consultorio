@echo off
setlocal EnableDelayedExpansion
chcp 65001 >nul 2>&1
title Sagrada Familia - Instalador del Sistema Clinico
color 1F

rem ===============================================================================
rem   CENTRO MEDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
rem       INSTALADOR AUTOMATICO DEL SISTEMA CLINICO LOCAL (v2.1)
rem ===============================================================================

cd /d "%~dp0"

echo ===============================================================================
echo   CENTRO MEDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
echo       INSTALADOR DEL SISTEMA CLINICO Y EXPEDIENTE ELECTRONICO
echo ===============================================================================
echo.

rem -------------------------------------------------------------------------------
rem COMPROBACION DEL MOTOR PYTHON
rem -------------------------------------------------------------------------------
echo [===>                 ] 15%% - Comprobando motor del sistema...

set "PY_CMD="
set "VENV_PY="

rem 1. Prioridad: Motor Python autónomo integrado (cero descargas, no requiere instalar)
if exist "%~dp0windows\python_embed\python.exe" (
    set "PY_CMD=%~dp0windows\python_embed\python.exe"
    set "VENV_PY=%~dp0windows\python_embed\python.exe"
    echo [=============>       ] 50%% - Motor Python portatil integrado detectado.
    echo [*] Librerias medicas preinstaladas listas (FastAPI, ReportLab, etc.)
    goto PASO_BD
)

rem 2. Si no esta embebido, buscar Python en el sistema
python --version >nul 2>&1
if %errorlevel% equ 0 (
    set "PY_CMD=python"
)

if "%PY_CMD%"=="" (
    py -3 --version >nul 2>&1
    if %errorlevel% equ 0 (
        set "PY_CMD=py -3"
    )
)

if "%PY_CMD%"=="" (
    if exist "%LOCALAPPDATA%\Programs\Python\Python311\python.exe" (
        set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python311\python.exe"
    ) else if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
        set "PY_CMD=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    ) else if exist "C:\Python311\python.exe" (
        set "PY_CMD=C:\Python311\python.exe"
        )
    )

    rem 3. Si no existe Python instalado, descargarlo con barra visible
    if "%PY_CMD%"=="" (
        echo.
        echo [=======>             ] 30%% - Python 3 no detectado en su equipo.
        echo [*] Descargando instalador oficial de Python 3.11...
        powershell -Command "[Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12; (New-Object System.Net.WebClient).DownloadFile('https://www.python.org/ftp/python/3.11.8/python-3.11.8-amd64.exe', '%TEMP%\python_setup.exe')"
        
        if exist "%TEMP%\python_setup.exe" (
            echo [*] Abriendo instalador de Python con ventana visible...
            echo [!] NOTA: Si Windows solicita confirmacion de permisos, seleccione 'SI'.
            "%TEMP%\python_setup.exe" /passive InstallAllUsers=0 PrependPath=1 Include_test=0
            del "%TEMP%\python_setup.exe" 2>nul
            set "PATH=%LOCALAPPDATA%\Programs\Python\Python311;%LOCALAPPDATA%\Programs\Python\Python311\Scripts;%PATH%"
            set "PY_CMD=python"
        ) else (
            echo.
        echo [!] AVISO: Puede instalar Python facilmente desde Microsoft Store
        echo     buscando 'Python 3.11' y haciendo clic en 'Obtener'.
        goto PAUSA_FINAL
    )
)

rem Entorno virtual tradicional si usa Python del sistema
if not exist "backend\venv\Scripts\python.exe" (
    %PY_CMD% -m venv backend\venv
)

if exist "backend\venv\Scripts\python.exe" (
    set "VENV_PY=backend\venv\Scripts\python.exe"
) else (
    set "VENV_PY=%PY_CMD%"
)

echo.
echo [=================>   ] 70%% - Instalando librerias medicas...
"%VENV_PY%" -m pip install -r backend\requirements.txt --quiet

:PASO_BD
rem -------------------------------------------------------------------------------
rem PASO: Inicialización de la Base de Datos SQLite
rem -------------------------------------------------------------------------------
echo.
echo [====================>] 85%% - Inicializando base de datos clinica y catalogos CIE-10...
cd backend
"%VENV_PY%" -c "from app.seed import seed_database; seed_database(); print('[OK] Datos iniciales de clinica sembrados')"
cd ..

rem -------------------------------------------------------------------------------
rem PASO: Crear Acceso Directo Oficial en el Escritorio
rem -------------------------------------------------------------------------------
echo.
echo [======================] 95%% - Creando acceso directo en el Escritorio...
powershell -Command "$ico = '%~dp0windows\sagrada_familia.ico'; $targetIco = if (Test-Path $ico) { $ico } else { '%SystemRoot%\System32\SHELL32.dll,13' }; $ws = New-Object -ComObject WScript.Shell; $s = $ws.CreateShortcut('%USERPROFILE%\Desktop\Sagrada Familia - Clinica.lnk'); $s.TargetPath = '%~dp0iniciar_sistema.bat'; $s.WorkingDirectory = '%~dp0'; $s.IconLocation = $targetIco; $s.Save()" >nul 2>&1

echo.
echo ===============================================================================
echo   [========================] 100%% - ¡INSTALACION COMPLETADA EXITOSAMENTE!
echo ===============================================================================
echo.
echo   Se ha configurado el sistema y creado el acceso directo oficial:
echo   🩺 'Sagrada Familia - Clinica' en su Escritorio.
echo.
echo   ¿Desea iniciar el sistema ahora mismo? (S/N):
set /p arrancar="> "
if /i "%arrancar%"=="s" (
    start "" "%~dp0iniciar_sistema.bat"
)

:PAUSA_FINAL
echo.
echo ===============================================================================
echo Presione cualquier tecla para salir...
pause >nul
exit /b 0
