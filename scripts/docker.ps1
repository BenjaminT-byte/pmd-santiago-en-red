# =============================================================================
# Santiago en Red · atajos de Docker Compose
# Uso: .\scripts\docker.ps1 [-Action up|down|build|restart|logs|ps|pipeline|loader|clean]
# =============================================================================
[CmdletBinding()]
param(
    [ValidateSet("up", "down", "build", "restart", "logs", "ps", "pipeline", "loader", "clean")]
    [string]$Action = "up",
    [switch]$Volumes
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "No se encontró Docker. Instala Docker Desktop y vuelve a intentar."
}

& docker info *> $null
if ($LASTEXITCODE -ne 0) {
    throw "Docker no está corriendo. Abre Docker Desktop y espera el daemon."
}

function Invoke-Compose {
    param([string[]]$Arguments)
    Write-Host ""
    Write-Host "> docker compose $($Arguments -join ' ')" -ForegroundColor Cyan
    & docker compose @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "El comando 'docker compose $($Arguments -join ' ')' falló con código $LASTEXITCODE."
    }
}

switch ($Action) {
    "up" {
        Invoke-Compose @("up", "-d", "--build")
        Write-Host ""
        Write-Host "Dashboard: http://localhost:8000" -ForegroundColor Green
        Write-Host "API docs:  http://localhost:8000/docs" -ForegroundColor DarkGray
        Write-Host "Neo4j:     http://localhost:7474 (neo4j / pmdpassword)" -ForegroundColor DarkGray
        Write-Host ""
        Write-Host "La primera vez puede tardar: el contenedor genera los artefactos." -ForegroundColor Yellow
        Write-Host "Sigue el progreso con: .\scripts\docker.ps1 -Action logs" -ForegroundColor DarkGray
    }
    "build" {
        Invoke-Compose @("build")
    }
    "down" {
        if ($Volumes) {
            Invoke-Compose @("down", "-v")
        } else {
            Invoke-Compose @("down")
        }
    }
    "restart" {
        Invoke-Compose @("restart", "app")
    }
    "logs" {
        Invoke-Compose @("logs", "-f", "app")
    }
    "ps" {
        Invoke-Compose @("ps")
    }
    "pipeline" {
        Invoke-Compose @("--profile", "tools", "run", "--rm", "pipeline")
    }
    "loader" {
        Invoke-Compose @("--profile", "tools", "run", "--rm", "loader")
    }
    "clean" {
        Write-Host "Esto detiene el stack y borra los volúmenes de PostGIS y Neo4j." -ForegroundColor Yellow
        Invoke-Compose @("down", "-v")
    }
}
