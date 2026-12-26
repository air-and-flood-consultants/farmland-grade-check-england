"""Make the small tables the tool needs, from the files the other scripts left in <folder>.

    python scripts/build_data.py --raw <folder>

data/maps.npz        both grade maps and the county of each 50 m square, in tiles of 100 km
data/surveyed.npz    which squares lie in a detailed survey, which one, and the grade it found
data/surveys.csv.gz  the surveys: year, report, size, share found 3a or better, and the share expected when it was held back
data/pieces.npz      how much more best land each part of a survey found than the model's table says
data/rates.json      the model's table, and how far English farmland is from a survey
data/both_maps.csv   where the two maps say a pair of grades, what share surveys found to be 3a or better
data/by_county.csv   where the new map says a grade, what share surveys found to be 3a or better, by county
data/km.npz          the chance for the farmland in each 1 km square, for the page
data/postcodes.npz   every postcode in use in England, to the nearest 100 m
"""

from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.csv as pc

import methods as m
from build_grid import COLS, ROWS, SIDE, SOUTH, WEST, burn
from build_samples import GRADES, county_grid, old_map, surveys

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
TILE = 2_000
NAMES = {1: "1", 2: "2", 3: "3a", 4: "3b", 5: "4", 6: "5"}
FEWEST = m.FEWEST
NO_CHANCE = 255
"""In data/km.npz: most of the farmland in this square is graded like land that was hardly surveyed (see ``tested`` in methods.py)."""


def maps(raw: Path) -> None:
    """Tiles start at easting and northing 0, so that a tile's name is its corner in units of 100 km."""
    new, old = np.load(raw / "work/predictive.npy", mmap_mode="r"), old_map(raw)
    _, county = county_grid(raw)
    out, top, left = {}, SOUTH // SIDE, WEST // SIDE
    for i in range((SOUTH + ROWS * SIDE) // (TILE * SIDE) + 1):
        for j in range((WEST + COLS * SIDE) // (TILE * SIDE) + 1):
            r0, c0 = max(i * TILE, top), max(j * TILE, left)
            r1, c1 = min((i + 1) * TILE, top + ROWS), min((j + 1) * TILE, left + COLS)
            if r1 <= r0 or c1 <= c0:
                continue
            for name, grid in (("new", new), ("old", old), ("county", county)):
                part = np.asarray(grid[r0 - top:r1 - top, c0 - left:c1 - left])
                if part.any():
                    full = np.zeros((TILE, TILE), np.uint8)
                    full[r0 - i * TILE:r1 - i * TILE, c0 - j * TILE:c1 - j * TILE] = part
                    out[f"{name}_{j}_{i}"] = full
    np.savez_compressed(DATA / "maps.npz", **out)
    print(f"maps.npz {(DATA / 'maps.npz').stat().st_size / 1e6:.1f} MB, {len(out)} tiles", flush=True)


def surveyed(raw: Path, full: pd.DataFrame) -> None:
    """Everything a survey looked at, land that is not farmland (7) too. Land marked 'not surveyed' is left out.

    ``found`` and ``hectares`` count every square that the new map grades too, which is what the chance is about. ``found_all`` and
    ``hectares_all`` count all the farmland of the survey. ``expected`` is worked out with the survey held back.
    """
    s = surveys(raw)
    names = sorted(s.survey.unique())
    number = {k: i for i, k in enumerate(names)}
    grade, which = burn(zip(s.geometry, s.grade)), burn(zip(s.geometry, s.survey.map(number)), "uint16")
    row, col = np.nonzero((grade > 0) & (grade <= 7))
    at = (row + SOUTH // SIDE).astype(np.int64) * 14_000 + col + WEST // SIDE
    np.savez_compressed(DATA / "surveyed.npz", step=np.diff(at, prepend=0).astype(np.uint32), survey=which[row, col], grade=grade[row, col])
    link = s.drop_duplicates("survey").set_index("survey")
    year = link.year.where(link.year.between(1988, 1999))
    shares = full.groupby("survey").agg(expected=("p", "first"), found=("best", "mean"), hectares=("best", "size"), e=("e", "mean"), n=("n", "mean"), county=("county", "first"))
    shares["hectares"] /= 4
    farm = grade[row, col] <= 6
    many = np.bincount(which[row, col][farm], minlength=len(names))
    good = np.bincount(which[row, col][farm], grade[row, col][farm] <= 3, len(names))
    every = pd.DataFrame({"found_all": good / np.where(many, many, np.nan), "hectares_all": many / 4}, index=names)
    out = pd.DataFrame({"survey": names}).set_index("survey")
    out["year"] = year.reindex(names).astype("Int64")
    out["report"] = link.published_.fillna("").str.strip().str.extract(r"^https?://publications\.naturalengland\.org\.uk/publication/(\d+)")[0].fillna("").reindex(names)
    lost = link.published_.fillna("").str.strip()[(out.report == "").reindex(link.index)]
    print("report links not read:", sorted(set(lost) - {""})[:5])
    odd = out.report[~out.report.str.fullmatch(r"\d*")]
    assert odd.empty, odd.unique()[:5]
    out = out.join(shares).join(every)
    for k, places in (("expected", 4), ("found", 4), ("hectares", 2), ("found_all", 4), ("hectares_all", 2), ("e", 0), ("n", 0)):
        out[k] = out[k].round(places)
    out[["e", "n"]] = out[["e", "n"]].astype("Int64")
    out.to_csv(DATA / "surveys.csv.gz", compression={"method": "gzip", "mtime": 0})
    print(f"{len(out):,} surveys, {out.found.notna().sum():,} with land that both grade; no report link {(out.report == '').sum()}; no year {out.year.isna().sum()}", flush=True)
    a, b = out.found, out.found_all
    print(f"found on the land that both grade against on all its farmland: more than 5 points apart in {((a - b).abs() > .05).sum()} surveys", flush=True)


def tally(y: pd.DataFrame, rng) -> dict:
    """What the surveys found on these squares, all of them counted, with a range from drawing the surveys again."""
    s = y.groupby("survey").best.agg(["sum", "size"]).to_numpy(float)
    row = {"surveys": len(s), "km2_surveyed": round(len(y) / 400, 1), "found_3a_or_better": "", "low": "", "high": ""}
    if len(s) < FEWEST:
        return row | {"read_this": f"Fewer than {FEWEST} surveys, so no share is given."}
    pick = rng.integers(0, len(s), (2_000, len(s))) if len(s) < 1_000 else rng.integers(0, len(s), (500, len(s)))
    share = s[pick, 0].sum(1) / s[pick, 1].sum(1)
    return row | {"found_3a_or_better": round(s[:, 0].sum() / s[:, 1].sum(), 3), "low": round(np.quantile(share, 0.025), 3), "high": round(np.quantile(share, 0.975), 3),
                  "read_this": "Share of surveyed land, 1988 to 1999. Surveys were made where development was proposed. Not the grade of any field."}


def both_maps(raw: Path) -> None:
    f, rng = m.everything(raw), np.random.default_rng(m.SEED)
    t = pd.DataFrame([{"new_map_says": NAMES[a], "old_map_says": "no grade" if b == 7 else str(b), **tally(f[(f.says == a) & (f.old == b)], rng)} for a in range(1, 7) for b in (1, 2, 3, 4, 5, 7)])
    t.to_csv(DATA / "both_maps.csv", index=False)
    print(t.drop(columns="read_this").to_string(), flush=True)


def by_county(raw: Path) -> None:
    f = pd.read_parquet(raw / "work/samples.parquet")
    f = f[f.says.between(1, 6) & (f.county != "")]
    f["best"] = f.grade <= 3
    rng, rows = np.random.default_rng(m.SEED), []
    for place, x in [("England", f), *sorted(f.groupby("county"))]:
        for label, y in [("any", x), *((NAMES[k], x[x.says == k]) for k in range(1, 7))]:
            rows.append({"county": place, "new_map_says": label, **tally(y, rng)})
    t = pd.DataFrame(rows)
    t.to_csv(DATA / "by_county.csv", index=False)
    print(t[t.county == "England"].drop(columns="read_this").to_string())
    print(f"county and grade pairs with a share: {(t.found_3a_or_better != '').sum()} of {len(t)}", flush=True)


def rates(raw: Path, d: pd.DataFrame, full: pd.DataFrame) -> None:
    """The model's own table, with thin pairs of grades pulled towards the new map's grade. What surveys found is in both_maps.csv.

    Pairs with fewer than 10 surveys or less than 1 km2 surveyed are null: the tool gives no chance there.
    """
    rate = m.rates(d, m.BOTH)
    middle, more, weight, survey = m.pieces(d, m.look(rate, d, m.BOTH))
    names = sorted(surveys(raw).survey.unique())
    np.savez_compressed(DATA / "pieces.npz", middle=middle.round().astype(np.int32), more=more.astype(np.float32), weight=weight.astype(np.float32), survey=np.array([names.index(s) for s in survey], np.uint16))
    # how far is ordinary farmland from the nearest survey? one square in every km
    new = np.load(raw / "work/predictive.npy", mmap_mode="r")
    row, col = np.meshgrid(np.arange(10, ROWS, 20), np.arange(10, COLS, 20), indexing="ij")
    says = new[row, col]
    farm = (says >= 1) & (says <= 6)
    at = np.column_stack([WEST + col[farm] * SIDE + 25, SOUTH + row[farm] * SIDE + 25]).astype(float)
    far = m.cKDTree(full[["e", "n"]].to_numpy(float)).query(at)[0]
    enough, old = m.tested(full), old_map(raw)[row, col][farm]
    asked = enough[says[farm].astype(int) - 1, np.where((old == 0) | (old > 7), 7, old).astype(int) - 1]
    out = {"rates": [[round(float(x), 4) if ok else None for x, ok in zip(*pair)] for pair in zip(rate[:6], enough[:6])], "farmland_without_a_chance": round(float(1 - asked.mean()), 3), "farmland_to_survey_km": {"middle": round(float(np.median(far)) / 1000, 1), "over_2": round(float((far > 2_000).mean()), 3), "over_5": round(float((far > 5_000).mean()), 3), "over_10": round(float((far > 10_000).mean()), 3)},
           "farmland_surveyed_both_grade": round(len(full) / (new[:] < 7).sum(where=new[:] > 0), 4), "counties": county_grid(raw)[0]}
    (DATA / "rates.json").write_text(json.dumps(out, indent=1) + "\n")
    print(pd.DataFrame(rate).round(2)); print(out["farmland_to_survey_km"], out["farmland_surveyed_both_grade"], "no chance on", out["farmland_without_a_chance"], flush=True)


def squares(raw: Path) -> None:
    """The same sums for the farmland in each 1 km square of England, for the page. Needs data/rates.json and data/pieces.npz.

    ``chance`` and ``new`` are 1 + 200 times a share, and 0 where there is less than 5 ha of graded farmland. ``bare`` is the share of the farmland,
    in percent, that gets no chance and is left out of ``chance``. ``thin`` says which grades most of that part has: ten times the number of
    the new map's grade plus the old map's, so 65 is grade 5 on both. ``poor`` marks squares that the new map calls mostly grade 4 or 5.
    """
    rate = np.array(json.loads((DATA / "rates.json").read_text())["rates"], np.float32)  # null becomes nan
    z, new, old = np.load(DATA / "pieces.npz"), np.load(raw / "work/predictive.npy", mmap_mode="r"), old_map(raw)
    county = county_grid(raw)[1]
    d = pd.read_parquet(raw / "work/samples.parquet", columns=["e", "n"])
    tree = m.cKDTree(d.to_numpy(float))
    look = np.zeros((9, 256), np.float32)
    look[1:7, :7] = rate[:, [6, 0, 1, 2, 3, 4, 5]]
    look[1:7, 7:] = rate[:, 6:7]
    high, wide = ROWS // 20, COLS // 20
    out = {k: np.zeros((high, wide), np.uint8) for k in ("chance", "new", "county", "near", "farm", "bare", "poor", "thin")}
    without = [(x + 1, y + 1) for x, y in np.argwhere(np.isnan(rate)) if y != 5]  # the old map has no sixth grade
    for i in range(high):
        a, b, c = (np.asarray(g[i * 20:i * 20 + 20]) for g in (new, old, county))
        farm = (a >= 1) & (a <= 6)
        cut = lambda x, r: x.reshape(20 // r, r, COLS // r, r).sum((1, 3), dtype=np.float32)  # noqa: E731
        value = look[a, b]
        known = farm & np.isfinite(value)
        many, sure = cut(farm, 10), cut(known, 10)  # in squares of 500 m, as in the model
        row, col = np.nonzero(many)
        if not len(row):
            continue
        at = np.column_stack([WEST + col * 500 + 250, SOUTH + i * 1000 + row * 500 + 250]).astype(float)
        more = np.zeros_like(many)
        more[row, col] = m.quick_nearby(at, z["middle"].astype(float), z["more"], z["weight"])
        km = lambda x: x.reshape(2, wide, 2).sum((0, 2))  # noqa: E731
        n = np.maximum(km(many), 1)
        some = km(many) >= 20  # 5 hectares or more of graded farmland
        each = np.clip(np.nan_to_num(value) + more.repeat(10, 0).repeat(10, 1), m.LOW, m.HIGH) * known  # trimmed square by square, as in the tool
        ask = km(sure) * 2 >= n  # as in the tool: no chance when over half of the farmland is of a kind that hardly anyone surveyed
        out["chance"][i] = np.where(some, np.where(ask, 1 + np.round(200 * km(cut(each, 10)) / np.maximum(km(sure), 1)), NO_CHANCE), 0)
        out["bare"][i] = np.where(some, np.ceil(100 * (1 - km(sure) / n) - 1e-4), 0)
        out["poor"][i] = some & (km(cut(farm & (a >= 5), 10)) * 2 > n)
        seven = np.where((b == 0) | (b > 7), 7, b)
        kinds = np.array([km(cut((a == x) & (seven == y), 10)) for x, y in without])
        out["thin"][i] = np.where(some & (out["bare"][i] > 0), np.array([10 * x + y for x, y in without])[kinds.argmax(0)], 0)
        out["new"][i] = np.where(some, 1 + np.round(200 * km(cut((a >= 1) & (a <= 3), 10)) / n), 0)
        out["farm"][i] = np.round(km(many) / 2)
        out["county"][i] = [np.bincount(c[:, j * 20:j * 20 + 20].ravel(), minlength=60)[1:].argmax() + 1 if c[:, j * 20:j * 20 + 20].any() else 0 for j in range(wide)]
        mid = np.column_stack([WEST + np.arange(wide) * 1000 + 500, np.full(wide, SOUTH + i * 1000 + 500)]).astype(float)
        out["near"][i] = np.minimum(np.round(tree.query(mid)[0] / 250), 255)
    np.savez_compressed(DATA / "km.npz", **out)
    given = (out["chance"] > 0) & (out["chance"] != NO_CHANCE)
    print("no chance, by the grades of most of that land:", dict(zip(*(x.tolist() for x in np.unique(out["thin"][out["chance"] == NO_CHANCE], return_counts=True)))))
    said = (out["chance"][given].astype(float) - 1) / 200
    print(f"no chance in {(out['chance'] == NO_CHANCE).sum():,} squares; part left out in {(given & (out['bare'] > 0)).sum():,}; mostly grade 4 or 5 in {(given & (out['poor'] > 0)).sum():,}, the highest chance there {said[out['poor'][given] > 0].max():.2f}")
    print(f"{len(said):,} squares of 1 km; chance under 20%: {(said < .2).mean():.3f}, 20 to 40: {((said >= .2) & (said < .4)).mean():.3f}, 40 to 60: {((said >= .4) & (said < .6)).mean():.3f}, 60 to 80: {((said >= .6) & (said < .8)).mean():.3f}, over: {(said >= .8).mean():.3f}", flush=True)


def postcodes(raw: Path) -> None:
    parts, use = [], ["pcds", "doterm", "ctry26cd", "east1m", "north1m"]
    with zipfile.ZipFile(raw / "places/onspd.zip") as z, z.open(next(n for n in z.namelist() if n.startswith("Data/") and n.endswith("_UK.csv"))) as f:
        options = pc.ConvertOptions(include_columns=use, column_types={u: "string" for u in use}, strings_can_be_null=False)
        for b in pc.open_csv(f, read_options=pc.ReadOptions(block_size=1 << 25), convert_options=options):
            t = b.to_pandas()
            parts.append(t[(t.ctry26cd == "E92000001") & (t.doterm == "") & (t.east1m != "")])
    d = pd.concat(parts, ignore_index=True)
    x = d.pcds.str.replace(" ", "").str.extract(r"^([A-Z]{1,2}\d[A-Z\d]?)(\d)([A-Z])([A-Z])$")
    assert x.notna().all().all()
    fronts = sorted(x[0].unique())
    code = (x[0].map({k: i for i, k in enumerate(fronts)}) * 6760 + x[1].astype(int) * 676 + (x[2].map(ord) - 65) * 26 + x[3].map(ord) - 65).to_numpy()
    order = np.argsort(code)
    code = code[order]
    assert (np.diff(code) > 0).all()
    e, n = ((d[k].astype(int).to_numpy()[order] / 100).round().astype(np.int32) for k in ("east1m", "north1m"))
    np.savez_compressed(DATA / "postcodes.npz", front=np.array(fronts), step=np.diff(code, prepend=0).astype(np.uint32), e=np.diff(e, prepend=0).astype(np.int16), n=np.diff(n, prepend=0).astype(np.int16))
    print(f"{len(d):,} postcodes", flush=True)


STEPS = {"maps": lambda raw: maps(raw), "postcodes": postcodes, "counties": by_county, "both_maps": both_maps}


def survey_tables(raw: Path) -> None:
    full = m.everything(raw)
    d = m.load(full)
    share = pd.concat([m.expected(d, full, test, train) for _, test, train in m.folds(d, full, "survey")])
    full["p"] = full.code.map(share)
    assert full.p.notna().all()
    surveyed(raw, full)
    rates(raw, d, full)


STEPS["surveys"] = survey_tables
STEPS["the_page"] = squares  # after "surveys", which is also their order in the alphabet


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--raw", required=True, type=Path)
    parser.add_argument("--only", nargs="*", choices=sorted(STEPS), default=sorted(STEPS), help="some of the steps, to run them side by side")
    ask = parser.parse_args()
    for step in ask.only:
        STEPS[step](ask.raw)
    print({f.name: round(f.stat().st_size / 1e3) for f in sorted(DATA.iterdir())}, "kB")


assert GRADES["Other"] == 7
if __name__ == "__main__":
    main()
