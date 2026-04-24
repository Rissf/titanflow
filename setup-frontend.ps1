# Setup script for frontend dependencies (Windows PowerShell)
# Usage: .\setup-frontend.ps1

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$frontendDir = Join-Path $projectRoot "frontend"
$nodeExe = Join-Path $env:USERPROFILE "scoop\apps\nodejs\current\node.exe"
$npmCmd = Join-Path $env:USERPROFILE "scoop\apps\nodejs\current\npm.cmd"

Write-Host ""
Write-Host "=== Conveyor Layout Editor — Frontend Setup ===" -ForegroundColor Cyan
Write-Host ""

# Check Node.js installation
if (-not (Test-Path $nodeExe)) {
  Write-Host "ERROR: Node.js not found at expected Scoop location:" -ForegroundColor Red
  Write-Host "  $nodeExe"
  Write-Host ""
  Write-Host "Please install Node.js using:" -ForegroundColor Yellow
  Write-Host "  scoop install nodejs"
  Write-Host ""
  exit 1
}

# Navigate to frontend directory
if (-not (Test-Path $frontendDir)) {
  Write-Host "ERROR: Frontend directory not found at $frontendDir" -ForegroundColor Red
  exit 1
}

Set-Location $frontendDir
Write-Host "Working directory: $(Get-Location)"
Write-Host ""

# Display Node version
Write-Host "Node version:" -ForegroundColor Gray
& $nodeExe --version
Write-Host ""

# Install dependencies
Write-Host "Running: npm install" -ForegroundColor Yellow
Write-Host ""
& $npmCmd install

if ($LASTEXITCODE -eq 0) {
  Write-Host ""
  Write-Host "✓ Dependencies installed successfully!" -ForegroundColor Green
  Write-Host ""
  Write-Host "Next steps:" -ForegroundColor Cyan
  Write-Host "  1. In this directory, run:" -ForegroundColor Gray
  Write-Host "       npm run dev" -ForegroundColor White
  Write-Host "  2. In another terminal, start the backend:" -ForegroundColor Gray
  Write-Host "       uv run src/api/main.py" -ForegroundColor White
  Write-Host ""
} else {
  Write-Host ""
  Write-Host "ERROR: npm install failed with exit code $LASTEXITCODE" -ForegroundColor Red
  Write-Host ""
  exit 1
}
