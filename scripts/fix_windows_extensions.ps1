# Ba'zi Windows qurilmalarida (App Control / Smart App Control) SQLAlchemy'ning
# tezlashtiruvchi .pyd fayllari bloklanadi. SQLAlchemy sof Python muqobilini
# ishlatishi uchun bloklangan .pyd fayllarni .pyd.blocked ga o'zgartiramiz.
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$site = "..\.venv\Lib\site-packages\sqlalchemy"
if (-not (Test-Path $site)) {
    Write-Error "SQLAlchemy topilmadi: $site"
    exit 1
}

Get-ChildItem $site -Filter *.pyd -Recurse | ForEach-Object {
    Rename-Item -Path $_.FullName -NewName ($_.Name + ".blocked") -Force
    Write-Host ("Bloklandi: " + $_.Name) -ForegroundColor Yellow
}

Write-Host "Tayyor. SQLAlchemy sof Python rejimida ishlaydi." -ForegroundColor Green
