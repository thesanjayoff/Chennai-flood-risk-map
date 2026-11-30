"""Fetch REAL rivers, canals, lakes, and drains for the Chennai AOI from
OpenStreetMap via the public Overpass API. No API key needed.

Licence: OpenStreetMap / ODbL 1.0 -- attribution required, share-alike on
the database. See data/sources.json (id: osm_water_drainage).

This is the one real-data fetcher in this build that needs nothing beyond
a network connection, so it is wired up for real, not stubbed.

Usage:
    python -m neer_nokku.fetch_osm_water
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request

from neer_nokku.aoi import AOI_BOUNDS_WGS84
from neer_nokku.paths import RAW_DIR, ensure_dirs

OVERPASS_URL = "https://overpass-api.de/api/interpreter"

_QUERY_TEMPLATE = """
[out:json][timeout:60];
(
  way["waterway"~"river|canal|stream|drain|ditch"]({bbox});
  way["natural"="water"]({bbox});
  way["water"]({bbox});
  way["landuse"="reservoir"]({bbox});
);
out geom;
"""


def build_query() -> str:
    b = AOI_BOUNDS_WGS84
    bbox = f"{b['min_lat']},{b['min_lon']},{b['max_lat']},{b['max_lon']}"
    return _QUERY_TEMPLATE.format(bbox=bbox)


def fetch(timeout_s: int = 60) -> dict:
    """Returns the raw Overpass JSON response. Raises on network/HTTP
    failure -- callers should treat that as "data unavailable right now",
    not as "there are no water features here" (see data/sources.json note
    on OSM drain mapping being incomplete).
    """
    query = build_query()
    req = urllib.request.Request(
        OVERPASS_URL,
        data=f"data={urllib.parse.quote(query)}".encode("utf-8"),
        headers={
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "neer-nokku-chennai-flood-map/0.1 (open-source, non-commercial)",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout_s) as resp:
        return json.loads(resp.read().decode("utf-8"))


def overpass_to_geojson(osm_json: dict) -> dict:
    features = []
    for el in osm_json.get("elements", []):
        if el.get("type") != "way" or "geometry" not in el:
            continue
        coords = [[pt["lon"], pt["lat"]] for pt in el["geometry"]]
        tags = el.get("tags", {})
        features.append({
            "type": "Feature",
            "geometry": {"type": "LineString", "coordinates": coords},
            "properties": {
                "osm_id": el["id"],
                "waterway": tags.get("waterway"),
                "natural": tags.get("natural"),
                "water": tags.get("water"),
                "landuse": tags.get("landuse"),
                "name": tags.get("name"),
                "source": "OpenStreetMap contributors, ODbL 1.0",
            },
        })
    return {"type": "FeatureCollection", "features": features}


def main() -> None:
    ensure_dirs(RAW_DIR)
    try:
        osm_json = fetch()
    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"Could not reach Overpass API ({exc}). Skipping -- this layer will stay demo_synthetic.")
        return

    geojson = overpass_to_geojson(osm_json)
    out_path = RAW_DIR / "osm_water_drainage.geojson"
    out_path.write_text(json.dumps(geojson, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(geojson['features'])} OSM water/drainage features to {out_path}")


if __name__ == "__main__":
    main()
