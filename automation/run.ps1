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
$hasKey = $env:ANTHROPIC_API_KEY -or (Test-Path (Join-Path $dir "api_key.txt"))
if ($hasKey) {
    & $py.Source -c "import anthropic" 2>$null
    if ($LASTEXITCODE -ne 0) {
        Write-Host "تثبيت مكتبة Claude..." -ForegroundColor Yellow
        & $py.Source -m pip install -r (Join-Path $dir "requirements.txt")
    }
}
Write-Host "بدء الرد التلقائي على الإيميلات (Claude + إيميلاتك)..." -ForegroundColor Green
& $py.Source (Join-Path $dir "email_auto_reply.py") @args
