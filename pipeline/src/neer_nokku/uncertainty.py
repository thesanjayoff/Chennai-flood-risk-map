"""Per-cell uncertainty: combine DEM-choice uncertainty, MCI weight-choice
sensitivity, and model disagreement (MCI vs logistic regression vs random
forest) into one number, then translate it into a plain confidence band.

This does not pretend to capture every source of error (SAR label bias is
handled separately in the evaluation report, since it is a bias in the
*training label*, not something an ensemble over the final score can see).
"""

from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter

from neer_nokku import mci
from neer_nokku.features import compute_normalized_features

CONFIDENCE_LABELS_EN = ["Low confidence", "Medium confidence", "High confidence"]
CONFIDENCE_LABELS_TA = ["குறைந்த நம்பகத்தன்மை", "நடுத்தர நம்பகத்தன்மை", "உயர் நம்பகத்தன்மை"]


def dem_ensemble_scores(seed: dict, n_realizations: int = 6, vertical_error_sigma_m: float = 1.2) -> np.ndarray:
    """Recompute the baseline MCI susceptibility score under several
    plausible DEM realizations, perturbed by spatially-correlated noise
    sized to the ~1-2 m vertical error documented for global DEMs in
    built-up terrain (data/sources.json). Returns an array of shape
    (n_realizations, rows, cols) of MCI scores.
    """
    rng = np.random.default_rng(777)
    rows, cols = seed["dem"].shape
    scores = np.zeros((n_realizations, rows, cols), dtype=float)

    for i in range(n_realizations):
        noise = gaussian_filter(rng.normal(0, 1, size=(rows, cols)), sigma=3)
        noise = noise / (noise.std() + 1e-9) * vertical_error_sigma_m
        perturbed_dem = seed["dem"] + noise

        normalized = compute_normalized_features(
            perturbed_dem, seed["stream_mask"], seed["dist_water_m"], seed["imperviousness"],
            seed["rainfall_intensity"], seed["soil_infiltration"], seed["grid"].cell_size_m,
        )
        scores[i] = mci.compute_mci(normalized, mci.EXPERT_AHP_WEIGHTS)

    return scores


def weight_sensitivity_scores(normalized: dict[str, np.ndarray]) -> np.ndarray:
    """MCI score under several documented weight sets (expert AHP,
    published-baseline-style, and the three single-feature baselines),
    shape (n_weight_sets, rows, cols).
    """
    weight_sets = [mci.EXPERT_AHP_WEIGHTS, mci.PUBLISHED_BASELINE_WEIGHTS]
    scores = np.stack([mci.compute_mci(normalized, w) for w in weight_sets])
    return scores


def combine_uncertainty(*component_ensembles: np.ndarray) -> np.ndarray:
    """Root-mean-square of each component's own standard deviation across
    its ensemble axis (axis 0), combined assuming independence. This is a
    simplification -- the true sources are correlated -- flagged here
    rather than glossed over.
    """
    stds = [np.std(ens, axis=0) for ens in component_ensembles]
    return np.sqrt(np.sum([s ** 2 for s in stds], axis=0))


def confidence_band(combined_uncertainty: np.ndarray, n_bands: int = 3) -> np.ndarray:
    """Low/Medium/High confidence, by tertile of this grid's own
    uncertainty distribution (inverted: low uncertainty -> high
    confidence).
    """
    quantiles = np.nanpercentile(combined_uncertainty, np.linspace(0, 100, n_bands + 1))
    quantiles[0] -= 1e-9
    band_from_low_unc = np.digitize(combined_uncertainty, quantiles[1:-1], right=True)
    return (n_bands - 1) - band_from_low_unc  # invert: low uncertainty -> highest confidence index
