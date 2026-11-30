@echo off
chcp 65001 >nul
title Generador de Instalador .EXE (IExpress Windows)
color 1F

echo ===============================================================================
echo     CENTRO MÉDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
echo         GENERADOR NATIVO DE INSTALADOR .EXE PARA WINDOWS
echo ===============================================================================
echo.

cd /d "%~dp0\.."

echo [*] Preparando paquete de archivos para el instalador...

:: Crear carpeta temporal de empaquetado
set "STAGE=%TEMP%\sagrada_familia_stage"
if exist "%STAGE%" rd /s /q "%STAGE%"
mkdir "%STAGE%"

echo [*] Copiando archivos del sistema...
xcopy /E /I /Q /Y backend "%STAGE%\backend" >nul
xcopy /E /I /Q /Y frontend\www "%STAGE%\frontend\www" >nul
xcopy /E /I /Q /Y windows "%STAGE%\windows" >nul
copy /Y *.bat "%STAGE%\" >nul
copy /Y *.sh "%STAGE%\" >nul
copy /Y *.md "%STAGE%\" >nul

:: Eliminar venv si existía en backend copiado
if exist "%STAGE%\backend\venv" rd /s /q "%STAGE%\backend\venv"

echo [*] Generando archivo de configuración SED para IExpress...
set "SED_FILE=%STAGE%\installer.sed"

(
echo [Version]
echo Class=IEXPRESS
echo SEDVersion=3
echo [Options]
echo PackagePurpose=InstallApp
echo ShowInstallProgramWindow=0
echo HideExtractAnimation=0
echo UseLongFileName=1
echo InsideCompressed=1
echo CAB_FixedSize=0
echo CAB_ResvCodeSigning=0
echo RebootMode=N
echo InstallPrompt=¿Desea instalar el Sistema Clínico Sagrada Familia en este equipo?
echo DisplayLicense=
echo FinishMessage=¡Instalación completada! Se ha configurado el sistema clínico en su equipo.
echo TargetName=%cd%\Instalador_Sagrada_Familia.exe
echo FriendlyName=Instalador Sagrada Familia - Centro Médico Integral
echo AppLaunched=cmd.exe /c instalar_windows.bat
echo PostInstallCmd=^<None^>
echo AdminQuietInstCmd=
echo UserQuietInstCmd=
echo SourceFiles=SourceFiles
echo [SourceFiles]
echo SourceFiles0=%STAGE%\
echo [SourceFiles0]
) > "%SED_FILE%"

:: Agregar cada archivo al SED
powershell -Command "Get-ChildItem -Path '%STAGE%' -Recurse -File | ForEach-Object { $rel = $_.FullName.Substring('%STAGE%'.Length + 1); Add-Content -Path '%SED_FILE%' -Value ('%%FILE' + $rel + '%%=' + $_.Name) }"

echo [*] Compilando Instalador_Sagrada_Familia.exe con el motor nativo de Windows...
iexpress /N /M "%SED_FILE%"

if exist "%cd%\Instalador_Sagrada_Familia.exe" (
    echo.
    echo ===============================================================================
    echo   ¡INSTALADOR .EXE GENERADO EXITOSAMENTE!
    echo ===============================================================================
    echo.
    echo  Archivo: %cd%\Instalador_Sagrada_Familia.exe
    echo  Tamaño: Listo para copiar en memoria USB o distribuir a los consultorios.
    echo.
) else (
    echo [*] Nota: También puede compilar el instalador con Inno Setup abriendo:
    echo     windows\instalador_sagrada_familia.iss
)

:: Limpiar archivos temporales
if exist "%STAGE%" rd /s /q "%STAGE%"

echo.
pause
