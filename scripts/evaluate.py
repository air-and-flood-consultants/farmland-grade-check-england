"""Test the chances on surveys that were held back from everything. Writes results/metrics.json and data/how_good.json.

    python scripts/evaluate.py --raw <folder>

Two tests. In the first a whole county is held back, with every survey within 5 km of it: a place where nobody has surveyed.
In the second a tenth of the surveys is held back, with everything within 500 m: a place with other surveys round about.
Whole sites are scored in the same two ways, with four counties at a time to keep it short.
"""

from __future__ import annotations

import argparse
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

import methods as m
from farmland_grade.model import ALIKE, HALF, LITTLE, alike, outcome

ROOT = Path(__file__).resolve().parents[1]
WAYS = {"one_number": (None, None), "new_map_table": ("says", None), "old_map_table": ("old", None), "both_maps_table": (m.BOTH, None),
        "surveys_only": (None, m.REACH), "new_map_and_surveys": ("says", m.REACH), "old_map_and_surveys": ("old", m.REACH), "ours": (m.BOTH, m.REACH)}
DRAWS = 1000
BANDS = [0, 1_000, 2_000, 5_000, 10_000, 20_000, 1e6]


def squares(job):
    raw, kind = job
    d = m.load(raw)
    p = {k: np.full(len(d), np.nan) for k in WAYS}
    p["believe_the_map"] = (d.says <= 3).to_numpy(float)
    gap = np.full(len(d), np.nan)
    xy = d[["e", "n"]].to_numpy(float)
    for g, test, train in m.folds(d, kind):
        gap[test] = m.cKDTree(xy[train]).query(xy[test])[0]
        for k, (key, reach) in WAYS.items():
            p[k][test] = m.chance(d, test, train, key, reach=reach)
    print("squares", kind, flush=True)
    return kind, p, gap


def sites(d: pd.DataFrame) -> pd.DataFrame:
    """Surveys with 1 hectare or more of land that both the survey and the map grade."""
    g = d.groupby("survey")
    s = pd.DataFrame({"found": g.best.mean(), "ha": g.squares.first() / 4, "county": g.county.first(), "map_says": g.says.agg(lambda x: (x <= 3).mean())})
    return s[s.ha >= 1]


def whole(job):
    """Each held-back site against the surveys most like it. Their own expected shares come from an inner split, so nothing held back is used."""
    raw, kind, part, parts = job
    d = m.load(raw)
    s = sites(d)
    if kind == "county":
        group, gap = d.county.map(m.tenths(d.county.unique(), many=12)), m.COUNTY_GAP
    else:
        group, gap = d.survey.map(m.tenths(d.survey.unique())), m.SURVEY_GAP
    out = []
    for g in sorted(group.unique())[part::parts]:
        test, train = m.split(d, (group == g).to_numpy(), gap)
        inner = d.survey.map(m.tenths(d.survey.iloc[train].unique(), many=4)).to_numpy()
        for way in ("new_map_table", "ours"):
            key, reach = WAYS[way]
            p = np.full(len(d), np.nan)
            p[test] = m.chance(d, test, train, key, reach=reach)
            for i in range(4):
                a, b = m.split(d, inner == i, m.SURVEY_GAP, train)
                p[a] = m.chance(d, a, b, key, reach=reach)
            mean = pd.Series(p).groupby(d.survey).mean()
            known = s[s.index.isin(d.survey.iloc[train].unique())]
            shares, sizes, found = mean[known.index].to_numpy(), known.ha.to_numpy(), known.found.to_numpy()
            for many in ((75, ALIKE, 300) if way == "ours" else (ALIKE,)):
                for k in np.unique(d.survey.iloc[test]):
                    if k in s.index:
                        r = s.loc[k]
                        near = found[alike(mean[k], r.ha, shares, sizes, many)]
                        out.append({"way": way, "many": many, "survey": k, "county": r.county, "ha": r.ha, "found": r.found, "map_says": r.map_says, "share": mean[k], **outcome(near), "twenty": float((near * r.ha >= 20).mean())})
            if way == "ours":
                for k in np.unique(d.survey.iloc[test]):
                    if k in s.index:  # size alone, no map
                        r = s.loc[k]
                        near = found[alike(0.5, r.ha, np.full(len(known), 0.5), sizes)]
                        out.append({"way": "size_only", "many": ALIKE, "survey": k, "county": r.county, "ha": r.ha, "found": r.found, "map_says": r.map_says, "share": 0.5, **outcome(near), "twenty": float((near * r.ha >= 20).mean())})
        print("sites", kind, g, flush=True)
    return kind, pd.DataFrame(out)


def spread(group, a, b, weight, seed=m.SEED):
    """How much smaller ``b`` is than ``a``, as a share of ``a``, and the middle 95% when whole groups are drawn again."""
    code = pd.factorize(group, sort=True)[0]
    sa, sb = np.bincount(code, weight * a), np.bincount(code, weight * b)
    pick = np.random.default_rng(seed).integers(0, len(sa), (DRAWS, len(sa)))
    g = 1 - sb[pick].sum(1) / sa[pick].sum(1)
    return {"gain": round(float(1 - sb.sum() / sa.sum()), 4), "low": round(float(np.quantile(g, 0.025)), 4), "high": round(float(np.quantile(g, 0.975)), 4)}


def r4(x):
    return {k: r4(v) for k, v in x.items()} if isinstance(x, dict) else round(x, 4) if isinstance(x, float) else x


def by(d, p, key):
    miss, table, right = m.misses(d, p["ours"])[0], m.misses(d, p["new_map_table"])[0], m.misses(d, p["ours"])[1]
    out = {}
    for k, i in d.groupby(key, observed=True).indices.items():
        w = d.area.to_numpy()[i]
        out[str(k)] = {"surveys": int(d.survey.iloc[i].nunique()), "km2": round(float(w.sum() / 400), 1), "ours": float(np.average(miss[i], weights=w)), "new_map_table": float(np.average(table[i], weights=w)), "right": float(np.average(right[i], weights=w)),
                       "said": float(np.average(p["ours"][i], weights=w)), "found": float(np.average(d.best.to_numpy()[i], weights=w))}
    return r4(out)


def site_scores(s: pd.DataFrame, kind: str) -> dict:
    s = s.sort_values(["way", "many", "survey"], kind="stable").reset_index(drop=True)
    pick = lambda way, many=ALIKE: s[(s.way == way) & (s.many == many)].set_index("survey")  # noqa: E731
    out = {}
    for name, x in {"size_only": pick("size_only"), "new_map_table": pick("new_map_table"), "ours": pick("ours"), "ours_75": pick("ours", 75), "ours_300": pick("ours", 300)}.items():
        big = x[x.ha >= 20]
        out[name] = {"half_brier": float(((x.half - (x.found >= HALF)) ** 2).mean()), "little_brier": float(((x.little - (x.found < LITTLE)) ** 2).mean()), "twenty_brier": float(((big.twenty - (big.found * big.ha >= 20)) ** 2).mean()),
                     "range_held": float(((x.found >= x.low) & (x.found <= x.high)).mean()), "range_width": float((x.high - x.low).mean()), "off_by": float((x.share - x.found).abs().mean())}
    x = pick("ours")
    out["believe_the_map"] = {"half_brier": float(((x.map_says >= HALF) != (x.found >= HALF)).mean()), "little_brier": float(((x.map_says < LITTLE) != (x.found < LITTLE)).mean()),
                              "twenty_brier": float(((x.map_says * x.ha >= 20) != (x.found * x.ha >= 20))[x.ha >= 20].mean()), "off_by": float((x.map_says - x.found).abs().mean())}
    y = pick("new_map_table").loc[x.index]
    group = x.county if kind == "county" else x.index
    one = np.ones(len(x))
    out["half_gain_over_new_map_table"] = spread(group, (y.half - (x.found >= HALF)) ** 2, (x.half - (x.found >= HALF)) ** 2, one)
    out["sites"], out["sites_20_ha"] = len(x), int((x.ha >= 20).sum())
    cal = {}
    for what, said, true in (("half", x.half, x.found >= HALF), ("little", x.little, x.found < LITTLE), ("twenty", x.twenty[x.ha >= 20], (x.found * x.ha >= 20)[x.ha >= 20])):
        b = pd.cut(said, [-1, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1], labels=False)
        cal[what] = [{"sites": int((b == i).sum()), "said": float(said[b == i].mean()), "found": float(true[b == i].mean())} for i in range(10) if (b == i).sum() >= 20]
    out["held_by_size"] = {k: float(((x.found >= x.low) & (x.found <= x.high))[(x.ha >= lo) & (x.ha < hi)].mean()) for k, lo, hi in (("1 to 5 ha", 1, 5), ("5 to 20 ha", 5, 20), ("20 to 100 ha", 20, 100), ("100 ha or more", 100, 1e9))}
    out["calibration"] = {k: [r4(c) for c in v] for k, v in cal.items()}
    # what the maps alone suggest: sites the new map calls all below 3a, and all 3a or better
    none, every = x[x.map_says == 0], x[x.map_says == 1]
    out["map_says_none"] = {"sites": len(none), "found_little": float((none.found < LITTLE).mean()), "found_half": float((none.found >= HALF).mean())}
    out["map_says_all"] = {"sites": len(every), "found_little": float((every.found < LITTLE).mean()), "found_half": float((every.found >= HALF).mean())}
    return r4(out)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True, type=Path)
    parser.add_argument("--reuse", action="store_true", help="only work out the scores again, from the held-back chances of the last run")
    ask = parser.parse_args()
    raw, kept = ask.raw, ask.raw / "work/held_back.pickle"
    d = m.load(raw)
    if ask.reuse:
        got, site = pd.read_pickle(kept)
    else:
        with Pool(2) as pool:
            a = pool.map_async(squares, [(raw, "county"), (raw, "survey")], chunksize=1)
            b = pool.map_async(whole, [(raw, k, i, 2) for k in ("county", "survey") for i in range(2)], chunksize=1)
            got, site = a.get(), b.get()
        pd.to_pickle((got, site), kept)
    full = pd.read_parquet(raw / "work/samples.parquet")
    f = full[full.says.between(1, 6) & (full.county != "")]
    out = {"surveyed": {"surveys": int(f.survey.nunique()), "km2": round(len(f) / 400), "years": [int(f.year[f.year < 2000].min()), int(f.year[f.year < 2000].max())], "best": float((f.grade <= 3).mean()),
                        "same_grade": float((f.grade == f.says).mean()), "same_side_of_3a": float(((f.grade <= 3) == (f.says <= 3)).mean()), "map_gives_no_grade": float((~full.says.between(1, 6)).mean()),
                        "by_new_map": {str(k): {"surveys": int(x.survey.nunique()), "km2": round(len(x) / 400, 1), "best": float((x.grade <= 3).mean())} for k, x in f.groupby("says")},
                        "by_old_map": {str(k): {"surveys": int(x.survey.nunique()), "km2": round(len(x) / 400, 1), "best": float((x.grade <= 3).mean())} for k, x in f.groupby("old") if 1 <= k <= 5}},
           "squares": {}, "sites": {}}
    for kind, p, gap in got:
        assert all(np.isfinite(v).all() for v in p.values())
        name, group = ("counties_held_back", d.county) if kind == "county" else ("surveys_held_back", d.survey)
        table = m.misses(d, p["new_map_table"])[0]
        ours = m.misses(d, p["ours"])[0]
        w = d.area.to_numpy()
        county = by(d, p, "county")
        fair = {k: v for k, v in county.items() if v["surveys"] >= 20}
        out["squares"][name] = {"scores": {k: r4(m.scores(d, v)) for k, v in p.items()}, "gain_over_new_map_table": spread(group, table, ours, w), "gain_over_old_map_and_surveys": spread(group, m.misses(d, p["old_map_and_surveys"])[0], ours, w),
                                "gain_over_both_maps_table": spread(group, m.misses(d, p["both_maps_table"])[0], ours, w), "gain_of_new_over_old_map_table": spread(group, m.misses(d, p["old_map_table"])[0], table, w),
                                "calibration": by(d, p, pd.cut(p["ours"], np.linspace(0, 1, 11), labels=False)), "by_distance_km": by(d, p, pd.cut(gap, BANDS, labels=["0-1", "1-2", "2-5", "5-10", "10-20", "20+"])),
                                "by_new_map_grade": by(d, p, "says"), "by_county": county, "counties_20_surveys": len(fair), "counties_where_table_is_as_good": sorted(k for k, v in fair.items() if v["ours"] >= v["new_map_table"])}
    for kind, name in (("county", "counties_held_back"), ("survey", "surveys_held_back")):
        out["sites"][name] = site_scores(pd.concat([x for k, x in site if k == kind]), kind)
    out = r4(out)
    (ROOT / "results/metrics.json").write_text(json.dumps(out, indent=1) + "\n")
    keep = {k: {"scores": v["scores"], "by_distance_km": v["by_distance_km"], "by_county": v["by_county"], "by_new_map_grade": v["by_new_map_grade"]} for k, v in out["squares"].items()}
    (ROOT / "data/how_good.json").write_text(json.dumps({"squares": keep, "sites": out["sites"]}, separators=(",", ":")) + "\n")
    short = {k: v for k, v in out["squares"].items()}
    for k, v in short.items():
        print(k)
        for a in ("scores", "gain_over_new_map_table", "gain_over_old_map_and_surveys", "gain_over_both_maps_table", "gain_of_new_over_old_map_table", "by_distance_km", "by_new_map_grade", "counties_20_surveys", "counties_where_table_is_as_good"):
            print(" ", a, json.dumps(v[a]))
    print(json.dumps(out["surveyed"], indent=0))
    print(json.dumps(out["sites"], indent=0))


if __name__ == "__main__":
    main()
