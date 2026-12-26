"""The ways of turning the maps into a chance, and the two ways of holding surveys back. Used by choose.py, evaluate.py and build_data.py."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from farmland_grade.model import CELL, HIGH, LOW, PULL, REACH, THIN  # noqa: E402

SEED = 1988
MOST = 100
"""Squares kept from one survey, drawn at random. Each stands for the squares left out, so areas still add up."""

COUNTY_GAP, SURVEY_GAP = 5_000, 500
"""Metres. Surveys closer than this to the held-back ones are left out of the sums too."""

PIECE = 2_000
"""Long surveys, such as those for a road, are cut into 2 km squares, so that each part counts where it lies."""

HALF_SIZE = 40
"""A piece of 40 squares (10 ha) counts half as much as a very large one."""


def load(raw: Path) -> pd.DataFrame:
    """Squares that both the surveys and the new map grade, at most 100 from each survey."""
    d = pd.read_parquet(raw / "work/samples.parquet")
    d = d[d.says.between(1, 6) & (d.county != "")].sort_values(["survey", "e", "n"], kind="stable").reset_index(drop=True)
    size = d.groupby("survey").e.transform("size")
    d["draw"] = np.random.default_rng(SEED).random(len(d))
    d["place"] = d.groupby("survey").draw.rank(method="first")
    d["area"] = size / np.minimum(size, MOST)
    d["squares"] = size
    d = d[d.place <= MOST].drop(columns=["draw", "place"]).reset_index(drop=True)
    d["best"] = (d.grade <= 3).astype(float)
    d["old"] = d.old.replace(0, 7).clip(upper=7)
    # a survey across a county border belongs to the county with most of it, so that it is held back whole
    many = d.groupby(["survey", "county"]).size().reset_index(name="k").sort_values(["survey", "k", "county"], ascending=[True, False, True])
    d["county"] = d.survey.map(many.drop_duplicates("survey").set_index("survey").county)
    return d


def tenths(names, seed: int = SEED, many: int = 10) -> dict:
    names = np.sort(names)
    return dict(zip(names, np.random.default_rng(seed).permutation(len(names)) % many))


def split(d: pd.DataFrame, held, gap: float, rows=None):
    """Row numbers held back, and the others further than ``gap`` from all of them. Only ``rows`` are used, if given."""
    rows = np.arange(len(d)) if rows is None else rows
    test, rest = rows[held[rows]], rows[~held[rows]]
    xy = d[["e", "n"]].to_numpy(float)
    near = cKDTree(xy[test]).query(xy[rest], distance_upper_bound=gap)[0]
    return test, rest[~np.isfinite(near)]


def folds(d: pd.DataFrame, kind: str):
    """(name, test, train). ``county``: every county in turn. ``survey``: tenths of the surveys, drawn at random."""
    groups, gap = (d.county, COUNTY_GAP) if kind == "county" else (d.survey.map(tenths(d.survey.unique())), SURVEY_GAP)
    for g in sorted(groups.unique()):
        yield g, *split(d, (groups == g).to_numpy(), gap)


def rates(t: pd.DataFrame, key: str | list[str], thin: float = THIN):
    """Share found best for each grade, or for each pair of grades with thin pairs pulled to the first grade's share."""
    keys = [key] if isinstance(key, str) else key
    t = t.assign(b=t.best * t.area)
    one = t.groupby(keys[0])[["b", "area"]].sum()
    first = (one.b / one.area).reindex(range(1, 8))
    if len(keys) == 1:
        return first.to_numpy()
    two = t.groupby(keys)[["b", "area"]].sum().reindex(pd.MultiIndex.from_product([range(1, 8)] * 2), fill_value=0)
    pull = np.repeat(first.to_numpy(), 7)
    return ((two.b + thin * pull) / (two.area + thin)).to_numpy().reshape(7, 7)


def look(rate, f: pd.DataFrame, key) -> np.ndarray:
    if isinstance(key, str):
        return rate[f[key].to_numpy() - 1]
    return rate[f[key[0]].to_numpy() - 1, f[key[1]].to_numpy() - 1]


def pieces(t: pd.DataFrame, base):
    """How much more best land each piece of a survey found than ``base`` said: its middle, that figure, its weight, and its survey."""
    cell = (t.e // PIECE).astype(np.int64) * 10_000 + t.n // PIECE
    code, names = pd.factorize(pd.MultiIndex.from_arrays([t.survey, cell]), sort=False)
    w, a = np.bincount(code), t.area.to_numpy()
    area = np.bincount(code, a)
    more = np.bincount(code, a * (t.best.to_numpy() - base)) / area
    return np.column_stack([np.bincount(code, t.e) / w, np.bincount(code, t.n) / w]), more, area / (area + HALF_SIZE), names.get_level_values(0)


def quick_nearby(xy, middle, more, weight, reach: float = REACH, pull: float = PULL) -> np.ndarray:
    """The same as ``nearby`` in the model, faster for many points. A test holds the two together."""
    cell, back = np.unique((xy // CELL).astype(np.int64), axis=0, return_inverse=True)
    at = cell * float(CELL) + CELL / 2
    pairs = cKDTree(at).sparse_distance_matrix(cKDTree(middle), 5 * reach, output_type="coo_matrix")
    w = weight[pairs.col] * np.exp(-pairs.data / reach)
    top, low = np.bincount(pairs.row, w * more[pairs.col], len(at)), np.bincount(pairs.row, w, len(at))
    return (top / (low + pull))[np.ravel(back)]


BOTH = ["says", "old"]


def chance(d: pd.DataFrame, test, train, key=BOTH, thin=THIN, reach: float | None = REACH, pull=PULL) -> np.ndarray:
    """The chance of 3a or better on each test square, from the training squares only."""
    t, p = d.iloc[train], d.iloc[test]
    if key is None:  # surveys only, no map
        one = np.average(t.best, weights=t.area)
        here, there = np.full(len(p), one), np.full(len(t), one)
    else:
        r = rates(t, key, thin)
        here, there = look(r, p, key), look(r, t, key)
    if reach:
        middle, more, weight, _ = pieces(t, there)
        here = here + quick_nearby(p[["e", "n"]].to_numpy(float), middle, more, weight, reach, pull)
    return np.clip(here, LOW, HIGH)


def misses(d: pd.DataFrame, p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Squared miss of each square, and whether the chance was on the right side of a half."""
    b = d.best.to_numpy()
    return (p - b) ** 2, ((p > 0.5) == (b > 0.5)).astype(float)


def scores(d: pd.DataFrame, p: np.ndarray) -> dict:
    """Brier score by area and with every survey counted once, and the share of land on the right side of the 3a line."""
    miss, right = misses(d, p)
    each = 1 / d.groupby("survey").e.transform("size").to_numpy()
    return {"brier": float(np.average(miss, weights=d.area)), "brier_survey": float(np.average(miss, weights=each)),
            "right": float(np.average(right, weights=d.area)), "right_survey": float(np.average(right, weights=each))}
