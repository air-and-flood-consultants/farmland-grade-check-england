"""Load the published tables."""

from __future__ import annotations

import csv
import gzip
import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from pyproj import Transformer

TILE, SIDE, WIDE = 2_000, 50, 14_000
"""Squares along a tile, metres along a square, and squares in a row of the whole grid."""

REPORT = "https://publications.naturalengland.org.uk/publication/"


@lru_cache(maxsize=1)
def folder() -> Path:
    here = Path(__file__).resolve()
    for d in (here.parent / "data", here.parents[2] / "data"):
        if (d / "maps.npz").exists():
            return d
    raise FileNotFoundError("the data folder is missing; run scripts/build_data.py")


@lru_cache(maxsize=1)
def _maps():
    return np.load(folder() / "maps.npz")


@lru_cache(maxsize=12)
def _tile(name: str):
    z = _maps()
    return z[name] if name in z.files else None


def at(what: str, e, n) -> np.ndarray:
    """The value of a map ("new", "old" or "county") at each point; 0 where it has none."""
    e, n = np.asarray(e, float), np.asarray(n, float)
    out = np.zeros(len(e), np.uint8)
    ok = np.isfinite(e) & np.isfinite(n) & (e >= 0) & (n >= 0) & (e < 1e6) & (n < 1e6)
    col, row = np.where(ok, e, 0).astype(np.int64) // SIDE, np.where(ok, n, 0).astype(np.int64) // SIDE
    for j, i in set(zip((col[ok] // TILE).tolist(), (row[ok] // TILE).tolist())):
        tile = _tile(f"{what}_{j}_{i}")
        if tile is not None:
            here = ok & (col // TILE == j) & (row // TILE == i)
            out[here] = tile[row[here] % TILE, col[here] % TILE]
    return out


@lru_cache(maxsize=1)
def _surveyed():
    z = np.load(folder() / "surveyed.npz")
    return np.cumsum(z["step"].astype(np.int64)), z["survey"], z["grade"]


def surveyed(e, n) -> tuple[np.ndarray, np.ndarray]:
    """Row number of the survey at each point, or -1, and the grade it found (7 is land that is not farmland)."""
    where, survey, grade = _surveyed()
    want = (np.asarray(n) // SIDE).astype(np.int64) * WIDE + (np.asarray(e) // SIDE).astype(np.int64)
    i = np.minimum(np.searchsorted(where, want), len(where) - 1)
    hit = where[i] == want
    return np.where(hit, survey[i].astype(int), -1), np.where(hit, grade[i], 0)


def nearest_survey(e: float, n: float, leave_out=()) -> float:
    """Metres to the nearest surveyed farmland, leaving some surveys out."""
    where, survey, grade = _surveyed()
    use = grade <= 6
    if len(leave_out):
        use = use & ~np.isin(survey, list(leave_out))
    east, north = (where[use] % WIDE) * SIDE + SIDE / 2, (where[use] // WIDE) * SIDE + SIDE / 2
    return float(np.sqrt(((east - e) ** 2 + (north - n) ** 2).min()))


@lru_cache(maxsize=1)
def surveys() -> dict:
    """The surveys, in the order of their row numbers."""
    with gzip.open(folder() / "surveys.csv.gz", "rt", encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    number = lambda k: np.array([float(r[k]) if r[k] else np.nan for r in rows])  # noqa: E731
    return {"survey": [r["survey"] for r in rows], "year": [int(r["year"]) if r["year"] else None for r in rows], "report": [REPORT + r["report"] if r["report"] else None for r in rows],
            "expected": number("expected"), "found": number("found"), "hectares": number("hectares"), "found_all": number("found_all"), "hectares_all": number("hectares_all")}


@lru_cache(maxsize=1)
def pieces() -> dict:
    z = np.load(folder() / "pieces.npz")
    return {k: z[k] for k in z.files}


@lru_cache(maxsize=1)
def rates() -> dict:
    return json.loads((folder() / "rates.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def how_good() -> dict:
    """What the test found. Written by scripts/evaluate.py."""
    return json.loads((folder() / "how_good.json").read_text(encoding="utf-8"))


def _found(name: str) -> list[dict]:
    with open(folder() / name, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["surveys"], r["km2_surveyed"] = int(r["surveys"]), float(r["km2_surveyed"])
        for k in ("found_3a_or_better", "low", "high"):
            r[k] = float(r[k]) if r[k] else None
    return rows


@lru_cache(maxsize=1)
def by_county() -> list[dict]:
    """What surveys found for each grade of the new map, by county."""
    return _found("by_county.csv")


@lru_cache(maxsize=1)
def both_maps() -> list[dict]:
    """What surveys found for each pair of grades, new map and old map. The model uses ``rates`` instead, where thin pairs are pulled."""
    return _found("both_maps.csv")


def counties() -> list[str]:
    return rates()["counties"]


@lru_cache(maxsize=1)
def _postcodes():
    z = np.load(folder() / "postcodes.npz")
    return {k: i for i, k in enumerate(z["front"].tolist())}, np.cumsum(z["step"].astype(np.int64)), np.cumsum(z["e"].astype(np.int64)) * 100, np.cumsum(z["n"].astype(np.int64)) * 100


FULL = re.compile(r"([A-Z]{1,2}\d[A-Z\d]?)(\d)([A-Z])([A-Z])")


def looks_like_postcode(text: str) -> bool:
    """A full postcode, or the first part of one."""
    return bool(re.fullmatch(r"[A-Z]{1,2}\d[A-Z\d]?\s*(\d[A-Z]{0,2})?", str(text).strip().upper()))


def postcode(text: str) -> tuple[int, int] | None:
    """Easting and northing, to 100 m, of a full postcode in use in England, or None."""
    m = FULL.fullmatch(re.sub(r"\s", "", str(text)).upper())
    front, code, e, n = _postcodes()
    if not m or m[1] not in front:
        return None
    want = front[m[1]] * 6760 + int(m[2]) * 676 + (ord(m[3]) - 65) * 26 + ord(m[4]) - 65
    i = int(np.searchsorted(code, want))
    return (int(e[i]), int(n[i])) if i < len(code) and code[i] == want else None


@lru_cache(maxsize=1)
def to_grid() -> Transformer:
    return Transformer.from_crs(4326, 27700, always_xy=True)
