# =============================================================================
# Santiago en Red · descarga de datos y pipeline completo
# Uso: .\scripts\run_pipeline.ps1 [-SkipDownload] [-NoCache]
# =============================================================================
[CmdletBinding()]
param(
    [switch]$SkipDownload,
    [switch]$NoCache
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "No existe .venv. Ejecuta primero .\scripts\setup.ps1"
}

function Invoke-Pmd {
    param([string[]]$Arguments)
    Write-Host ""
    Write-Host "> python -m pmd $($Arguments -join ' ')" -ForegroundColor Cyan
    & $python -m pmd @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "El comando 'python -m pmd $($Arguments -join ' ')' falló con código $LASTEXITCODE."
    }
}

Write-Host ""
Write-Host "Santiago en Red · pipeline" -ForegroundColor Cyan
Write-Host ""

if (-not $SkipDownload) {
    Invoke-Pmd @("download")
} else {
    Write-Host "Descarga omitida (-SkipDownload)." -ForegroundColor Yellow
}

$buildArgs = @("build")
if ($NoCache) { $buildArgs += "--no-cache" }
Invoke-Pmd $buildArgs

Write-Host ""
Write-Host "Pipeline completado. Salidas en web/data/." -ForegroundColor Green
Write-Host "Levanta el dashboard con: .\scripts\serve.ps1" -ForegroundColor Cyan
Write-Host ""
