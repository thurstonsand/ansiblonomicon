# Edge runs web apps because Dia, the default browser, ignores --app.
param(
    [Parameter(Mandatory)][string]$Name,
    [Parameter(Mandatory)][string]$Url,
    [Parameter(Mandatory)][string]$Description,
    [Parameter(Mandatory)][string]$Icon,
    [switch]$Check
)
$ErrorActionPreference = 'Stop'

$path = Join-Path ([Environment]::GetFolderPath('Programs')) "$Name.lnk"
$target = "${env:ProgramFiles(x86)}\Microsoft\Edge\Application\msedge.exe"
$arguments = "--app=$Url"
$iconPath = Join-Path $HOME ".local\share\icons\$Icon"
$iconLocation = "$iconPath,0"

if (-not (Test-Path $path)) {
    if ($Check) {
        Write-Output "$Name would be added to the Start menu"
        exit 0
    }
} else {
    $existing = (New-Object -ComObject WScript.Shell).CreateShortcut($path)
    $inSync = (
        $existing.TargetPath -eq $target -and
        $existing.Arguments -eq $arguments -and
        $existing.Description -eq $Description -and
        $existing.IconLocation -eq $iconLocation
    )
    if ($inSync) {
        exit 0
    }
    if ($Check) {
        Write-Output "$Name Start menu shortcut would be updated"
        exit 0
    }
}

if (-not (Test-Path $iconPath)) {
    throw "Web app icon is missing: $iconPath"
}

$shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($path)
$shortcut.TargetPath = $target
$shortcut.Arguments = $arguments
$shortcut.Description = $Description
$shortcut.IconLocation = $iconLocation
$shortcut.Save()
