"""One row for each 50 m square whose middle lies in a detailed survey: what the survey found and what the maps say.

    python scripts/build_samples.py --raw <folder>

<folder>/work/samples.parquet   e, n, survey, year, grade, map, old map, county
<folder>/work/near_*.npy        the same squares with the map's grades round about
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyogrio

from build_grid import COLS, ROWS, SIDE, SOUTH, WEST, burn, unpack
from counties import COUNTY

GRADES = {"Grade 1": 1, "Grade 2": 2, "Grade 3a": 3, "Grade 3b": 4, "Grade 4": 5, "Grade 5": 6, "Other": 7, "Not Surveyed": 8, "": 8}


def surveys(raw: Path) -> pd.DataFrame:
    d = pyogrio.read_dataframe(unpack(raw, "surveys"))
    d["grade"] = d.alc_grade.fillna("").str.strip().map(GRADES)
    assert d.grade.notna().all(), d.alc_grade[d.grade.isna()].unique()
    d["survey"] = d.rpt.fillna("").str.strip() + "_" + d.job_number.fillna("").str.strip()
    two = d.job_number.str.extract(r"(\d\d)\s*[A-Za-z]?$")[0].astype(float)
    d["year"] = np.where(two >= 80, 1900 + two, 2000 + two)
    # where two surveys overlap the later one counts; the name settles the rest
    return d.sort_values(["year", "survey"], kind="stable", na_position="first").reset_index(drop=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", required=True, type=Path)
    raw = parser.parse_args().raw
    d = surveys(raw)
    print(f"{len(d):,} outlines, {d.survey.nunique():,} surveys, {d.rpt_jobnum.nunique():,} report names")
    print("years", d.drop_duplicates("survey").year.value_counts(dropna=False).sort_index().to_dict())
    print("no year:", d.job_number[d.year.isna()].unique()[:20])
    print("bad shapes", int((~d.geometry.is_valid).sum()), "area km2", round(d.area.sum() / 1e6, 1), "stated", round(d.hectares.sum() / 100, 1))
    farm = d[d.grade <= 6]
    print("farmland km2 by grade", (farm.area.groupby(farm.alc_grade).sum() / 1e6).round(1).to_dict(), "together", round(farm.area.sum() / 1e6, 1))

    names = sorted(d.survey.unique())
    number = {s: i + 1 for i, s in enumerate(names)}
    grade = burn(zip(d.geometry, d.grade))
    which = burn(zip(d.geometry, d.survey.map(number)), "uint16")
    back = burn(zip(d.geometry[::-1], d.survey[::-1].map(number)), "uint16")
    print(f"squares in a survey {(which > 0).sum():,}; in two or more surveys {(which != back).sum():,}")
    first = burn(zip(d.geometry[::-1], d.grade[::-1]))
    both = (which != back) & (grade <= 6) & (first <= 6)
    print(f"surveyed twice as farmland: {both.sum():,}; same side of the 3a line {np.mean((grade[both] <= 3) == (first[both] <= 3)):.3f}; same grade {np.mean(grade[both] == first[both]):.3f}")

    twice = {"squares_in_two_surveys": int(both.sum()), "same_side_of_3a": round(float(np.mean((grade[both] <= 3) == (first[both] <= 3))), 4), "same_grade": round(float(np.mean(grade[both] == first[both])), 4)}
    (Path(__file__).resolve().parents[1] / "results/surveyed_twice.json").write_text(json.dumps(twice, indent=1) + "\n")

    row, col = np.nonzero((grade > 0) & (grade <= 6))
    out = pd.DataFrame({"e": WEST + col * SIDE + SIDE // 2, "n": SOUTH + row * SIDE + SIDE // 2, "survey": np.array(["", *names])[which[row, col]], "grade": grade[row, col]})
    out["year"] = out.survey.map(d.drop_duplicates("survey").set_index("survey").year)
    predictive = np.load(raw / "work/predictive.npy", mmap_mode="r")
    out["says"] = predictive[row, col]
    out["old"] = old_map(raw)[row, col]
    names, grid = county_grid(raw)
    out["county"] = np.array(["", *names])[grid[row, col]]
    out.to_parquet(raw / "work/samples.parquet")
    show(out)


def old_map(raw: Path) -> np.ndarray:
    """The provisional map of about 1970 on the same squares. It has one grade 3."""
    path = raw / "work/provisional.npy"
    if not path.exists():
        old = pyogrio.read_dataframe(unpack(raw, "provisional"))
        column = next(c for c in old.columns if "grade" in c.lower())
        code = {"Grade 1": 1, "Grade 2": 2, "Grade 3": 3, "Grade 4": 4, "Grade 5": 5, "Non Agricultural": 7, "Urban": 8, "Exclusion": 9}
        lost = set(old[column]) - set(code)
        assert not lost, lost
        np.save(path, burn(zip(old.geometry, old[column].map(code))))
    return np.load(path, mmap_mode="r")


def county_grid(raw: Path) -> tuple[list[str], np.ndarray]:
    path, names = raw / "work/county.npy", sorted(set(COUNTY.values()))
    if not path.exists():
        found = json.loads((raw / "places/councils.geojson").read_text())["features"]
        shapes = {f["properties"]["CTYUA24NM"]: f["geometry"] for f in found}
        assert set(shapes) == set(COUNTY), set(shapes) ^ set(COUNTY)
        np.save(path, burn((shapes[k], names.index(COUNTY[k]) + 1) for k in sorted(shapes)))
    return names, np.load(path, mmap_mode="r")


def show(out: pd.DataFrame) -> None:
    print(f"{len(out):,} squares of surveyed farmland, {out.survey.nunique():,} surveys; outside every council {(out.county == '').sum()}")
    print("map says, on surveyed farmland:", out.says.value_counts().sort_index().to_dict())
    f = out[out.says.between(1, 6)]
    print(f"both graded: {len(f):,} squares = {len(f) * 0.0025:,.0f} km2, same grade {np.mean(f.grade == f.says):.3f}, same side of 3a {np.mean((f.grade <= 3) == (f.says <= 3)):.3f}")
    print(pd.crosstab(f.says, f.grade))
    print(pd.crosstab(f.old, f.grade))
    t = f.assign(best=f.grade <= 3).groupby("says").agg(squares=("best", "size"), surveys=("survey", "nunique"), best=("best", "mean"))
    print(t.round(3))
    t = f.assign(best=f.grade <= 3, right=(f.grade <= 3) == (f.says <= 3)).groupby("county").agg(squares=("best", "size"), surveys=("survey", "nunique"), best=("best", "mean"), right=("right", "mean"))
    print(t.round(3).to_string())


if __name__ == "__main__":
    main()
