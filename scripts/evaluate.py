"""Test the chances on surveys that were held back from everything. Writes results/metrics.json and data/how_good.json.

    python scripts/evaluate.py --raw <folder>

Two tests. In the first a whole county is held back, with every survey within 5 km of it: a place where nobody has surveyed.
In the second a tenth of the surveys is held back, with everything within 500 m: a place with other surveys round about.
Whole sites are scored in the same two ways, with four counties at a time to keep it short. What a survey found is counted on all of its squares.
Three more ways of holding back show whether the gain stays: another draw of the tenths, tenths with a gap of 5 km, and blocks of 100 km.
"""

from __future__ import annotations

import argparse
import json
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

import methods as m
from counties import REGION
from farmland_grade.model import ALIKE, HALF, LITTLE, alike, outcome

ROOT = Path(__file__).resolve().parents[1]
WAYS = {"one_number": (None, None), "new_map_table": ("says", None), "old_map_table": ("old", None), "both_maps_table": (m.BOTH, None),
        "surveys_only": (None, m.REACH), "new_map_and_surveys": ("says", m.REACH), "old_map_and_surveys": ("old", m.REACH), "ours": (m.BOTH, m.REACH)}
SHORT = ("new_map_table", "both_maps_table", "ours")
OTHERS = ("another_draw", "gap_5_km", "blocks")
DRAWS = 1000
BANDS = [0, 1_000, 2_000, 5_000, 10_000, 20_000, 1e6]


def squares(job):
    raw, kind = job
    full = m.everything(raw)
    d = m.load(full)
    ways = SHORT if kind in OTHERS else tuple(WAYS)
    p = {k: np.full(len(d), np.nan) for k in ways}
    if kind not in OTHERS:
        p["believe_the_map"] = (d.says <= 3).to_numpy(float)
    gap = np.full(len(d), np.nan)
    xy = d[["e", "n"]].to_numpy(float)
    for g, test, train in m.folds(d, full, kind):
        gap[test] = m.cKDTree(xy[train]).query(xy[test])[0]
        for k in ways:
            p[k][test] = m.chance(d, test, train, WAYS[k][0], reach=WAYS[k][1])
    print("squares", kind, flush=True)
    return kind, p, gap


def sites(full: pd.DataFrame) -> pd.DataFrame:
    """Surveys with 1 hectare or more of land that both the survey and the map grade, counted on every square. Listed by ``code``."""
    g = full.assign(good=full.says <= 3).groupby("code")
    s = pd.DataFrame({"survey": g.survey.first(), "found": g.best.mean(), "ha": g.size() / 4, "county": g.county.first(), "map_says": g.good.mean()})
    return s[s.ha >= 1]


def whole(job):
    """Each held-back site against the surveys most like it. Their own expected shares come from an inner split, so nothing held back is used."""
    raw, kind, part, parts = job
    full = m.everything(raw)
    d, s = m.load(full), sites(full)
    if kind == "county":
        group, gap = d.county.map(m.tenths(d.county.unique(), many=12)), m.COUNTY_GAP
    else:
        group, gap = d.survey.map(m.tenths(d.survey.unique())), m.SURVEY_GAP
    out = []
    for g in sorted(group.unique())[part::parts]:
        test, train = m.split(d, full, (group == g).to_numpy(), gap)
        inner = d.survey.map(m.tenths(d.survey.iloc[train].unique(), many=4)).to_numpy()
        inside = [m.split(d, full, inner == i, m.SURVEY_GAP, train) for i in range(4)]
        known = s[s.index.isin(d.code.iloc[train].unique())]
        asked = [k for k in np.unique(d.code.iloc[test]) if k in s.index]
        sizes, found = known.ha.to_numpy(), known.found.to_numpy()
        for way in ("size_only", *SHORT):
            if way == "size_only":  # no map
                mean = pd.Series(0.5, index=s.index)
            else:
                key, reach = WAYS[way]
                mean = pd.concat([m.expected(d, full, a, b, key, reach) for a, b in [(test, train), *inside]])
            shares = mean[known.index].to_numpy()
            for many in ((75, ALIKE, 300) if way == "ours" else (ALIKE,)):
                for k in asked:
                    r = s.loc[k]
                    near = found[alike(mean[k], r.ha, shares, sizes, many)]
                    out.append({"way": way, "many": many, "survey": r.survey, "county": r.county, "ha": r.ha, "found": r.found, "map_says": r.map_says, "share": mean[k], **outcome(near), "twenty": float((near * r.ha >= 20).mean())})
        print("sites", kind, g, flush=True)
    return kind, pd.DataFrame(out)


def spread(group, a, b, weight, seed=m.SEED):
    """How much smaller ``b`` is than ``a``, as a share of ``a``, and the middle 95% when whole groups are drawn again."""
    code = pd.factorize(group, sort=True)[0]
    sa, sb = np.bincount(code, weight * a), np.bincount(code, weight * b)
    pick = np.random.default_rng(seed).integers(0, len(sa), (DRAWS, len(sa)))
    g = 1 - sb[pick].sum(1) / sa[pick].sum(1)
    return {"gain": round(float(1 - sb.sum() / sa.sum()), 4), "low": round(float(np.quantile(g, 0.025)), 4), "high": round(float(np.quantile(g, 0.975)), 4)}


def gains(d, p, group) -> dict:
    """How much lower the tool's error is than that of each table, by area and with every survey counted once."""
    ours = m.misses(d, p["ours"])[0]
    return {f"gain_over_{k}{end}": spread(group, m.misses(d, p[k])[0], ours, w) for k in ("new_map_table", "both_maps_table") for end, w in (("", d.area.to_numpy()), ("_each_survey_once", m.once(d)))}


def regions(d, p) -> dict:
    """What the surveys near by add to both maps, region by region. Surveys are drawn again for the range."""
    where, out = d.county.map(REGION).to_numpy(), {}
    both, ours, w, code = m.misses(d, p["both_maps_table"])[0], m.misses(d, p["ours"])[0], d.area.to_numpy(), d.code.to_numpy()
    for r in sorted(set(where)):
        i = where == r
        out[r] = {"surveys": len(np.unique(code[i])), "both_maps_table": float(np.average(both[i], weights=w[i])), "ours": float(np.average(ours[i], weights=w[i])), "gain": spread(code[i], both[i], ours[i], w[i])}
    return out


def part(d, p, use) -> dict:
    """The scores by area on some of the land."""
    w = d.area.to_numpy()[use]
    return {"surveys": int(d.code[use].nunique()), "km2": float(w.sum() / 400), **{k: float(np.average(m.misses(d, p[k])[0][use], weights=w)) for k in SHORT}}


def r4(x):
    return {k: r4(v) for k, v in x.items()} if isinstance(x, dict) else round(x, 4) if isinstance(x, float) else x


def by(d, p, key):
    miss, table, right = m.misses(d, p["ours"])[0], m.misses(d, p["new_map_table"])[0], m.misses(d, p["ours"])[1]
    both, out = m.misses(d, p["both_maps_table"])[0], {}
    for k, i in d.groupby(key, observed=True).indices.items():
        w = d.area.to_numpy()[i]
        out[str(k)] = {"surveys": int(d.survey.iloc[i].nunique()), "km2": round(float(w.sum() / 400), 1), "ours": float(np.average(miss[i], weights=w)), "new_map_table": float(np.average(table[i], weights=w)), "both_maps_table": float(np.average(both[i], weights=w)),
                       "right": float(np.average(right[i], weights=w)), "right_map_alone": float(np.average(((d.says.to_numpy() <= 3) == (d.best.to_numpy() > 0.5))[i], weights=w)),
                       "said": float(np.average(p["ours"][i], weights=w)), "found": float(np.average(d.best.to_numpy()[i], weights=w))}
    return r4(out)


def site_scores(s: pd.DataFrame, kind: str) -> dict:
    s = s.sort_values(["way", "many", "survey"], kind="stable").reset_index(drop=True)
    pick = lambda way, many=ALIKE: s[(s.way == way) & (s.many == many)].set_index("survey")  # noqa: E731
    out = {}
    for name, x in {"size_only": pick("size_only"), "new_map_table": pick("new_map_table"), "both_maps_table": pick("both_maps_table"), "ours": pick("ours"), "ours_75": pick("ours", 75), "ours_300": pick("ours", 300)}.items():
        big = x[x.ha >= 20]
        out[name] = {"half_brier": float(((x.half - (x.found >= HALF)) ** 2).mean()), "little_brier": float(((x.little - (x.found < LITTLE)) ** 2).mean()), "twenty_brier": float(((big.twenty - (big.found * big.ha >= 20)) ** 2).mean()),
                     "range_held": float(((x.found >= x.low) & (x.found <= x.high)).mean()), "range_width": float((x.high - x.low).mean()), "off_by": float((x.share - x.found).abs().mean())}
    x = pick("ours")
    out["believe_the_map"] = {"half_brier": float(((x.map_says >= HALF) != (x.found >= HALF)).mean()), "little_brier": float(((x.map_says < LITTLE) != (x.found < LITTLE)).mean()),
                              "twenty_brier": float(((x.map_says * x.ha >= 20) != (x.found * x.ha >= 20))[x.ha >= 20].mean()), "off_by": float((x.map_says - x.found).abs().mean())}
    group = x.county if kind == "county" else x.index
    for rival in ("new_map_table", "both_maps_table"):
        y = pick(rival).loc[x.index]
        out[f"half_gain_over_{rival}"] = spread(group, (y.half - (x.found >= HALF)) ** 2, (x.half - (x.found >= HALF)) ** 2, np.ones(len(x)))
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
    f = m.everything(raw)
    d = m.load(f)
    if ask.reuse:
        got, site = pd.read_pickle(kept)
    else:
        with Pool(2) as pool:
            a = pool.map_async(squares, [(raw, k) for k in ("county", "survey", *OTHERS)], chunksize=1)
            b = pool.map_async(whole, [(raw, k, i, 2) for k in ("county", "survey") for i in range(2)], chunksize=1)
            got, site = a.get(), b.get()
        pd.to_pickle((got, site), kept)
    lost = pd.read_parquet(raw / "work/samples.parquet", columns=["says"])
    out = {"surveyed": {"surveys": int(f.survey.nunique()), "km2": round(len(f) / 400), "years": [int(f.year[f.year < 2000].min()), int(f.year[f.year < 2000].max())], "best": float((f.grade <= 3).mean()),
                        "same_grade": float((f.grade == f.says).mean()), "same_side_of_3a": float(((f.grade <= 3) == (f.says <= 3)).mean()), "map_gives_no_grade": float((~lost.says.between(1, 6)).mean()),
                        "by_new_map": {str(k): {"surveys": int(x.survey.nunique()), "km2": round(len(x) / 400, 1), "best": float((x.grade <= 3).mean())} for k, x in f.groupby("says")},
                        "by_old_map": {str(k): {"surveys": int(x.survey.nunique()), "km2": round(len(x) / 400, 1), "best": float((x.grade <= 3).mean())} for k, x in f.groupby("old") if 1 <= k <= 5}},
           "squares": {}, "other_ways_of_holding_back": {}, "sites": {}}
    for kind, p, gap in got:
        assert all(np.isfinite(v).all() for v in p.values())
        if kind in OTHERS:
            group = m.holding(d, kind)[0]
            out["other_ways_of_holding_back"][kind] = {"groups": int(group.nunique()), "scores": {k: r4(m.scores(d, v)) for k, v in p.items()}, **gains(d, p, group if kind == "blocks" else d.survey)}
            continue
        name, group = ("counties_held_back", d.county) if kind == "county" else ("surveys_held_back", d.survey)
        table, ours, w = m.misses(d, p["new_map_table"])[0], m.misses(d, p["ours"])[0], d.area.to_numpy()
        county = by(d, p, "county")
        answers = m.look(m.tested(f), d, m.BOTH)
        fair = {k: v for k, v in county.items() if v["surveys"] >= 20}
        out["squares"][name] = {"scores": {k: r4(m.scores(d, v)) for k, v in p.items()}, **gains(d, p, group), "gain_over_old_map_and_surveys": spread(group, m.misses(d, p["old_map_and_surveys"])[0], ours, w),
                                "gain_of_new_over_old_map_table": spread(group, m.misses(d, p["old_map_table"])[0], table, w), "by_region": regions(d, p),
                                "calibration": by(d, p, pd.cut(p["ours"], np.linspace(0, 1, 11), labels=False)), "by_distance_km": by(d, p, pd.cut(gap, BANDS, labels=["0-1", "1-2", "2-5", "5-10", "10-20", "20+"])),
                                "where_the_tool_answers": part(d, p, answers), "grade_4_or_5": part(d, p, answers & (d.says >= 5).to_numpy()),
                                "by_new_map_grade": by(d, p, "says"), "by_county": county, "counties_20_surveys": len(fair), "counties_where_table_is_as_good": sorted(k for k, v in fair.items() if v["ours"] >= v["new_map_table"]),
                                "counties_where_both_maps_table_is_as_good": sorted(k for k, v in fair.items() if v["ours"] >= v["both_maps_table"])}
    for kind, name in (("county", "counties_held_back"), ("survey", "surveys_held_back")):
        out["sites"][name] = site_scores(pd.concat([x for k, x in site if k == kind]), kind)
    out = r4(out)
    (ROOT / "results/metrics.json").write_text(json.dumps(out, indent=1) + "\n")
    keep = {k: {"scores": v["scores"], "by_distance_km": v["by_distance_km"], "by_county": v["by_county"], "by_new_map_grade": v["by_new_map_grade"]} for k, v in out["squares"].items()}
    (ROOT / "data/how_good.json").write_text(json.dumps({"squares": keep, "sites": out["sites"]}, separators=(",", ":")) + "\n")
    for k, v in {**out["squares"], **out["other_ways_of_holding_back"]}.items():
        print("\n" + k, {a: (b["brier"], b["brier_survey"]) for a, b in v["scores"].items()})
        for g in v:
            if g.startswith("gain"):
                print("  ", g, v[g])
    for k, v in out["squares"].items():
        s = out["sites"][k]
        print("\n" + k, "both maps as good in", v["counties_where_both_maps_table_is_as_good"], "new map as good in", v["counties_where_table_is_as_good"])
        print("  where it answers", v["where_the_tool_answers"], "grade 4 or 5", v["grade_4_or_5"])
        print("  regions",{r: (x["surveys"], x["gain"]) for r, x in v["by_region"].items()})
        print("  whole sites, half or more:", {a: s[a]["half_brier"] for a in ("believe_the_map", "size_only", "new_map_table", "both_maps_table", "ours")}, "range held", s["ours"]["range_held"])
        print("  ", s["half_gain_over_new_map_table"], s["half_gain_over_both_maps_table"], s["map_says_none"], s["map_says_all"], "sites", s["sites"])


if __name__ == "__main__":
    main()
