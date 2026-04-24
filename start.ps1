# Start the FastAPI backend
# Run from project root:
#   uv run src/api/main.py
#
# Then in a second terminal, start the frontend:
#   cd frontend
#   npm install
#   npm run dev
#
# Backend: http://localhost:8000
# Frontend: http://localhost:5173  (auto-proxies /api to backend)
# API docs: http://localhost:8000/docs

param(
  [switch]$BackendOnly,
  [switch]$FrontendOnly
)

$root = $PSScriptRoot
$backendUrl = "http://localhost:8000"
$frontendUrl = "http://localhost:5173"
$docsUrl = "$backendUrl/docs"

if (-not $FrontendOnly) {
  Write-Host "Starting FastAPI backend on :8000 ..."
  Write-Host "Backend: $backendUrl"
  Write-Host "API docs: $docsUrl"
  Start-Process -NoNewWindow -FilePath "uv" -ArgumentList "run", "src/api/main.py" -WorkingDirectory $root
}

if (-not $BackendOnly) {
  Write-Host "Starting Vite frontend on :5173 ..."
  Write-Host "Frontend: $frontendUrl"
  Set-Location "$root\frontend"
  npm run dev
}
