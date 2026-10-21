$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root

docker compose down
if (Get-Command npx -ErrorAction SilentlyContinue) {
    npx supabase stop
}
Write-Host "INT-AI-01 containers and local Supabase are stopped. Ollama remains available for other local work."
