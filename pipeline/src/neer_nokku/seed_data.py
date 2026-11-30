"""Generate small, fully synthetic seed/demo data so the whole pipeline and
app run end-to-end on first checkout, with no external downloads.

Every array/field produced here is fictional -- it approximates plausible
Chennai terrain and flood patterns for demonstration purposes only, and is
labelled `synthetic_demo: true` everywhere it surfaces. It must never be
read as real elevation, real rainfall totals, or a real recorded flood
extent. Real-data fetch scripts (fetch_osm_water.py and friends) are
separate and clearly distinguished in data/sources.json.

Deterministic: every random draw uses a fixed seed, so re-running this
script reproduces byte-identical seed data (checked by tests/test_seed_reproducible.py).
"""

from __future__ import annotations

import json

import numpy as np
from scipy.ndimage import gaussian_filter

from neer_nokku.grid import Grid, build_aoi_grid, cell_centers_lonlat

SEED = 20151201  # the date of the 2015 Chennai floods, as a memorable fixed seed

EVENTS = [
    {"id": "2015-demo", "label_en": "Dec 2015 (illustrative)", "label_ta": "டிசம்பர் 2015 (விளக்கமான)", "rain_mm": 345, "severity": 1.0},
    {"id": "2021-demo", "label_en": "Nov 2021 (illustrative)", "label_ta": "நவம்பர் 2021 (விளக்கமான)", "rain_mm": 210, "severity": 0.6},
    {"id": "2023-demo", "label_en": "Dec 2023 (illustrative)", "label_ta": "டிசம்பர் 2023 (விளக்கமான)", "rain_mm": 180, "severity": 0.45},
]


def river_column(rows: int, cols: int) -> np.ndarray:
    r = np.arange(rows)
    return 0.52 * cols + 0.16 * cols * np.sin(r / max(rows - 1, 1) * 2 * np.pi * 0.8)


def synthetic_dem(grid: Grid, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    rows, cols = grid.rows, grid.cols
    rr, cc = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij")
    river_col = river_column(rows, cols)[:, None]

    dist_to_river = np.abs(cc - river_col)
    base = 2.5 + 0.09 * dist_to_river  # valley rises away from the river
    regional_tilt = 0.015 * (cols - cc)  # mild rise moving inland (west)

    noise = gaussian_filter(rng.normal(0, 1, size=(rows, cols)), sigma=3) * 1.4
    dem = base + regional_tilt + noise

    # one deliberate interior pit (undrained low-lying patch) for the
    # depression/sink derivative to have something real to find
    pit_r, pit_c = int(rows * 0.3), int(cols * 0.35)
    yy, xx = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij")
    pit_dist = np.sqrt((yy - pit_r) ** 2 + (xx - pit_c) ** 2)
    dem -= np.clip(1.6 - pit_dist * 0.25, 0, None)

    stream_mask = dist_to_river <= 0.8
    dem[stream_mask] -= 1.2  # river channel cut below its banks
    return dem.astype("float32"), stream_mask


def synthetic_imperviousness(grid: Grid, dist_to_river: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    noise = gaussian_filter(rng.normal(0, 1, size=dist_to_river.shape), sigma=2)
    built_up = 0.75 - 0.10 * np.exp(-dist_to_river / 6) + 0.15 * noise
    return np.clip(built_up, 0.02, 0.97).astype("float32")


def synthetic_population_density(imperviousness: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    noise = gaussian_filter(rng.normal(0, 1, size=imperviousness.shape), sigma=2)
    density = 4000 + 22000 * imperviousness + 2500 * noise  # people / km2, illustrative
    return np.clip(density, 100, None).astype("float32")


def synthetic_rainfall_intensity(shape: tuple[int, int], rng: np.random.Generator) -> np.ndarray:
    """A smooth, illustrative design-rainfall-intensity proxy (mm/hr), NOT a
    real IMD/IMERG/ERA5-Land statistic. Real extreme-rainfall statistics
    belong in rainfall.py once real station/gridded data is wired in.
    """
    noise = gaussian_filter(rng.normal(0, 1, size=shape), sigma=5)
    return np.clip(45 + 12 * noise, 15, None).astype("float32")


def synthetic_soil_infiltration(imperviousness: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Illustrative infiltration capacity proxy (0=poor, 1=good), coarsely
    anti-correlated with imperviousness plus noise, NOT real soil survey
    data. Real soil data is coarse resolution anyway (see data/sources.json).
    """
    noise = gaussian_filter(rng.normal(0, 1, size=imperviousness.shape), sigma=4)
    infiltration = 0.8 - 0.5 * imperviousness + 0.15 * noise
    return np.clip(infiltration, 0.05, 0.95).astype("float32")


def demo_ward_polygons(grid: Grid) -> list[dict]:
    """5 schematic, non-official ward-sized polygons tiling the AOI."""
    import shapely.geometry as geom

    n_wards = 5
    wards = []
    col_edges = np.linspace(0, grid.cols, n_wards + 1)
    rng = np.random.default_rng(SEED + 1)
    for i in range(n_wards):
        c0, c1 = col_edges[i], col_edges[i + 1]
        x0, y0 = grid.transform @ (c0, 0)
        x1, y1 = grid.transform @ (c1, grid.rows)
        from pyproj import Transformer
        from neer_nokku.aoi import UTM44N, WGS84
        to_wgs = Transformer.from_crs(UTM44N, WGS84, always_xy=True)
        corners_utm = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        corners_wgs84 = [to_wgs.transform(x, y) for x, y in corners_utm]
        poly = geom.Polygon(corners_wgs84)
        wards.append({
            "ward_id": f"DEMO-{i + 1:02d}",
            "ward_name_en": f"Demo Ward {i + 1}",
            "ward_name_ta": f"மாதிரி வார்டு {i + 1}",
            "zone_name_en": "Demo Zone A" if i < 3 else "Demo Zone B",
            "zone_name_ta": "மாதிரி மண்டலம் A" if i < 3 else "மாதிரி மண்டலம் B",
            "synthetic_demo": True,
            "population": int(rng.integers(28000, 62000)),
            "geometry": poly,
        })
    return wards


def synthetic_flood_extent(dem, hand, imperviousness, event, rng: np.random.Generator) -> np.ndarray:
    """A plausible-looking 'SAR-style' flood label for one event: lower HAND
    and higher rainfall severity -> more likely flooded, with built-up
    (dense) cells under-detected to emulate the real SAR layover/shadow
    bias documented in data/sources.json.
    """
    severity = event["severity"]
    hand_norm = hand / (np.nanpercentile(hand, 95) + 1e-6)
    score = severity * 1.3 - hand_norm - 0.3 * imperviousness
    score += gaussian_filter(rng.normal(0, 1, size=score.shape), sigma=1.5) * 0.25
    flooded = score > 0.15

    # SAR under-detection in dense built-up areas: randomly suppress some
    # true positives where imperviousness is high
    suppress_prob = np.clip(imperviousness - 0.5, 0, 0.45)
    suppress = rng.random(size=flooded.shape) < suppress_prob
    sar_label = flooded & ~suppress
    return sar_label, flooded  # (sar-visible label, "true" synthetic flood for bias QA)


def synthetic_citizen_reports(grid: Grid, true_flood_by_event, lon_arr, lat_arr, rng: np.random.Generator) -> list[dict]:
    reports = []
    report_id = 1
    for event in EVENTS:
        true_flood = true_flood_by_event[event["id"]]
        flooded_cells = np.argwhere(true_flood)
        if len(flooded_cells) == 0:
            continue
        n_reports = min(12, len(flooded_cells))
        chosen = rng.choice(len(flooded_cells), size=n_reports, replace=False)
        for idx in chosen:
            r, c = flooded_cells[idx]
            depth = rng.choice(["ankle", "knee", "waist"], p=[0.5, 0.35, 0.15])
            verification = rng.choice(
                ["unverified", "community_confirmed", "verified"], p=[0.45, 0.35, 0.2]
            )
            reports.append({
                "report_id": f"RPT-{report_id:04d}",
                "event_id": event["id"],
                "grid_row": int(r),
                "grid_col": int(c),
                "public_lon": round(float(lon_arr[r, c]), 4),  # generalized to cell centre
                "public_lat": round(float(lat_arr[r, c]), 4),
                "depth_category": depth,
                "verification_status": verification,
                "timestamp": f"{event['id'][:4]}-11-15T10:00:00+05:30",
                "photo_redacted": True,
                "synthetic_demo": True,
            })
            report_id += 1
    return reports


def build_all_seed_data() -> dict:
    grid = build_aoi_grid()
    rng = np.random.default_rng(SEED)
    lon_arr, lat_arr = cell_centers_lonlat(grid)

    dem, stream_mask = synthetic_dem(grid, rng)
    rows, cols = grid.rows, grid.cols
    rr, cc = np.meshgrid(np.arange(rows), np.arange(cols), indexing="ij")
    dist_to_river = np.abs(cc - river_column(rows, cols)[:, None])

    imperviousness = synthetic_imperviousness(grid, dist_to_river, rng)
    population_density = synthetic_population_density(imperviousness, rng)
    rainfall_intensity = synthetic_rainfall_intensity(dem.shape, rng)
    soil_infiltration = synthetic_soil_infiltration(imperviousness, rng)

    from neer_nokku import terrain
    filled = terrain.fill_depressions(dem)
    flowdir = terrain.flow_direction_d8(filled)
    flow_acc = terrain.flow_accumulation(flowdir, filled)
    slope = terrain.slope_degrees(dem, grid.cell_size_m)
    twi = terrain.topographic_wetness_index(flow_acc, slope, grid.cell_size_m)
    hand = terrain.height_above_nearest_drainage(filled, flowdir, stream_mask)
    dist_water_m = terrain.distance_to_feature(stream_mask, grid.cell_size_m)
    rel_elev = terrain.local_relative_elevation(dem, window=9)
    sinks = terrain.depression_mask(dem, filled)

    sar_labels = {}
    true_flood = {}
    for event in EVENTS:
        sar, truth = synthetic_flood_extent(dem, hand, imperviousness, event, rng)
        sar_labels[event["id"]] = sar
        true_flood[event["id"]] = truth

    reports = synthetic_citizen_reports(grid, true_flood, lon_arr, lat_arr, rng)
    wards = demo_ward_polygons(grid)

    return {
        "grid": grid,
        "lon": lon_arr,
        "lat": lat_arr,
        "dem": dem,
        "filled_dem": filled,
        "stream_mask": stream_mask,
        "flow_acc": flow_acc,
        "slope": slope,
        "twi": twi,
        "hand": hand,
        "dist_water_m": dist_water_m,
        "rel_elev": rel_elev,
        "sinks": sinks,
        "imperviousness": imperviousness,
        "population_density": population_density,
        "rainfall_intensity": rainfall_intensity,
        "soil_infiltration": soil_infiltration,
        "sar_labels": sar_labels,
        "true_flood": true_flood,
        "citizen_reports": reports,
        "wards": wards,
        "events": EVENTS,
    }
