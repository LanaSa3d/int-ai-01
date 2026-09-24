$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot

Write-Host "Preparing the INT-AI-01 local demonstration..." -ForegroundColor Cyan

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "Docker is not available. Start Docker Desktop and run this script again."
}

if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    throw "Ollama is not available. Start Ollama and run this script again."
}

$installedModels = ollama list | Out-String
foreach ($requiredModel in @("qwen3:8b", "qwen3-embedding:0.6b")) {
    if ($installedModels -notmatch [regex]::Escape($requiredModel)) {
        throw "The local model $requiredModel is missing. Run: ollama pull $requiredModel"
    }
}

try {
    $supabaseStatus = npx supabase status -o json 2>$null | ConvertFrom-Json
} catch {
    Write-Host "Starting local Supabase..." -ForegroundColor Yellow
    npx supabase start | Out-Host
    $supabaseStatus = npx supabase status -o json | ConvertFrom-Json
}

Write-Host "Applying any new local database migrations..." -ForegroundColor Yellow
npx supabase migration up | Out-Host

if (-not (Test-Path -LiteralPath ".env")) {
    Copy-Item -LiteralPath ".env.example" -Destination ".env"
}

$environmentText = Get-Content -LiteralPath ".env" -Raw
$environmentText = $environmentText -replace '(?m)^APP_SUPABASE_URL=.*$', "APP_SUPABASE_URL=$($supabaseStatus.API_URL)"
$environmentText = $environmentText -replace '(?m)^APP_SUPABASE_PUBLISHABLE_KEY=.*$', "APP_SUPABASE_PUBLISHABLE_KEY=$($supabaseStatus.PUBLISHABLE_KEY)"
$environmentText = $environmentText -replace '(?m)^APP_SUPABASE_SECRET_KEY=.*$', "APP_SUPABASE_SECRET_KEY=$($supabaseStatus.SECRET_KEY)"
[System.IO.File]::WriteAllText((Join-Path $projectRoot ".env"), $environmentText, [System.Text.UTF8Encoding]::new($false))

$tenantId = "22222222-2222-2222-2222-222222222222"
$demoTimestamp = [DateTimeOffset]::UtcNow.ToUnixTimeSeconds()
$signupHeaders = @{ apikey = $supabaseStatus.PUBLISHABLE_KEY }

function New-DemoAccount {
    param(
        [Parameter(Mandatory)] [string] $PlatformId
    )

    $email = "lana.$PlatformId.demo.$demoTimestamp@example.test"
    $password = "Demo-$([guid]::NewGuid().ToString('N').Substring(0, 12))!"
    $signupBody = @{ email = $email; password = $password } | ConvertTo-Json
    $signup = Invoke-RestMethod -Method Post -Uri "$($supabaseStatus.API_URL)/auth/v1/signup" -Headers $signupHeaders -ContentType "application/json" -Body $signupBody

    return [pscustomobject]@{
        Email = $email
        Password = $password
        UserId = [guid]::Parse($signup.user.id).ToString()
        AccessToken = $signup.access_token
        PlatformId = $PlatformId
    }
}

$imtithalAccount = New-DemoAccount -PlatformId "imtithal"
$emdadAccount = New-DemoAccount -PlatformId "emdad"

$frontendEnvironment = @"
VITE_API_URL=http://127.0.0.1:8000/api/v1
VITE_SUPABASE_URL=$($supabaseStatus.API_URL)
VITE_SUPABASE_PUBLISHABLE_KEY=$($supabaseStatus.PUBLISHABLE_KEY)
"@
[System.IO.File]::WriteAllText((Join-Path $projectRoot "frontend\.env.local"), $frontendEnvironment, [System.Text.UTF8Encoding]::new($false))

$demoAccounts = @(
    @{ platform_id = "imtithal"; email = $imtithalAccount.Email; password = $imtithalAccount.Password },
    @{ platform_id = "emdad"; email = $emdadAccount.Email; password = $emdadAccount.Password }
) | ConvertTo-Json
[System.IO.File]::WriteAllText((Join-Path $projectRoot "frontend\public\demo-accounts.json"), $demoAccounts, [System.Text.UTF8Encoding]::new($false))

$sql = @"
insert into public.tenants (id, name)
values ('$tenantId', 'Synthetic Tenant A')
on conflict (id) do update set name = excluded.name;

insert into public.platform_memberships (user_id, platform_id, tenant_id, role_id)
values
    ('$($imtithalAccount.UserId)', 'imtithal', '$tenantId', 'platform_admin'),
    ('$($emdadAccount.UserId)', 'emdad', '$tenantId', 'platform_admin')
on conflict (user_id, platform_id, tenant_id, role_id) do update set is_active = true;
"@
$sql | docker exec -i supabase_db_int-ai-01 psql -U postgres -d postgres | Out-Null
Set-Clipboard -Value $imtithalAccount.AccessToken

$apiReady = $false
try {
    $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health" -TimeoutSec 2
    $apiReady = $health.status -eq "ok"
} catch {
    $apiReady = $false
}

if (-not $apiReady) {
    $pythonPath = Join-Path $projectRoot ".venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $pythonPath)) {
        throw "The project virtual environment is missing. Create it and install the project first."
    }
    Start-Process -FilePath $pythonPath -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory $projectRoot -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        Start-Sleep -Milliseconds 500
        try {
            $health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/health" -TimeoutSec 2
            if ($health.status -eq "ok") { $apiReady = $true; break }
        } catch {
            $apiReady = $false
        }
    }
}

if (-not $apiReady) {
    throw "FastAPI did not become ready. Run: .venv\Scripts\python.exe -m uvicorn app.main:app --reload"
}

$frontendReady = $false
try {
    Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:5173" -TimeoutSec 2 | Out-Null
    $frontendReady = $true
} catch {
    $frontendReady = $false
}

if (-not $frontendReady) {
    if (-not (Test-Path -LiteralPath "frontend\node_modules")) {
        Push-Location "frontend"
        try { npm install | Out-Host } finally { Pop-Location }
    }
    $npmPath = (Get-Command npm.cmd).Source
    Start-Process -FilePath $npmPath -ArgumentList "run", "dev" -WorkingDirectory (Join-Path $projectRoot "frontend") -WindowStyle Hidden
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        Start-Sleep -Milliseconds 500
        try {
            Invoke-WebRequest -UseBasicParsing "http://127.0.0.1:5173" -TimeoutSec 2 | Out-Null
            $frontendReady = $true
            break
        } catch {
            $frontendReady = $false
        }
    }
}

if (-not $frontendReady) {
    throw "The React interface did not become ready. Run: cd frontend; npm run dev"
}

Start-Process "http://127.0.0.1:5173"

Write-Host ""
Write-Host "The demonstration is ready." -ForegroundColor Green
Write-Host "Open: http://127.0.0.1:5173"
Write-Host ""
Write-Host "IMTITHAL demonstration account" -ForegroundColor Cyan
Write-Host "  Email: $($imtithalAccount.Email)"
Write-Host "  Password: $($imtithalAccount.Password)"
Write-Host "  Membership: IMTITHAL administrator only"
Write-Host ""
Write-Host "EMDAD demonstration account" -ForegroundColor Cyan
Write-Host "  Email: $($emdadAccount.Email)"
Write-Host "  Password: $($emdadAccount.Password)"
Write-Host "  Membership: EMDAD administrator only"
Write-Host ""
Write-Host "Shared synthetic tenant: $tenantId"
Write-Host "The IMTITHAL access token is copied for the optional Swagger 403 demonstration."
Write-Host "Swagger remains available at http://127.0.0.1:8000/docs if technical details are requested."
Write-Host "No real or confidential data was created."
