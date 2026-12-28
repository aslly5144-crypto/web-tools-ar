$ErrorActionPreference = "Stop"
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not (Test-Path (Join-Path $dir "accounts.json"))) {
    Copy-Item (Join-Path $dir "accounts.example.json") (Join-Path $dir "accounts.json")
    Write-Host "تم إنشاء accounts.json — املأ بياناتك ثم شغّل الملف تاني." -ForegroundColor Yellow
    Start-Process notepad (Join-Path $dir "accounts.json")
    exit 1
}
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { Write-Host "Python غير مثبت. ثبّته من python.org" -ForegroundColor Red; exit 1 }
Write-Host "بدء الرد التلقائي على الإيميلات..." -ForegroundColor Green
& $py.Source (Join-Path $dir "email_auto_reply.py") @args
