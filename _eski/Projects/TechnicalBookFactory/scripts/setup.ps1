# TechnicalBookFactory — Windows kurulum
# Kullanım:  powershell -ExecutionPolicy Bypass -File scripts\setup.ps1

$ErrorActionPreference = "Stop"
$kok = Split-Path -Parent $PSScriptRoot
Set-Location $kok

Write-Host "== Python sanal ortamı ==" -ForegroundColor Cyan
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
& .\.venv\Scripts\python.exe -m pip install --upgrade pip

Write-Host "== Paket kurulumu (motor + dev) ==" -ForegroundColor Cyan
& .\.venv\Scripts\python.exe -m pip install -e ".[dev]"

Write-Host "== PDF motoru (birincil: WeasyPrint) ==" -ForegroundColor Cyan
try {
    & .\.venv\Scripts\python.exe -m pip install -e ".[pdf-weasy]"
} catch {
    Write-Host "WeasyPrint kurulamadı. ADR 0001 yedek planı: playwright." -ForegroundColor Yellow
}

Write-Host "== Ortam kontrolü ==" -ForegroundColor Cyan
& .\.venv\Scripts\python.exe -m technicalbookfactory.cli doctor

Write-Host ""
Write-Host "Hazır. Sanal ortamı açmak için:  .\.venv\Scripts\Activate.ps1" -ForegroundColor Green
