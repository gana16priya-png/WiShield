param([string]$Python = "python", [string]$Wheelhouse, [switch]$Offline)
$ErrorActionPreference = "Stop"
Push-Location $PSScriptRoot
try {
    $py = ".\.venv\Scripts\python.exe"
    if (!(Test-Path -LiteralPath $py)) {
        if (Test-Path -LiteralPath ".venv") { throw "Inspect incomplete .venv before continuing." }
        & $Python -m venv .venv
        if ($LASTEXITCODE) { throw "Python 3.11 venv creation failed" }
    }
    & $py -c "import sys; assert sys.prefix != sys.base_prefix and sys.version_info[:2] == (3,11)"
    if ($LASTEXITCODE) { throw "Use a local Python 3.11 virtual environment." }
    $flags = @()
    if ($Wheelhouse) { $flags = @("--no-index", "--find-links", $Wheelhouse) }
    elseif ($Offline) { throw "Offline mode needs -Wheelhouse" }
    & $py -m pip install --disable-pip-version-check @flags -r backend/requirements.txt
    if ($LASTEXITCODE) { throw "Dependency setup failed" }
    & $py -m pip check
    if ($LASTEXITCODE) { throw "Python dependency mismatch" }
    if (!(Test-Path frontend/node_modules)) {
        $npmFlags = @()
        if ($Offline) { $npmFlags += "--offline" }
        npm.cmd --prefix frontend ci --ignore-scripts --no-audit --no-fund @npmFlags
        if ($LASTEXITCODE) { throw "Frontend install failed" }
    }
    npm.cmd --prefix frontend run check
    if ($LASTEXITCODE) { throw "TypeScript check failed" }
    npm.cmd --prefix frontend run build
    if ($LASTEXITCODE) { throw "Dashboard build failed" }
    & $py -B -c "from backend.runtime import DEMO,benchmarks,restore; restore(DEMO/'cnn.json'); assert benchmarks()['edge']"
    if ($LASTEXITCODE) { throw "Missing demo assets" }
    Write-Host "Ready. Run .\start_demo.ps1"
} finally { Pop-Location }
