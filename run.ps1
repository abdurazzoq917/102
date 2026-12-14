# Windows uchun tez ishga tushirish
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".\.venv\Scripts\python.exe")) {
    Write-Error "Virtual muhit topilmadi. Avval: python -m venv .venv; pip install -r requirements-dev.txt"
    exit 1
}

$env:PYTHONPATH = $PSScriptRoot

Write-Host "Migratsiyalar qo'llanmoqda..." -ForegroundColor Cyan
& ".\.venv\Scripts\python.exe" -m alembic upgrade head

Write-Host "Bot ishga tushmoqda..." -ForegroundColor Green
& ".\.venv\Scripts\python.exe" -m app.main
