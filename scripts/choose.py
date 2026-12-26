"""Choose the three settings on half of the counties and score them on the other half. Writes results/choice.json.

    python scripts/choose.py --raw <folder>

The first trials looked at all counties, and the pull of the table was lowered after a review had looked at poor land. So this is run to
see what an honest choice would have given: 40 random halves, the best settings on one half, their score on the other. It also shows what
the pull of the table does to the score, on all land and on land that the new map calls grade 4 or 5.
"""

from __future__ import annotations

import argparse
import json
from itertools import product
from multiprocessing import Pool
from pathlib import Path

import numpy as np

import methods as m

TRY = list(product((20, 100, 500, 2_000, 8_000), (3_000, 6_000, 12_000), (0.3, 1.0)))
"""Thin, reach, pull."""
ROOT = Path(__file__).resolve().parents[1]


def run(job):
    raw, kind = job
    full = m.everything(raw)
    d = m.load(full)
    out = np.zeros((len(TRY) + 1, len(d)))
    for g, test, train in m.folds(d, full, kind):
        t, p = d.iloc[train], d.iloc[test]
        out[-1, test] = m.chance(d, test, train, "says", reach=None)
        xy, near = p[["e", "n"]].to_numpy(float), {}
        for thin in sorted({x[0] for x in TRY}):
            r = m.rates(t, m.BOTH, thin)
            here = m.look(r, p, m.BOTH)
            middle, more, weight, _ = m.pieces(t, m.look(r, t, m.BOTH))
            for i, (a, reach, pull) in enumerate(TRY):
                if a == thin:
                    if reach not in near:
                        near[reach] = m.reached(xy, middle, weight, reach)
                    out[i, test] = np.clip(here + m.moved(near[reach], more, pull), m.LOW, m.HIGH)
    names = sorted(d.county.unique())
    code = d.county.map({c: i for i, c in enumerate(names)}).to_numpy()
    area, poor = d.area.to_numpy(), (d.says >= 5).to_numpy()
    print(kind, "done", flush=True)
    miss = np.array([m.misses(d, p)[0] for p in out])
    return np.array([np.bincount(code, area * x) for x in miss]), np.bincount(code, area), (miss[:, poor] * area[poor]).sum(1) / area[poor].sum()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--raw", required=True, type=Path)
    raw = parser.parse_args().raw
    with Pool(2) as pool:
        got = pool.map(run, [(raw, "county"), (raw, "survey")], chunksize=1)
    both = [sums.sum(1) / area.sum() for sums, area, _ in got]
    for i, s in enumerate(TRY):
        print(s, "counties held back", round(both[0][i], 4), "surveys held back", round(both[1][i], 4))
    rng, n = np.random.default_rng(m.SEED), got[0][0].shape[1]
    picks, honest, used = [], [], TRY.index((m.THIN, m.REACH, m.PULL))
    for _ in range(40):
        half = np.isin(np.arange(n), rng.permutation(n)[: n // 2])
        on = lambda h: sum(s[:-1][:, h].sum(1) / a[h].sum() for s, a, _ in got) / 2  # noqa: E731
        best = int(np.argmin(on(half)))
        picks.append(best)
        off = [(s[best, ~half].sum() / a[~half].sum(), s[used, ~half].sum() / a[~half].sum(), s[-1, ~half].sum() / a[~half].sum()) for s, a, _ in got]
        honest.append(off)
    h = np.array(honest).mean(0)
    many = np.bincount(picks, minlength=len(TRY))
    pulls = {str(x[0]): {k: {"all_land": round(float(b[i]), 4), "grade_4_or_5": round(float(g[2][i]), 4)} for k, b, g in zip(("counties", "surveys"), both, got)} for i, x in enumerate(TRY) if x[1:] == (m.REACH, m.PULL)}
    out = {"settings_tried": len(TRY), "used": dict(zip(("thin", "reach_m", "pull"), TRY[used])),
           "range_over_settings": {k: [round(float(b[:-1].min()), 4), round(float(b[:-1].max()), 4)] for k, b in zip(("counties", "surveys"), both)},
           "halves": 40, "times_picked": {str(TRY[i]): int(many[i]) for i in np.argsort(-many, kind="stable") if many[i]},
           "on_the_other_half": {k: dict(zip(("picked", "used", "new_map_table"), np.round(v, 4).tolist())) for k, v in zip(("counties", "surveys"), h)},
           "by_pull_of_the_table": pulls}
    (ROOT / "results/choice.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
