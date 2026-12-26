"""Does machine learning do better than the plain sums? Writes results/trees.json. The tool does not use it.

    python scripts/try_trees.py --raw <folder>

Boosted trees get both grades, the grades on three rings round about (150 m, 500 m and 1.5 km) and, in one version, the position in England.
Counties are held back four at a time and surveys a tenth at a time, as in evaluate.py.
"""

from __future__ import annotations

import argparse
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier

import methods as m
from build_grid import COLS, ROWS, SOUTH, WEST

ROOT = Path(__file__).resolve().parents[1]


def features(raw: Path, d) -> np.ndarray:
    row, col = ((d.n - SOUTH) // 50).to_numpy(), ((d.e - WEST) // 50).to_numpy()
    out = [d.says, d.old]
    for name in ("predictive", "provisional"):
        grid = np.load(raw / f"work/{name}.npy", mmap_mode="r")
        for r in (3, 10, 30):
            turn = np.arange(12) * np.pi / 6
            g = np.array([grid[np.clip(row + round(r * np.sin(t)), 0, ROWS - 1), np.clip(col + round(r * np.cos(t)), 0, COLS - 1)] for t in turn], float)
            farm = (g >= 1) & (g <= 6)
            many = np.maximum(farm.sum(0), 1)
            out += [((g <= 3) & farm).sum(0) / many, farm.mean(0), np.where(farm, g, 0).sum(0) / many]
    return np.column_stack([*out, d.e, d.n])


def run(job):
    raw, kind = job
    full = m.everything(raw)
    d = m.load(full)
    x, best, area = features(raw, d), d.best.to_numpy(), d.area.to_numpy()
    few = np.random.default_rng(m.SEED).random(len(d)) < 0.35
    p = {k: np.full(len(d), np.nan) for k in ("ours", "trees", "trees_with_position", "trees_and_surveys")}
    group, gap = (d.county.map(m.tenths(d.county.unique(), many=12)), m.COUNTY_GAP) if kind == "county" else (d.survey.map(m.tenths(d.survey.unique())), m.SURVEY_GAP)
    for g in sorted(group.unique()):
        test, train = m.split(d, full, (group == g).to_numpy(), gap)
        p["ours"][test] = m.chance(d, test, train)
        fit = train[few[train]]
        for name, use in (("trees", x[:, :-2]), ("trees_with_position", x)):
            k = HistGradientBoostingClassifier(max_iter=120, learning_rate=0.05, max_leaf_nodes=12, min_samples_leaf=2000, l2_regularization=10, random_state=0)
            k.fit(use[fit], best[fit], sample_weight=area[fit])
            p[name][test] = k.predict_proba(use[test])[:, 1]
            if name == "trees":
                middle, more, weight, _ = m.pieces(d.iloc[train], k.predict_proba(use[train])[:, 1])
                p["trees_and_surveys"][test] = np.clip(p[name][test] + m.quick_nearby(d[["e", "n"]].to_numpy(float)[test], middle, more, weight), m.LOW, m.HIGH)
        print(kind, g, flush=True)
    return {k: {a: round(b, 4) for a, b in m.scores(d, v).items()} for k, v in p.items()}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True, type=Path)
    raw = parser.parse_args().raw
    with Pool(2) as pool:
        a, b = pool.map(run, [(raw, "county"), (raw, "survey")], chunksize=1)
    out = {"counties_held_back": a, "surveys_held_back": b}
    (ROOT / "results/trees.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
