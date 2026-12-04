# =============================================================================
# Santiago en Red · PostGIS + Neo4j con Docker
# Uso: .\scripts\start_services.ps1 [-SkipLoad] [-TimeoutSeconds 180]
# =============================================================================
[CmdletBinding()]
param(
    [switch]$SkipLoad,
    [int]$TimeoutSeconds = 180
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

$python = Join-Path $Root ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "No existe .venv. Ejecuta primero .\scripts\setup.ps1"
}

# ---------------------------------------------------------------------------
# Docker
# ---------------------------------------------------------------------------
$docker = Get-Command docker -ErrorAction SilentlyContinue
if (-not $docker) {
    throw "No se encontró Docker. Instala Docker Desktop o usa el dashboard sin Docker."
}

Write-Host ""
Write-Host "Verificando Docker…" -ForegroundColor Cyan
& docker info *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Docker no está corriendo. Abre Docker Desktop, espera el daemon y reintenta."
}

Write-Host "Levantando PostGIS y Neo4j…" -ForegroundColor Cyan
& docker compose up -d postgis neo4j
if ($LASTEXITCODE -ne 0) { throw "Falló 'docker compose up -d postgis neo4j'." }

# ---------------------------------------------------------------------------
# Espera de salud
# ---------------------------------------------------------------------------
function Wait-ForPostgis {
    param([int]$Timeout)
    $deadline = (Get-Date).AddSeconds($Timeout)
    while ((Get-Date) -lt $deadline) {
        & docker exec pmd-postgis pg_isready -U pmd -d pmd *> $null
        if ($LASTEXITCODE -eq 0) { return $true }
        Start-Sleep -Seconds 3
    }
    return $false
}

function Wait-ForNeo4j {
    param([int]$Timeout)
    $deadline = (Get-Date).AddSeconds($Timeout)
    while ((Get-Date) -lt $deadline) {
        try {
            Invoke-WebRequest -Uri "http://localhost:7474" -UseBasicParsing -TimeoutSec 5 *> $null
            return $true
        } catch {
            Start-Sleep -Seconds 3
        }
    }
    return $false
}

Write-Host "Esperando PostGIS…" -ForegroundColor Cyan
if (-not (Wait-ForPostgis -Timeout $TimeoutSeconds)) {
    throw "PostGIS no respondió en $TimeoutSeconds s. Revisa 'docker compose logs postgis'."
}
Write-Host "PostGIS listo." -ForegroundColor Green

Write-Host "Esperando Neo4j…" -ForegroundColor Cyan
if (-not (Wait-ForNeo4j -Timeout $TimeoutSeconds)) {
    throw "Neo4j no respondió en $TimeoutSeconds s. Revisa 'docker compose logs neo4j'."
}
Write-Host "Neo4j listo." -ForegroundColor Green

if ($SkipLoad) {
    Write-Host ""
    Write-Host "Servicios arriba. Carga omitida (-SkipLoad)." -ForegroundColor Yellow
    Write-Host "  python -m pmd postgis" -ForegroundColor DarkGray
    Write-Host "  python -m pmd neo4j" -ForegroundColor DarkGray
    exit 0
}

# ---------------------------------------------------------------------------
# Cargas
# ---------------------------------------------------------------------------
Write-Host ""
Write-Host "Cargando resultados en PostGIS…" -ForegroundColor Cyan
& $python -m pmd postgis
if ($LASTEXITCODE -ne 0) { throw "Falló la carga a PostGIS." }

Write-Host ""
Write-Host "Cargando grafo en Neo4j…" -ForegroundColor Cyan
& $python -m pmd neo4j
if ($LASTEXITCODE -ne 0) { throw "Falló la carga a Neo4j." }

Write-Host ""
Write-Host "Servicios listos." -ForegroundColor Green
Write-Host "  PostGIS:      postgresql://pmd:pmd@localhost:5432/pmd" -ForegroundColor DarkGray
Write-Host "  Neo4j:        http://localhost:7474 (neo4j / pmdpassword)" -ForegroundColor DarkGray
Write-Host "  Consultas SQL: sql/03_analysis.sql" -ForegroundColor DarkGray
Write-Host "  Consultas Cypher: cypher/02_analysis.cypher" -ForegroundColor DarkGray
Write-Host ""
