$ErrorActionPreference = "Stop"

$accounts = Get-Content ".\frontend\public\demo-accounts.json" | ConvertFrom-Json
$account = $accounts | Where-Object platform_id -eq "imtithal" | Select-Object -First 1
$keyLine = Get-Content ".\frontend\.env.local" |
    Where-Object { $_ -match "^VITE_SUPABASE_PUBLISHABLE_KEY=" }
$publishableKey = ($keyLine -split "=", 2)[1]

$login = Invoke-RestMethod -Method Post `
    -Uri "http://127.0.0.1:54321/auth/v1/token?grant_type=password" `
    -Headers @{ apikey = $publishableKey } `
    -ContentType "application/json" `
    -Body (@{ email = $account.email; password = $account.password } | ConvertTo-Json)
$headers = @{ Authorization = "Bearer $($login.access_token)" }
$context = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/v1/me/context" -Headers $headers
$membership = $context.memberships |
    Where-Object platform_id -eq "imtithal" |
    Select-Object -First 1

$temporaryFile = New-TemporaryFile
try {
    Set-Content -LiteralPath $temporaryFile.FullName -Encoding utf8 -Value (
        "Synthetic deletion verification only. This contains no APTWatch information."
    )
    $uploadJson = & curl.exe --silent --show-error --fail `
        -H "Authorization: Bearer $($login.access_token)" `
        -F "tenant_id=$($membership.tenant_id)" `
        -F "title=Synthetic deletion verification" `
        -F "version=temporary" `
        -F "language=en" `
        -F "module=Verification" `
        -F "access_level=admins_only" `
        -F "file=@$($temporaryFile.FullName);filename=synthetic-delete-check.txt;type=text/plain" `
        "http://127.0.0.1:8000/api/v1/platforms/imtithal/documents"
    $upload = $uploadJson | ConvertFrom-Json
    $delete = Invoke-RestMethod -Method Delete `
        -Uri "http://127.0.0.1:8000/api/v1/platforms/imtithal/documents/$($upload.document_id)?tenant_id=$($membership.tenant_id)" `
        -Headers $headers
    $remaining = Invoke-RestMethod `
        -Uri "http://127.0.0.1:8000/api/v1/platforms/imtithal/documents?tenant_id=$($membership.tenant_id)" `
        -Headers $headers
    $audit = Invoke-RestMethod `
        -Uri "http://127.0.0.1:8000/api/v1/platforms/imtithal/audit-events?tenant_id=$($membership.tenant_id)" `
        -Headers $headers

    [pscustomobject]@{
        uploaded = $upload.chunk_count -gt 0
        deleted = $delete.message -eq "Document permanently deleted."
        absent_after_delete = -not ($remaining.document_id -contains $upload.document_id)
        audit_recorded = $audit[0].event_type -eq "document_delete"
    } | ConvertTo-Json -Compress
}
finally {
    Remove-Item -LiteralPath $temporaryFile.FullName -Force
}
