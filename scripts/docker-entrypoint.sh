#!/usr/bin/env sh
# ---------------------------------------------------------------------------
# Santiago en Red · entrypoint del contenedor
# Genera los artefactos si faltan y luego levanta el dashboard.
# ---------------------------------------------------------------------------
set -eu

cd /app
PORT="${PMD_PORT:-8000}"

if [ "${PMD_AUTO_BUILD:-1}" = "1" ] && [ ! -f web/data/summary.json ]; then
    echo "[PMD] No hay artefactos en web/data/."
    echo "[PMD] Descargando insumos y ejecutando el pipeline (puede tardar unos minutos)…"
    python -m pmd download
    python -m pmd build
fi

if [ ! -f web/data/summary.json ]; then
    echo "[PMD] ADVERTENCIA: falta web/data/summary.json."
    echo "[PMD] El dashboard arrancará, pero la API responderá 503."
    echo "[PMD] Ejecuta: docker compose --profile tools run --rm pipeline"
fi

exec python -m pmd serve --host 0.0.0.0 --port "$PORT"
