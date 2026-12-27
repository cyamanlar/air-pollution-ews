# SPDX-FileCopyrightText: 2026 cyamanlar
# SPDX-License-Identifier: LicenseRef-cyamanlar-All-Rights-Reserved
"""Helpers for gridded NetCDF files from the data stores."""
import zipfile
from pathlib import Path

import xarray as xr

from config import AREA


def unzip_if_needed(path: Path, out_dir: Path) -> list[Path]:
    """Return the NetCDF files in a download, extracting a zip if needed."""
    out_dir.mkdir(parents=True, exist_ok=True)
    if zipfile.is_zipfile(path):
        with zipfile.ZipFile(path) as zf:
            zf.extractall(out_dir)
        path.unlink()
        return sorted(out_dir.glob("*.nc"))
    target = out_dir / (path.stem + ".nc")
    path.replace(target)
    return [target]


def _coord(ds: xr.Dataset, names: tuple[str, ...]) -> str:
    for n in names:
        if n in ds.coords or n in ds.dims:
            return n
    raise KeyError(f"none of {names} found in {list(ds.coords)}")


def crop_to_area(ds: xr.Dataset, area=AREA) -> xr.Dataset:
    """Cut a dataset to [north, west, south, east].

    Handles latitude in either order and longitude in 0..360 or -180..180.
    """
    north, west, south, east = area
    lat = _coord(ds, ("latitude", "lat"))
    lon = _coord(ds, ("longitude", "lon"))
    if float(ds[lon].max()) > 180:
        ds = ds.assign_coords({lon: ((ds[lon] + 180) % 360) - 180}).sortby(lon)
    ds = ds.sortby(lat)
    return ds.sel({lat: slice(south, north), lon: slice(west, east)})
