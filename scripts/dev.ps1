# Starts the API and the website together. Press Ctrl+C to stop both.
# Usage: powershell -ExecutionPolicy Bypass -File scripts\dev.ps1
# Add -Watch while editing the website. It reloads on every change, but uses memory the AI needs.
param([switch]$Watch)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

# Only these settings are read here. SMTP secrets never reach the Next.js process.
$settings = @{ BACKEND_HOST = '127.0.0.1'; BACKEND_PORT = '8000'; BACKEND_URL = '' }
if (Test-Path "$root\.env") {
    foreach ($line in Get-Content "$root\.env" -Encoding UTF8) {
        if ($line -match '^(BACKEND_HOST|BACKEND_PORT|BACKEND_URL)=(.+)$') { $settings[$Matches[1]] = $Matches[2].Trim() }
    }
}
$env:BACKEND_URL = if ($settings.BACKEND_URL) { $settings.BACKEND_URL } else { "http://127.0.0.1:$($settings.BACKEND_PORT)" }
$env:NEXT_TELEMETRY_DISABLED = '1'

foreach ($file in 'backend\.venv\Scripts\python.exe', 'frontend\node_modules\.bin\next.cmd') {
    if (-not (Test-Path "$root\$file")) { throw "Packages are missing or incomplete. Run scripts\setup.ps1 first." }
}

# Build the website when its files are newer than the last build.
if (-not $Watch) {
    $build = Get-Item "$root\frontend\.next\BUILD_ID" -ErrorAction SilentlyContinue
    $newest = Get-ChildItem "$root\frontend\app", "$root\frontend\components", "$root\frontend\lib", "$root\frontend\messages",
        "$root\frontend\next.config.ts", "$root\frontend\package-lock.json" -Recurse -File |
        Sort-Object LastWriteTime | Select-Object -Last 1
    if (-not $build -or $newest.LastWriteTime -gt $build.LastWriteTime) {
        Write-Host 'Preparing the website. This takes about a minute and only happens after changes.'
        npm run build --prefix "$root\frontend"
        if ($LASTEXITCODE -ne 0) { throw 'Preparing the website failed. See the message above.' }
    }
}

$api = Start-Process -PassThru -NoNewWindow -WorkingDirectory "$root\backend" `
    -FilePath "$root\backend\.venv\Scripts\python.exe" `
    -ArgumentList '-m', 'uvicorn', 'app.main:app', '--host', $settings.BACKEND_HOST, '--port', $settings.BACKEND_PORT
try {
    Write-Host 'Starting the API. This can take up to a minute on a slow computer.'
    $ready = $false
    $deadline = (Get-Date).AddMinutes(2)
    while (-not $ready) {
        if ($api.HasExited) { throw 'The API stopped. See the message above.' }
        if ((Get-Date) -gt $deadline) { throw 'The API did not start within 2 minutes.' }
        try { Invoke-RestMethod "$env:BACKEND_URL/api/health" -TimeoutSec 5 | Out-Null; $ready = $true }
        catch { Start-Sleep -Seconds 1 }
    }
    Write-Host 'Website: http://127.0.0.1:3000   API docs:' "$env:BACKEND_URL/docs"
    if ($Watch) { npm run dev --prefix "$root\frontend" } else { npm run start --prefix "$root\frontend" }
}
finally {
    if (-not $api.HasExited) { taskkill /PID $api.Id /T /F | Out-Null }
}
