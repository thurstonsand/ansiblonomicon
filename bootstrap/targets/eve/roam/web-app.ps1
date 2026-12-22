# Edge runs the web app because Dia, the default browser, ignores --app.
$ErrorActionPreference = 'Stop'
$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut("$([Environment]::GetFolderPath('Programs'))\Pi Roam.lnk")
$shortcut.TargetPath = "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
$shortcut.Arguments = '--app=https://radius.earendil.com/pi/org_35iMEyjPOII4raasWx9Sb/01a29bd0-8732-73ed-a00a-12863a9d3148'
$shortcut.Description = 'Pi Roam on pod042, through Radius'
$shortcut.IconLocation = "$HOME\.local\share\icons\pi-roam.ico"
$shortcut.Save()
