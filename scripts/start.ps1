# Starts the full Q-Guard stack for local development or a demo:
#   1. Hardhat node (new window)        http://127.0.0.1:8545
#   2. deploys QGuardLedger to it        writes blockchain\deployments\localhost.json
#   3. FastAPI backend (new window)      http://127.0.0.1:8000
#   4. Vite frontend (new window)        http://localhost:5173
#
#   powershell -ExecutionPolicy Bypass -File scripts\start.ps1
#
# Close the three windows to stop. The Hardhat chain lives in memory, so every
# start begins with an empty transaction history and a fresh contract.

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot

function Test-Port([int]$Port) {
    $client = New-Object System.Net.Sockets.TcpClient
    try { $client.Connect('127.0.0.1', $Port); return $true } catch { return $false } finally { $client.Close() }
}

function Wait-Port([int]$Port, [string]$Name, [int]$Seconds = 60) {
    for ($i = 0; $i -lt $Seconds; $i++) {
        if (Test-Port $Port) { return }
        Start-Sleep -Seconds 1
    }
    throw "$Name did not start on port $Port within $Seconds seconds."
}

function Start-Window([string]$Title, [string]$Folder, [string]$Command) {
    $dir = Join-Path $root $Folder
    $script = "`$Host.UI.RawUI.WindowTitle = 'Q-Guard: $Title'; Set-Location -LiteralPath '$dir'; $Command"
    $process = Start-Process powershell -ArgumentList '-NoExit', '-Command', $script -PassThru
    Write-Host ("Started {0} (window process id {1})" -f $Title, $process.Id)
}

foreach ($port in 8545, 8000, 5173) {
    if (Test-Port $port) { throw "Port $port is already in use. Close the old Q-Guard windows first." }
}
if (-not (Test-Path (Join-Path $root 'backend\.venv'))) {
    throw 'Dependencies are missing. Run scripts\setup.ps1 first.'
}

Start-Window 'Hardhat node' 'blockchain' 'npm run node'
Wait-Port 8545 'Hardhat node'

Write-Host "`nDeploying QGuardLedger..." -ForegroundColor Cyan
Push-Location -LiteralPath (Join-Path $root 'blockchain')
try {
    npm run deploy:local
    if ($LASTEXITCODE -ne 0) { throw 'Contract deployment failed.' }
}
finally {
    Pop-Location
}

Start-Window 'Backend' 'backend' '.\.venv\Scripts\python -m uvicorn app.main:app --port 8000'
Start-Window 'Frontend' 'frontend' 'npm run dev -- --port 5173 --strictPort'
Wait-Port 8000 'Backend' 90
Wait-Port 5173 'Frontend'

Write-Host "`nQ-Guard is running: open http://localhost:5173" -ForegroundColor Green
