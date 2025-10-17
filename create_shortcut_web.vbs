Set WshShell = CreateObject("WScript.Shell")
Set oShell = CreateObject("Shell.Application")

' Ruta donde se creará el acceso directo (Escritorio)
desktopPath = WshShell.SpecialFolders("Desktop")

' Ruta al archivo BAT
batPath = WshShell.CurrentDirectory & "\launch_Web_server.bat"

' Crear el acceso directo
Set oLink = WshShell.CreateShortcut(desktopPath & "\VeraCrypt Web.lnk")
oLink.TargetPath = batPath
oLink.WorkingDirectory = WshShell.CurrentDirectory
oLink.Description = "Sistema VeraCrypt - Servidor Web"
oLink.Save

' Intentar asignar un icono (si existe)
iconPath = WshShell.CurrentDirectory & "\veracrypt_web.ico"
Set fso = CreateObject("Scripting.FileSystemObject")
If fso.FileExists(iconPath) Then
    oLink.IconLocation = iconPath
    oLink.Save
End If

MsgBox "Acceso directo creado en el Escritorio: 'VeraCrypt Web'", vbInformation, "Sistema VeraCrypt"