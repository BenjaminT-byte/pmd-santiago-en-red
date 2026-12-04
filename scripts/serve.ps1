# =============================================================================
# Santiago en Red · servidor del dashboard
# Uso: .\scripts\serve.ps1 [-BindHost 127.0.0.1] [-Port 8000] [-Reload]
# =============================================================================
[CmdletBinding()]
param(
    [string]$BindHost = "127.0.0.1",
    [int]$Port = 8000,
    [switch]$Reload
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "No existe .venv. Ejecuta primero .\scripts\setup.ps1"
}

$summary = Join-Path $Root "web\data\summary.json"
if (-not (Test-Path $summary)) {
    Write-Host "No se encontró web/data/summary.json." -ForegroundColor Yellow
    Write-Host "Ejecuta primero: .\scripts\run_pipeline.ps1" -ForegroundColor Yellow
    throw "Faltan artefactos del pipeline."
}

$arguments = @("-m", "pmd", "serve", "--host", $BindHost, "--port", "$Port")
if ($Reload) { $arguments += "--reload" }

Write-Host ""
Write-Host "Santiago en Red · dashboard" -ForegroundColor Cyan
Write-Host "  http://${BindHost}:${Port}" -ForegroundColor Green
Write-Host "  API docs: http://${BindHost}:${Port}/docs" -ForegroundColor DarkGray
Write-Host "  Ctrl+C para detener." -ForegroundColor DarkGray
Write-Host ""

& $python @arguments
