"""Command line: farmland-grade check | compare | county"""

from __future__ import annotations

import argparse
import csv
import json
import sys

from . import __version__
from .tool import CannotAnswer, check, compare, county, pct, read_sites


def _list(shares: dict) -> str:
    return ", ".join(f"{k} {pct(v)}" for k, v in shares.items())


def _check(r: dict) -> None:
    s, c = r["site"], r["chance"]
    print(f"{s['name']}: {s['hectares']:,g} hectares, {s['county'] or 'county not known'}.")
    for x in r["already_surveyed"]["surveys"]:
        print(f"\nAlready surveyed: {pct(x['share_of_site'])} of the site, survey {x['survey']}, {x['year'] or 'year not known'}.")
        print(f"  It found: {_list(x['found'])}." + (f" {x['report']}" if x["report"] else " No link to the report is given in the data."))
    print("\nWhat the maps say (grade, share of the site):")
    print(f"  Defra's new map:       {_list(r['maps']['new_map'])}")
    print(f"  The old map (1970s):   {_list(r['maps']['old_map'])}. It has one grade 3.")
    if c:
        lo, hi = c["share_range_8_in_10"]
        print(f"\nWhat a survey is likely to find: {pct(c['expected_share_3a_or_better'])} of the farmland at grade 3a or better, on average.")
        print(f"  Of the {c['alike_surveys']} past surveys most like this site:")
        print(f"    {c['found_half_or_more']:>4} found best farmland on half of the site or more")
        print(f"    {c['found_in_between']:>4} found some, on a tenth to a half")
        print(f"    {c['found_under_a_tenth']:>4} found next to none, under a tenth")
        if "found_20_hectares_or_more" in c:
            print(f"    {c['found_20_hectares_or_more']:>4} would mean 20 hectares or more of it on a site this size")
        print(f"  8 in 10 of them found between {pct(lo)} and {pct(hi)}.")
        moved = c["moved_by_nearby_surveys"]
        points = round(abs(moved) * 100)
        print(f"  From the two maps alone: {pct(c['from_the_two_maps'])}. Surveys near by {'hardly changed that' if points == 0 else ('raised' if moved > 0 else 'lowered') + ' that by about ' + str(points) + (' point' if points == 1 else ' points')}. The nearest is {r['nearest_other_survey_km']:g} km away.")
        g = r["how_good"]
        print(f"\nHow good is it? In the test {g['test']}, on land {g['distance_km']} km from a survey, {pct(g['right_side_of_3a'])} of land was put on the right side of the 3a line.")
        if "county" in g:
            print(f"  In {g['county']['name']}: {pct(g['county']['right_side_of_3a'])}, from {g['county']['surveys']} surveys.")
    print("\nRead this:")
    for w in r["read_this"]:
        print(f"  {w}")


def _compare(r: dict) -> None:
    print(f"{'Site':<28}{'Hectares':>9}{'Expected':>10}{'8 in 10 found':>17}{'Half or more':>14}")
    for x in r["sites"]:
        print(f"{x['name'][:27]:<28}{x['hectares']:>9,g}{pct(x['expected_share_3a_or_better']):>10}{pct(x['range_low']) + ' to ' + pct(x['range_high']):>17}{str(x['of_150_alike_surveys_half_or_more']) + ' of 150':>14}")
    for x in r["no_answer"]:
        print(f"\nNo answer for {x['name']}: {x['why']}")
    print("\nRead this:")
    for w in r["read_this"]:
        print(f"  {w}")


def _county(r: dict) -> None:
    print(f"{r['county']}: where Defra's new map says a grade, how much of the land did surveys find to be 3a or better?\n")
    print(f"  {'New map says':<14}{'Surveys':>8}{'km2':>8}{'3a or better':>14}{'Range':>14}")
    for x in r["table"]:
        none = x["found_3a_or_better"] is None
        print(f"  {x['new_map_says']:<14}{x['surveys']:>8,}{x['km2_surveyed']:>8,.1f}{'too few' if none else pct(x['found_3a_or_better']):>14}{'' if none else pct(x['low']) + ' to ' + pct(x['high']):>14}")
    if "how_good" in r:
        g = r["how_good"]
        print(f"\nTested {g['test']}: {pct(g['right_side_of_3a'])} of land on the right side of the 3a line.")
        print(f"  Error {g['error']:.3f}, against {g['error_new_map_table']:.3f} for the new map alone turned into chances, and {g['error_both_maps_table']:.3f} for both maps without the surveys near by. Lower is better; knowing nothing gives 0.250.")
    print("\nRead this:")
    for w in r["read_this"]:
        print(f"  {w}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="farmland-grade", description="How likely is a soil survey to find best farmland (grade 3a or better) on a site in England? Not the grade of any field.")
    ap.add_argument("--version", action="version", version=__version__)
    sub = ap.add_subparsers(dest="ask", required=True)
    a = sub.add_parser("check", help="one site")
    a.add_argument("where", nargs="?", help='a full postcode, "latitude, longitude" or "easting, northing" (leave out with --boundary)')
    a.add_argument("--hectares", help="the size of the site")
    a.add_argument("--boundary", metavar="FILE", help="the site's outline as GeoJSON, instead of a place and a size")
    b = sub.add_parser("compare", help="several sites, from a CSV file with the columns name, where, hectares")
    b.add_argument("file")
    b.add_argument("--csv", metavar="FILE", help="write the answers to a spreadsheet")
    c = sub.add_parser("county", help="how the new map has fared against surveys in a county, or in England")
    c.add_argument("name")
    for s in (a, b, c):
        s.add_argument("--json", action="store_true", help="every number, for another program")
    x = ap.parse_args(argv)
    try:
        if x.ask == "check":
            if x.boundary:
                with open(x.boundary, encoding="utf-8-sig") as f:
                    r = check(boundary=f.read())
            else:
                r = check(x.where, x.hectares)
        else:
            r = compare(read_sites(x.file)) if x.ask == "compare" else county(x.name)
    except CannotAnswer as e:
        print(e, file=sys.stderr)
        return 2
    except UnicodeDecodeError:
        print("The boundary could not be read. It must be GeoJSON text.", file=sys.stderr)
        return 2
    except OSError as e:
        print(f"Could not open {e.filename}: {e.strerror}.", file=sys.stderr)
        return 1
    print(json.dumps(r, indent=2, ensure_ascii=False)) if x.json else {"check": _check, "compare": _compare, "county": _county}[x.ask](r)
    if x.ask == "compare" and x.csv:
        try:
            with open(x.csv, "w", newline="", encoding="utf-8-sig") as f:
                w = csv.writer(f)
                keys = ["name", "where", "hectares", "county", "expected_share_3a_or_better", "range_low", "range_high", "of_150_alike_surveys_half_or_more", "of_150_alike_surveys_under_a_tenth", "new_map_3a_or_better", "share_already_surveyed", "nearest_other_survey_km", "no_answer", "read_this"]
                w.writerow(keys)
                for row in r["sites"]:
                    w.writerow([row.get(k, "") for k in keys])
                for row in r["no_answer"]:
                    w.writerow([row["name"], *[""] * 11, row["why"], r["read_this"][0]])
        except OSError as e:
            print(f"Could not write {x.csv}: {e.strerror}. Is it open in another program, or in a folder you cannot write to?", file=sys.stderr)
            return 1
        print(f"\nWritten: {x.csv}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
