# =============================================================================
# Santiago en Red · instalación del entorno
# Uso: .\scripts\setup.ps1
# =============================================================================
[CmdletBinding()]
param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

Write-Host ""
Write-Host "Santiago en Red · configuración del entorno" -ForegroundColor Cyan
Write-Host "Raíz: $Root" -ForegroundColor DarkGray
Write-Host ""

# ---------------------------------------------------------------------------
# Python
# ---------------------------------------------------------------------------
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    throw "No se encontró Python. Instala Python 3.11+ y vuelve a ejecutar."
}
$version = & python --version 2>&1
Write-Host "Python detectado: $version" -ForegroundColor Green

# ---------------------------------------------------------------------------
# Entorno virtual
# ---------------------------------------------------------------------------
$venvPython = Join-Path $Root ".venv\Scripts\python.exe"
if ($Force -and (Test-Path (Join-Path $Root ".venv"))) {
    Write-Host "Eliminando .venv existente (-Force)…" -ForegroundColor Yellow
    Remove-Item (Join-Path $Root ".venv") -Recurse -Force
}
if (-not (Test-Path $venvPython)) {
    Write-Host "Creando entorno virtual .venv…" -ForegroundColor Cyan
    & python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "No se pudo crear el entorno virtual." }
} else {
    Write-Host "Entorno virtual ya existe." -ForegroundColor DarkGray
}

# ---------------------------------------------------------------------------
# Dependencias
# ---------------------------------------------------------------------------
Write-Host "Actualizando pip…" -ForegroundColor Cyan
& $venvPython -m pip install --upgrade pip --quiet
if ($LASTEXITCODE -ne 0) { throw "Falló la actualización de pip." }

Write-Host "Instalando requirements.txt…" -ForegroundColor Cyan
& $venvPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Falló la instalación de requirements.txt." }

Write-Host "Instalando el paquete en modo editable…" -ForegroundColor Cyan
& $venvPython -m pip install -e .
if ($LASTEXITCODE -ne 0) { throw "Falló la instalación editable del paquete." }

# ---------------------------------------------------------------------------
# Configuración local
# ---------------------------------------------------------------------------
$envPath = Join-Path $Root ".env"
$envExample = Join-Path $Root ".env.example"
if (-not (Test-Path $envPath) -and (Test-Path $envExample)) {
    Copy-Item $envExample $envPath
    Write-Host "Creado .env a partir de .env.example." -ForegroundColor Green
}

Write-Host ""
Write-Host "Entorno listo." -ForegroundColor Green
Write-Host ""
Write-Host "Siguientes pasos:" -ForegroundColor Cyan
Write-Host "  .\scripts\run_pipeline.ps1   Descarga datos y ejecuta el pipeline"
Write-Host "  .\scripts\serve.ps1         Levanta el dashboard"
Write-Host "  .\scripts\start_services.ps1  PostGIS + Neo4j (requiere Docker)"
Write-Host ""
Write-Host "También puedes usar directamente:" -ForegroundColor DarkGray
Write-Host "  .\.venv\Scripts\python.exe -m pmd info" -ForegroundColor DarkGray
Write-Host ""
