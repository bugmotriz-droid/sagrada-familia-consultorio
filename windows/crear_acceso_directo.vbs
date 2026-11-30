Set oWS = WScript.CreateObject("WScript.Shell")
sLinkFile = oWS.SpecialFolders("Desktop") & "\Sagrada Familia - Clinica.lnk"
Set oLink = oWS.CreateShortcut(sLinkFile)

' Ruta del directorio base (un nivel arriba de windows/)
Set fso = CreateObject("Scripting.FileSystemObject")
currentDir = fso.GetParentFolderName(WScript.ScriptFullName)
rootDir = fso.GetParentFolderName(currentDir)

oLink.TargetPath = rootDir & "\iniciar_sistema.bat"
oLink.WorkingDirectory = rootDir
oLink.Description = "Sistema Clinico Sagrada Familia - Centro Medico Integral"
icoPath = rootDir & "\windows\sagrada_familia.ico"
If fso.FileExists(icoPath) Then
    oLink.IconLocation = icoPath
Else
    oLink.IconLocation = "%SystemRoot%\System32\SHELL32.dll,13"
End If
oLink.WindowStyle = 1
oLink.Save
