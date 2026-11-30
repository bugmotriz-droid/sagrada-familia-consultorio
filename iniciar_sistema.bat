@echo off
chcp 65001 >nul
title Sagrada Familia - Servidor Clinico Local
color 0A

cd /d "%~dp0"

echo ===============================================================================
echo     CENTRO MEDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
echo             SISTEMA CLINICO Y EXPEDIENTE ELECTRONICO (LOCAL)
echo ===============================================================================
echo.

set "RUN_PY="

rem 1. Probar Python autonomo integrado (cero dependencias externas)
if exist "%~dp0windows\python_embed\python.exe" (
    set "RUN_PY=%~dp0windows\python_embed\python.exe"
) else if exist "%~dp0backend\venv\Scripts\python.exe" (
    set "RUN_PY=%~dp0backend\venv\Scripts\python.exe"
)

if "%RUN_PY%"=="" (
    echo [!] No se encontro el entorno configurado.
    echo [*] Ejecutando el instalador por primera vez...
    call instalar_windows.bat
    exit /b 0
)

rem Si la base de datos aun no existe, inicializarla
if not exist "backend\sagrada_familia.db" (
    echo [*] Inicializando base de datos clinica inicial...
    cd backend
    "%RUN_PY%" -c "from app.seed import seed_database; seed_database()"
    cd ..
)

rem Obtener direccion IP local en la red Wi-Fi / LAN para Tablets y Celulares
set "LOCAL_IP=127.0.0.1"
for /f "tokens=*" %%i in ('"%RUN_PY%" -c "import socket; s=socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.connect(('8.8.8.8', 80)); print(s.getsockname()[0]); s.close()" 2^>nul') do (
    set "LOCAL_IP=%%i"
)

echo [*] Iniciando servidor clinico en segundo plano...
echo [*] Puerto: 8000 (Escuchando en todas las interfaces de red)
echo.

rem Matar cualquier proceso colgado previo en puerto 8000
for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8000 ^| findstr LISTENING 2^>nul') do (
    taskkill /F /PID %%a >nul 2>&1
)

rem Arrancar el servidor Uvicorn en segundo plano
start "Sagrada Familia - Backend Engine" /min cmd /c "cd /d "%~dp0backend" && "%RUN_PY%" -m uvicorn app.main:app --host 0.0.0.0 --port 8000"

rem Esperar a que el servidor este listo
timeout /t 3 /nobreak >nul

rem Abrir navegador en la computadora local
start http://localhost:8000

cls
echo ===============================================================================
echo     CENTRO MEDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
echo                      ¡SISTEMA EN FUNCIONAMIENTO!
echo ===============================================================================
echo.
echo  [+] COMPUTADORA PRINCIPAL (ESTE EQUIPO):
echo      Abra su navegador en: http://localhost:8000
echo.
echo  [+] TABLETS Y CELULARES EN EL CONSULTORIO (CONECTADOS AL MISMO WI-FI):
echo      Abra en Chrome o Safari de su Tablet/Celular la direccion:
echo      👉  http://%LOCAL_IP%:8000
echo.
echo      (Tip: En su Tablet puede presionar 'Agregar a Pantalla de Inicio' o 
echo            'Instalar Aplicacion' para usarlo como App nativa en pantalla completa)
echo.
echo -------------------------------------------------------------------------------
echo  PERFILES DISPONIBLES:
echo    - Medico General: dr.ricardo / medico123
echo    - Psicologia:     dra.norma  / psico123
echo    - Recepcion:      recepcion  / recep123
echo    - Farmacia:       farmacia   / farma123
echo -------------------------------------------------------------------------------
echo.
echo  [!] NOTA: Deje esta ventana abierta mientras este usando el sistema.
echo  Para cerrar el sistema, presione cualquier tecla en esta ventana o ejecute 'detener_sistema.bat'.
echo.
pause >nul

echo.
echo [*] Cerrando servidor clinico...
call detener_sistema.bat
