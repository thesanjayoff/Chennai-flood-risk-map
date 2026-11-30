"""Roll cell-level susceptibility up to wards (and zones), with area and
population weighting, and report the within-ward distribution so a single
ward number never hides street-level variation (the modifiable areal unit
problem, MAUP).
"""

from __future__ import annotations

import numpy as np
from shapely.geometry import Point


def assign_ward_ids(lon: np.ndarray, lat: np.ndarray, wards: list[dict]) -> np.ndarray:
    """Point-in-polygon assignment of each cell centre to a ward id (or
    None). Fine at seed-data scale (thousands of cells); for a full city
    grid, rasterizing the ward polygons would be the faster equivalent.
    """
    ward_id = np.full(lon.shape, None, dtype=object)
    for ward in wards:
        geom = ward["geometry"]
        minx, miny, maxx, maxy = geom.bounds
        candidate = (lon >= minx) & (lon <= maxx) & (lat >= miny) & (lat <= maxy)
        rows, cols = np.where(candidate)
        for r, c in zip(rows, cols):
            if ward_id[r, c] is None and geom.contains(Point(lon[r, c], lat[r, c])):
                ward_id[r, c] = ward["ward_id"]
    return ward_id


def rollup_to_wards(
    ward_id_grid: np.ndarray,
    score: np.ndarray,
    uncertainty: np.ndarray,
    population_density: np.ndarray,
    cell_area_km2: float,
    wards: list[dict],
) -> list[dict]:
    results = []
    for ward in wards:
        mask = ward_id_grid == ward["ward_id"]
        n_cells = int(mask.sum())
        if n_cells == 0:
            results.append({**_ward_meta(ward), "n_cells": 0, "warning": "no grid cells fell inside this ward polygon"})
            continue

        cell_scores = score[mask]
        cell_unc = uncertainty[mask]
        cell_pop_density = population_density[mask]
        cell_pop = cell_pop_density * cell_area_km2  # people per cell

        area_weighted_mean = float(np.mean(cell_scores))  # equal-area cells
        total_pop = float(np.sum(cell_pop))
        pop_weighted_mean = (
            float(np.sum(cell_scores * cell_pop) / total_pop) if total_pop > 0 else area_weighted_mean
        )

        results.append({
            **_ward_meta(ward),
            "n_cells": n_cells,
            "area_km2": round(n_cells * cell_area_km2, 3),
            "estimated_population": int(round(total_pop)),
            "susceptibility_area_weighted": round(area_weighted_mean, 4),
            "susceptibility_population_weighted": round(pop_weighted_mean, 4),
            "uncertainty_mean": round(float(np.mean(cell_unc)), 4),
            "uncertainty_max": round(float(np.max(cell_unc)), 4),
            "within_ward_distribution": {
                "min": round(float(np.min(cell_scores)), 4),
                "p25": round(float(np.percentile(cell_scores, 25)), 4),
                "median": round(float(np.median(cell_scores)), 4),
                "p75": round(float(np.percentile(cell_scores, 75)), 4),
                "max": round(float(np.max(cell_scores)), 4),
                "std": round(float(np.std(cell_scores)), 4),
            },
        })
    return results


def _ward_meta(ward: dict) -> dict:
    return {
        "ward_id": ward["ward_id"],
        "ward_name_en": ward["ward_name_en"],
        "ward_name_ta": ward["ward_name_ta"],
        "zone_name_en": ward["zone_name_en"],
        "zone_name_ta": ward["zone_name_ta"],
        "synthetic_demo": ward.get("synthetic_demo", False),
    }
