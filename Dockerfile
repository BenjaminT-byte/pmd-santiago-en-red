# syntax=docker/dockerfile:1

# ---------------------------------------------------------------------------
# Santiago en Red · imagen del pipeline + dashboard
# ---------------------------------------------------------------------------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# curl se usa en el healthcheck del contenedor.
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# Dependencias primero para aprovechar la caché de capas.
COPY requirements.txt ./
RUN python -m pip install --upgrade pip \
    && python -m pip install -r requirements.txt

# Código del proyecto e instalación editable (config.ROOT = /app).
COPY . .
RUN python -m pip install --no-deps -e .

EXPOSE 8000

# Por defecto arranca el dashboard; docker compose puede sobrescribir el comando.
CMD ["sh", "/app/scripts/docker-entrypoint.sh"]
