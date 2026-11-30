from datetime import datetime, timedelta

import pyproj
import pytest

from neer_nokku.aoi import UTM44N, WGS84
from neer_nokku.citizen_reports import (
    ReportValidationError,
    detect_duplicate_clusters,
    generalize_location,
    sanitize_text,
    validate_report,
)
from neer_nokku.grid import build_aoi_grid

to_utm = pyproj.Transformer.from_crs(WGS84, UTM44N, always_xy=True)
to_wgs84 = pyproj.Transformer.from_crs(UTM44N, WGS84, always_xy=True)


def test_generalize_location_never_returns_exact_input():
    grid = build_aoi_grid()
    exact_lat, exact_lon = 13.001234, 80.221234
    result = generalize_location(exact_lat, exact_lon, grid, to_wgs84, to_utm)
    assert round(result["public_lat"], 6) != round(exact_lat, 6)
    assert round(result["public_lon"], 6) != round(exact_lon, 6)
    assert 0 <= result["grid_row"] < grid.rows
    assert 0 <= result["grid_col"] < grid.cols


def test_generalize_location_two_nearby_points_snap_to_same_cell():
    grid = build_aoi_grid()
    r1 = generalize_location(13.0001, 80.2201, grid, to_wgs84, to_utm)
    r2 = generalize_location(13.00015, 80.22015, grid, to_wgs84, to_utm)
    assert (r1["grid_row"], r1["grid_col"]) == (r2["grid_row"], r2["grid_col"])
    assert r1["public_lat"] == r2["public_lat"]
    assert r1["public_lon"] == r2["public_lon"]


def test_validate_report_rejects_out_of_area_point():
    with pytest.raises(ReportValidationError):
        validate_report({"lat": 28.6, "lon": 77.2, "depth_category": "ankle", "timestamp": "2023-12-01T10:00:00"})


def test_validate_report_rejects_bad_depth_category():
    with pytest.raises(ReportValidationError):
        validate_report({"lat": 13.0, "lon": 80.2, "depth_category": "neck-deep", "timestamp": "2023-12-01T10:00:00"})


def test_sanitize_text_strips_tags_and_truncates():
    out = sanitize_text("<script>alert(1)</script>hello", max_len=5)
    assert "<" not in out
    assert len(out) <= 5


def test_detect_duplicate_clusters_groups_same_cell_within_window():
    base = datetime(2023, 12, 1, 10, 0, 0)
    reports = [
        {"grid_row": 1, "grid_col": 1, "timestamp": base},
        {"grid_row": 1, "grid_col": 1, "timestamp": base + timedelta(minutes=30)},
        {"grid_row": 1, "grid_col": 1, "timestamp": base + timedelta(hours=10)},  # outside window -> new cluster
        {"grid_row": 2, "grid_col": 2, "timestamp": base},  # different cell -> new cluster
    ]
    out = detect_duplicate_clusters(reports, window=timedelta(hours=3))
    assert out[0]["cluster_id"] == out[1]["cluster_id"]
    assert out[2]["cluster_id"] != out[0]["cluster_id"]
    assert out[3]["cluster_id"] != out[0]["cluster_id"]
