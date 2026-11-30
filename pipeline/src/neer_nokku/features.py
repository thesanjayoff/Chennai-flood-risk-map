"""Shared helper: terrain derivatives -> normalized MCI feature set, for a
given DEM. Used by the main export pipeline, the DEM-choice uncertainty
ensemble, and the DEM comparison -- so "what features feed the index" is
defined in exactly one place.
"""

from __future__ import annotations

import numpy as np

from neer_nokku import mci, terrain


def compute_normalized_features(
    dem: np.ndarray,
    stream_mask: np.ndarray,
    dist_water_m: np.ndarray,
    imperviousness: np.ndarray,
    rainfall_intensity: np.ndarray,
    soil_infiltration: np.ndarray,
    cell_size_m: float,
) -> dict[str, np.ndarray]:
    filled = terrain.fill_depressions(dem)
    flowdir = terrain.flow_direction_d8(filled)
    flow_acc = terrain.flow_accumulation(flowdir, filled)
    slope = terrain.slope_degrees(dem, cell_size_m)
    twi = terrain.topographic_wetness_index(flow_acc, slope, cell_size_m)
    hand = terrain.height_above_nearest_drainage(filled, flowdir, stream_mask)
    rel_elev = terrain.local_relative_elevation(dem, window=9)

    return mci.normalize_features({
        "inv_rel_elev": 1 - rel_elev,
        "inv_hand": -hand,
        "twi": twi,
        "flow_acc": flow_acc,
        "inv_dist_water": -dist_water_m,
        "imperviousness": imperviousness,
        "rainfall": rainfall_intensity,
        "soil_infiltration_inv": 1 - soil_infiltration,
    })
