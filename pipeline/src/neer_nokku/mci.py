"""Baseline multi-criteria susceptibility index (MCI): a simple, fully
explainable weighted sum over normalized terrain/drainage/land-cover/
rainfall features. Every weight set is a plain dict so it is trivially
adjustable and auditable -- there is no hidden tuning.

Two weight sets are shipped:
  - PUBLISHED_BASELINE_WEIGHTS: the typical parameter set used in existing
    Chennai multi-criteria flood studies (elevation, slope, flow
    accumulation, drainage density/TWI, soil proxy, rainfall, land cover),
    for an honest apples-to-apples comparison against this project's own
    choices.
  - EXPERT_AHP_WEIGHTS: this project's own expert-informed weights.
"""

from __future__ import annotations

import numpy as np

FEATURE_KEYS = [
    "inv_rel_elev",   # low local relative elevation -> higher susceptibility
    "inv_hand",       # low height above nearest drainage -> higher susceptibility
    "twi",            # high topographic wetness -> higher susceptibility
    "flow_acc",        # high flow accumulation -> higher susceptibility
    "inv_dist_water",  # close to water -> higher susceptibility
    "imperviousness",  # more built-up/impervious -> higher susceptibility
    "rainfall",        # higher rainfall intensity/total -> higher susceptibility
    "soil_infiltration_inv",  # poor infiltration -> higher susceptibility
]

EXPERT_AHP_WEIGHTS = {
    "inv_rel_elev": 0.20,
    "inv_hand": 0.20,
    "twi": 0.12,
    "flow_acc": 0.10,
    "inv_dist_water": 0.13,
    "imperviousness": 0.15,
    "rainfall": 0.08,
    "soil_infiltration_inv": 0.02,
}

PUBLISHED_BASELINE_WEIGHTS = {
    "inv_rel_elev": 0.25,  # "elevation"
    "inv_hand": 0.10,
    "twi": 0.15,  # drainage density / TWI combined
    "flow_acc": 0.10,
    "inv_dist_water": 0.05,
    "imperviousness": 0.15,  # "land cover"
    "rainfall": 0.15,
    "soil_infiltration_inv": 0.05,  # "soil"
}

BASELINE_SINGLE_FEATURE_WEIGHTS = {
    "elevation_only": {"inv_rel_elev": 1.0},
    "twi_only": {"twi": 1.0},
    "hand_only": {"inv_hand": 1.0},
}


def _minmax(x: np.ndarray) -> np.ndarray:
    finite = x[np.isfinite(x)]
    if finite.size == 0:
        return np.zeros_like(x)
    lo, hi = np.nanmin(finite), np.nanmax(finite)
    if hi - lo < 1e-9:
        return np.zeros_like(x)
    out = (x - lo) / (hi - lo)
    return np.clip(np.nan_to_num(out, nan=0.0), 0.0, 1.0)


def normalize_features(raw: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    """Min-max normalize every feature in `raw` to [0, 1], all already
    oriented so that larger values mean "more susceptible".
    """
    return {k: _minmax(v) for k, v in raw.items() if v is not None}


def compute_mci(normalized: dict[str, np.ndarray], weights: dict[str, float]) -> np.ndarray:
    used = {k: w for k, w in weights.items() if k in normalized}
    total_w = sum(used.values())
    if total_w <= 0:
        raise ValueError("weights sum to zero for the available features")
    acc = None
    for key, w in used.items():
        contribution = normalized[key] * (w / total_w)
        acc = contribution if acc is None else acc + contribution
    return acc


RANK_BAND_LABELS_EN = ["Very low", "Low", "Moderate", "High", "Very high"]
RANK_BAND_LABELS_TA = ["மிகக் குறைவு", "குறைவு", "நடுத்தரம்", "அதிகம்", "மிக அதிகம்"]


def rank_bands(score: np.ndarray, n_bands: int = 5) -> np.ndarray:
    """Quantile-based rank bands (0 = Very low .. n_bands-1 = Very high),
    computed from this grid's own score distribution so bands stay
    meaningful locally rather than against an arbitrary global scale.
    """
    quantiles = np.nanpercentile(score, np.linspace(0, 100, n_bands + 1))
    quantiles[0] -= 1e-9
    bands = np.digitize(score, quantiles[1:-1], right=True)
    return np.clip(bands, 0, n_bands - 1)
