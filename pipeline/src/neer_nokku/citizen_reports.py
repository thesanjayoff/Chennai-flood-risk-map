"""Import, validate, privacy-generalize, and de-duplicate citizen
waterlogging reports from CSV, GeoJSON, or an Open311-style payload.

Reports are evidence and validation data, never ground truth (see
README). Nothing here stores or exports an exact reported coordinate --
every public-facing location is snapped to its 100 m grid cell centre
before it leaves this module.
"""

from __future__ import annotations

import csv
import json
import re
from datetime import datetime, timedelta
from pathlib import Path

ALLOWED_DEPTH = {"ankle", "knee", "waist"}
ALLOWED_VERIFICATION = {"unverified", "community_confirmed", "verified"}

_TAG_RE = re.compile(r"<[^>]*>")
_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


class ReportValidationError(ValueError):
    pass


def sanitize_text(text: str | None, max_len: int = 500) -> str:
    """Defense-in-depth text cleaning: strips HTML tags/control chars and
    truncates. The web app must still HTML-escape on render -- this is not
    a substitute for that.
    """
    if not text:
        return ""
    cleaned = _TAG_RE.sub("", text)
    cleaned = _CONTROL_RE.sub("", cleaned)
    return cleaned.strip()[:max_len]


def validate_report(raw: dict) -> dict:
    try:
        lat = float(raw["lat"])
        lon = float(raw["lon"])
    except (KeyError, TypeError, ValueError) as exc:
        raise ReportValidationError(f"lat/lon missing or not numeric: {exc}") from exc

    if not (12.7 <= lat <= 13.3 and 79.9 <= lon <= 80.5):
        raise ReportValidationError("location falls outside the Chennai metro area bounding box")

    depth = str(raw.get("depth_category", "")).strip().lower()
    if depth not in ALLOWED_DEPTH:
        raise ReportValidationError(f"depth_category must be one of {sorted(ALLOWED_DEPTH)}")

    timestamp_raw = raw.get("timestamp")
    try:
        timestamp = datetime.fromisoformat(str(timestamp_raw))
    except (TypeError, ValueError) as exc:
        raise ReportValidationError(f"timestamp is not a valid ISO 8601 datetime: {exc}") from exc

    return {
        "lat": lat,
        "lon": lon,
        "depth_category": depth,
        "timestamp": timestamp,
        "notes": sanitize_text(raw.get("notes")),
        "source": sanitize_text(raw.get("source", "import"), max_len=100),
    }


def generalize_location(lat: float, lon: float, grid, to_wgs84_transformer, to_utm_transformer) -> dict:
    """Snap an exact report location to the centre of its ~100 m grid
    cell. The exact lat/lon passed in is never returned or stored in the
    public output of this function.
    """
    x, y = to_utm_transformer.transform(lon, lat)
    col = int((x - grid.transform.c) // grid.cell_size_m)
    row = int((grid.transform.f - y) // grid.cell_size_m)
    row = max(0, min(grid.rows - 1, row))
    col = max(0, min(grid.cols - 1, col))
    cx, cy = grid.cell_center_utm(row, col)
    pub_lon, pub_lat = to_wgs84_transformer.transform(cx, cy)
    return {"grid_row": row, "grid_col": col, "public_lon": round(pub_lon, 4), "public_lat": round(pub_lat, 4)}


def detect_duplicate_clusters(reports: list[dict], window: timedelta = timedelta(hours=3)) -> list[dict]:
    """Group reports that land in the same grid cell within a short time
    window into one cluster, so a flood of near-identical reports doesn't
    masquerade as independent evidence. Mutates nothing; returns a new
    list with a `cluster_id` field added.
    """
    by_cell: dict[tuple[int, int], list[int]] = {}
    for i, r in enumerate(reports):
        by_cell.setdefault((r["grid_row"], r["grid_col"]), []).append(i)

    out = [dict(r) for r in reports]
    cluster_counter = 0
    for cell, idxs in by_cell.items():
        idxs_sorted = sorted(idxs, key=lambda i: reports[i]["timestamp"])
        cluster_id = None
        last_ts = None
        for i in idxs_sorted:
            ts = reports[i]["timestamp"]
            if last_ts is None or ts - last_ts > window:
                cluster_counter += 1
                cluster_id = f"CLUSTER-{cluster_counter:05d}"
            out[i]["cluster_id"] = cluster_id
            last_ts = ts
    return out


def load_csv(path: Path) -> list[dict]:
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_geojson(path: Path) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    rows = []
    for feature in data.get("features", []):
        props = dict(feature.get("properties", {}))
        lon, lat = feature["geometry"]["coordinates"][:2]
        props["lon"], props["lat"] = lon, lat
        rows.append(props)
    return rows


def load_open311(payload: list[dict] | dict) -> list[dict]:
    """Minimal Open311 GeoReport v2 'requests' response -> our raw report
    shape. Maps service_request fields; unmapped fields are dropped.
    """
    requests = payload if isinstance(payload, list) else payload.get("requests", [])
    rows = []
    for req in requests:
        rows.append({
            "lat": req.get("lat"),
            "lon": req.get("long") or req.get("lon"),
            "timestamp": req.get("requested_datetime"),
            "depth_category": (req.get("extended_attributes") or {}).get("depth_category", ""),
            "notes": req.get("description"),
            "source": "open311",
        })
    return rows
