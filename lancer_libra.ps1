# Script de lancement rapide de LIBRA (Backend FastAPI + Frontend React)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Démarrage du Backend LIBRA (port 8000)..." -ForegroundColor Magenta
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\backend'; .\venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000"

Write-Host "Démarrage du Frontend LIBRA (port 5173)..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "Set-Location '$root\frontend'; npm run dev"
