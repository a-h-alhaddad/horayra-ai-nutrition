# One-time setup. Installs everything inside this project and changes no system settings.
# Usage: powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent

# Keep caches and temporary files on this drive, for this process only.
foreach ($name in 'pip', 'npm', 'tmp') { New-Item -ItemType Directory -Force "$root\.cache\$name" | Out-Null }
$env:PIP_CACHE_DIR = "$root\.cache\pip"
$env:npm_config_cache = "$root\.cache\npm"
$env:TEMP = "$root\.cache\tmp"
$env:TMP = $env:TEMP

function Assert-Success([string]$step) { if ($LASTEXITCODE -ne 0) { throw "$step failed" } }

foreach ($tool in 'python', 'node', 'npm', 'ollama') {
    if (-not (Get-Command $tool -ErrorAction SilentlyContinue)) { throw "$tool is not installed. See README.md." }
}
if (-not (Test-Path "$root\.env")) { Copy-Item "$root\.env.example" "$root\.env" }

$python = "$root\backend\.venv\Scripts\python.exe"
if (-not (Test-Path $python)) { python -m venv "$root\backend\.venv"; Assert-Success 'Creating the Python environment' }
& $python -m pip install --disable-pip-version-check -r "$root\backend\requirements-dev.txt"; Assert-Success 'Python packages'
# Not "npm ci": that deletes every package first, and a locked file then leaves a broken install.
Push-Location "$root\frontend"
try { npm install --no-audit --no-fund; Assert-Success 'Frontend packages' } finally { Pop-Location }

$settings = Get-Content "$root\.env" -Encoding UTF8
foreach ($key in 'LLM_MODEL', 'EMBED_MODEL') {
    $model = ($settings | Where-Object { $_ -match "^$key=" }) -replace "^$key=", ''
    ollama pull $model; Assert-Success "Downloading $model"
}
& $python "$root\backend\scripts\ingest.py"; Assert-Success 'Building the knowledge index'
Write-Host "`nReady. Start the app with: powershell -ExecutionPolicy Bypass -File scripts\dev.ps1"
