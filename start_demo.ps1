$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    if ($env:WISHIELD_DATABASE_URL) { throw "Unset WISHIELD_DATABASE_URL for the SQLite demo." }
    if (!(Test-Path .venv/Scripts/python.exe) -or !(Test-Path frontend/dist/index.html)) {
        throw "Run .\setup.ps1 first."
    }
    Write-Host "Simulation only. Open http://127.0.0.1:8000 after startup. Press Ctrl+C here to stop."
    & .\.venv\Scripts\python.exe -B -m backend.launch
    if ($LASTEXITCODE) { throw "Demo stopped with exit code $LASTEXITCODE" }
} finally { Pop-Location }
