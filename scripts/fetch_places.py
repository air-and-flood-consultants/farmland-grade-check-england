"""Download the postcode directory and the outlines of England and its councils. Nothing here needs an account or a key.

    python scripts/fetch_places.py --raw <folder>

A file that is already there is kept. The postcode directory is about 250 MB.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import requests

ONSPD = "https://www.arcgis.com/sharing/rest/content/items/c30935856807445cb57da840abf54b29/data"  # ONS Postcode Directory, November 2026
ONS = "https://services1.arcgis.com/ESMARspQHYMw9BZ9/arcgis/rest/services/{}/FeatureServer/0/query"
OUTLINES = {
    "england.geojson": ("Countries_December_2025_Boundaries_UK_BGC", "CTRY25NM='England'", 1),
    "councils.geojson": ("Counties_and_Unitary_Authorities_December_2024_Boundaries_UK_BGC", "CTYUA24CD LIKE 'E%'", 153),
}
"""File, layer, which outlines, and how many there must be."""


def outlines(folder: Path) -> None:
    for name, (layer, which, many) in OUTLINES.items():
        path = folder / name
        if not path.exists():
            rows = []
            while len(rows) < many:
                q = {"where": which, "outFields": "*", "outSR": 27700, "f": "geojson", "resultOffset": len(rows), "resultRecordCount": 40, "orderByFields": "FID"}
                reply = requests.get(ONS.format(layer), params=q, timeout=300)
                reply.raise_for_status()
                got = reply.json().get("features", [])
                if not got:
                    raise SystemExit(f"{name}: expected {many} outlines, got {len(rows)}. {reply.text[:300]}")
                rows += got
            path.write_text(json.dumps({"type": "FeatureCollection", "features": rows}))
        print(f"{name}: {path.stat().st_size / 1e6:.1f} MB", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True, type=Path)
    folder = parser.parse_args().raw / "places"
    folder.mkdir(parents=True, exist_ok=True)
    outlines(folder)
    path = folder / "onspd.zip"
    if not path.exists():
        part = path.with_suffix(".part")
        with requests.get(ONSPD, stream=True, timeout=300) as reply:
            reply.raise_for_status()
            with open(part, "wb") as file:
                for piece in reply.iter_content(1 << 20):
                    file.write(piece)
        part.rename(path)
    print(f"onspd.zip: {path.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
