"""The ways of turning the maps into a chance, and the ways of holding surveys back. Used by choose.py, try_trees.py, evaluate.py and build_data.py.

What a survey found is always counted on all of its squares (``everything``). The sample (``load``) is only for fitting the sums and for the
square by square score.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial import cKDTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from farmland_grade.model import CELL, FEWEST, HIGH, LEAST, LOW, PULL, REACH, THIN  # noqa: E402

SEED = 1988
MOST = 100
"""Squares of one survey used to fit the sums, drawn at random. Each stands for the squares left out, so areas still add up."""

COUNTY_GAP, SURVEY_GAP = 5_000, 500
"""Metres. Surveys closer than this to the held-back ones are left out of the sums too."""

PIECE = 2_000
"""Long surveys, such as those for a road, are cut into 2 km squares, so that each part counts where it lies."""

HALF_SIZE = 40
"""A piece of 40 squares (10 ha) counts half as much as a very large one."""


def everything(raw: Path) -> pd.DataFrame:
    """Every square that both the surveys and the new map grade. ``code`` numbers the surveys in the order of their names."""
    d = pd.read_parquet(raw / "work/samples.parquet")
    d = d[d.says.between(1, 6) & (d.county != "")].sort_values(["survey", "e", "n"], kind="stable").reset_index(drop=True)
    d["code"] = pd.factorize(d.survey, sort=True)[0]
    d["best"] = (d.grade <= 3).astype(float)
    d["old"] = d.old.replace(0, 7).clip(upper=7)
    # a survey across a county border belongs to the county with most of it, so that it is held back whole
    many = d.groupby(["survey", "county"]).size().reset_index(name="k").sort_values(["survey", "k", "county"], ascending=[True, False, True])
    d["county"] = d.survey.map(many.drop_duplicates("survey").set_index("survey").county)
    return d


def load(full: pd.DataFrame) -> pd.DataFrame:
    """At most 100 squares from each survey. For fitting and the square by square score, never for what a survey found."""
    d = full.copy()
    size = d.groupby("code").e.transform("size")
    d["draw"] = np.random.default_rng(SEED).random(len(d))
    d["place"] = d.groupby("code").draw.rank(method="first")
    d["area"] = size / np.minimum(size, MOST)
    return d[d.place <= MOST].drop(columns=["draw", "place"]).reset_index(drop=True)


def tenths(names, seed: int = SEED, many: int = 10) -> dict:
    names = np.sort(names)
    return dict(zip(names, np.random.default_rng(seed).permutation(len(names)) % many))


def split(d: pd.DataFrame, full: pd.DataFrame, held, gap: float, rows=None):
    """Row numbers held back, and the others further than ``gap`` from every square of the held-back surveys. Only ``rows`` are used, if given."""
    rows = np.arange(len(d)) if rows is None else rows
    test, rest = rows[held[rows]], rows[~held[rows]]
    back = np.isin(full.code.to_numpy(), np.unique(d.code.to_numpy()[test]))
    near = cKDTree(full.loc[back, ["e", "n"]].to_numpy(float)).query(d[["e", "n"]].to_numpy(float)[rest], distance_upper_bound=gap)[0]
    return test, rest[~np.isfinite(near)]


def holding(d: pd.DataFrame, kind: str):
    """Which group each row belongs to, and the gap. The last three are other ways of holding back, to see whether the gain stays."""
    if kind == "county":
        return d.county, COUNTY_GAP
    if kind == "blocks":  # squares of 100 km, each survey whole, by its middle
        middle = d.groupby("code")[["e", "n"]].transform("mean") // 100_000
        return (middle.e * 100 + middle.n).astype(int), COUNTY_GAP
    seed, gap = {"survey": (SEED, SURVEY_GAP), "another_draw": (7, SURVEY_GAP), "gap_5_km": (2024, COUNTY_GAP)}[kind]
    return d.survey.map(tenths(d.survey.unique(), seed)), gap


def folds(d: pd.DataFrame, full: pd.DataFrame, kind: str):
    """(name, test, train). ``county``: every county in turn. ``survey``: tenths of the surveys, drawn at random. See ``holding`` for the others."""
    groups, gap = holding(d, kind)
    for g in sorted(groups.unique()):
        yield g, *split(d, full, (groups == g).to_numpy(), gap)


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


def tested(full: pd.DataFrame) -> np.ndarray:
    """Which pairs of grades were surveyed enough, new map by old map. The tool gives no chance for the others."""
    many = full.groupby(["says", "old"]).code.agg(["nunique", "size"]).reindex(pd.MultiIndex.from_product([range(1, 8)] * 2), fill_value=0)
    return ((many["nunique"] >= FEWEST) & (many["size"] >= 400 * LEAST)).to_numpy().reshape(7, 7)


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


def reached(xy, middle, weight, reach: float = REACH):
    """The slow part of ``quick_nearby``: which pieces count at which 500 m square, and how much. It does not depend on what the pieces found."""
    cell, back = np.unique((xy // CELL).astype(np.int64), axis=0, return_inverse=True)
    at = cell * float(CELL) + CELL / 2
    pairs = cKDTree(at).sparse_distance_matrix(cKDTree(middle), 5 * reach, output_type="coo_matrix")
    w = weight[pairs.col] * np.exp(-pairs.data / reach)
    return pairs.row, pairs.col, w, np.bincount(pairs.row, w, len(at)), np.ravel(back)


def moved(found, more, pull: float = PULL) -> np.ndarray:
    row, col, w, low, back = found
    return (np.bincount(row, w * more[col], len(low)) / (low + pull))[back]


def quick_nearby(xy, middle, more, weight, reach: float = REACH, pull: float = PULL) -> np.ndarray:
    """The same as ``nearby`` in the model, faster for many points. A test holds the two together."""
    return moved(reached(xy, middle, weight, reach), more, pull)


BOTH = ["says", "old"]


def chance(d: pd.DataFrame, test, train, key=BOTH, thin=THIN, reach: float | None = REACH, pull=PULL) -> np.ndarray:
    """The chance of 3a or better on each test square, from the training squares only."""
    return chance_at(d.iloc[test], d.iloc[train], key, thin, reach, pull)


def chance_at(p: pd.DataFrame, t: pd.DataFrame, key=BOTH, thin=THIN, reach: float | None = REACH, pull=PULL) -> np.ndarray:
    """The same for any squares ``p``, from the squares ``t``."""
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


def expected(d: pd.DataFrame, full: pd.DataFrame, test, train, key=BOTH, reach: float | None = REACH) -> pd.Series:
    """The expected share of each held-back survey, over all of its squares, by ``code``."""
    ask = full[np.isin(full.code.to_numpy(), np.unique(d.code.to_numpy()[test]))]
    return pd.Series(chance_at(ask, d.iloc[train], key, reach=reach)).groupby(ask.code.to_numpy()).mean()


def misses(d: pd.DataFrame, p: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Squared miss of each square, and whether the chance was on the right side of a half."""
    b = d.best.to_numpy()
    return (p - b) ** 2, ((p > 0.5) == (b > 0.5)).astype(float)


def once(d: pd.DataFrame) -> np.ndarray:
    """Weights that count every survey the same, whatever its size."""
    return 1 / d.groupby("code").e.transform("size").to_numpy()


def scores(d: pd.DataFrame, p: np.ndarray) -> dict:
    """Brier score by area and with every survey counted once, and the share of land on the right side of the 3a line."""
    miss, right = misses(d, p)
    each = once(d)
    return {"brier": float(np.average(miss, weights=d.area)), "brier_survey": float(np.average(miss, weights=each)),
            "right": float(np.average(right, weights=d.area)), "right_survey": float(np.average(right, weights=each))}
