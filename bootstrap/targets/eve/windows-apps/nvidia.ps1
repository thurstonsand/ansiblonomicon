$ErrorActionPreference = 'Stop'

function Install-NvidiaPackage([string]$name, [string]$url) {
    $temporary = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
    New-Item -ItemType Directory -Path $temporary | Out-Null
    try {
        $installer = Join-Path $temporary 'setup.exe'
        Write-Output "NVIDIA: downloading $name"
        curl.exe --fail --location --silent --show-error --output $installer $url
        if ($LASTEXITCODE -ne 0) { throw "NVIDIA download failed: $LASTEXITCODE" }
        $signature = Get-AuthenticodeSignature $installer
        if ($signature.Status -ne 'Valid' -or
            $signature.SignerCertificate.Subject -notlike 'CN=NVIDIA Corporation,*') {
            throw "$name installer does not have a valid NVIDIA signature"
        }
        $process = Start-Process -FilePath $installer -ArgumentList '-s -noreboot' -Verb RunAs -Wait -PassThru
        if ($process.ExitCode -notin 0, 3010) {
            throw "$name installation failed: $($process.ExitCode)"
        }
        if ($process.ExitCode -eq 3010) {
            Write-Warning "Restart Windows to finish installing $name."
        }
    }
    finally {
        Remove-Item -Recurse -Force $temporary
    }
}

function Test-NvidiaDriverInstalled {
    [xml]$drivers = pnputil.exe /enum-drivers /class Display /format xml
    if ($LASTEXITCODE -ne 0) { throw "Driver enumeration failed: $LASTEXITCODE" }
    return [bool]($drivers.SelectNodes('/PnpUtil/Driver') | Where-Object {
        $_.ProviderName -eq 'NVIDIA' -and
        [version](($_.DriverVersion -split ' ')[-1]) -ge [version]'32.0.16.2114'
    })
}

# Bootstrap a known Windows 11 / RTX 2070 release; NVIDIA App owns subsequent updates.
if (-not (Test-NvidiaDriverInstalled)) {
    Install-NvidiaPackage 'GeForce Game Ready Driver 621.14' 'https://us.download.nvidia.com/Windows/621.14/621.14-desktop-win10-win11-64bit-international-dch-whql.exe'
    if (-not (Test-NvidiaDriverInstalled)) {
        throw 'NVIDIA 621.14 or newer is missing from the driver store after installation'
    }
}
else {
    Write-Output 'NVIDIA: Game Ready driver 621.14 or newer already installed'
}

$app = Join-Path $env:ProgramFiles 'NVIDIA Corporation\NVIDIA App\CEF\NVIDIA app.exe'
if (-not (Test-Path $app)) {
    Install-NvidiaPackage 'NVIDIA App 11.0.9.585' 'https://us.download.nvidia.com/nvapp/client/11.0.9.585/x64/NVIDIA_app_v11.0.9.585_x64.exe'
    if (-not (Test-Path $app)) {
        throw 'NVIDIA App is missing after installation'
    }
}
else {
    Write-Output 'NVIDIA: NVIDIA App already installed'
}
