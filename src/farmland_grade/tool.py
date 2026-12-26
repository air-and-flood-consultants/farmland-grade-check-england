"""The three questions: is a survey of this site likely to find best farmland, how do several sites compare, and how has the map fared in this county."""

from __future__ import annotations

import csv
import json
import math
import re

import numpy as np
import shapely
from shapely.geometry import Point, shape

from . import tables
from .model import ALIKE, HALF, HIGH, LITTLE, LOW, REACH, alike, nearby, outcome

GRADE = {1: "1", 2: "2", 3: "3a", 4: "3b", 5: "4", 6: "5", 7: "not farmland", 8: "built-up"}
OLD = {1: "1", 2: "2", 3: "3", 4: "4", 5: "5", 7: "not farmland", 8: "built-up", 9: "left out", 0: "nothing"}
SMALLEST, LARGEST = 1.0, 2_000.0
"""Hectares. Sites in the test were 1 hectare or more."""

NOT_A_GRADE = "This is the chance that a survey would find best farmland. It is not the grade of any field, and it does not replace a survey."
NOT_FIELD = "Defra says its new map is for a broad view only and is not suitable for single fields or sites. That is why the answer is a chance."
WHERE_FROM = "The surveys are from 1988 to 1999 and were made where development was proposed, often near towns. Land unlike that is less well tested."
POOR = "Take care: the new map calls most of this farmland grade 4 or 5. Little of such land was surveyed, and only where development was proposed. The chance is hardly tested on hills and moors."
COUNT = f"Surveys up to {5 * REACH // 1000} km away count in the chance, the nearer the more."
SHEET = "Chance that a soil survey would find grade 3a or better, from surveys of 1988 to 1999. Not the grade of any field. Does not replace a survey."


class CannotAnswer(ValueError):
    """The reason is in plain words, for the person who asked."""


def pct(x: float) -> str:
    n = math.floor(100 * x + 0.5)
    return "under 1%" if n == 0 and x > 0 else "over 99%" if n == 100 and x < 1 else f"{n}%"


def _hectares(x) -> float:
    if x is None or str(x).strip() == "":
        raise CannotAnswer("Give the size of the site in hectares, or its boundary. The answer depends on the size.")
    try:
        v = float(str(x).replace(",", "").strip())
    except ValueError:
        raise CannotAnswer(f"The size must be a number of hectares, not '{x}'.") from None
    if not math.isfinite(v) or v < SMALLEST:
        raise CannotAnswer("This tool was tested on sites of 1 hectare or more. For less than that, ask a soil surveyor.")
    if v > LARGEST:
        raise CannotAnswer(f"{v:,.0f} hectares is more than this tool takes for one site ({LARGEST:,.0f}). Split it into parts. One square kilometre is 100 hectares.")
    return v


def place(where: str) -> dict:
    """A full postcode, "latitude, longitude", or "easting, northing" as a point in England."""
    text = str(where or "").strip()
    if not text:
        raise CannotAnswer("Say where the site is: a full postcode, a latitude and longitude, or an easting and northing.")
    m = re.fullmatch(r"(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)", text)
    if m:
        a, b = float(m[1]), float(m[2])
        if 49 < a < 61 and -9 < b < 3:
            e, n = tables.to_grid().transform(b, a)
        elif a > 1_000 and b > 1_000:
            e, n = a, b
        else:
            raise CannotAnswer("That does not look like a place in England. Write a latitude and longitude as 52.19, 0.12, or an easting and northing as 545000, 258000.")
        return {"name": text, "e": float(e), "n": float(n), "postcode": False}
    if tables.looks_like_postcode(text):
        spot = tables.postcode(text)
        if spot is None:
            if not tables.FULL.fullmatch(re.sub(r"\s", "", text).upper()):
                raise CannotAnswer(f"'{text}' is only part of a postcode. Give all of it, such as CB22 5HT.")
            raise CannotAnswer(f"'{text}' is not a postcode in use in England. This tool covers England only. If the site is in England, give a latitude and longitude.")
        code = re.sub(r"\s", "", text).upper()
        return {"name": f"{code[:-3]} {code[-3:]}", "e": float(spot[0]), "n": float(spot[1]), "postcode": True}
    raise CannotAnswer(f"'{text}' is not a full postcode, a latitude and longitude, or an easting and northing.")


def outline(geojson):
    """A boundary in GeoJSON, as text or already read, on the national grid."""
    try:
        g = json.loads(geojson) if isinstance(geojson, (str, bytes)) else geojson
        kind = g["type"]
        shapes = [shape(f["geometry"]) for f in g["features"] if f.get("geometry")] if kind == "FeatureCollection" else [shape(g["geometry"] if kind == "Feature" else g)]
    except (ValueError, KeyError, TypeError, AttributeError, IndexError, shapely.errors.ShapelyError):
        raise CannotAnswer("The boundary could not be read. It must be GeoJSON with a polygon in it. Most mapping programs can save that.") from None
    shapes = [s for s in shapes if s.geom_type in ("Polygon", "MultiPolygon") and not s.is_empty]
    if not shapes:
        raise CannotAnswer("There is no polygon in the boundary file. A line or a point has no area.")
    s = shapely.union_all([shapely.make_valid(x) for x in shapes])
    x0, y0, x1, y1 = s.bounds
    if -9 < x0 and x1 < 3 and 49 < y0 and y1 < 61:
        s = shapely.transform(s, lambda c: np.column_stack(tables.to_grid().transform(c[:, 0], c[:, 1])))
    elif 49 < x0 and x1 < 61 and -9 < y0 and y1 < 3:
        raise CannotAnswer("The boundary has latitude before longitude. GeoJSON needs longitude first.")
    elif not (x0 > 1_000 and y0 > 1_000 and x1 < 700_000 and y1 < 1_300_000):
        raise CannotAnswer("The boundary is not in Britain, or not in longitude and latitude or national grid metres.")
    return s


def _points(s) -> np.ndarray:
    """Points every 10 metres inside a site, or every 25 metres when it is over 400 hectares."""
    step = 10 if s.area <= 4e6 else 25
    x0, y0, x1, y1 = s.bounds
    if (x1 - x0) * (y1 - y0) > 5e8:
        raise CannotAnswer("The parts of this boundary are too far apart for one site. Ask about them one at a time.")
    x, y = np.meshgrid(np.arange(math.floor(x0 / step) * step + step / 2, x1, step), np.arange(math.floor(y0 / step) * step + step / 2, y1, step))
    x, y = x.ravel(), y.ravel()
    inside = shapely.contains_xy(s, x, y)
    return np.column_stack([x[inside], y[inside]])


def _shares(values, names) -> dict:
    k, many = np.unique(values, return_counts=True)
    return {names[int(a)]: round(float(b) / len(values), 3) for a, b in zip(k, many)}


def _tested(far: float, county: str) -> dict:
    """How the chances did in the test on land this far from any survey, and in this county."""
    name = "surveys_held_back" if far <= 5_000 else "counties_held_back"
    band = next(b for b, top in (("0-1", 1), ("1-2", 2), ("2-5", 5), ("5-10", 10), ("10-20", 20), ("20+", 1e9)) if far / 1000 <= top)
    good = tables.how_good()["squares"][name]
    b, c, plain = good["by_distance_km"][band], good["by_county"].get(county), tables.how_good()["sites"][name]
    out = {"test": "with other surveys near by" if far <= 5_000 else "with no survey for at least 5 km", "distance_km": band, "right_side_of_3a": b["right"], "surveys": b["surveys"], "error": b["ours"], "error_new_map_table": b["new_map_table"], "error_both_maps_table": b["both_maps_table"],
           "range_held": plain["ours"]["range_held"], "sites": plain["sites"]}
    if c:
        out["county"] = {"name": county, "surveys": c["surveys"], "right_side_of_3a": c["right"], "error": c["ours"], "error_new_map_table": c["new_map_table"], "error_both_maps_table": c["both_maps_table"]}
    return out


def hardly_surveyed(pair: int) -> tuple[str, str]:
    """A pair of grades in words, and how little of such land was surveyed. 65 is number 6 on the new map (grade 5) and 5 on the old one."""
    a, b = divmod(int(pair), 10)
    says = "grade 5 on both maps" if (a, b) == (6, 5) else f"grade {GRADE[a]} on the new map with {'no grade' if b == 7 else 'grade ' + str(b)} on the old one"
    seen = next(r for r in tables.both_maps() if (r["new_map_says"], r["old_map_says"]) == (GRADE[a], "no grade" if b == 7 else str(b)))
    return says, f"only {seen['surveys']} surveys looked at such land, on {seen['km2_surveyed']:g} km2 in all England"


def check(where: str | None = None, hectares=None, boundary=None) -> dict:
    """The chance that a detailed soil survey of a site would find grade 3a or better, from a boundary, or from a point and a size."""
    notes = []
    if boundary is not None:
        s = outline(boundary)
        ha = s.area / 1e4
        _hectares(ha)
        name = "the boundary given"
    else:
        size, p = _hectares(hectares), place(where)
        s, ha, name = Point(p["e"], p["n"]).buffer(math.sqrt(size * 1e4 / math.pi), quad_segs=32), size, p["name"]
        notes.append(f"No boundary was given, so the site is taken as a circle of {size:g} hectares round this point." + (" A postcode is only the middle of its area, to about 100 m, and in the country the area can be kilometres wide. A boundary is much better." if p["postcode"] else " A boundary is better."))
    xy = _points(s)
    new, old, county = tables.at("new", *xy.T), tables.at("old", *xy.T), tables.at("county", *xy.T)
    away = (new == 0) & (county == 0)
    if away.mean() > 0.5:
        raise CannotAnswer("This site is not in England, or is in the sea. The surveys and the maps here are for England only.")
    if away.any():
        notes.append(f"{pct(away.mean())} of the site is outside England or in the sea and is left out.")
    inside = county[county > 0]
    home = tables.counties()[int(np.bincount(inside).argmax()) - 1] if len(inside) else ""
    out = {"site": {"name": name, "hectares": round(ha, 1), "county": home}}

    row, found = tables.surveyed(*xy.T)
    on_it, done = [], tables.surveys()
    for i in np.unique(row[row >= 0]):
        part = row == i
        on_it.append({"survey": done["survey"][i], "year": done["year"][i], "share_of_site": round(float(part.mean()), 3), "found": _shares(found[part], GRADE),
                      "found_3a_or_better": round(float((found[part] <= 3).sum() / max((found[part] <= 6).sum(), 1)), 3) if (found[part] <= 6).any() else None, "report": done["report"][i]})
    on_it.sort(key=lambda r: (-r["share_of_site"], r["survey"]))
    out["already_surveyed"] = {"share_of_site": round(float((row >= 0).mean()), 3), "surveys": on_it}

    farm = (new >= 1) & (new <= 6)
    land = ha * farm.mean()
    out["maps"] = {"new_map": _shares(new[~away], {**GRADE, 0: "nothing"}), "old_map": _shares(old[~away], OLD), "graded_hectares": round(land, 1)}
    if land < 0.95 * SMALLEST:
        why = "built-up land" if (new == 8).sum() >= (new == 7).sum() else "woodland, water or other land that is not farmland"
        reason = f"Defra's new map shows {'all' if not farm.any() else 'nearly all'} of this site as {why} and gives {'no grade' if not farm.any() else 'a grade for less than 1 hectare'}, so there is no chance to give."
        if not on_it:
            raise CannotAnswer(reason + " If there are fields here, only a survey can tell.")
        return out | {"chance": None, "read_this": [f"{reason} But part of it has been surveyed: see the survey."] + notes}
    poor = np.isin(new[farm], (5, 6)).mean() > 0.5
    if farm[~away].mean() < 0.995:
        notes.append(f"The new map gives no grade for {pct(1 - farm[~away].mean())} of the site (woodland, water or built-up). That part is left out.")

    # land graded like land that was hardly surveyed gets no number, and the surveys near by are not carried on to it
    rate, around = np.array(tables.rates()["rates"], float), tables.pieces()
    old7 = np.where((old == 0) | (old > 7), 7, old).astype(int)
    known = farm.copy()
    known[farm] = np.isfinite(rate[new[farm] - 1, old7[farm] - 1])
    lost = farm & ~known
    if lost.any():
        pairs, many = np.unique(new[lost].astype(int) * 10 + old7[lost], return_counts=True)
        says, few = hardly_surveyed(pairs[many.argmax()])
        why = f"{'It' if len(pairs) == 1 else 'Most of it'} is {says}, and {few}."
        share = lost.sum() / farm.sum()
        if share > 0.5 or ha * known.mean() < 0.95 * SMALLEST:
            reason = f"No chance is given here. {pct(share)} of the farmland on this site is of a kind that was hardly surveyed. {why}"
            if not on_it:
                raise CannotAnswer(reason + " Only a survey can tell.")
            return out | {"chance": None, "read_this": [f"{reason} But part of the site has been surveyed: see the survey."] + notes}
        notes.append(f"{pct(share)} of the farmland on this site is left out, because land of that kind was hardly surveyed. {why} The chance says nothing about that part.")
    farm, land = known, ha * known.mean()
    out["maps"]["hectares_with_a_chance"] = round(land, 1)

    ours = np.unique(row[row >= 0])  # surveys on this land are shown, and left out of the sums as in the test
    keep = ~np.isin(around["survey"], ours)
    base = rate[new[farm] - 1, old7[farm] - 1]
    more = nearby(xy[farm],around["middle"][keep], around["more"][keep], around["weight"][keep])
    share = float(np.clip(base + more, LOW, HIGH).mean())
    use = np.isfinite(done["found"]) & (np.nan_to_num(done["hectares"]) >= 1)
    use[ours] = False
    past = np.flatnonzero(use)
    near = done["found"][past[alike(share, land, done["expected"][past], done["hectares"][past])]]
    o = outcome(near)
    half, little = int((near >= HALF).sum()), int((near < LITTLE).sum())
    out["chance"] = {"expected_share_3a_or_better": round(share, 3), "from_the_two_maps": round(float(base.mean()), 3), "moved_by_nearby_surveys": round(float(more.mean()), 3),
                     "alike_surveys": ALIKE, "found_half_or_more": half, "found_in_between": ALIKE - half - little, "found_under_a_tenth": little,
                     "share_range_8_in_10": [round(o["low"], 3), round(o["high"], 3)]}
    if land >= 20:
        out["chance"]["found_20_hectares_or_more"] = int((near * land >= 20).sum())
    middle = xy[farm].mean(0)
    far = tables.nearest_survey(*middle, ours)
    out["nearest_other_survey_km"] = round(far / 1000, 1)
    out["how_good"] = _tested(far, home)
    first = []
    if out["already_surveyed"]["share_of_site"] > 0:
        first.append(f"{pct(out['already_surveyed']['share_of_site'])} of this site already lies in a detailed survey. For that part use what the survey found, not the chance.")
    if far > 10_000:
        first.append(f"Take care: the nearest other survey is {far / 1000:.0f} km away, and the chances were less good this far from any survey. {COUNT}")
    elif far > 5_000:
        first.append(f"The nearest other survey is {far / 1000:.1f} km away. {COUNT}")
    if poor:
        first.append(POOR)
    out["read_this"] = first + [NOT_A_GRADE, NOT_FIELD, *notes, WHERE_FROM]
    return out


def compare(sites: list[dict]) -> dict:
    """Several sites, the least likely to be best farmland first. Each has a name, a place and a size in hectares, or a boundary."""
    if not isinstance(sites, list) or not sites:
        raise CannotAnswer("Give at least one site, each with a name, a place and a size in hectares.")
    if len(sites) > 200:
        raise CannotAnswer("That is more than 200 sites. Send them in parts.")
    rows, lost = [], []
    for i, x in enumerate(sites, 1):
        name = str(x.get("name") or x.get("where") or f"site {i}")
        try:
            r = check(x.get("where"), x.get("hectares"), x.get("boundary"))
        except CannotAnswer as e:
            lost.append({"name": name, "why": str(e)})
            continue
        c = r["chance"]
        if c is None:
            lost.append({"name": name, "why": r["read_this"][0]})
            continue
        rows.append({"name": name, "where": r["site"]["name"], "hectares": r["site"]["hectares"], "county": r["site"]["county"], "expected_share_3a_or_better": c["expected_share_3a_or_better"], "range_low": c["share_range_8_in_10"][0], "range_high": c["share_range_8_in_10"][1],
                     "of_150_alike_surveys_half_or_more": c["found_half_or_more"], "of_150_alike_surveys_under_a_tenth": c["found_under_a_tenth"], "new_map_3a_or_better": round(sum(r["maps"]["new_map"].get(k, 0) for k in ("1", "2", "3a")) / max(sum(r["maps"]["new_map"].get(k, 0) for k in ("1", "2", "3a", "3b", "4", "5")), 1e-9), 3),
                     "share_already_surveyed": r["already_surveyed"]["share_of_site"], "nearest_other_survey_km": r["nearest_other_survey_km"], "read_this": SHEET})
    rows.sort(key=lambda r: (r["expected_share_3a_or_better"], r["name"]))
    return {"sites": rows, "no_answer": lost, "read_this": [NOT_A_GRADE, "The order is of chances. Two sites whose ranges overlap may well turn out the other way round, and nearly all ranges overlap.", NOT_FIELD, WHERE_FROM]}


def read_sites(path: str) -> list[dict]:
    """A spreadsheet saved as CSV with the columns name, where and hectares."""
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            rows = [{str(k or "").strip().lower(): v for k, v in r.items()} for r in csv.DictReader(f)]
    except UnicodeDecodeError:
        raise CannotAnswer(f"{path} is not a CSV file. In Excel choose 'Save as' and 'CSV UTF-8'.") from None
    if not rows or not {"where", "hectares"} <= set(rows[0]):
        raise CannotAnswer("The file needs a first row with the column names: name, where, hectares.")
    return rows


def county(name: str) -> dict:
    """Where the new map says a grade, how often a survey found 3a or better, in one county or in England."""
    plain = lambda t: " ".join(re.sub(r"\b(county|of|the|city)\b", " ", re.sub(r"[^a-z ]", " ", t.lower())).split())  # noqa: E731
    want = plain(str(name or ""))
    want = {"london": "greater london", "durham": plain("County Durham"), "manchester": "greater manchester", "humberside": "east riding yorkshire", "wight": "isle wight"}.get(want, want)
    known = ["England", *tables.counties()]
    hit = [k for k in known if plain(k) == want]
    if not hit:
        some = [k for k in known if want and want in plain(k)][:4]
        raise CannotAnswer(f"'{name}' is not one of the 47 counties here." + (f" Did you mean {' or '.join(some)}?" if some else " Use the county, such as Kent or West Yorkshire, not the district. A postcode or a boundary works with 'check'."))
    rows = [{k: r[k] for k in ("new_map_says", "surveys", "km2_surveyed", "found_3a_or_better", "low", "high")} for r in tables.by_county() if r["county"] == hit[0]]
    out = {"county": hit[0], "table": rows}
    good = tables.how_good()["squares"]["counties_held_back"]
    c = good["by_county"].get(hit[0])
    if c:
        out["how_good"] = {"test": "with every survey in the county and within 5 km left out", "surveys": c["surveys"], "right_side_of_3a": c["right"], "error": c["ours"], "error_new_map_table": c["new_map_table"], "error_both_maps_table": c["both_maps_table"]}
    out["read_this"] = ["These are shares of surveyed land, with a range from drawing the surveys again. They are not the grade of any field.", "No share is given for fewer than 10 surveys.", WHERE_FROM]
    return out
