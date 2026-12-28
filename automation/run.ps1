$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$accountsPath = Join-Path $dir "accounts.json"
if (-not (Test-Path $accountsPath)) {
    Copy-Item (Join-Path $dir "accounts.example.json") $accountsPath
    Write-Host "تم إنشاء accounts.json — املأ بياناتك ثم شغّل الملف تاني." -ForegroundColor Yellow
    Start-Process notepad $accountsPath
    exit 1
}
$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { Write-Host "Python غير مثبت. ثبّته من python.org" -ForegroundColor Red; exit 1 }

$placeholders = @("GMAIL_APP_PASSWORD", "OUTLOOK_APP_PASSWORD", "YAHOO_APP_PASSWORD", "ZOHO_APP_PASSWORD", "APP_PASSWORD")
while ($true) {
    $ready = $false
    try {
        $accts = Get-Content $accountsPath -Raw | ConvertFrom-Json
        if ($accts -isnot [System.Array]) { $accts = @($accts) }
        $ready = @($accts | Where-Object { $_.enabled -eq $true -and $_.email -and $_.password -and $placeholders -notcontains $_.password }).Count -gt 0
    } catch {}
    $keyPath = Join-Path $dir "api_key.txt"
    $hasKey = [bool]$env:ANTHROPIC_API_KEY -or ((Test-Path $keyPath) -and ((Get-Content $keyPath -Raw).Trim().Length -gt 0))
    if ($ready -and $hasKey) { break }
    $wait = @()
    if (-not $ready) { $wait += "App Password في accounts.json" }
    if (-not $hasKey) { $wait += "مفتاح Claude في api_key.txt" }
    Write-Host ("[انتظار] " + ($wait -join " + ")) -ForegroundColor Yellow
    Start-Sleep -Seconds 10
}

& $py.Source -c "import anthropic" 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "تثبيت مكتبة Claude (anthropic)..." -ForegroundColor Yellow
    & $py.Source -m pip install -r (Join-Path $dir "requirements.txt")
}
Write-Host "بدء الرد التلقائي على الإيميلات بـ Claude..." -ForegroundColor Green
& $py.Source (Join-Path $dir "email_auto_reply.py") @args
