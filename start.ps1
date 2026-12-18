$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
if (-not (Test-Path .venv\Scripts\python.exe)) { python -m venv .venv; if ($LASTEXITCODE) { throw 'Python venv failed' } }
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
& $python -m pip install -r backend\requirements.txt
if ($LASTEXITCODE) { throw 'Backend dependency installation failed' }
Push-Location frontend
try { npm ci; if ($LASTEXITCODE) { throw 'npm install failed' }; npm run build; if ($LASTEXITCODE) { throw 'Frontend build failed' } } finally { Pop-Location }
Write-Host 'Open http://127.0.0.1:8000 after the server starts.'
& $python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
