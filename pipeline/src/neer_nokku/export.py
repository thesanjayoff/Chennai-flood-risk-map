"""Run the full seed-to-export pipeline: terrain -> MCI -> ML evaluation ->
uncertainty -> ward roll-up -> GeoJSON/JSON files for the app and for
download, plus the evaluation report that is the project's main
deliverable.

Entry point: `python -m neer_nokku.cli all` (see cli.py).
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from neer_nokku import load_app_config, mci, ml, rollup, uncertainty
from neer_nokku.aoi import AOI_BOUNDS_WGS84
from neer_nokku.dem_compare import compare_dems, sample_reference_points, synthesize_candidate_dems
from neer_nokku.features import compute_normalized_features
from neer_nokku.paths import APP_PUBLIC_DATA_DIR, PROCESSED_DIR, RAW_DIR, SOURCES_PATH, ensure_dirs
from neer_nokku.reasons import top_reasons_for_ward
from neer_nokku.seed_data import build_all_seed_data


def _feature_collection(features: list[dict]) -> dict:
    return {"type": "FeatureCollection", "features": features}


def run_pipeline(out_dirs: list[Path] | None = None) -> dict:
    cfg = load_app_config()
    seed = build_all_seed_data()
    grid = seed["grid"]
    rng = np.random.default_rng(42)

    normalized = compute_normalized_features(
        seed["dem"], seed["stream_mask"], seed["dist_water_m"], seed["imperviousness"],
        seed["rainfall_intensity"], seed["soil_infiltration"], grid.cell_size_m,
    )

    score_expert = mci.compute_mci(normalized, mci.EXPERT_AHP_WEIGHTS)
    score_published = mci.compute_mci(normalized, mci.PUBLISHED_BASELINE_WEIGHTS)
    baseline_scores = {
        name: mci.compute_mci(normalized, w) for name, w in mci.BASELINE_SINGLE_FEATURE_WEIGHTS.items()
    }
    rank = mci.rank_bands(score_expert)

    # --- uncertainty: DEM choice + weight choice + model disagreement ---
    dem_ensemble = uncertainty.dem_ensemble_scores(seed, n_realizations=6)
    weight_ensemble = uncertainty.weight_sensitivity_scores(normalized)

    feature_table = ml.build_feature_table(seed)
    rf_model = ml.random_forest_factory()
    rf_model.fit(feature_table[ml.FEATURE_COLUMNS], feature_table["label"])
    cell_features = feature_table[feature_table.event_id == seed["events"][0]["id"]][ml.FEATURE_COLUMNS]
    ml_prob = rf_model.predict_proba(cell_features)[:, 1].reshape(grid.rows, grid.cols)

    model_ensemble = np.stack([score_expert, score_published, ml_prob])
    combined_unc = uncertainty.combine_uncertainty(dem_ensemble, weight_ensemble, model_ensemble)
    confidence = uncertainty.confidence_band(combined_unc)

    # --- ward roll-up ---
    ward_id_grid = rollup.assign_ward_ids(seed["lon"], seed["lat"], seed["wards"])
    cell_area_km2 = (grid.cell_size_m / 1000) ** 2
    ward_results = rollup.rollup_to_wards(ward_id_grid, score_expert, combined_unc, seed["population_density"], cell_area_km2, seed["wards"])

    for ward, ward_def in zip(ward_results, seed["wards"]):
        mask = ward_id_grid == ward_def["ward_id"]
        if mask.sum() == 0:
            ward["top_reasons"] = []
            continue
        mean_norm = {k: float(np.mean(v[mask])) for k, v in normalized.items()}
        ward["top_reasons"] = top_reasons_for_ward(mean_norm, mci.EXPERT_AHP_WEIGHTS)

    # --- ML evaluation (the main deliverable) ---
    event_ids = [e["id"] for e in seed["events"]]
    evaluation = {"spatial_block_cv": {}, "event_holdout": {}, "baseline_comparison": {}}
    for eid in event_ids:
        evaluation["spatial_block_cv"][eid] = {
            "logistic_regression": ml.spatial_cv_evaluate(feature_table, eid, ml.logistic_regression_factory),
            "random_forest": ml.spatial_cv_evaluate(feature_table, eid, ml.random_forest_factory),
        }

    train_events, test_event = event_ids[:2], event_ids[2]
    evaluation["event_holdout"] = {
        "train_events": train_events,
        "test_event": test_event,
        "logistic_regression": ml.event_holdout_evaluate(feature_table, train_events, test_event, ml.logistic_regression_factory),
        "random_forest": ml.event_holdout_evaluate(feature_table, train_events, test_event, ml.random_forest_factory),
    }

    test_rows = feature_table[feature_table.event_id == test_event]
    y_test = test_rows["label"].to_numpy()
    rows_idx, cols_idx = test_rows["row"].to_numpy(), test_rows["col"].to_numpy()
    all_scores_to_compare = {
        **baseline_scores,
        "published_multi_criteria_index": score_published,
        "expert_ahp_index": score_expert,
    }
    for name, score_grid in all_scores_to_compare.items():
        evaluation["baseline_comparison"][name] = ml.evaluate_predictions(y_test, score_grid[rows_idx, cols_idx])

    # --- DEM comparison ---
    candidates = synthesize_candidate_dems(seed["dem"], seed["imperviousness"], rng)
    ref_points = sample_reference_points(seed["dem"], rng, n_points=40)

    def feature_fn(dem):
        return compute_normalized_features(dem, seed["stream_mask"], seed["dist_water_m"], seed["imperviousness"],
                                            seed["rainfall_intensity"], seed["soil_infiltration"], grid.cell_size_m)

    def rank_band_fn(norm_features):
        return mci.rank_bands(mci.compute_mci(norm_features, mci.EXPERT_AHP_WEIGHTS))

    dem_comparison = compare_dems(candidates, ref_points, rank_band_fn, feature_fn)

    # --- assemble GeoJSON / JSON outputs ---
    cell_features_out = []
    for r in range(grid.rows):
        for c in range(grid.cols):
            poly = grid.cell_polygon_wgs84(r, c)
            cell_features_out.append({
                "type": "Feature",
                "geometry": json.loads(_to_geojson_geom(poly)),
                "properties": {
                    "cell_id": f"{r}_{c}",
                    "ward_id": ward_id_grid[r, c],
                    "susceptibility_score": round(float(score_expert[r, c]), 4),
                    "rank_band": int(rank[r, c]),
                    "rank_band_en": mci.RANK_BAND_LABELS_EN[int(rank[r, c])],
                    "rank_band_ta": mci.RANK_BAND_LABELS_TA[int(rank[r, c])],
                    "confidence_band_en": uncertainty.CONFIDENCE_LABELS_EN[int(confidence[r, c])],
                    "confidence_band_ta": uncertainty.CONFIDENCE_LABELS_TA[int(confidence[r, c])],
                    "uncertainty": round(float(combined_unc[r, c]), 4),
                    "elevation_m_synthetic": round(float(seed["dem"][r, c]), 2),
                    "hand_m": round(float(seed["hand"][r, c]), 2),
                    "twi": round(float(seed["twi"][r, c]), 2),
                    "dist_to_water_m": round(float(min(seed["dist_water_m"][r, c], 9999)), 1),
                    "imperviousness": round(float(seed["imperviousness"][r, c]), 3),
                    "population_density_per_km2": round(float(seed["population_density"][r, c]), 0),
                    "is_depression": bool(seed["sinks"][r, c]),
                    "synthetic_demo": True,
                },
            })

    ward_features_out = []
    for ward_def, ward_result in zip(seed["wards"], ward_results):
        ward_features_out.append({
            "type": "Feature",
            "geometry": json.loads(_to_geojson_geom(ward_def["geometry"])),
            "properties": ward_result,
        })

    flood_event_features = []
    for event in seed["events"]:
        sar = seed["sar_labels"][event["id"]]
        for r in range(grid.rows):
            for c in range(grid.cols):
                if sar[r, c]:
                    flood_event_features.append({
                        "type": "Feature",
                        "geometry": json.loads(_to_geojson_geom(grid.cell_polygon_wgs84(r, c))),
                        "properties": {"event_id": event["id"], "label_en": event["label_en"], "label_ta": event["label_ta"],
                                       "source": "synthetic_demo_sar_style_label", "synthetic_demo": True},
                    })

    report_features = []
    for rep in seed["citizen_reports"]:
        report_features.append({
            "type": "Feature",
            "geometry": {"type": "Point", "coordinates": [rep["public_lon"], rep["public_lat"]]},
            "properties": {k: v for k, v in rep.items() if k not in ("grid_row", "grid_col")},
        })

    methodology = {
        "app": cfg,
        "sources": json.loads(SOURCES_PATH.read_text(encoding="utf-8")),
        "weights": {"expert_ahp": mci.EXPERT_AHP_WEIGHTS, "published_baseline": mci.PUBLISHED_BASELINE_WEIGHTS},
        "cell_size_m": grid.cell_size_m,
        "aoi_bounds_wgs84": AOI_BOUNDS_WGS84,
        "aoi_rows": grid.rows,
        "aoi_cols": grid.cols,
        "rank_bands_en": mci.RANK_BAND_LABELS_EN,
        "rank_bands_ta": mci.RANK_BAND_LABELS_TA,
        "confidence_bands_en": uncertainty.CONFIDENCE_LABELS_EN,
        "confidence_bands_ta": uncertainty.CONFIDENCE_LABELS_TA,
        "events": seed["events"],
        "disclaimer": cfg["disclaimer"],
        "data_dictionary": _data_dictionary(),
    }

    evaluation_out = {
        "ml_evaluation": evaluation,
        "dem_comparison": dem_comparison,
        "notes": (
            "All figures here are computed on this build's synthetic seed data "
            "(data/sources.json marks every layer demo_synthetic vs fetchable_live). "
            "They demonstrate the evaluation METHOD end-to-end -- event-based "
            "holdout, spatial block CV, DEM-choice sensitivity -- not real-world "
            "Chennai flood-prediction performance. Re-run against real DEM/SAR/"
            "rainfall data before citing these numbers as results."
        ),
    }

    outputs = {
        "cells.geojson": _feature_collection(cell_features_out),
        "wards.geojson": _feature_collection(ward_features_out),
        "flood_events.geojson": _feature_collection(flood_event_features),
        "citizen_reports.geojson": _feature_collection(report_features),
        "methodology.json": methodology,
        "evaluation.json": evaluation_out,
    }

    # Optional REAL data: if fetch_osm_water.py has been run, include its
    # live OpenStreetMap water/drainage layer (ODbL 1.0, attribution
    # required). Silently absent otherwise -- the app treats this layer as
    # optional and hides its toggle when the file is missing.
    osm_water_path = RAW_DIR / "osm_water_drainage.geojson"
    if osm_water_path.exists():
        outputs["osm_water.geojson"] = json.loads(osm_water_path.read_text(encoding="utf-8"))

    targets = out_dirs or [APP_PUBLIC_DATA_DIR, PROCESSED_DIR]
    for target in targets:
        ensure_dirs(target)
        for filename, payload in outputs.items():
            (target / filename).write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        _write_geopackage(target, outputs)

    return outputs


def _write_geopackage(target: Path, outputs: dict) -> None:
    """Also write cells and wards as a single GeoPackage, for the
    spec-required "GeoPackage and GeoJSON" data download. Geopandas reads
    straight from the GeoJSON FeatureCollections already built above, so
    there is exactly one source of truth for the geometry/attributes.
    """
    import geopandas as gpd

    gpkg_path = target / "neer_nokku.gpkg"
    if gpkg_path.exists():
        gpkg_path.unlink()
    for layer, key in (("cells", "cells.geojson"), ("wards", "wards.geojson"), ("flood_events", "flood_events.geojson")):
        flat_features = [
            {**feat, "properties": {k: (json.dumps(v, ensure_ascii=False) if isinstance(v, (list, dict)) else v)
                                     for k, v in feat["properties"].items()}}
            for feat in outputs[key]["features"]
        ]
        gpd.GeoDataFrame.from_features(flat_features, crs="EPSG:4326").to_file(gpkg_path, layer=layer, driver="GPKG")


def _to_geojson_geom(shapely_geom) -> str:
    import shapely

    return shapely.to_geojson(shapely_geom)


def _data_dictionary() -> dict:
    return {
        "cells.geojson": {
            "susceptibility_score": "0-1 multi-criteria susceptibility score (expert AHP weights); higher = more susceptible. NOT a probability of flooding.",
            "rank_band": "0=Very low .. 4=Very high, by quantile of this grid's own score distribution.",
            "confidence_band_en/ta": "Low/Medium/High confidence, derived from DEM-choice + weight-choice + model-disagreement uncertainty.",
            "uncertainty": "Combined standard deviation across DEM realizations, MCI weight sets, and model types.",
            "hand_m": "Height Above Nearest Drainage, metres.",
            "twi": "Topographic Wetness Index.",
            "is_depression": "True if this cell was a filled depression/sink in the DEM.",
        },
        "wards.geojson": {
            "susceptibility_area_weighted": "Simple mean of cell scores within the ward.",
            "susceptibility_population_weighted": "Population-weighted mean of cell scores within the ward.",
            "within_ward_distribution": "min/p25/median/p75/max/std of cell scores inside the ward -- read this before trusting the single ward number (MAUP).",
        },
        "flood_events.geojson": {
            "label_en/ta": "Event label.",
            "source": "Always synthetic_demo_sar_style_label in this seed build -- see data/sources.json for how to plug in real Sentinel-1/NRSC/Copernicus EMS products.",
        },
        "citizen_reports.geojson": {
            "public_lon/public_lat": "Generalized to the centre of the report's 100 m grid cell -- never the exact reported location.",
            "verification_status": "unverified | community_confirmed | verified.",
        },
    }
