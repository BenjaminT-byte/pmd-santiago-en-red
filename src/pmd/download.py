"""Descarga de datos abiertos: GTFS DTPM, comunas y establecimientos de salud."""

from __future__ import annotations

import shutil
import zipfile
from pathlib import Path

import requests

from . import config


def _download(url: str, destination: Path, *, force: bool = False) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and not force:
        print(f"[PMD] Ya existe {destination} ({destination.stat().st_size / 1e6:.1f} MB)")
        return destination
    print(f"[PMD] Descargando {url}")
    with requests.get(url, stream=True, timeout=120) as response:
        response.raise_for_status()
        total = int(response.headers.get("content-length", 0))
        downloaded = 0
        with destination.open("wb") as handle:
            for chunk in response.iter_content(chunk_size=1024 * 1024):
                if not chunk:
                    continue
                handle.write(chunk)
                downloaded += len(chunk)
                if total:
                    print(
                        f"\r  {downloaded / 1e6:6.1f} / {total / 1e6:6.1f} MB",
                        end="",
                        flush=True,
                    )
        print()
    print(f"[PMD] Guardado en {destination}")
    return destination


def _extract_zip(zip_path: Path, destination: Path, *, force: bool = False) -> None:
    marker = destination / "stops.txt"
    if marker.exists() and not force:
        print(f"[PMD] Feed ya extraído en {destination}")
        return
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as archive:
        archive.extractall(destination)
    print(f"[PMD] Extraído en {destination}")


def download_all(*, force: bool = False) -> None:
    """Descarga y extrae todos los insumos del proyecto."""
    config.ensure_directories()

    # Feed vigente
    current_zip = _download(config.CURRENT_FEED_URL, config.GTFS_CURRENT_ZIP, force=force)
    _extract_zip(current_zip, config.GTFS_CURRENT_DIR, force=force)

    # Feed histórico (2026.zip contiene un zip por fecha)
    historical_zip = _download(
        config.PREVIOUS_FEED_URL, config.GTFS_HISTORICAL_ZIP, force=force
    )
    extracted_dir = config.RAW_DIR / "hist"
    member_path = extracted_dir / config.PREVIOUS_FEED_MEMBER
    if not member_path.exists() or force:
        extracted_dir.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(historical_zip) as archive:
            archive.extract(config.PREVIOUS_FEED_MEMBER, extracted_dir)
        print(f"[PMD] Extraído {config.PREVIOUS_FEED_MEMBER}")
    _extract_zip(member_path, config.GTFS_PREVIOUS_DIR, force=force)

    # Comunas
    _download(config.COMMUNES_URL, config.COMMUNES_GEOJSON, force=force)

    # Hospitales
    _download(config.HEALTH_URL, config.HEALTH_CSV, force=force)

    # Limpieza opcional del zip histórico completo (142 MB) para ahorrar disco.
    # Se conserva por defecto para permitir comparar otras fechas.
    print("[PMD] Insumos listos.")


def clean_raw(*, keep_feeds: bool = True) -> None:
    """Elimina archivos temporales de descarga."""
    for path in (config.RAW_DIR / "hist",):
        if path.exists():
            shutil.rmtree(path, ignore_errors=True)
            print(f"[PMD] Eliminado {path}")
    if not keep_feeds:
        for path in (config.GTFS_CURRENT_DIR, config.GTFS_PREVIOUS_DIR):
            if path.exists():
                shutil.rmtree(path, ignore_errors=True)
                print(f"[PMD] Eliminado {path}")
