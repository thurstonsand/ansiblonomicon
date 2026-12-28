# Run wt itself, not mise's shim, which stays in a worktree's folder and keeps Windows from removing it.
$env:PATH = "$env:LOCALAPPDATA\mise\installs\github-thurstonsand-wt\latest\.mise-bins;$env:PATH"

git wt shell powershell | Out-String | Invoke-Expression
