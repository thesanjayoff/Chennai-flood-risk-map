"""Build the regular ~100 m analysis grid over the AOI, in UTM 44N metres,
with helpers to convert cell indices to WGS84 polygons for export.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pyproj
import rasterio
from rasterio.transform import Affine, from_origin
from shapely.geometry import Polygon, box

from neer_nokku.aoi import AOI_BOUNDS_WGS84, CELL_SIZE_M, UTM44N, WGS84

_to_utm = pyproj.Transformer.from_crs(WGS84, UTM44N, always_xy=True)
_to_wgs84 = pyproj.Transformer.from_crs(UTM44N, WGS84, always_xy=True)


@dataclass(frozen=True)
class Grid:
    rows: int
    cols: int
    cell_size_m: float
    transform: Affine  # UTM metres, origin at top-left (north-west) corner

    def cell_center_utm(self, r: int, c: int) -> tuple[float, float]:
        x, y = self.transform @ (c + 0.5, r + 0.5)
        return x, y

    def cell_polygon_wgs84(self, r: int, c: int) -> Polygon:
        x0, y0 = self.transform @ (c, r)
        x1, y1 = self.transform @ (c + 1, r + 1)
        corners_utm = [(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)]
        corners_wgs84 = [_to_wgs84.transform(x, y) for x, y in corners_utm]
        return Polygon(corners_wgs84)

    def cell_area_m2(self) -> float:
        return self.cell_size_m ** 2


def build_aoi_grid(cell_size_m: float = CELL_SIZE_M) -> Grid:
    west_utm, south_utm = _to_utm.transform(AOI_BOUNDS_WGS84["min_lon"], AOI_BOUNDS_WGS84["min_lat"])
    east_utm, north_utm = _to_utm.transform(AOI_BOUNDS_WGS84["max_lon"], AOI_BOUNDS_WGS84["max_lat"])

    west = min(west_utm, east_utm)
    east = max(west_utm, east_utm)
    south = min(south_utm, north_utm)
    north = max(south_utm, north_utm)

    cols = int(np.ceil((east - west) / cell_size_m))
    rows = int(np.ceil((north - south) / cell_size_m))
    transform = from_origin(west, north, cell_size_m, cell_size_m)
    return Grid(rows=rows, cols=cols, cell_size_m=cell_size_m, transform=transform)


def cell_centers_lonlat(grid: Grid) -> tuple[np.ndarray, np.ndarray]:
    """Return (lon, lat) arrays of shape (rows, cols) for every cell centre."""
    rr, cc = np.meshgrid(np.arange(grid.rows), np.arange(grid.cols), indexing="ij")
    xs, ys = grid.transform @ (cc + 0.5, rr + 0.5)
    lon, lat = _to_wgs84.transform(xs.ravel(), ys.ravel())
    return np.array(lon).reshape(grid.rows, grid.cols), np.array(lat).reshape(grid.rows, grid.cols)


def write_raster(path, array: np.ndarray, grid: Grid, dtype="float32", nodata=None):
    profile = {
        "driver": "GTiff",
        "height": grid.rows,
        "width": grid.cols,
        "count": 1,
        "dtype": dtype,
        "crs": UTM44N,
        "transform": grid.transform,
        "nodata": nodata,
    }
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(array.astype(dtype), 1)
