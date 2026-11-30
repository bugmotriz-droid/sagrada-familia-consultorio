; ===============================================================================
; CENTRO MÉDICO INTEGRAL SAGRADA FAMILIA - COATEPEC, VERACRUZ
; GUION DE INSTALACIÓN PROFESIONAL DE WINDOWS (.EXE) - INNO SETUP 6
; ===============================================================================

#define MyAppName "Centro Médico Sagrada Familia"
#define MyAppVersion "2.1"
#define MyAppPublisher "Centro Médico Integral Sagrada Familia"
#define MyAppURL "http://localhost:8000"
#define MyAppExeName "iniciar_sistema.bat"

[Setup]
AppId={{9549D859-ACFF-4277-835A-5F55CDAC2024}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\Sagrada Familia
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
LicenseFile=
OutputDir=..\dist
OutputBaseFilename=Instalador_Sagrada_Familia_v2.1
SetupIconFile=sagrada_familia.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=admin
ArchitecturesInstallIn64BitMode=x64

[Languages]
Name: "spanish"; MessagesFile: "compiler:Languages\Spanish.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"
Name: "startupicon"; Description: "Iniciar automáticamente el sistema clínico al encender la computadora"; GroupDescription: "Autoarranque:"

[Files]
; Copiar todos los archivos del sistema a la carpeta destino
Source: "..\\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs; Excludes: ".git,backend\\venv,dist,*.pyc,__pycache__"

[Icons]
; Acceso directo en el menú Inicio
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\windows\sagrada_familia.ico"; Comment: "Sistema Clínico y Expediente Electrónico"
Name: "{group}\Detener Sistema"; Filename: "{app}\detener_sistema.bat"; Comment: "Detener el servidor clínico"
Name: "{group}\{cm:UninstallProgram,{#MyAppName}}"; Filename: "{uninstallexe}"

; Acceso directo en el Escritorio
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon; IconFilename: "{app}\windows\sagrada_familia.ico"; WorkingDir: "{app}"

; Acceso directo en Inicio de Windows (Autoarranque)
Name: "{commonstartup}\{#MyAppName}"; Filename: "{app}\windows\iniciar_segundo_plano.vbs"; Tasks: startupicon; IconFilename: "{app}\windows\sagrada_familia.ico"; WorkingDir: "{app}"

[Run]
; Ejecutar instalador de dependencias y base de datos durante la instalación
Filename: "{cmd}"; Parameters: "/c ""{app}\instalar_windows.bat"""; StatusMsg: "Configurando entorno médico, base de datos clínica y dependencias..."; Flags: runhidden

; Opción de iniciar el sistema al terminar
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: shellexec postinstall skipifsilent nowait
