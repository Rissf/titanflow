@echo off
REM Setup script for Windows — installs frontend dependencies
REM Requires: Node.js installed via Scoop

setlocal enabledelayedexpansion

cd /d "%~dp0\frontend" 2>nul || (
  echo.
  echo ERROR: Could not navigate to frontend folder.
  echo Make sure to run this from the project root.
  pause
  exit /b 1
)

set NODE_PATH=%USERPROFILE%\scoop\apps\nodejs\current\node.exe
set NPM_PATH=%USERPROFILE%\scoop\apps\nodejs\current\npm.cmd

if not exist "!NODE_PATH!" (
  echo.
  echo ERROR: Node.js not found at expected Scoop location.
  echo Please install Node.js using: scoop install nodejs
  pause
  exit /b 1
)

echo.
echo === Conveyor Layout Editor — Frontend Setup ===
echo.
echo Node version:
"!NODE_PATH!" --version

echo.
echo Running: npm install
echo.

"!NPM_PATH!" install

if !ERRORLEVEL! EQU 0 (
  echo.
  echo ✓ Dependencies installed successfully!
  echo.
  echo To start the frontend dev server:
  echo   npm run dev
  echo.
) else (
  echo.
  echo ERROR: npm install failed with exit code !ERRORLEVEL!
  echo.
)

pause
