$ErrorActionPreference = "Stop"
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$startup = Join-Path $env:APPDATA "Microsoft\Windows\Start Menu\Programs\Startup"
$launcher = Join-Path $startup "EmailAutoReply.cmd"
$py = (Get-Command python -ErrorAction SilentlyContinue)
if (-not $py) { Write-Host "Python not found. Install from python.org" -ForegroundColor Red; exit 1 }
$cmd = "@echo off`r`nstart """" /B powershell -NoProfile -ExecutionPolicy Bypass -File ""$dir\run.ps1""`r`n"
[System.IO.File]::WriteAllText($launcher, $cmd, [System.Text.Encoding]::ASCII)
Write-Host "Auto-start installed: $launcher" -ForegroundColor Green
