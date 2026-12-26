"""Every percentage and every score in the README and METHOD is worked out again here from the results.

Each checked phrase is taken out of the text. What is left may hold only the few numbers named in LEFT, which are not results.
"""

import json
import math
import re
from pathlib import Path

import numpy as np
import pytest

from farmland_grade import cli, model, tables, tool
from farmland_grade.tool import pct

ROOT = Path(__file__).resolve().parents[1]
read = lambda name: json.loads((ROOT / "results" / name).read_text(encoding="utf-8"))  # noqa: E731
M, CHOICE, TREES, TWICE = (read(f"{x}.json") for x in ("metrics", "choice", "trees", "surveyed_twice"))
COUNTY, SURVEY = M["squares"]["counties_held_back"], M["squares"]["surveys_held_back"]
SITE, NEAR = M["sites"]["counties_held_back"], M["sites"]["surveys_held_back"]
RATES = tables.rates()
FAR = RATES["farmland_to_survey_km"]
FIVE = next(p for p in tables.both_maps() if (p["new_map_says"], p["old_map_says"]) == ("5", "5"))
NUMBER = re.compile(r"\d+(?:\.\d+)?%|(?<![\d.])0\.\d{2,3}(?!\d)")


def d3(x):
    return f"{math.floor(1000 * x + 0.5 + 1e-9) / 1000:.3f}"


def text(name):
    return " ".join((ROOT / name).read_text(encoding="utf-8").replace("\n> ", "\n").split())


def one(x):
    return f"{math.floor(1000 * x + 0.5 + 1e-9) / 10:.1f}%"


def span(g, of=""):
    return f"{one(g['gain'])} ({of}{one(g['low'])} to {one(g['high'])})"


def row(place, grade):
    return next(r for r in tables.by_county() if r["county"] == place and r["new_map_says"] == grade)


def pair(new, old):
    """What surveys found, never the model's own table in rates.json."""
    p = next(p for p in tables.both_maps() if (p["new_map_says"], p["old_map_says"]) == (new, old))
    return f"{pct(p['found_3a_or_better'])} of the land (range {pct(p['low'])} to {pct(p['high'])})"


def by_region(kind=SURVEY):
    return sorted(((r, x["gain"]["gain"]) for r, x in kind["by_region"].items()), key=lambda x: (-x[1], x[0]))


def worse():
    c = COUNTY["by_county"]
    return sorted((k for k in c if c[k]["surveys"] >= 20 and c[k]["right"] < c[k]["right_map_alone"]), key=lambda k: (c[k]["right"] - c[k]["right_map_alone"], k))


def readme():
    a, b, none, every, bad, c = COUNTY["scores"], SURVEY["scores"], SITE["map_says_none"], SITE["map_says_all"], worse(), COUNTY["by_county"]
    assert bad[:2] == ["Cornwall", "Hampshire"]
    for g in ("1", "2", "3a", "3b", "4", "5"):
        r = row("England", g)
        yield f"| {g} | {pct(r['found_3a_or_better'])} | {pct(r['low'])} to {pct(r['high'])} | {r['surveys']:,} |"
    names = {"Believe the new map as it stands": "believe_the_map", "New map, turned into chances": "new_map_table", "Old map, turned into chances": "old_map_table", "Surveys near by, no map": "surveys_only", "Old map and surveys near by": "old_map_and_surveys",
             "Both maps, turned into chances": "both_maps_table"}
    for n, k in names.items():
        yield f"| {n} | {d3(a[k]['brier'])} | {pct(a[k]['right'])} | {d3(b[k]['brier'])} | {pct(b[k]['right'])} |"
    yield "| **This tool: both maps and surveys near by** | " + " | ".join(f"**{x}**" for x in (d3(a["ours"]["brier"]), pct(a["ours"]["right"]), d3(b["ours"]["brier"]), pct(b["ours"]["right"]))) + " |"
    yield f"what {M['surveyed']['surveys']:,} real surveys found"
    yield f"puts {none['sites']:,} surveyed sites wholly below 3a. On {pct(none['found_half'])} of them"
    yield f"On {pct(none['found_little'])} it found next to none"
    yield f"puts {every['sites']:,} surveyed sites wholly at 3a or better. On {pct(every['found_little'])} of them"
    yield f"best farmland on {pct(row('Cornwall', '3a')['found_3a_or_better'])} of the land in Cornwall and {pct(row('County Durham', '3a')['found_3a_or_better'])} in County Durham"
    s = row("Somerset", "3b")
    yield f"on {pct(s['found_3a_or_better'])} of the land in Somerset (range {pct(s['low'])} to {pct(s['high'])})"
    c1, c2, c3 = (pct(row(k, "any")["found_3a_or_better"]) for k in ("Cornwall", "County Durham", "England"))
    yield f"whatever the map says, it is {c1} in Cornwall, {c2} in County Durham and {c3} in England"
    yield f"old map says 2, surveys found best farmland on {pair('3a', '2')}. Where the old map says 4, on {pair('3a', '4').replace(' of the land', '')}."
    yield f"Little of it was surveyed ({M['surveyed']['by_new_map']['6']['km2']:.0f} km²)"
    yield f"On about {pct(RATES['farmland_without_a_chance'])} of England's farmland the tool gives no chance"
    yield f"Only {FIVE['surveys']} surveys looked at such land, on {FIVE['km2_surveyed']:g} km² in all"
    south = COUNTY["by_region"]["London and South East"]
    assert south["surveys"] == max(x["surveys"] for x in COUNTY["by_region"].values()) and south["gain"]["gain"] <= 0  # "the most surveys", "no better"
    yield f"With whole counties held back, the tool did no better than the two maps alone in London and the South East, which has the most surveys ({south['surveys']:,}): {span(south['gain'])}"
    for n, k in {"Both maps, turned into chances (the strongest simple method)": "gain_over_both_maps_table", "New map alone, turned into chances": "gain_over_new_map_table"}.items():
        yield f"| {n} | {span(COUNTY[k])} | {span(SURVEY[k])} |"
        k += "_each_survey_once"
        yield f"| The same, every survey counted once whatever its size | {span(COUNTY[k])} | {span(SURVEY[k])} |"
    assert max(x["gain_over_both_maps_table"]["gain"] for x in (COUNTY, SURVEY)) < 0.1  # "they do not reach it in either test"
    assert COUNTY["gain_over_both_maps_table_each_survey_once"]["low"] < 0  # "cannot be told from nothing"
    assert min((v["brier"], k) for k, v in a.items() if k != "ours")[1] == "both_maps_table"  # "the strongest simple method"
    from_maps = [(x["new_map_table"]["brier"] - x["both_maps_table"]["brier"]) / (x["new_map_table"]["brier"] - x["ours"]["brier"]) for x in (a, b)]
    assert abs(from_maps[0] - 0.7) < 0.03 and abs(from_maps[1] - 1 / 2) < 0.03, from_maps  # "seven tenths of it ... and about half"
    r = by_region()
    yield f"most in the {r[0][0]} ({one(r[0][1])}) and the {r[1][0]} ({one(r[1][1])}). In the other regions it is {one(r[-1][1])} to {one(r[2][1])}."
    yield f"more often in {len(bad)} of {COUNTY['counties_20_surveys']} counties"
    yield " and ".join(f"{k} ({pct(c[k]['right_map_alone'])} against {pct(c[k]['right'])})" for k in bad[:2])
    m = COUNTY["gain_of_new_over_old_map_table"]
    assert m["low"] < 0 < m["high"]
    yield f"its error is {100 * m['gain']:.1f}% lower, with a range from {-100 * m['low']:.1f}% higher to {100 * m['high']:.1f}% lower"
    t = TREES["counties_held_back"]
    yield f"{d3(t['trees_and_surveys']['brier'])} against {d3(t['ours']['brier'])} with counties held back"
    yield f"found on {pct(SITE['ours']['range_held'])} of {SITE['sites']:,} sites"
    yield f"The grade was the same on 44% of the land. We get {pct(M['surveyed']['same_grade'])} too"
    yield f"about {pct(RATES['farmland_surveyed_both_grade'])} of England's farmland"
    yield f"{pct(FAR['over_5'])} of farmland is more than 5 km from any survey, and {pct(FAR['over_10'])} is more than 10 km"
    yield f"same side of the 3a line on {pct(TWICE['same_side_of_3a'])} of it"
    yield f"{pct(M['surveyed']['map_gives_no_grade'])} of the surveyed farmland"


def method():
    a, b = COUNTY["scores"], SURVEY["scores"]
    names = {"Knowing nothing: one number for all land": "one_number", "Believe the new map as it stands": "believe_the_map", "New map, turned into chances": "new_map_table", "Old map, turned into chances": "old_map_table", "Surveys near by, no map": "surveys_only",
             "New map and surveys near by": "new_map_and_surveys", "Old map and surveys near by": "old_map_and_surveys", "Both maps, turned into chances": "both_maps_table"}
    for n, k in names.items():
        yield f"| {n} | {d3(a[k]['brier'])} | {d3(b[k]['brier'])} |"
    yield f"| **This tool** | **{d3(a['ours']['brier'])}** | **{d3(b['ours']['brier'])}** |"
    for n, k in {"the new map, turned into chances": "gain_over_new_map_table", "the new map, every survey counted once": "gain_over_new_map_table_each_survey_once", "the old map and surveys near by": "gain_over_old_map_and_surveys",
                 "both maps, turned into chances": "gain_over_both_maps_table", "both maps, every survey counted once": "gain_over_both_maps_table_each_survey_once"}.items():
        yield f"| {n} | {span(COUNTY[k])} | {span(SURVEY[k])} |"
    for n, k in {"Tenths of the surveys, another draw": "another_draw", "Tenths, another draw, everything within 5 km left out": "gap_5_km", "Blocks of 100 km, everything within 5 km left out": "blocks"}.items():
        x = M["other_ways_of_holding_back"][k]
        yield f"| {n} | {span(x['gain_over_both_maps_table'])} | {span(x['gain_over_both_maps_table_each_survey_once'])} |"
    for r, x in COUNTY["by_region"].items():
        yield f"| {r} | {x['surveys']:,} | {span(x['gain'])} | {span(SURVEY['by_region'][r]['gain'])} |"
    yield f"or better, in {len(COUNTY['counties_where_both_maps_table_is_as_good'])} counties when they were held back and in {len(SURVEY['counties_where_both_maps_table_is_as_good'])} in the other test"
    s = tables.surveys()
    apart = int((np.abs(s["found"] - s["found_all"]) > 0.05).sum())
    yield f"more than 5 points apart for {apart} of the {M['surveyed']['surveys']:,} surveys"
    for n, k in {"Size of the site only": "size_only", "Believe the new map as it stands": "believe_the_map", "New map, turned into chances": "new_map_table", "Both maps, turned into chances": "both_maps_table"}.items():
        yield f"| {n} | {d3(SITE[k]['half_brier'])} | {d3(NEAR[k]['half_brier'])} |"
    yield f"| **This tool** | **{d3(SITE['ours']['half_brier'])}** | **{d3(NEAR['ours']['half_brier'])}** |"
    yield f"{pct(TWICE['same_side_of_3a'])} of them"
    yield f"{TWICE['squares_in_two_surveys']:,} squares of farmland"
    yield f"{M['surveyed']['surveys']:,} surveys, on {M['surveyed']['km2']:,} km²"
    yield f"On {pct(M['surveyed']['map_gives_no_grade'])} of the surveyed farmland"
    yield f"on 44% of the land, and we get {pct(M['surveyed']['same_grade'])}"
    yield f"on {pct(a['ours']['right'])} and {pct(b['ours']['right'])} of the land. The new map alone managed {pct(a['believe_the_map']['right'])}"
    yield f"in {', '.join(COUNTY['counties_where_table_is_as_good'][:-1])} and {COUNTY['counties_where_table_is_as_good'][-1]} when they were held back, and in {' and '.join(SURVEY['counties_where_table_is_as_good'])} in the other test"
    yield f"out of {COUNTY['counties_20_surveys']} counties"
    yield f"There are {SITE['sites']:,} surveys with a hectare"
    for n, k in {"new map's": "half_gain_over_new_map_table", "both maps'": "half_gain_over_both_maps_table"}.items():
        yield f"{n} chances is {span(SITE[k])} and {span(NEAR[k])}"
    yield f"held the result on {pct(SITE['ours']['range_held'])} and {pct(NEAR['ours']['range_held'])} of the sites"
    yield f"hardly move: {d3(SITE['ours_75']['half_brier'])} and {d3(SITE['ours_300']['half_brier'])} with counties"
    h, r, t = CHOICE["on_the_other_half"], CHOICE["range_over_settings"], TREES
    yield f"best of {CHOICE['settings_tried']} settings"
    yield f"other half, {CHOICE['halves']} times over"
    yield f"picked settings scored {d3(h['counties']['picked'])} and {d3(h['surveys']['picked'])}"
    yield f"ones we use scored {d3(h['counties']['used'])} and {d3(h['surveys']['used'])} on the same halves, and the new map's table {d3(h['counties']['new_map_table'])} and {d3(h['surveys']['new_map_table'])}"
    yield f"ran from {d3(r['counties'][0])} to {d3(r['counties'][1])} and from {d3(r['surveys'][0])} to {d3(r['surveys'][1])}"
    yield f"scored {d3(t['counties_held_back']['trees_and_surveys']['brier'])} with counties held back and {d3(t['surveys_held_back']['trees_and_surveys']['brier'])} with surveys held back, against {d3(t['counties_held_back']['ours']['brier'])} and {d3(t['surveys_held_back']['ours']['brier'])} for the plain sums"
    yield f"fell from 2.9% to {one(COUNTY['gain_over_both_maps_table']['gain'])} with counties held back, and from 6.7% to {one(SURVEY['gain_over_both_maps_table']['gain'])} near other surveys"
    yield f"more often in {len(worse())} counties, and it was 9 before"
    yield f"to a survey is {FAR['middle']} km, {pct(FAR['over_5'])} of farmland is more than 5 km away and {pct(FAR['over_10'])} more than 10 km"
    yield f"as much as {model.THIN:,} squares ({model.THIN / 4:g} hectares)"
    for thin, x in CHOICE["by_pull_of_the_table"].items():
        yield f"| {int(thin):,} squares{', used now' if int(thin) == model.THIN else ', used before' if thin == '2000' else ''} | {d3(x['counties']['all_land'])} | {d3(x['counties']['grade_4_or_5'])} | {d3(x['surveys']['all_land'])} | {d3(x['surveys']['grade_4_or_5'])} |"
    left = [M["surveyed"]["km2"] - x["where_the_tool_answers"]["km2"] for x in (COUNTY, SURVEY)]
    assert max(left) < 2 and all(abs(x["where_the_tool_answers"]["ours"] - x["scores"]["ours"]["brier"]) < 0.001 for x in (COUNTY, SURVEY))
    yield "changes no score by as much as 0.001"
    yield f"about {pct(RATES['farmland_without_a_chance'])} of England's farmland"
    yield f"{FIVE['surveys']} surveys, on {FIVE['km2_surveyed']:g} km²"
    none = {(p["new_map_says"], p["old_map_says"]): p for p in tables.both_maps() if p["surveys"] < model.FEWEST or p["km2_surveyed"] < model.LEAST}
    assert set(none) == {("5", "5"), ("5", "no grade"), ("1", "5"), ("3a", "5"), ("5", "1")}  # "five such pairs"
    yield f"{none['5', 'no grade']['surveys']} surveys, on {none['5', 'no grade']['km2_surveyed']:g} km²"
    x, y = COUNTY["grade_4_or_5"], SURVEY["grade_4_or_5"]
    yield f"On land that the new map calls grade 4 or 5, and where the tool gives a chance, the tool scores {d3(x['ours'])} and {d3(y['ours'])}, and both maps turned into chances {d3(x['both_maps_table'])} and {d3(y['both_maps_table'])}"
    pull = CHOICE["by_pull_of_the_table"][str(model.THIN)]
    yield f"With the land where it gives no chance put back in, the tool scores {d3(pull['counties']['grade_4_or_5'])} and {d3(pull['surveys']['grade_4_or_5'])}"
    yield f"falls by 63% over {model.REACH // 1000} km, and beyond {5 * model.REACH // 1000} km it does not count"
    yield f"kept between {pct(model.LOW)} and {pct(model.HIGH)}"
    yield f"Then we take the {model.ALIKE} past surveys"


LEFT = {"README.md": {"0.25", "86%", "45%", "100%"}, "docs/METHOD.md": {"80%", "0%", "100%", "40%", "60%", "45%"}}
"""Not results: a coin, and the example answer (held to the tool below). In METHOD, 8 in 10 as a percentage, the ends of a range, and what earlier
versions said on hill tops and moors."""


@pytest.mark.parametrize("name, phrases", [("README.md", readme), ("docs/METHOD.md", method)])
def test_every_number_is_the_measured_one(name, phrases):
    t = text(name)
    for p in phrases():
        assert p in t, p
        t = t.replace(p, " ")
    assert set(NUMBER.findall(t)) <= LEFT[name], sorted(set(NUMBER.findall(t)) - LEFT[name])


def test_the_example_in_the_readme_is_what_the_tool_says(capsys):
    assert cli.main(["check", "52.1, 0.1", "--hectares", "25"]) == 0
    said = capsys.readouterr().out
    block = (ROOT / "README.md").read_text(encoding="utf-8").split("```text\n")[1].split("```")[0]
    for line in block.splitlines():
        assert line in said, line


def test_the_page_has_every_county_and_the_measured_numbers():
    page = (ROOT / "docs/index.html").read_text(encoding="utf-8")
    assert "window.ready)await" not in page  # the check from scripts/check_page.py was taken out again
    for i, c in enumerate(tables.counties(), 1):
        assert f'<option value="{i}">{c}</option>' in page
    none, every = SITE["map_says_none"], SITE["map_says_all"]
    for x in (f"<b>{pct(none['found_half'])}</b><span>of {none['sites']:,} surveyed sites", f"<b>{pct(every['found_little'])}</b><span>of {every['sites']:,} surveyed sites", f"<b>{pct(COUNTY['scores']['believe_the_map']['right'])} and {pct(COUNTY['scores']['ours']['right'])}</b>"):
        assert x in page, x
    for k in ("ours", "both_maps_table", "new_map_table", "believe_the_map"):
        assert f"<b>{d3(COUNTY['scores'][k]['brier'])}</b>" in page
    for c, g in (("Cornwall", "3a"), ("County Durham", "3a"), ("Somerset", "3b"), ("England", "3a"), ("England", "3b")):
        assert re.search(rf"<span>{c}, map says {g}</span><div[^>]*></div><b>{pct(row(c, g)['found_3a_or_better'])}</b>", page), c
    for x in (COUNTY, SURVEY):
        for k in ("gain_over_both_maps_table", "gain_over_both_maps_table_each_survey_once", "gain_over_new_map_table"):
            assert span(x[k], "range ") in page, k
    south = COUNTY["by_region"]["London and South East"]["gain"]
    assert f"the tool did no better than the two maps alone in London and the South East, which has the most surveys: {span(south, 'range ')}" in page
    assert f"only {FIVE['surveys']} surveys looked at such land, on {FIVE['km2_surveyed']:g} km² in all England" in page and "no chance given: such land was hardly surveyed" in page
    assert f'"count":"{tool.COUNT}"' in page and "esc(DATA.count)" in page and "two maps speak" not in page
    assert page.index('<p id="what">') < page.index('<div id="map"') < page.index('<div class="legend">')  # what blue and grey mean is above the map, for a picture of the top of the page. The key must follow the map, or the map pictures lose it
    assert tool.POOR in page and f"only {M['surveyed']['by_new_map']['6']['km2']:.0f} km² that the map calls grade 5 was surveyed" in page
    cells = page.split("<h2>What both maps say together</h2>")[1].split("</table>")[0]
    for p in tables.both_maps():
        if p["old_map_says"] != "no grade" and p["found_3a_or_better"] is not None:
            assert f">{pct(p['found_3a_or_better'])}<span" in cells and f"{pct(p['low'])} to {pct(p['high'])}<br>{p['surveys']:,} surveys" in cells


def test_the_sources_are_named_in_their_own_words():
    said = ("© Department for Environment, Food & Rural Affairs copyright and/or database right 2024. All rights reserved.", "© Natural England copyright. Contains Ordnance Survey data © Crown copyright and database right 2026.",
            "Source: Office for National Statistics licensed under the Open Government Licence v.3.0")
    page = (ROOT / "docs/index.html").read_text(encoding="utf-8").replace("&amp;", "&")
    for x in said:
        assert x in page.split("<footer>")[1].split("</footer>")[0] and x in text("DATA-LICENCES.md").replace("> ", ""), x
    assert f"addAttribution('{said[2]}')" in page  # so that it is on every picture of the map


def test_the_words_keep_the_house_rules():
    for name in ("README.md", "docs/METHOD.md", "DATA-LICENCES.md", "CITATION.cff", "docs/index.html"):
        t = (ROOT / name).read_text(encoding="utf-8")
        assert "\u2014" not in t and "\u2013" not in t, name
    first = text("README.md")[:900]
    assert "never gives the grade of a field" in first and "does not replace a survey" in first
