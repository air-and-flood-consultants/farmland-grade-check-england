"""Download the national map, the detailed surveys and the method reports.

    python scripts/fetch_maps.py --raw <folder>

Files that are already there are left alone. Delete one to fetch it again.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import requests

DEFRA = "https://environment.data.gov.uk/api/file/download"
PREDICTIVE = "b3749cb5-9a6e-4791-a154-cc2b5a78c782"
SURVEYS = "fcb11d52-2cc9-4930-b8a7-8b07c2154407"
PROVISIONAL = "f33896b6-9847-4f03-b5d9-3c55497a003c"

FILES = [
    (PROVISIONAL, "Provisional_Agricultural_Land_Classification_ALC.gpkg.zip", "provisional.gpkg.zip"),
    (PREDICTIVE, "RDE118 - Task 9 - Final Report - Methodology_v2.pdf", "rde118_methodology.pdf"),
    (PREDICTIVE, "RDE118 - Task 9 - Final Report -Summary_v4.pdf", "rde118_summary.pdf"),
    (PREDICTIVE, "ReadMe.xlsx", "predictive_readme.xlsx"),
    (SURVEYS, "Agricultural_Land_Classification_ALC_Grades_Post_1988_Survey_polygons.gpkg.zip", "surveys.gpkg.zip"),
    (PREDICTIVE, "Predictive_Agricultural_Land_Classification_Map_for_England.gpkg.zip", "predictive.gpkg.zip"),
]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True, type=Path)
    raw = parser.parse_args().raw
    raw.mkdir(parents=True, exist_ok=True)
    for dataset, name, short in FILES:
        out = raw / short
        if out.exists():
            print(f"{short}: already here", flush=True)
            continue
        part = out.with_suffix(out.suffix + ".part")
        with requests.get(DEFRA, params={"fileDataSetId": dataset, "fileName": name}, stream=True, timeout=120) as reply:
            reply.raise_for_status()
            with open(part, "wb") as file:
                for piece in reply.iter_content(1 << 20):
                    file.write(piece)
        part.rename(out)
        print(f"{short}: {out.stat().st_size:,} bytes", flush=True)


if __name__ == "__main__":
    main()
