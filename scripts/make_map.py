"""Write docs/index.html, the demo page.

    python scripts/make_map.py

Everything comes from data/ and results/. scripts/page.js holds the map and the sums, which are the same as the tool's.
"""

from __future__ import annotations

import base64
import html
import io
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]
from farmland_grade import tables  # noqa: E402
from farmland_grade.tool import COUNT, NOT_A_GRADE, POOR, hardly_surveyed, pct  # noqa: E402
from page import SEQUENTIAL, bars, legend, render, table  # noqa: E402

WEST, SOUTH = 80_000, 5_000
GREY = "#8b8f94"
"""No chance is given: such land was hardly surveyed. It is mostly grade 5 on both maps."""
CSS = """
.ask{display:flex;flex-wrap:wrap;gap:10px 16px;margin:0 0 12px}.ask label{display:flex;flex-direction:column;font-size:13px;color:var(--ink2);gap:3px;flex:1 1 170px}
.ask input,.ask select{font:inherit;color:var(--ink);padding:7px 9px;border:1px solid #b9bec4;border-radius:6px;background:#fff;min-width:0;width:100%}
.card{background:var(--surface);border:1px solid var(--line);border-radius:8px;padding:12px 16px;margin:12px 0}.card p{margin:4px 0 8px}.card ul{margin:4px 0 8px;padding-left:20px}
.small,small{font-size:13px;color:var(--ink2)}#what{margin:0 0 10px;font-size:14px;color:var(--ink)}.tiles{margin-top:18px}
.bar .track{position:relative;background:none!important;height:16px;border-radius:0}.bar .track div{height:16px}.bar .track i{position:absolute;top:7px;height:2px;background:#191919}.bar .none{font-style:normal;color:var(--ink2)}
.pairs td,.pairs th{text-align:center;cursor:default}.pairs td:first-child{font-weight:600}
@media(max-width:600px){.bar{grid-template-columns:118px 1fr 52px}}
"""


def one(x: float) -> str:
    """A gain in percent with one decimal, halves up, as in the README and METHOD."""
    return f"{math.floor(1000 * x + 0.5 + 1e-9) / 10:.1f}%"


def lower(g: dict) -> str:
    return f"{one(g['gain'])} (range {one(g['low'])} to {one(g['high'])})"


def picture(*bands) -> str:
    """Three grids of small numbers as a PNG, north at the top."""
    file = io.BytesIO()
    Image.fromarray(np.dstack(bands)[::-1].copy(), "RGB").save(file, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(file.getvalue()).decode()


def pairs() -> str:
    """What surveys found for each pair of grades, as a table with shading."""
    known = {(p["new_map_says"], p["old_map_says"]): p for p in tables.both_maps()}
    head = "".join(f"<th>Old map {k}</th>" for k in range(1, 6))
    rows = ""
    for name in ("1", "2", "3a", "3b", "4", "5"):
        cells = ""
        for k in range(1, 6):
            p = known[name, str(k)]
            if p["found_3a_or_better"] is None:
                cells += f'<td style="color:var(--ink2)">too few<span style="display:block;font-size:13px">{p["surveys"]} surveys</span></td>'
                continue
            step = min(4, int(p["found_3a_or_better"] * 5 + 1e-9))
            cells += f'<td style="background:{SEQUENTIAL[step]};color:{"#fff" if step > 2 else "#191919"}">{pct(p["found_3a_or_better"])}<span style="display:block;font-size:13px;color:inherit">{pct(p["low"])} to {pct(p["high"])}<br>{p["surveys"]:,} surveys, {p["km2_surveyed"]:.{0 if p["km2_surveyed"] >= 10 else 1}f} km²</span></td>'
        rows += f"<tr><td>New map {name}</td>{cells}</tr>"
    return f'<div class="wrap pairs"><table><thead><tr><th></th>{head}</tr></thead><tbody>{rows}</tbody></table></div>'


def main() -> None:
    m = json.loads((ROOT / "results/metrics.json").read_text())
    trees = json.loads((ROOT / "results/trees.json").read_text())
    k, s, names = np.load(ROOT / "data/km.npz"), tables.surveys(), tables.counties()
    back = Transformer.from_crs(27700, 4326, always_xy=True)
    import csv
    import gzip
    with gzip.open(ROOT / "data/surveys.csv.gz", "rt", encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["found"]]
    lon, lat = back.transform([float(r["e"]) for r in rows], [float(r["n"]) for r in rows])
    dots = [[round(a, 4), round(b, 4), round(float(r["found"]), 4), round(float(r["expected"]), 4), float(r["hectares"]), names.index(r["county"]) + 1, int(r["year"]) if r["year"] else 0, r["report"], round(float(r["found_all"]), 4), float(r["hectares_all"])] for a, b, r in zip(lat, lon, rows)]
    bounds = []
    for i in range(1, len(names) + 1):
        row, col = np.nonzero(k["county"] == i)
        x, y = back.transform([WEST + col.min() * 1000, WEST + (col.max() + 1) * 1000], [SOUTH + row.min() * 1000, SOUTH + (row.max() + 1) * 1000])
        bounds.append([[round(y[0], 3), round(x[0], 3)], [round(y[1], 3), round(x[1], 3)]])
    good = []
    for name in ("surveys_held_back", "counties_held_back"):
        b = m["squares"][name]["by_distance_km"]
        good.append({"bands": [[top, b[band]["right"]] for band, top in (("0-1", 1), ("1-2", 2), ("2-5", 5), ("5-10", 10), ("10-20", 20), ("20+", 1e9)) if band in b]})
    t = tables.by_county()
    thin = {int(x): " is {}, and {}.".format(*hardly_surveyed(x)).replace("km2", "km²") for x in np.unique(k["thin"]) if x}
    data = {"grey": GREY, "poor": POOR, "count": COUNT, "thin": thin, "grid": {"west": WEST, "south": SOUTH, "wide": int(k["chance"].shape[1]), "high": int(k["chance"].shape[0])}, "pictures": [picture(k["chance"], k["new"], k["county"]), picture(k["bare"] + 128 * k["poor"], k["near"], k["thin"])],
            "counties": names, "bounds": bounds, "surveys": dots, "colours": SEQUENTIAL, "good": good, "table": [[r["county"], r["new_map_says"], r["surveys"], r["km2_surveyed"], r["found_3a_or_better"], r["low"], r["high"]] for r in t]}
    a, b = m["squares"]["counties_held_back"], m["squares"]["surveys_held_back"]
    site = m["sites"]["counties_held_back"]
    none, every, seen = site["map_says_none"], site["map_says_all"], m["surveyed"]
    options = '<option value="0">All of England</option>' + "".join(f'<option value="{i}">{html.escape(n)}</option>' for i, n in enumerate(names, 1))
    controls = f"""<div class="ask"><label>Show on the map<select id="layer"><option value="chance">What a survey would find, on average</option><option value="newmap">What Defra's new map says</option><option value="surveys">The past surveys</option></select></label>
<label>County, for the map and the first chart<select id="go">{options}</select></label><label>Latitude, longitude<input id="at" placeholder="or click the map" autocomplete="off"></label><label>Size of the site, hectares<input id="ha" type="number" min="1" max="2000" step="any"></label></div>
<div id="answer" class="card" role="status"></div>"""
    steps = ("under 20% at 3a or better", "20 to 40%", "40 to 60%", "60 to 80%", "80% or more")
    key = legend([*zip(SEQUENTIAL, steps), (GREY, "no chance given: such land was hardly surveyed (mostly grade 5 on both maps)")])
    tiles = [(pct(none["found_half"]), f"of {none['sites']:,} surveyed sites that Defra's new map calls all below grade 3a turned out to be best farmland on half or more"),
             (pct(every["found_little"]), f"of {every['sites']:,} surveyed sites that it calls all 3a or better had next to none (under a tenth)"),
             (f"{pct(a['scores']['believe_the_map']['right'])} and {pct(a['scores']['ours']['right'])}", "of surveyed land is put on the right side of the 3a line by the new map alone, and by this tool in counties held back from it")]
    tile = '<div class="tiles">' + "".join(f'<div class="tile"><b>{v}</b><span>{html.escape(w)}</span></div>' for v, w in tiles) + "</div>"
    third = lambda x: math.floor(1000 * x + 0.5 + 1e-9) / 1000  # noqa: E731  three decimals, halves up, as in the README
    error = lambda x: f"{third(x):.3f}"  # noqa: E731
    way = [("Believe the new map as it stands", "believe_the_map", True), ("New map, turned into chances", "new_map_table", True), ("Old map, turned into chances", "old_map_table", True), ("Surveys near by, no map", "surveys_only", True),
           ("Old map and surveys near by", "old_map_and_surveys", True), ("Both maps, turned into chances", "both_maps_table", True), ("This tool: both maps and surveys", "ours", False)]
    mix = a["gain_of_new_over_old_map_table"]
    look = {(r["county"], r["new_map_says"]): r["found_3a_or_better"] for r in t}
    differ = bars([(f"{c}, map says {g}", look[c, g], c == "England") for c, g in (("Cornwall", "3a"), ("England", "3a"), ("County Durham", "3a"), ("Somerset", "3b"), ("England", "3b"))], 1)
    ends = {(r["county"], r["new_map_says"]): f"{pct(r['low'])} to {pct(r['high'])} in {r['county']}" for r in t if r["low"] is not None}
    spans = f"{ends['Cornwall', '3a']}, {ends['County Durham', '3a']} and {ends['Somerset', '3b']}"
    body = tile + f"""<h2>Where the new map says a grade, what did surveys find?</h2><p class="lede">Surveys of 1988 to 1999. Grade 5 looks odd: in all of England only {seen['by_new_map']['6']['km2']:.0f} km² that the map calls grade 5 was surveyed, where development was proposed. Do not read it as a figure for hills and moors.</p><div class="bars" id="bars"></div>
<p class="small">The range comes from drawing the surveys again. No share is given for fewer than 10 surveys. Not the grade of any field.</p>
<h2>How much does it differ by county?</h2><p class="lede">Share of surveyed land found to be 3a or better, 1988 to 1999. County figures have wide ranges: {spans}. Not the grade of any field.</p>{differ}
<p class="small">Source: Office for National Statistics licensed under the Open Government Licence v.3.0 (county outlines).</p>
<h2>What both maps say together</h2><p class="lede">Share of surveyed land found to be 3a or better, 1988 to 1999, with a range from drawing the surveys again. The old map is from the 1970s and has one grade 3. Where both maps call the land good, it mostly was.</p>{pairs()}
<p class="small">No share is given for fewer than 10 surveys. The tool gives no chance there, nor where less than 1 km² was surveyed. For its chances it pulls pairs with little surveyed land a little towards the share for the new map's grade, so it can differ from this table there.</p>
<h2>How good is it?</h2><p class="lede">The bar is the error of the chances (the Brier score) with each county held back in turn. Shorter is better. A coin gives 0.25.</p>"""
    body += bars([(n, third(a["scores"][w]["brier"]), base) for n, w, base in way], 0.36, "{:.3f}")
    g, h, at = a["gain_over_new_map_table"], b["gain_over_new_map_table"], a["by_county"]
    far, near, far1, near1 = a["gain_over_both_maps_table"], b["gain_over_both_maps_table"], a["gain_over_both_maps_table_each_survey_once"], b["gain_over_both_maps_table_each_survey_once"]
    top = sorted(b["by_region"].items(), key=lambda x: (-x[1]["gain"]["gain"], x[0]))
    worse =sorted((c for c in at if at[c]["surveys"] >= 20 and at[c]["right"] < at[c]["right_map_alone"]), key=lambda c: (at[c]["right"] - at[c]["right_map_alone"], c))
    body += f"""<h2>How much better, and where not</h2><ul class="lede"><li><b>Much of the gain comes from simply reading the two maps together:</b> about seven tenths of it where a whole county is held back, and about half where other surveys are near by. Anyone can do that with the table above. The rest comes from the surveys near by, which are this tool's own addition. Over both maps they lower the error by {lower(near)} where other surveys lie near, and by {lower(far)} where a whole county and all within 5 km of it are held back. We had set a tenth as the least worth having. Neither reaches it.</li>
<li>Counting every survey once, whatever its size, those two figures are {lower(near1)} and {lower(far1)}. The second cannot be told from nothing.</li>
<li>Where other surveys lie near, they help most in the {top[0][0]} ({one(top[0][1]['gain']['gain'])}) and the {top[1][0]} ({one(top[1][1]['gain']['gain'])}). In the other regions it is {one(top[-1][1]['gain']['gain'])} to {one(top[2][1]['gain']['gain'])}. With whole counties held back, the tool did no better than the two maps alone in London and the South East, which has the most surveys: {lower(a['by_region']['London and South East']['gain'])}.</li>
<li>Against a weaker rival, the new map alone turned into chances, the tool's error is lower by {lower(h)} where other surveys lie near and by {lower(g)} with the county held back.</li>
<li>It does not win everywhere. With the whole county held back, the new map alone was on the right side of the 3a line more often in {len(worse)} of {a['counties_20_surveys']} counties. The largest gaps were in {worse[0]} ({pct(at[worse[0]]['right_map_alone'])} against {pct(at[worse[0]]['right'])}) and {worse[1]} ({pct(at[worse[1]]['right_map_alone'])} against {pct(at[worse[1]]['right'])}).</li>
<li>For this one question, 3a or better, the new map alone is not clearly better than the 1970s map once both are turned into chances: {100 * mix['gain']:.1f}% lower error, with a range from {abs(100 * mix['low']):.1f}% higher to {100 * mix['high']:.1f}% lower. Only the new map tries to split grade 3 into 3a and 3b.</li>
<li>Machine learning was tried and is not used. It scored {error(trees['counties_held_back']['trees_and_surveys']['brier'])}, against {error(trees['counties_held_back']['ours']['brier'])} for the plain sums, with counties held back four at a time.</li>
<li>Defra's own method report already compared the map with these surveys for England as a whole: the grade was the same on 44% of the land. We get {pct(seen['same_grade'])}. It gave no figures by county or for "3a or better".</li></ul>
<h2>All counties</h2><p class="lede">Share of surveyed land found to be 3a or better, for all of it and where the new map says 3a or 3b. Then the share put on the right side of the 3a line when the whole county was held back: by the new map alone and by this tool. Tap a heading to sort.</p>"""
    many ={r["county"]: r["surveys"] for r in t if r["new_map_says"] == "any"}  # as on the command line: a survey across a border counts in both
    share = lambda c, w: "too few" if look[c, w] is None else pct(look[c, w])  # noqa: E731
    body += table(["County", "Surveys", "Found, all land", "Map says 3a", "Map says 3b", "Right side, map alone", "Right side, this tool"], [[c, f"{many[c]:,}", share(c, "any"), share(c, "3a"), share(c, "3b"), *((pct(a["by_county"][c]["right_map_alone"]), pct(a["by_county"][c]["right"])) if a["by_county"][c]["surveys"] >= 20 else ("too few", "too few"))] for c in names if c in a["by_county"]])
    away = tables.rates()["farmland_to_survey_km"]
    body += f"""<h2>What this cannot tell you</h2><ul class="lede"><li><b>The grade of any field.</b> Defra says its map gives a broad view and is not suitable for single fields or sites. Natural England expects a detailed survey where best farmland is at stake. This page only says how likely one is to find it.</li>
<li><b>That a survey is not needed.</b> Even where the chance is low, some surveys found best farmland on most of the site.</li>
<li><b>Anything about land that hardly anyone surveyed, such as high moors.</b> About {pct(tables.rates()['farmland_without_a_chance'])} of England's farmland, most of it grade 5 on both maps, is of a kind that fewer than 10 surveys looked at, or on less than 1 km² in all. It gets no chance. Squares that are mostly such land are grey on the map.</li>
<li><b>Much about land unlike the surveyed land.</b> The surveys are from 1988 to 1999, cover about {pct(tables.rates()['farmland_surveyed_both_grade'])} of England's farmland, and were made where development was proposed. {pct(away['over_10'])} of farmland is more than 10 km from any of them, much of it in the hills.</li>
<li><b>What later surveys found.</b> Those made for planning applications since 1999 are not in the national file.</li><li>Anything about food grown today, soil health or a changing climate.</li></ul>
<p class="lede"><a href="https://github.com/air-and-flood-consultants/farmland-grade-check-england">The tool, the method and the data</a></p>"""
    page = render(title="How likely is a soil survey to find best farmland here?", lede="Defra's farmland map is not made for single fields, but people argue from it because few fields have an open survey. This page shows what past surveys found where the maps said the same. It gives the chance of finding grade 1, 2 or 3a, which planning calls the best and most versatile land. It never gives the grade of a field. For developers comparing sites, planning officers and neighbourhood forums.",
                  controls=controls + '<p id="what"></p>', css=CSS, tiles=[], data=data, map_js=(ROOT / "scripts/page.js").read_text(encoding="utf-8"), legend_html=key, body=body, centre=(52.9, -1.8), zoom=6,
                  footer=f"{html.escape(NOT_A_GRADE)} © Department for Environment, Food &amp; Rural Affairs copyright and/or database right 2024. All rights reserved. © Natural England copyright. Contains Ordnance Survey data © Crown copyright and database right 2026. Source: Office for National Statistics licensed under the Open Government Licence v.3.0. All of these data are used under the Open Government Licence v3.0. Built by Air &amp; Flood Consultants. Code: Apache 2.0.")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs/index.html").write_text(page, encoding="utf-8")
    print(f"docs/index.html {len(page) / 1e6:.2f} MB, {len(dots):,} surveys, {len(s['survey']):,} in all")


if __name__ == "__main__":
    main()
