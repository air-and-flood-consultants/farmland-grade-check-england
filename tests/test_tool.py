import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

from farmland_grade import cli, tables, tool
from farmland_grade.model import CELL, PULL, REACH, alike, nearby, outcome

ROOT = Path(__file__).resolve().parents[1]


def box(e, n, side):
    return {"type": "Polygon", "coordinates": [[[e, n], [e + side, n], [e + side, n + side], [e, n + side], [e, n]]]}


# --- the sums


def test_one_survey_moves_the_chance_less_with_distance():
    middle, more, weight = np.array([[250.0, 250.0]]), np.array([0.5]), np.array([1.0])
    got = nearby([[250, 250], [250 + REACH, 250], [250 + 5 * REACH + CELL, 250]], middle, more, weight)
    far = np.exp(-1)
    assert np.allclose(got, [0.5 / (1 + PULL), 0.5 * far / (far + PULL), 0])


def test_no_surveys_near_by_changes_nothing():
    assert nearby([[0, 0]], np.empty((0, 2)), np.empty(0), np.empty(0)).tolist() == [0]


def test_alike_weighs_a_tenth_in_share_like_a_doubling_in_size():
    got = alike(0.5, 10, [0.5, 0.6, 0.5, 0.9], [10, 10, 21, 10], many=3)
    assert got.tolist() == [0, 1, 2]


def test_outcome_counts():
    o = outcome([0, 0.05, 0.1, 0.5, 1])
    assert o["little"] == 0.4 and o["half"] == 0.4 and o["low"] <= o["middle"] <= o["high"]


def test_the_quick_sum_in_the_test_is_the_same_as_the_tools():
    for x in ("scipy", "pandas"):
        pytest.importorskip(x)
    sys.path.insert(0, str(ROOT / "scripts"))
    from methods import quick_nearby

    rng = np.random.default_rng(0)
    xy, p = rng.uniform(0, 60_000, (300, 2)), tables.pieces()
    middle, more, weight = rng.uniform(0, 60_000, (80, 2)), rng.normal(0, 0.3, 80), rng.random(80)
    assert np.allclose(nearby(xy, middle, more, weight), quick_nearby(xy, middle, more, weight))
    real = np.array([[545_000, 258_000], [180_000, 40_000], [400_000, 600_000]], float)
    assert np.allclose(nearby(real, p["middle"], p["more"], p["weight"]), quick_nearby(real, p["middle"].astype(float), p["more"], p["weight"]), atol=1e-5)


# --- the tables


def test_the_tables_fit_each_other():
    s, p, r = tables.surveys(), tables.pieces(), np.array(tables.rates()["rates"], float)
    assert len(s["survey"]) == len(set(s["survey"])) == 4405
    assert p["survey"].max() < len(s["survey"]) and len(tables.counties()) == 47
    known = np.isfinite(r)
    assert r.shape == (6, 7) and (r[known] > 0).all() and (r[known] < 1).all()
    names, old = ("1", "2", "3a", "3b", "4", "5"), ("1", "2", "3", "4", "5", None, "no grade")  # the old map has no sixth grade
    enough = {(x["new_map_says"], x["old_map_says"]) for x in tables.both_maps() if x["surveys"] >= 10 and x["km2_surveyed"] >= 1}
    assert len(enough) == 31 and all(known[i, j] == ((a, b) in enough) for i, a in enumerate(names) for j, b in enumerate(old))
    assert {y for y in s["year"] if y} == set(range(1988, 2000))
    known = s["found"][np.isfinite(s["found"])]
    assert len(known) == 4111 and known.min() >= 0 and known.max() <= 1


def test_the_county_table_is_whole_and_every_row_has_its_caution():
    rows = tables.by_county()
    assert len(rows) == 48 * 7 and {r["county"] for r in rows} == {"England", *tables.counties()}
    for r in rows:
        assert r["read_this"]
        assert (r["found_3a_or_better"] is None) == (r["surveys"] < 10)
        if r["low"] is not None:
            assert r["low"] <= r["found_3a_or_better"] <= r["high"]
    england = next(r for r in rows if r["county"] == "England" and r["new_map_says"] == "any")
    assert abs(england["km2_surveyed"] - sum(r["km2_surveyed"] for r in rows if r["county"] != "England" and r["new_map_says"] == "any")) < 3


def every_square():
    """Every surveyed square of farmland, from the published tables alone: survey, grade found, new map, old map and county."""
    where, survey, grade = tables._surveyed()
    farm = grade <= 6
    e, n = (where[farm] % tables.WIDE) * 50 + 25, (where[farm] // tables.WIDE) * 50 + 25
    return survey[farm].astype(int), grade[farm] <= 3, *(tables.at(k, e, n) for k in ("new", "old", "county"))


def test_what_each_survey_found_is_counted_on_all_of_its_squares():
    s, (survey, good, new, _, county) = tables.surveys(), every_square()
    both = (new >= 1) & (new <= 6) & (county > 0)
    for use, found, size in ((both, "found", "hectares"), (np.ones(len(good), bool), "found_all", "hectares_all")):
        many, best = np.bincount(survey[use], minlength=4405), np.bincount(survey[use], good[use], 4405)
        some = many > 0
        assert np.allclose(s[found][some], best[some] / many[some], atol=6e-5) and np.allclose(s[size][some], many[some] / 4)
        assert np.isnan(s[found][~some]).all()


def test_the_two_maps_table_is_what_surveys_found_and_not_the_models_table():
    survey, good, new, old, county = every_square()
    old = np.where((old == 0) | (old > 5), 7, old)
    names, seen = {"1": 1, "2": 2, "3a": 3, "3b": 4, "4": 5, "5": 6}, 0
    for r in tables.both_maps():
        use = (new == names[r["new_map_says"]]) & (old == (7 if r["old_map_says"] == "no grade" else int(r["old_map_says"]))) & (county > 0)
        assert r["surveys"] == len(np.unique(survey[use])) and abs(r["km2_surveyed"] - use.sum() / 400) < 0.051 and r["read_this"]
        if r["surveys"] < 10:
            assert r["found_3a_or_better"] is None
            continue
        assert abs(r["found_3a_or_better"] - good[use].mean()) < 6e-4 and r["low"] <= r["found_3a_or_better"] <= r["high"]
        seen += 1
    assert seen == 34


def test_a_dot_on_the_page_says_the_same_as_the_tool():
    """The popup of a survey and the tool's answer for a site inside it come from the same squares."""
    page = (ROOT / "docs/index.html").read_text(encoding="utf-8")
    dots = json.loads(page.split("const DATA=")[1].split(";\n")[0].replace("<\\/", "</"))["surveys"]
    s = tables.surveys()
    known = np.flatnonzero(np.isfinite(s["found"]))
    assert len(dots) == len(known) == 4111
    assert [[d[2], d[8], d[9]] for d in dots] == [[s["found"][i], s["found_all"][i], s["hectares_all"][i]] for i in known]


def test_the_table_beats_believing_the_map_on_the_published_surveys():
    s = tables.surveys()
    ok = np.isfinite(s["found"])
    assert np.average(np.abs(s["expected"] - s["found"])[ok], weights=s["hectares"][ok]) < 0.35
    assert np.corrcoef(s["expected"][ok], s["found"][ok])[0, 1] > 0.5  # expected was worked out with the survey held back


def test_the_page_holds_the_same_chances_as_the_tool():
    k, rng = np.load(ROOT / "data/km.npz"), np.random.default_rng(11)
    none, some, poor = k["chance"] == 255, (k["chance"] > 0) & (k["chance"] < 255), k["poor"] > 0
    for which, many in ((some & ~poor, 20), (some & poor, 10), (some & (k["bare"] > 0), 10), (none, 10)):
        row, col = np.nonzero((k["farm"] >= 80) & which)
        seen = 0
        for i in rng.permutation(len(row)):
            at = row[i], col[i]
            try:
                r = tool.check(boundary=box(80_000 + 1000 * int(col[i]), 5_000 + 1000 * int(row[i]), 1000))
            except tool.CannotAnswer as why:
                assert none[at] == ("No chance is given here" in str(why)), why
                seen += bool(none[at])
            else:
                if r["already_surveyed"]["surveys"]:
                    continue
                assert not none[at] and abs(r["chance"]["expected_share_3a_or_better"] - (int(k["chance"][at]) - 1) / 200) < 0.006
                assert (tool.POOR in r["read_this"]) == bool(poor[at])
                assert any("is left out, because land of that kind was hardly surveyed" in x for x in r["read_this"]) == bool(k["bare"][at])
                seen += 1
            if seen == many:
                break
        assert seen == many


# --- one site


def test_an_ordinary_site():
    r = tool.check("52.1, 0.1", 25)
    c = r["chance"]
    assert r["site"]["county"] == "Cambridgeshire"
    assert c["found_half_or_more"] + c["found_in_between"] + c["found_under_a_tenth"] == c["alike_surveys"] == 150
    assert 0 < c["expected_share_3a_or_better"] < 1 and c["share_range_8_in_10"][0] <= c["share_range_8_in_10"][1]
    assert tool.NOT_A_GRADE in r["read_this"] and tool.NOT_FIELD in r["read_this"]
    assert any("circle" in x for x in r["read_this"])


def test_a_place_a_grid_reference_and_a_boundary_agree():
    e, n = tables.to_grid().transform(0.1, 52.1)
    a, b = tool.check("52.1, 0.1", 25), tool.check(f"{e:.0f}, {n:.0f}", 25)
    assert abs(a["chance"]["expected_share_3a_or_better"] - b["chance"]["expected_share_3a_or_better"]) < 0.01
    m = tool.check(boundary=json.dumps({"type": "FeatureCollection", "features": [{"type": "Feature", "properties": {}, "geometry": box(e - 250, n - 250, 500)}]}))
    assert m["site"]["hectares"] == 25 and abs(a["chance"]["expected_share_3a_or_better"] - m["chance"]["expected_share_3a_or_better"]) < 0.05


def test_a_postcode_without_a_space_is_the_same_place():
    a, b = tool.place("PE132AB"), tool.place("pe13 2ab")
    assert a == b and a["name"] == "PE13 2AB"
    assert abs(a["e"] - 546_000) < 6_000 and abs(a["n"] - 309_000) < 6_000  # Wisbech, not Peterborough


@pytest.mark.parametrize("where, size, words", [
    ("", 5, "Say where"), ("PE13", 5, "only part of a postcode"), ("CF10 3AT", 5, "not a postcode in use in England"), ("ZZ99 9ZZ", 5, "not a postcode in use"),
    ("somewhere nice", 5, "not a full postcode"), ("12, 13", 5, "does not look like a place in England"), ("51.8, -3.2", 5, "not in England"), ("55.95, -3.19", 5, "not in England"),
    ("53.0, 0.7", 5, "not in England"), ("SW1A 1AA", 5, "built-up"), ("52.1, 0.1", None, "size of the site"), ("52.1, 0.1", "", "size of the site"), ("52.1, 0.1", "big", "number of hectares"),
    ("52.1, 0.1", 0.5, "1 hectare or more"), ("52.1, 0.1", -3, "1 hectare or more"), ("52.1, 0.1", float("nan"), "1 hectare or more"), ("52.1, 0.1", 90_000, "more than this tool takes"),
])
def test_what_it_cannot_answer_it_says_in_words(where, size, words):
    with pytest.raises(tool.CannotAnswer, match=words):
        tool.check(where, size)


@pytest.mark.parametrize("shape, words", [
    ("not json", "could not be read"), ({"type": "Point", "coordinates": [0.1, 52.1]}, "no polygon"), ({"type": "Polygon", "coordinates": [[[52.1, 0.1], [52.2, 0.1], [52.2, 0.2], [52.1, 0.1]]]}, "latitude before longitude"),
    ({"type": "Polygon", "coordinates": [[[100, 10], [101, 10], [101, 11], [100, 10]]]}, "not in Britain"), (box(545_000, 258_000, 20), "1 hectare or more"), ([], "could not be read"),
])
def test_bad_boundaries(shape, words):
    with pytest.raises(tool.CannotAnswer, match=words):
        tool.check(boundary=shape)


def test_a_site_across_the_scottish_border_says_what_was_left_out():
    r = None
    for n in range(646_000, 657_000, 250):  # along the border by Berwick
        new, county = (tables.at(k, [392_000 + x for x in range(25, 1000, 50)] * 20, [n + y for y in range(25, 1000, 50) for _ in range(20)]) for k in ("new", "county"))
        out = ((new == 0) & (county == 0)).mean()
        if 0.1 < out < 0.4:
            r = tool.check(boundary=box(392_000, n, 1000))
            break
    assert r and any("outside England" in x for x in r["read_this"])


def test_a_surveyed_site_shows_its_survey_first_and_leaves_it_out_of_the_sums():
    s = tables.surveys()
    where, survey, grade = tables._surveyed()
    i = int(np.nanargmax(np.where(np.array(s["hectares"]) < 300, s["hectares"], np.nan)))
    mine = np.flatnonzero((survey == i) & (grade <= 6))
    spot = where[mine[len(mine) // 2]]
    e, n = int(spot % tables.WIDE) * 50 + 25, int(spot // tables.WIDE) * 50 + 25
    r = tool.check(f"{e}, {n}", 5)
    assert s["survey"][i] in [x["survey"] for x in r["already_surveyed"]["surveys"]]
    assert "already lies in a detailed survey" in r["read_this"][0]
    assert r["nearest_other_survey_km"] > 0


def test_far_from_any_survey_it_says_so_first():
    k = np.load(ROOT / "data/km.npz")
    row, col = np.nonzero((k["farm"] >= 90) & (k["near"] >= 60))  # 15 km or more
    r = tool.check(boundary=box(80_000 + 1000 * int(col[0]), 5_000 + 1000 * int(row[0]), 1000))
    assert r["nearest_other_survey_km"] > 10 and r["read_this"][0].startswith("Take care: the nearest other survey")
    assert r["how_good"]["test"] == "with no survey for at least 5 km"


@pytest.mark.parametrize("where, least, most", [("52.9101, 0.8315", 10, 11), ("54.7030, -2.5600", 5, 10)])
def test_far_surveys_still_move_the_chance_and_it_never_says_they_do_not(where, least, most):
    """Norfolk and Cumbria: the first line once said that only the two maps count there, while surveys moved the chance by about 20 points."""
    r = tool.check(where, 50)
    assert least < r["nearest_other_survey_km"] < most and abs(r["chance"]["moved_by_nearby_surveys"]) > 0.15
    first = r["read_this"][0]
    assert first.endswith(tool.COUNT) and "nearest other survey" in first and f"up to {5 * REACH // 1000} km" in tool.COUNT
    assert not any(x in " ".join(r["read_this"]).lower() for x in ("only the two maps", "say little", "maps alone"))


HIGH = {"Cross Fell": "54.7030, -2.4870", "Scafell Pike": "54.4542, -3.2116", "Helvellyn": "54.5271, -3.0167", "Whernside": "54.2275, -2.4030", "Kinder Scout": "53.3850, -1.8730", "High Willhays": "50.6850, -4.0100"}


@pytest.mark.parametrize("name", HIGH)
def test_a_hill_top_gets_no_number(name):
    """Both maps say grade 5, and only 9 surveys ever looked at such land."""
    with pytest.raises(tool.CannotAnswer, match="No chance is given here. .* grade 5 on both maps, and only 9 surveys .* Only a survey can tell"):
        tool.check(HIGH[name], 50)
    k = np.load(ROOT / "data/km.npz")
    lat, lon = map(float, HIGH[name].split(","))
    e, n = tables.to_grid().transform(lon, lat)
    assert k["chance"][int(n - 5_000) // 1000, int(e - 80_000) // 1000] == 255  # grey on the page


def test_a_moor_with_no_grade_on_the_old_map_gets_no_number_either():
    """35 surveys touched such land, but only 0.4 km2 of it in all."""
    k = np.load(ROOT / "data/km.npz")
    row, col = np.nonzero((k["farm"] >= 190) & (k["bare"] == 100) & (k["thin"] == 67) & (k["chance"] == 255))
    with pytest.raises(tool.CannotAnswer, match="No chance is given here. .* grade 5 on the new map with no grade on the old one, and only 35 surveys"):
        tool.check(boundary=box(80_000 + 1000 * int(col[-1]), 5_000 + 1000 * int(row[-1]), 1000))


def test_no_chance_reaches_a_comparison_with_its_reason():
    r = tool.compare([{"name": "fell", "where": HIGH["Cross Fell"], "hectares": 50}, {"name": "field", "where": "52.1, 0.1", "hectares": 25}])
    assert [x["name"] for x in r["sites"]] == ["field"] and "grade 5 on both maps" in r["no_answer"][0]["why"]


def test_a_site_partly_on_such_land_says_what_is_left_out():
    k = np.load(ROOT / "data/km.npz")
    row, col = np.nonzero((k["farm"] >= 190) & (k["bare"] >= 20) & (k["bare"] <= 40) & (k["chance"] < 255) & (k["near"] >= 12) & (k["thin"] == 65))
    r = tool.check(boundary=box(80_000 + 1000 * int(col[0]), 5_000 + 1000 * int(row[0]), 1000))
    assert any("is left out, because land of that kind was hardly surveyed" in x and "grade 5 on both maps, and only 9 surveys" in x for x in r["read_this"])
    assert r["maps"]["hectares_with_a_chance"] < 0.85 * r["maps"]["graded_hectares"]


# --- several sites, and counties


def test_compare_sorts_and_keeps_the_ones_without_an_answer(tmp_path, capsys):
    (tmp_path / "in.csv").write_text("Name,Where,Hectares\nA,\"52.1, 0.1\",25\nB,\"50.6, -4.5\",40\nC,\"51.8, -3.2\",10\nD,\"52.5, 1.0\",\n", encoding="utf-8-sig")
    assert cli.main(["compare", str(tmp_path / "in.csv"), "--csv", str(tmp_path / "out.csv")]) == 0
    assert "No answer for C" in capsys.readouterr().out
    with open(tmp_path / "out.csv", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 4 and all(r["read_this"] for r in rows)
    share = [float(r["expected_share_3a_or_better"]) for r in rows if r["expected_share_3a_or_better"]]
    assert share == sorted(share) and len(share) == 2
    assert {r["name"] for r in rows if r["no_answer"]} == {"C", "D"}


def test_compare_refuses_nonsense(tmp_path, capsys):
    (tmp_path / "x.csv").write_text("place\nKent\n")
    assert cli.main(["compare", str(tmp_path / "x.csv")]) == 2
    assert "column names" in capsys.readouterr().err
    assert cli.main(["compare", str(tmp_path / "none.csv")]) == 1
    assert "Could not open" in capsys.readouterr().err
    with pytest.raises(tool.CannotAnswer):
        tool.compare([])


@pytest.mark.parametrize("name, want", [("kent", "Kent"), ("Durham", "County Durham"), ("London", "Greater London"), ("England", "England"), ("Isle of Wight", "Isle of Wight")])
def test_county_names(name, want):
    r = tool.county(name)
    assert r["county"] == want and len(r["table"]) == 7


def test_every_county_answers_and_a_district_is_refused():
    for c in tables.counties():
        assert tool.county(c)["county"] == c
    for bad in ("Leeds", "", "Yorkshire"):
        with pytest.raises(tool.CannotAnswer, match="not one of the 47"):
            tool.county(bad)


def test_command_line(capsys):
    assert cli.main(["county", "Somerset"]) == 0
    assert "not the grade of any field" in capsys.readouterr().out
    assert cli.main(["check", "52.1, 0.1", "--hectares", "25", "--json"]) == 0
    assert json.loads(capsys.readouterr().out)["chance"]["alike_surveys"] == 150
    assert cli.main(["check", "52.1, 0.1"]) == 2
    assert "size of the site" in capsys.readouterr().err
    assert cli.main(["check", "--boundary", "nowhere.geojson"]) == 1


def test_mcp_passes_the_reason_on():
    pytest.importorskip("mcp")
    import asyncio

    from mcp.server.mcpserver.exceptions import ToolError

    from farmland_grade import mcp_server

    assert {t.name for t in asyncio.run(mcp_server.server.list_tools())} == {"check_site", "compare_sites", "county_table"}
    with pytest.raises(ToolError, match="size of the site"):
        mcp_server.check_site("52.1, 0.1")
    with pytest.raises(ToolError, match="not one of the 47"):
        mcp_server.county_table("Leeds")
    assert mcp_server.check_site("52.1, 0.1", 25)["chance"]["alike_surveys"] == 150
