"""Terrain hydrology derivatives, implemented from scratch with numpy/scipy.

This plays the role the spec assigns to WhiteboxTools/GRASS/PySheds ("or an
equivalent open tool"). It is original code, kept deliberately simple and
loop-based so every function can be hand-verified on tiny grids (see
tests/test_terrain.py) -- at full-city raster sizes, swap in WhiteboxTools
or GRASS for speed; the interfaces here would stay the same.

Grid convention: 2D numpy arrays, row 0 = north, col 0 = west, equal cell
size in both axes (metres). D8 neighbour directions are encoded 0-7:
  0=E 1=SE 2=S 3=SW 4=W 5=NW 6=N 7=NE
NO_FLOW = -1 marks an outlet / edge cell with nowhere lower to drain to.
"""

from __future__ import annotations

import heapq

import numpy as np
from scipy import ndimage

NO_FLOW = -1

_D8_OFFSETS = [
    (0, 1),   # 0 E
    (1, 1),   # 1 SE
    (1, 0),   # 2 S
    (1, -1),  # 3 SW
    (0, -1),  # 4 W
    (-1, -1),  # 5 NW
    (-1, 0),  # 6 N
    (-1, 1),  # 7 NE
]
_D8_DIST_FACTOR = [1, 2 ** 0.5, 1, 2 ** 0.5, 1, 2 ** 0.5, 1, 2 ** 0.5]


def fill_depressions(dem: np.ndarray) -> np.ndarray:
    """Priority-flood depression filling (Barnes et al. 2014 style).

    Treats the raster edge as the only outlet: a cell can always drain off
    the edge of the study area. This means an interior pit is filled to the
    elevation of its lowest edge-connected pour point. Limitation: real
    sinks that would actually pond (e.g. behind a bund, or a borrow pit)
    look identical to a DEM artefact here -- both get filled. We record
    which cells were raised (see `depression_mask`) so that choice stays
    visible rather than silently assumed.
    """
    rows, cols = dem.shape
    filled = np.full_like(dem, np.inf, dtype=float)
    visited = np.zeros_like(dem, dtype=bool)
    heap: list[tuple[float, int, int]] = []

    for r in range(rows):
        for c in range(cols):
            if r == 0 or c == 0 or r == rows - 1 or c == cols - 1:
                filled[r, c] = dem[r, c]
                visited[r, c] = True
                heapq.heappush(heap, (dem[r, c], r, c))

    while heap:
        elev, r, c = heapq.heappop(heap)
        for dr, dc in _D8_OFFSETS:
            nr, nc = r + dr, c + dc
            if 0 <= nr < rows and 0 <= nc < cols and not visited[nr, nc]:
                visited[nr, nc] = True
                new_elev = max(dem[nr, nc], elev)
                filled[nr, nc] = new_elev
                heapq.heappush(heap, (new_elev, nr, nc))
    return filled


def depression_mask(dem: np.ndarray, filled: np.ndarray, epsilon: float = 1e-6) -> np.ndarray:
    """Cells that were raised by filling -- i.e. depressions in the raw DEM."""
    return (filled - dem) > epsilon


def flow_direction_d8(filled: np.ndarray) -> np.ndarray:
    """Steepest-descent D8 flow direction on a depression-filled DEM.

    Flat cells / edge cells with no lower neighbour get NO_FLOW (-1); this
    under-represents true flow-routing across perfectly flat ground, which
    is noted in the method docs.
    """
    rows, cols = filled.shape
    flowdir = np.full((rows, cols), NO_FLOW, dtype=int)
    for r in range(rows):
        for c in range(cols):
            best_slope = 0.0
            best_dir = NO_FLOW
            for d, (dr, dc) in enumerate(_D8_OFFSETS):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    drop = filled[r, c] - filled[nr, nc]
                    slope = drop / _D8_DIST_FACTOR[d]
                    if slope > best_slope:
                        best_slope = slope
                        best_dir = d
            flowdir[r, c] = best_dir
    return flowdir


def flow_accumulation(flowdir: np.ndarray, filled: np.ndarray) -> np.ndarray:
    """Number of cells (including self) draining through each cell.

    Cells are processed from highest to lowest elevation so every upstream
    contribution is accounted for before it is passed downstream -- this is
    correct because water only flows from a higher filled-elevation cell to
    a strictly lower (or equal, never upstream) one.
    """
    rows, cols = flowdir.shape
    acc = np.ones((rows, cols), dtype=float)
    order = np.dstack(np.unravel_index(np.argsort(-filled, axis=None), filled.shape))[0]
    for r, c in order:
        d = flowdir[r, c]
        if d == NO_FLOW:
            continue
        dr, dc = _D8_OFFSETS[d]
        nr, nc = r + dr, c + dc
        if 0 <= nr < rows and 0 <= nc < cols:
            acc[nr, nc] += acc[r, c]
    return acc


def slope_degrees(dem: np.ndarray, cell_size_m: float) -> np.ndarray:
    """Maximum downhill slope to any of the 8 neighbours, in degrees."""
    rows, cols = dem.shape
    slope = np.zeros((rows, cols), dtype=float)
    for r in range(rows):
        for c in range(cols):
            best = 0.0
            for d, (dr, dc) in enumerate(_D8_OFFSETS):
                nr, nc = r + dr, c + dc
                if 0 <= nr < rows and 0 <= nc < cols:
                    drop = dem[r, c] - dem[nr, nc]
                    if drop > 0:
                        run = _D8_DIST_FACTOR[d] * cell_size_m
                        best = max(best, np.degrees(np.arctan(drop / run)))
            slope[r, c] = best
    return slope


def topographic_wetness_index(flow_accum: np.ndarray, slope_deg: np.ndarray, cell_size_m: float) -> np.ndarray:
    """TWI = ln( specific catchment area / tan(slope) ), with a slope floor
    of 0.1 degrees so flat cells (common in flood-prone deltas) don't blow
    up to infinity -- this floor is a modelling choice, documented here
    rather than hidden in a constant.
    """
    specific_catchment_area = flow_accum * cell_size_m
    slope_rad = np.radians(np.maximum(slope_deg, 0.1))
    return np.log(specific_catchment_area / np.tan(slope_rad))


def height_above_nearest_drainage(filled: np.ndarray, flowdir: np.ndarray, stream_mask: np.ndarray) -> np.ndarray:
    """HAND: for each cell, follow its D8 flow path downstream until a
    stream cell (or the edge) is reached, and return elevation minus the
    elevation at that point. Memoised so each path is walked once.
    """
    rows, cols = filled.shape
    hand = np.full((rows, cols), np.nan, dtype=float)
    base_elev = np.full((rows, cols), np.nan, dtype=float)

    def resolve(r: int, c: int, path: list[tuple[int, int]]) -> float:
        if stream_mask[r, c]:
            base_elev[r, c] = filled[r, c]
        elif not np.isnan(base_elev[r, c]):
            pass
        else:
            d = flowdir[r, c]
            if d == NO_FLOW:
                base_elev[r, c] = filled[r, c]
            else:
                dr, dc = _D8_OFFSETS[d]
                nr, nc = r + dr, c + dc
                if not (0 <= nr < rows and 0 <= nc < cols):
                    base_elev[r, c] = filled[r, c]
                elif (nr, nc) in path:
                    base_elev[r, c] = filled[r, c]  # defensive: break any cycle
                else:
                    path.append((r, c))
                    base = resolve(nr, nc, path)
                    base_elev[r, c] = base
        return base_elev[r, c]

    for r in range(rows):
        for c in range(cols):
            if np.isnan(base_elev[r, c]):
                resolve(r, c, [])
            hand[r, c] = max(filled[r, c] - base_elev[r, c], 0.0)
    return hand


def distance_to_feature(mask: np.ndarray, cell_size_m: float) -> np.ndarray:
    """Euclidean distance (metres) from every cell to the nearest True cell
    in `mask` (water, coast, etc.), via scipy's exact distance transform.
    """
    if not mask.any():
        return np.full(mask.shape, np.inf)
    return ndimage.distance_transform_edt(~mask) * cell_size_m


def local_relative_elevation(dem: np.ndarray, window: int = 9) -> np.ndarray:
    """Percentile rank (0-1) of each cell's elevation within a window x
    window neighbourhood -- a cheap proxy for "relative elevation within
    the local catchment" that avoids computing true catchments per cell.
    """
    def rank_pct(values: np.ndarray) -> float:
        center = values[len(values) // 2]
        return float(np.mean(values <= center))

    return ndimage.generic_filter(dem, rank_pct, size=window, mode="nearest")
