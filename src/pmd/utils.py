"""Utilidades compartidas por el pipeline."""

from __future__ import annotations

import json
import math
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Mapping, Sequence

import numpy as np
import pandas as pd


# ---------------------------------------------------------------------------
# Tiempo
# ---------------------------------------------------------------------------
def parse_gtfs_time(value: Any) -> float:
    """Convierte ``HH:MM:SS`` de GTFS a segundos.

    GTFS permite horas >= 24 para viajes que cruzan la medianoche.
    """
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return math.nan
    text = str(value).strip()
    if not text:
        return math.nan
    parts = text.split(":")
    if len(parts) != 3:
        return math.nan
    try:
        hours, minutes, seconds = (int(float(p)) for p in parts)
    except ValueError:
        return math.nan
    return hours * 3600 + minutes * 60 + seconds


def format_seconds(seconds: float) -> str:
    """Formatea segundos como ``HH:MM`` (admite horas > 24)."""
    if seconds is None or (isinstance(seconds, float) and math.isnan(seconds)):
        return ""
    seconds = int(seconds)
    hours, rem = divmod(seconds, 3600)
    minutes = rem // 60
    return f"{hours:02d}:{minutes:02d}"


def now_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


# ---------------------------------------------------------------------------
# Texto
# ---------------------------------------------------------------------------
def clean_text(value: Any) -> str:
    """Normaliza espacios, quita caracteres de control y arregla mojibake típico."""
    if value is None:
        return ""
    if isinstance(value, float) and math.isnan(value):
        return ""
    text = str(value)
    text = text.replace("\u00ad", "").replace("\ufffd", "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def strip_accents(text: str) -> str:
    normalized = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in normalized if not unicodedata.combining(ch))


def slugify(text: str) -> str:
    text = strip_accents(clean_text(text)).lower()
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


# ---------------------------------------------------------------------------
# Números
# ---------------------------------------------------------------------------
def clamp(value: float, low: float = 0.0, high: float = 1.0) -> float:
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return low
    return max(low, min(high, float(value)))


def safe_div(numerator: float, denominator: float, default: float = 0.0) -> float:
    if denominator in (0, None) or (isinstance(denominator, float) and math.isnan(denominator)):
        return default
    return numerator / denominator


def percentile_rank(series: pd.Series) -> pd.Series:
    """Rango percentil 0-1 robusto ante empates."""
    series = pd.to_numeric(series, errors="coerce")
    if series.notna().sum() == 0:
        return pd.Series(0.0, index=series.index)
    return series.rank(pct=True, method="average").fillna(0.0)


def round_float(value: Any, digits: int = 4) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return round(number, digits)


def round_int(value: Any) -> int | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(number) or math.isinf(number):
        return None
    return int(round(number))


# ---------------------------------------------------------------------------
# JSON / GeoJSON
# ---------------------------------------------------------------------------
def json_default(value: Any) -> Any:
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return None if math.isnan(float(value)) else round(float(value), 6)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, set):
        return sorted(value)
    raise TypeError(f"Tipo no serializable: {type(value)!r}")


def write_json(path: Path, payload: Any, *, compact: bool = True) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    kwargs: dict[str, Any] = {
        "ensure_ascii": False,
        "default": json_default,
    }
    if compact:
        kwargs["separators"] = (",", ":")
    else:
        kwargs["indent"] = 2
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, **kwargs)


def read_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def round_coords(coords: Any, digits: int = 5) -> Any:
    """Redondea recursivamente coordenadas GeoJSON."""
    if isinstance(coords, (list, tuple)):
        return [round_coords(item, digits) for item in coords]
    if isinstance(coords, float):
        return round(coords, digits)
    return coords


def feature_collection(features: Sequence[Mapping[str, Any]]) -> dict[str, Any]:
    return {"type": "FeatureCollection", "features": list(features)}


def point_feature(lon: float, lat: float, properties: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "type": "Feature",
        "properties": dict(properties),
        "geometry": {
            "type": "Point",
            "coordinates": [round(float(lon), 6), round(float(lat), 6)],
        },
    }


# ---------------------------------------------------------------------------
# Varios
# ---------------------------------------------------------------------------
def chunks(sequence: Sequence[Any], size: int) -> Iterable[Sequence[Any]]:
    for start in range(0, len(sequence), size):
        yield sequence[start : start + size]


def series_to_int_list(series: pd.Series) -> list[int]:
    return [int(v) for v in pd.to_numeric(series, errors="coerce").dropna().tolist()]
