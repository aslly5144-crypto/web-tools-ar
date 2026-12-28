$ErrorActionPreference = "Stop"
$dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$accounts = Join-Path $dir "accounts.json"
if (-not (Test-Path $accounts)) {
    Write-Host "املأ accounts.json الأول، ثم شغّل install-task.ps1" -ForegroundColor Yellow
    exit 1
}
$py = (Get-Command python).Source
$action = New-ScheduledTaskAction -Execute $py -Argument "`"$dir\email_auto_reply.py`"" -WorkingDirectory $dir
$trigger = New-ScheduledTaskTrigger -AtLogOn
Register-ScheduledTask -TaskName "EmailAutoReply" -Action $action -Trigger $trigger -Force | Out-Null
Write-Host "تم تثبيت التشغيل التلقائي عند كل دخول للويندوز ✅" -ForegroundColor Green
