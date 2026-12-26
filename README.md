# farmland-grade-check-england

**Before you pay for a soil survey: how likely is it to find best farmland on this site?**

> This tool never gives the grade of a field. Defra says its farmland map gives a broad view and is not suitable for single fields or sites.
> So the answer here is a chance, with a range, and it does not replace a survey.

Planning in England asks how good the farmland on a site is. Grades 1, 2 and 3a count as "best and most versatile". Few fields have an open
survey, so people argue from a map.

- **Developers have the problem.** One [solar farm in Derbyshire](https://assets.publishing.service.gov.uk/media/66012fd0f1d3a065f132ac6e/8_Lullington_Solar_Park_Ltd_v_Secretary_of_State_for_Levelling_Up__Housing_and_Communities__2024__EWHC_295__Admin_.pdf)
  was planned with a map, made by consultants, that showed the site as grade 3b apart from small slivers. The developer's own survey then found best farmland on
  48% of it. No other site had been surveyed, because of cost and practicality. The planning inspector called that "a significant omission", and the High Court let the refusal stand.
- **Councils have it too.** [North Somerset's paper of May 2026](https://n-somerset.gov.uk/sites/default/files/2026-05/best%20and%20most%20versatile%20agricultural%20land%20topic%20paper%20update%20-%20May%202026.pdf)
  uses Defra's new map to say which proposed housing sites are not best farmland. It adds that this is a guide only, and that detailed surveys may replace it.

This tool looks up what 4,111 real surveys found where the maps said the same thing.

- A **developer or land agent** compares sites before paying for surveys.
- A **planning officer** asks how much weight "the map says 3b" can bear in their county, and whether to ask for a survey.
- A **neighbourhood forum** checks what an applicant's map can and cannot show.

[Open the demo map](https://air-and-flood-consultants.github.io/farmland-grade-check-england/) · [Method](docs/METHOD.md) ·
[Data and licences](DATA-LICENCES.md)

## What we found

Share of surveyed land that turned out to be grade 3a or better, in England:

| Defra's new map says | Surveys found 3a or better | Range | Surveys |
|---|---|---|---|
| 1 | 81% | 75% to 86% | 536 |
| 2 | 72% | 69% to 74% | 1,982 |
| 3a | 55% | 52% to 57% | 2,130 |
| 3b | 30% | 27% to 33% | 2,307 |
| 4 | 25% | 19% to 30% | 586 |
| 5 | 40% | 30% to 51% | 329 |

- **"The map says 3b" does not settle it.** The new map puts 727 surveyed sites wholly below 3a. On 26% of them the survey found best farmland on
  half of the site or more. On 50% it found next to none (under a tenth).
- **"The map says 3a or better" does not settle it either.** It puts 1,548 surveyed sites wholly at 3a or better. On 15% of them the survey found next to none.
- **It differs by county.** Where the map says 3a, surveys found best farmland on 82% of the land in Cornwall and 25% in County Durham. Where it says 3b, they found it on 44% of the land in Somerset (range 25% to 60%). The page and
  the tool give the table for each of 47 counties, and say "too few" where there are fewer than 10 surveys.
- **The 1970s map still helps.** Where the new map says 3a and the old map says 2, surveys found best farmland on 74% of the land. Where the old map says 4, on 36%.
- Grade 5 looks odd. Little of it was surveyed (11 km²), nearly all near proposed development. Do not read much into it.

## How good is it?

We held surveys back, worked out the chances without them, and compared. The error is the Brier score: 0 is perfect, and 0.25 is what tossing a coin gives.
"Right side" is the share of land put on the right side of the 3a line.

| Method | Error, whole county held back | Right side | Error, other surveys near by | Right side |
|---|---|---|---|---|
| Believe the new map as it stands | 0.335 | 66% | 0.335 | 66% |
| New map, turned into chances | 0.218 | 66% | 0.217 | 66% |
| Old map, turned into chances | 0.221 | 65% | 0.220 | 65% |
| Surveys near by, no map | 0.238 | 58% | 0.219 | 65% |
| Old map and surveys near by | 0.213 | 66% | 0.201 | 69% |
| Both maps, turned into chances | 0.205 | 67% | 0.204 | 68% |
| **This tool: both maps and surveys near by** | **0.199** | **69%** | **0.190** | **71%** |

- **The gain is real but modest.** The simple method to beat is the new map turned into chances. With other surveys near by, the error is 12% lower (range 11% to 14%).
  With the whole county held back it is 8% lower (range 6% to 11%). We had set a tenth as the least worth having, so **it falls short in places without surveys.**
- **It does not win everywhere.** With the county held back, the new map alone was on the right side more often in 9 of 41 counties. The largest gaps were in
  Cornwall (76% against 63%) and Hampshire (72% against 62%).
- **For this one question the new map is not clearly better than the old one.** Turned into chances, its error is 1.4% lower, with a range from 1.7% higher
  to 5.0% lower. Only the new map tries to split grade 3 into 3a and 3b.
- **Machine learning is not used.** It gained very little: 0.197 against 0.199 with counties held back.
- **For whole sites**, the 8 in 10 range held what the survey found on 91% of 3,929 sites, so it is a little wide. It is often very wide, because
  many sites turn out to be nearly all best farmland or nearly none.

## Use it

Not a programmer? The [demo map](https://air-and-flood-consultants.github.io/farmland-grade-check-england/) needs nothing installed. Click a place and type the
size of the site. It works by square kilometre. The tool below works on the site itself.

You need [Python](https://www.python.org/downloads/) 3.10 or later and [Git](https://git-scm.com/downloads).

**Mac.** Open Terminal and type these three lines, one at a time:

```bash
python3 -m venv ~/farmland
source ~/farmland/bin/activate
pip install git+https://github.com/air-and-flood-consultants/farmland-grade-check-england
```

**Windows.** Open PowerShell and type these two lines:

```powershell
py -m venv $HOME\farmland
& $HOME\farmland\Scripts\python -m pip install git+https://github.com/air-and-flood-consultants/farmland-grade-check-england
```

In a new terminal later, a Mac needs the `source` line again first. On Windows, write `& $HOME\farmland\Scripts\farmland-grade` where the examples say
`farmland-grade`.

**One site.** Give a full postcode, or a latitude and longitude, and the size in hectares:

```bash
farmland-grade check "52.1, 0.1" --hectares 25
```

It answers (shortened):

```text
What a survey is likely to find: 86% of the farmland at grade 3a or better, on average.
  Of the 150 past surveys most like this site:
     134 found best farmland on half of the site or more
       8 found some, on a tenth to a half
       8 found next to none, under a tenth
  8 in 10 of them found between 45% and 100%.
```

A boundary is much better than a point. Save it from your mapping program as GeoJSON:

```bash
farmland-grade check --boundary site.geojson
```

**Several sites.** Make a spreadsheet with the columns `name`, `where` and `hectares`, and save it as CSV:

```bash
farmland-grade compare sites.csv --csv answers.csv
```

**One county.** Where the new map says a grade, what did surveys find?

```bash
farmland-grade county Somerset
```

Add `--json` at the end for every number.

### With an AI assistant

Claude, ChatGPT and other assistants can ask the same three questions through the Model Context Protocol (MCP), the common way to plug a program into
an assistant. Install it with this instead:

```bash
pip install "farmland-grade-check-england[mcp] @ git+https://github.com/air-and-flood-consultants/farmland-grade-check-england"
```

On Windows, start that line with `& $HOME\farmland\Scripts\python -m pip` instead of `pip`. Then add a local server that runs the command
`farmland-grade-mcp`.

## What is new here

- **Defra's own report already tested the new map against these surveys**, for England as a whole. The grade was the same on 44% of the land. We get 44% too. The
  report is with the [map's data](https://environment.data.gov.uk/dataset/a817d96f-271d-487b-89ad-48d271f931aa). It gives no figures by county, none for "3a or better",
  and no chance for a site. Those are what this tool adds.
- [Natural England's likelihood maps](https://publications.naturalengland.org.uk/category/5208993007403008) of 2017 show land with a high, moderate or low
  likelihood of best farmland. They are PDF maps for strategic planning, with three classes.
- [LandTech](https://land.tech/blog/the-agricultural-land-classification-map-just-got-an-upgrade-and-it-matters-for-every-greenfield-site-youre-looking-at) explains
  what the new map means for developers. It gives no figures for how often the map is right.
- [Cranfield University](https://meetingorganizer.copernicus.org/EGU25/EGU25-19972.html) has reported a machine learning grade map. We found no open file of it.

We did not find an open tool that gives the chance for a site, or the record by county. If you know of one, please open an issue and we will link to it.

## Limits

- **It cannot say that a survey is not needed.** Even where the chance is low, some surveys found best farmland on most of the site.
  [Government advice](https://www.gov.uk/government/publications/agricultural-land-assess-proposals-for-development/guide-to-assessing-development-proposals-on-agricultural-land)
  says predictive maps are not suitable for single fields or sites.
- **The surveys lie where development was proposed**, often near towns. They cover about 2% of England's farmland. The hills are hardly tested.
- **Far from a survey it is weaker.** 38% of farmland is more than 5 km from any survey, and 14% is more than 10 km away. There the tool says so in its first line.
- **The surveys are from 1988 to 1999.** Surveys made since then for planning applications are not in the national file. Ask the council for those.
- **Surveys disagree a little with each other.** Where two covered the same land, they were on the same side of the 3a line on 96% of it.
- **The new map gives no grade for some surveyed fields**, 13% of the surveyed farmland. It calls them woodland, water or built-up. The tool gives no chance there.
- **A postcode is only the middle of its area**, to about 100 m. In the country that area can be kilometres wide.
- **Slope was not tried as an extra.** Defra's map already uses it.
- It covers England only, and sites from 1 to 2,000 hectares. It says nothing about soil health, today's crops or a changing climate.

## Rebuild it

`data/` holds the tables the tool needs. To build them again, clone the repo and give a folder outside it, with about 2 GB free:

```bash
pip install -e ".[build,mcp,test]"
python scripts/fetch_maps.py --raw <folder>
python scripts/fetch_places.py --raw <folder>
python scripts/build_grid.py --raw <folder>
python scripts/build_samples.py --raw <folder>
python scripts/choose.py --raw <folder>
python scripts/evaluate.py --raw <folder>
python scripts/try_trees.py --raw <folder>
python scripts/build_data.py --raw <folder>
python scripts/make_map.py
pytest
```

## Licence

Code: Apache 2.0. Data: Open Government Licence v3.0, see [DATA-LICENCES.md](DATA-LICENCES.md). Made by
[Air & Flood Consultants](https://www.airandfloodconsultants.co.uk).
