Set WshShell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")

' Obtener directorio raíz
currentDir = fso.GetParentFolderName(WScript.ScriptFullName)
rootDir = fso.GetParentFolderName(currentDir)

' Comando para arrancar el servidor clínico en segundo plano (Ventana oculta = 0)
cmd = "cmd /c cd /d """ & rootDir & "\backend"" && call venv\Scripts\activate.bat && uvicorn app.main:app --host 0.0.0.0 --port 8000"

WshShell.Run cmd, 0, False
