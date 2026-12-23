# One-time setup after cloning: installs every dependency, compiles the
# contract and creates backend\.env from the example.
#
#   powershell -ExecutionPolicy Bypass -File scripts\setup.ps1
#
# Requires Node.js 22+ and Python 3.11 (the `py` launcher) on Windows.

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

function Invoke-Step([string]$Title, [string]$Folder, [scriptblock]$Action) {
    Write-Host "`n== $Title" -ForegroundColor Cyan
    Push-Location -LiteralPath (Join-Path $root $Folder)
    try {
        & $Action
        if ($LASTEXITCODE -ne 0) { throw "$Title failed (exit code $LASTEXITCODE)" }
    }
    finally {
        Pop-Location
    }
}

Invoke-Step 'Blockchain: install Hardhat' 'blockchain' { npm ci }
Invoke-Step 'Blockchain: compile QGuardLedger' 'blockchain' { npx hardhat build }

Invoke-Step 'Backend: create Python 3.11 virtual environment' 'backend' {
    if (-not (Test-Path '.venv')) { py -3.11 -m venv .venv } else { $global:LASTEXITCODE = 0 }
}
Invoke-Step 'Backend: install Python packages' 'backend' {
    .\.venv\Scripts\python -m pip install --disable-pip-version-check -r requirements.txt
}
Invoke-Step 'Backend: create .env' 'backend' {
    if (-not (Test-Path '.env')) { Copy-Item '.env.example' '.env'; Write-Host 'Created backend\.env' }
    else { Write-Host 'backend\.env already exists, left unchanged' }
    $global:LASTEXITCODE = 0
}

Invoke-Step 'Frontend: install packages' 'frontend' { npm ci }
Invoke-Step 'End-to-end test: install packages' 'e2e' { npm ci }

Write-Host "`nSetup complete. Start everything with: powershell -ExecutionPolicy Bypass -File scripts\start.ps1" -ForegroundColor Green
