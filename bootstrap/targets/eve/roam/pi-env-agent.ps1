# The mise\pi-env Scheduled Task starts this under a headless conhost, and it restarts
# the agent and takes it down as amp-runner.ps1 does its runner.
$ErrorActionPreference = 'Stop'
$console = Get-Process -Id (Get-CimInstance Win32_Process -Filter "ProcessId=$PID").ParentProcessId
$installs = "$env:LOCALAPPDATA\mise\installs"

# Roam's plugins start `sh`, which Git for Windows keeps off PATH, and `git wt`, whose mise
# shim would stay in a worktree's folder and keep Windows from removing it.
$env:PATH = "$installs\github-thurstonsand-wt\latest;$env:ProgramFiles\Git\bin;$env:PATH"

while (-not $console.HasExited) {
    $agent = Start-Process -FilePath "$installs\npm-earendil-works-pi-env\latest\node_modules\@earendil-works\pi-env\bin\pi-env-windows-x64\pi-env.exe" -ArgumentList agent -NoNewWindow -PassThru
    while (-not $agent.WaitForExit(2000) -and -not $console.HasExited) {}
    if (-not $agent.HasExited) {
        Stop-Process -Id $agent.Id -Force
    }
    Start-Sleep -Seconds 5
}
