"""Put the new national map on its own 50 m grid, so that it can be laid under the surveys.

    python scripts/build_grid.py --raw <folder>

<folder>/work/predictive.npy   grade of each 50 m square: 1, 2, 3 (3a), 4 (3b), 5 (grade 4), 6 (grade 5), 7 not farmland, 8 urban, 0 nothing
The first row is the southern one.
"""

from __future__ import annotations

import argparse
import zipfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pyogrio
from rasterio.features import rasterize
from rasterio.transform import from_origin

WEST, SOUTH, COLS, ROWS, SIDE = 80_000, 5_000, 11_520, 13_060, 50
STEP = 40_000


def unpack(raw: Path, name: str) -> Path:
    """The GeoPackage inside a downloaded zip."""
    folder = raw / name
    folder.mkdir(exist_ok=True)
    with zipfile.ZipFile(raw / f"{name}.gpkg.zip") as z:
        info = next(i for i in z.infolist() if i.filename.endswith(".gpkg"))
        out = folder / Path(info.filename).name
        if not out.exists() or out.stat().st_size != info.file_size:
            with z.open(info) as source, open(out, "wb") as file:
                while piece := source.read(1 << 22):
                    file.write(piece)
    return out


def burn(shapes, dtype="uint8"):
    """Values at the middles of the 50 m squares."""
    grid = rasterize(shapes, out_shape=(ROWS, COLS), transform=from_origin(WEST, SOUTH + ROWS * SIDE, SIDE, SIDE), dtype=dtype)
    return grid[::-1]


def part(job):
    path, starts = job
    out = np.zeros((ROWS, COLS), np.uint8)
    for start in starts:
        d = pyogrio.read_dataframe(path, columns=["alcgrade"], skip_features=start, max_features=STEP)
        grid = burn(zip(d.geometry, d.alcgrade))
        np.maximum(out, grid, out=out)
        print(f"polygons from {start:,}", flush=True)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True, type=Path)
    raw = parser.parse_args().raw
    (raw / "work").mkdir(exist_ok=True)
    path = unpack(raw, "predictive")
    many = pyogrio.read_info(path)["features"]
    starts = list(range(0, many, STEP))
    with Pool(2) as pool:
        a, b = pool.map(part, [(path, starts[::2]), (path, starts[1::2])])
    grid = np.maximum(a, b)
    np.save(raw / "work/predictive.npy", grid)
    share = np.bincount(grid.ravel(), minlength=9)[1:] / (grid > 0).sum()
    print(f"{(grid > 0).sum() * SIDE**2 / 1e6:,.0f} km2; shares, to hold against Table 1 of the report:", np.round(100 * share, 1))


if __name__ == "__main__":
    main()
