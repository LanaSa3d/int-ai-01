param([switch]$SkipBrowser)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

Write-Host "Preparing local INT-AI-01 demonstration..."
& "$PSScriptRoot\prepare_weekly_demo.ps1"

Write-Host "Building and starting final Docker services..."
docker compose up --build -d

$demoAccounts = Join-Path $root "frontend\public\demo-accounts.json"
if (Test-Path $demoAccounts) {
    docker cp $demoAccounts "int-ai-01-frontend-1:/usr/share/nginx/html/demo-accounts.json" | Out-Null
}

$deadline = (Get-Date).AddMinutes(3)
do {
    try {
        $health = Invoke-RestMethod "http://127.0.0.1:8000/api/v1/health" -TimeoutSec 5
        $ui = Invoke-WebRequest "http://127.0.0.1:5174" -UseBasicParsing -TimeoutSec 5
        if ($health.status -eq "ok" -and $ui.StatusCode -eq 200) { break }
    } catch { Start-Sleep -Seconds 3 }
} while ((Get-Date) -lt $deadline)

if ((Get-Date) -ge $deadline) { throw "The final demo services did not become ready." }

Write-Host "Demo ready: http://127.0.0.1:5174"
Write-Host "Swagger:   http://127.0.0.1:8000/docs"
if (-not $SkipBrowser) {
    Start-Process "http://127.0.0.1:5174/?demo=ready"
    Start-Process "http://127.0.0.1:8000/docs"
}
