"""DEM comparison: benchmark candidate DEMs against reference elevation
points, and measure how much the final susceptibility map would change
under each candidate DEM (rank correlation + share of cells changing rank
band).

In this seed/demo build there is no independently surveyed elevation
dataset to benchmark against, so the comparison is illustrative: this
project's own synthetic DEM stands in for "ground truth", and the three
candidate products below are built by perturbing it with noise and bias
patterns sized to match literature-reported DEM error characteristics
(see data/sources.json for each real product's citation). Swap in real
GLO-30/FABDEM/NASADEM rasters and real benchmark points
(survey marks, documented high-water marks) once available, using the
same `compare_dems` function -- the method does not change.
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.stats import spearmanr


def synthesize_candidate_dems(true_dem: np.ndarray, imperviousness: np.ndarray, rng: np.random.Generator) -> dict[str, np.ndarray]:
    def corr_noise(sigma_m: float, smooth: float = 3.0) -> np.ndarray:
        n = gaussian_filter(rng.normal(0, 1, size=true_dem.shape), sigma=smooth)
        return n / (n.std() + 1e-9) * sigma_m

    return {
        "glo30_like": true_dem + corr_noise(1.8) + 0.6 * imperviousness,  # building-height bias in dense areas
        "fabdem_like": true_dem + corr_noise(1.0),  # building/forest bias removed
        "nasadem_like": true_dem + corr_noise(2.2),
    }


def sample_reference_points(true_dem: np.ndarray, rng: np.random.Generator, n_points: int = 40) -> list[tuple[int, int, float]]:
    """Stand-in for surveyed benchmarks / documented high-water marks:
    random point samples of the "true" DEM with small measurement noise.
    """
    rows, cols = true_dem.shape
    rs = rng.integers(0, rows, size=n_points)
    cs = rng.integers(0, cols, size=n_points)
    measurement_noise = rng.normal(0, 0.15, size=n_points)  # survey-grade, far more precise than any DEM
    return [(int(r), int(c), float(true_dem[r, c] + measurement_noise[i])) for i, (r, c) in enumerate(zip(rs, cs))]


def vertical_error_stats(dem: np.ndarray, reference_points: list[tuple[int, int, float]]) -> dict:
    errors = np.array([dem[r, c] - z for r, c, z in reference_points])
    return {
        "n_points": len(reference_points),
        "mean_error_m": round(float(errors.mean()), 3),
        "rmse_m": round(float(np.sqrt((errors ** 2).mean())), 3),
        "mae_m": round(float(np.abs(errors).mean()), 3),
    }


def compare_dems(candidate_dems: dict[str, np.ndarray], reference_points: list[tuple[int, int, float]], rank_band_fn, feature_fn) -> dict:
    """`feature_fn(dem) -> normalized susceptibility features dict`,
    `rank_band_fn(score) -> band array`. Returns per-DEM error stats and
    pairwise rank correlation / class-change stats against the best DEM.
    """
    errors = {name: vertical_error_stats(dem, reference_points) for name, dem in candidate_dems.items()}
    best_name = min(errors, key=lambda n: errors[n]["rmse_m"])

    bands = {}
    for name, dem in candidate_dems.items():
        features = feature_fn(dem)
        bands[name] = rank_band_fn(features)

    best_band = bands[best_name]
    impact = {}
    for name, band in bands.items():
        if name == best_name:
            continue
        rho, _ = spearmanr(best_band.ravel(), band.ravel())
        pct_changed = float(np.mean(best_band != band))
        impact[name] = {"rank_correlation_vs_best": round(float(rho), 4), "pct_cells_changing_band": round(pct_changed, 4)}

    return {
        "vertical_error_by_dem": errors,
        "selected_dem": best_name,
        "selection_reason": f"lowest RMSE against {len(reference_points)} reference points",
        "impact_of_dem_choice": impact,
    }
