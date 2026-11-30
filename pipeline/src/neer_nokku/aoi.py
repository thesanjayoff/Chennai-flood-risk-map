"""Area of interest for the seed/demo build: a small patch of the Adyar basin
in Chennai, chosen per the spec's build order ("the Adyar basin first").

Real coordinates, synthetic terrain and boundaries -- see data/sources.json.
CRS is EPSG:4326 for storage, EPSG:32644 (UTM 44N, metres) for raster/grid math.
"""

from __future__ import annotations

WGS84 = "EPSG:4326"
UTM44N = "EPSG:32644"  # metres, correct zone for Chennai (80.27E)

# Small bounding box straddling the Adyar river near Saidapet/Guindy, Chennai.
AOI_BOUNDS_WGS84 = {
    "min_lon": 80.205,
    "min_lat": 12.985,
    "max_lon": 80.250,
    "max_lat": 13.020,
}

CELL_SIZE_M = 100
