import numpy as np
from shapely.geometry import box

from neer_nokku.rollup import assign_ward_ids, rollup_to_wards


def _toy_grid_lonlat():
    # 2x4 grid of cell centres, 1 degree spacing, west ward = cols 0-1, east ward = cols 2-3
    lon = np.array([
        [0.5, 1.5, 2.5, 3.5],
        [0.5, 1.5, 2.5, 3.5],
    ])
    lat = np.array([
        [0.5, 0.5, 0.5, 0.5],
        [1.5, 1.5, 1.5, 1.5],
    ])
    return lon, lat


def test_assign_ward_ids_partitions_grid():
    lon, lat = _toy_grid_lonlat()
    wards = [
        {"ward_id": "W", "geometry": box(0, 0, 2, 2)},
        {"ward_id": "E", "geometry": box(2, 0, 4, 2)},
    ]
    ward_id_grid = assign_ward_ids(lon, lat, wards)
    assert list(ward_id_grid[0]) == ["W", "W", "E", "E"]
    assert list(ward_id_grid[1]) == ["W", "W", "E", "E"]


def test_rollup_area_and_population_weighting():
    ward_id_grid = np.array([["W", "W"], ["W", "W"]], dtype=object)
    score = np.array([[0.2, 0.8], [0.2, 0.8]])
    uncertainty = np.array([[0.1, 0.1], [0.1, 0.3]])
    # make population much higher where score is high, to pull the
    # population-weighted mean up relative to the plain area-weighted mean
    population_density = np.array([[100.0, 10000.0], [100.0, 10000.0]])
    wards = [{
        "ward_id": "W", "ward_name_en": "W", "ward_name_ta": "W",
        "zone_name_en": "Z", "zone_name_ta": "Z", "synthetic_demo": True,
    }]

    [result] = rollup_to_wards(ward_id_grid, score, uncertainty, population_density, cell_area_km2=0.01, wards=wards)

    assert result["n_cells"] == 4
    assert abs(result["susceptibility_area_weighted"] - 0.5) < 1e-9
    assert result["susceptibility_population_weighted"] > result["susceptibility_area_weighted"]
    assert result["within_ward_distribution"]["min"] == 0.2
    assert result["within_ward_distribution"]["max"] == 0.8
    assert result["uncertainty_max"] == 0.3


def test_rollup_handles_ward_with_no_cells():
    ward_id_grid = np.array([["A", "A"]], dtype=object)
    score = np.array([[0.5, 0.5]])
    uncertainty = np.array([[0.1, 0.1]])
    pop = np.array([[100.0, 100.0]])
    wards = [{
        "ward_id": "EMPTY", "ward_name_en": "Empty", "ward_name_ta": "Empty",
        "zone_name_en": "Z", "zone_name_ta": "Z", "synthetic_demo": True,
    }]
    [result] = rollup_to_wards(ward_id_grid, score, uncertainty, pop, cell_area_km2=0.01, wards=wards)
    assert result["n_cells"] == 0
    assert "warning" in result
