import numpy as np

from neer_nokku.seed_data import build_all_seed_data


def test_seed_data_is_reproducible():
    """The pipeline must reproduce the same results from scratch."""
    a = build_all_seed_data()
    b = build_all_seed_data()
    assert np.array_equal(a["dem"], b["dem"])
    assert np.array_equal(a["hand"], b["hand"])
    assert a["citizen_reports"] == b["citizen_reports"]


def test_export_pipeline_smoke(tmp_path):
    from neer_nokku.export import run_pipeline

    outputs = run_pipeline(out_dirs=[tmp_path])
    assert (tmp_path / "cells.geojson").exists()
    assert (tmp_path / "wards.geojson").exists()
    assert (tmp_path / "methodology.json").exists()
    assert (tmp_path / "evaluation.json").exists()

    cells = outputs["cells.geojson"]["features"]
    assert len(cells) > 0
    for feat in cells[:5]:
        props = feat["properties"]
        assert 0.0 <= props["susceptibility_score"] <= 1.0
        assert 0 <= props["rank_band"] <= 4
        assert props["synthetic_demo"] is True

    wards = outputs["wards.geojson"]["features"]
    assert len(wards) == 5
    for feat in wards:
        props = feat["properties"]
        assert 0.0 <= props["susceptibility_area_weighted"] <= 1.0

    evaluation = outputs["evaluation.json"]
    assert "ml_evaluation" in evaluation and "dem_comparison" in evaluation
