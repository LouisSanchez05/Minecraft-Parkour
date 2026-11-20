# Run from an Administrator PowerShell. This only installs the WSL prerequisite.
$ErrorActionPreference = 'Stop'
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'WSL installation needs Administrator PowerShell. Reopen PowerShell as Administrator and rerun this script.'
}
& wsl.exe --install -d Ubuntu-22.04
if ($LASTEXITCODE -ne 0) { throw "WSL installation exited with code $LASTEXITCODE" }
Write-Host 'Restart Windows if requested, open Ubuntu, and create your Linux user.'
Write-Host 'Then follow README.md to run the Ubuntu setup script; it installs Linux Miniforge if needed.'

