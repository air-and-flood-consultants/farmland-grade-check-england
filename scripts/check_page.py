"""Compare the page's own sums with the tool, in a real browser.

    python scripts/check_page.py                         adds a check to docs/index.html. Open the page: the heading says how many agree.
    python scripts/check_page.py --show "52.1, 0.1" 25    opens the page at one place and size instead, to look at it
    python scripts/check_page.py --from "How good"        shows the page from that heading down, for a picture of the lower half
    python scripts/make_map.py                           writes the clean page again. Always do this afterwards.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from pyproj import Transformer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from farmland_grade import tool  # noqa: E402

JS = """<script>(async()=>{while(!window.ready)await new Promise(r=>setTimeout(r,50));const Q=%s;let ok=0,bad=[],open=0;map.setView=()=>map;map.fitBounds=()=>map;
for(const c of Q){const v=at(cell(...grid(c.at[0],c.at[1])));if(c.none||!v||v.chance===null){if(c.none&&v&&v.chance===null)ok++;else bad.push({page:v,tool:c});continue}const a=v?alike(v.chance,c.ha):null,far=v?Math.abs(v.chance-c.chance):9;if(v&&far<.006&&Math.abs(v.map-c.map)<.006&&Math.abs(v.near-c.near)<1.2&&Math.abs(a.half-c.half)<=3&&Math.abs(a.little-c.little)<=3&&Math.abs(a.low-c.low)<.06&&Math.abs(a.high-c.high)<.06)ok++;else bad.push({page:{...v,...a},tool:c})}
const texts=new Set();for(let i=0;i<=C.length;i++){$('go').value=i;$('go').dispatchEvent(new Event('change'));texts.add($('bars').textContent);if($('bars').textContent.startsWith(i?C[i-1]:'England')&&!$('bars').textContent.match(/NaN|undefined|null/))open++}
let dotsok=0;$('layer').value='surveys';for(let i=1;i<=C.length;i++){$('go').value=i;paint();if(dots.getLayers().length===S.filter(s=>s[5]===i).length)dotsok++}
const say=[];for(const[t,h]of[['52.1, 0.1',''],['52.1, 0.1','25'],['52.1, 0.1','0'],['51.8, -3.2','5'],['51.505, -0.14','5'],['SW1A 1AA','5'],['53.0, 0.7','5'],['54.7030, -2.4870','50'],['54.7030, -2.5600','50']]){$('at').value=t;$('ha').value=h;$('at').dispatchEvent(new Event('change'));say.push(t+' | '+h+' => '+$('answer').textContent.slice(0,330))}
document.body.innerHTML='<h1>'+ok+' of '+Q.length+' squares agree. '+open+' of '+(C.length+1)+' counties open, '+texts.size+' different. Dots right in '+dotsok+'.</h1><pre style="white-space:pre-wrap">'+say.join('\\n\\n')+'\\n\\n'+bad.slice(0,6).map(x=>JSON.stringify(x)).join('\\n\\n')+'</pre>'})()</script>"""
SHOW = "<script>(async()=>{while(!window.ready)await new Promise(r=>setTimeout(r,50));$('ha').value=%s;$('at').value=%s;$('at').dispatchEvent(new Event('change'))})()</script>"

FROM = "<script>(async()=>{while(!window.ready)await new Promise(r=>setTimeout(r,50));const h=[...document.querySelectorAll('h2')].find(x=>x.textContent.startsWith(%s));for(let e=h.previousElementSibling;e;e=e.previousElementSibling)e.style.display='none'})()</script>"


def questions(many: int = 150) -> list[dict]:
    """Squares of 1 km drawn at random, without a survey on them, answered by the tool with the square as the boundary."""
    k, rng, out = np.load(ROOT / "data/km.npz"), np.random.default_rng(5), []
    row, col = np.nonzero(k["farm"] >= 60)
    back = Transformer.from_crs(27700, 4326, always_xy=True)
    for i in rng.permutation(len(row)):
        e, n = 80_000 + 1000 * int(col[i]), 5_000 + 1000 * int(row[i])
        lon, lat = back.transform(e + int(rng.integers(20, 980)), n + int(rng.integers(20, 980)))
        try:
            r = tool.check(boundary={"type": "Polygon", "coordinates": [[[e, n], [e + 1000, n], [e + 1000, n + 1000], [e, n + 1000], [e, n]]]})
        except tool.CannotAnswer as why:
            if "No chance is given" in str(why):  # and not a square that is mostly sea or Wales
                out.append({"at": [lat, lon], "none": True})
            if len(out) == many:
                return out
            continue
        if r["already_surveyed"]["surveys"]:
            continue
        c, new = r["chance"], r["maps"]["new_map"]
        farm = sum(new.get(g, 0) for g in ("1", "2", "3a", "3b", "4", "5"))
        out.append({"at": [lat, lon], "ha": r["maps"]["hectares_with_a_chance"],"chance": c["expected_share_3a_or_better"], "map": sum(new.get(g, 0) for g in ("1", "2", "3a")) / farm, "near": r["nearest_other_survey_km"], "half": c["found_half_or_more"], "little": c["found_under_a_tenth"], "low": c["share_range_8_in_10"][0], "high": c["share_range_8_in_10"][1]})
        if len(out) == many:
            return out
    raise SystemExit("not enough squares")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--show", nargs=2, metavar=("PLACE", "HECTARES"))
    parser.add_argument("--from", dest="start", metavar="HEADING")
    ask = parser.parse_args()
    path = ROOT / "docs/index.html"
    page = path.read_text(encoding="utf-8")
    if "window.ready)await" in page:
        raise SystemExit("The page already has a check in it. Run scripts/make_map.py first.")
    if ask.start:
        path.write_text(page.replace("</body>", FROM % json.dumps(ask.start) + "</body>"), encoding="utf-8")
        return
    add = SHOW % (json.dumps(ask.show[1]), json.dumps(ask.show[0])) if ask.show else JS % json.dumps(questions())
    path.write_text(page.replace("</body>", add + "</body>"), encoding="utf-8")
    print("Open docs/index.html. Then run scripts/make_map.py to take the check out again.")


if __name__ == "__main__":
    main()
