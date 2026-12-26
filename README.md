# farmland-grade-check-england

**Before you pay for a soil survey: how likely is it to find best farmland on this site?**

> This tool never gives the grade of a field. Defra says its farmland map gives a broad view and is not suitable for single fields or sites.
> So the answer here is a chance, with a range, and it does not replace a survey.

Planning in England asks how good the farmland on a site is. Grades 1, 2 and 3a count as "best and most versatile". Few fields have an open
survey, so people argue from a map.

- **Developers have the problem.** For one [solar farm in Derbyshire](https://assets.publishing.service.gov.uk/media/66012fd0f1d3a065f132ac6e/8_Lullington_Solar_Park_Ltd_v_Secretary_of_State_for_Levelling_Up__Housing_and_Communities__2024__EWHC_295__Admin_.pdf)
  the developer surveyed its own site, and nearly half of it was best farmland. It surveyed nowhere else, because of cost and practicality, and assumed that other grade 3 land
  near by was much the same. The planning inspector accepted that the whole area could not be surveyed, but called the lack of any other survey work "a significant omission".
  Permission was refused, and a challenge in the High Court failed in 2024.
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

- **"The map says 3b" does not settle it.** The new map puts 713 surveyed sites wholly below 3a. On 26% of them the survey found best farmland on
  half of the site or more. On 51% it found next to none (under a tenth).
- **"The map says 3a or better" does not settle it either.** It puts 1,497 surveyed sites wholly at 3a or better. On 15% of them the survey found next to none.
- **It differs by county.** Where the map says 3a, surveys found best farmland on 82% of the land in Cornwall and 25% in County Durham. Where it says 3b, they found it on 44% of the land in Somerset (range 25% to 60%).
  On all surveyed land, whatever the map says, it is 54% in Cornwall, 28% in County Durham and 50% in England. The page and
  the tool give the table for each of 47 counties, and say "too few" where there are fewer than 10 surveys.
- **The 1970s map still helps.** Where the new map says 3a and the old map says 2, surveys found best farmland on 74% of the land (range 71% to 78%).
  Where the old map says 4, on 34% (range 29% to 40%). The page has the whole table.
- **Grade 5 looks odd.** Little of it was surveyed (11 km²), and only where development was proposed. Do not read it as a figure for hills and moors.
- **On about 8% of England's farmland the tool gives no chance**, because land graded like that was hardly surveyed. Most of it is grade 5 on both maps, high moors among it. Only 9 surveys looked at
  such land, on 0.5 km² in all. The tool says so in words, and the map shows it in grey.

## How good is it?

We held surveys back, worked out the chances without them, and compared. The error is the Brier score: 0 is perfect, and 0.25 is what tossing a coin gives.
"Right side" is the share of land put on the right side of the 3a line.

| Method | Error, whole county held back | Right side | Error, other surveys near by | Right side |
|---|---|---|---|---|
| Believe the new map as it stands | 0.335 | 66% | 0.335 | 66% |
| New map, turned into chances | 0.218 | 66% | 0.217 | 66% |
| Old map, turned into chances | 0.221 | 65% | 0.220 | 65% |
| Surveys near by, no map | 0.238 | 58% | 0.220 | 64% |
| Old map and surveys near by | 0.213 | 66% | 0.201 | 69% |
| Both maps, turned into chances | 0.204 | 68% | 0.203 | 68% |
| **This tool: both maps and surveys near by** | **0.199** | **69%** | **0.190** | **72%** |

**Much of the gain comes from simply reading the two maps together**, which anyone can do with the table on the page: about seven tenths of it where a whole county is held back,
and about half where other surveys are near by. The rest comes from the surveys near by, which are this tool's own addition. This is how much lower the tool's error is than that
of each simple method, with ranges. A figure below nought means that the tool did worse.

| The tool's error is lower than for | Whole county held back | Other surveys near by |
|---|---|---|
| Both maps, turned into chances (the strongest simple method) | 2.8% (0.9% to 4.8%) | 6.4% (4.7% to 8.0%) |
| The same, every survey counted once whatever its size | 0.6% (-0.8% to 2.1%) | 4.8% (4.0% to 5.8%) |
| New map alone, turned into chances | 8.8% (6.3% to 11.3%) | 12.3% (10.5% to 14.1%) |
| The same, every survey counted once whatever its size | 5.7% (3.6% to 7.8%) | 9.9% (8.6% to 11.1%) |

- **The surveys near by help a little where there are some, and hardly at all where none is within 5 km.** We had set a tenth as the least worth having. Over both maps
  they do not reach it in either test. With a county held back and every survey counted once, the gain cannot be told from nothing.
- **It differs by region.** With other surveys near by, they lower the error most in the North East (15.3%) and the South West (10.0%). In the other regions it is 0.8% to 6.2%.
  With whole counties held back, the tool did no better than the two maps alone in London and the South East, which has the most surveys (1,194): -1.1% (-3.1% to 0.7%).
- **It does not win everywhere.** With the county held back, the new map alone was on the right side more often in 11 of 41 counties. The largest gaps were in
  Cornwall (76% against 62%) and Hampshire (72% against 62%).
- **For this one question the new map is not clearly better than the old one.** Turned into chances, its error is 1.4% lower, with a range from 1.7% higher
  to 5.0% lower. Only the new map tries to split grade 3 into 3a and 3b.
- **Machine learning is not used.** It gained very little: 0.197 against 0.199 with counties held back, four at a time.
- **For whole sites**, the 8 in 10 range held what the survey found on 90% of 3,929 sites, so it is a little wide. It is often very wide, because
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
- **The surveys lie where development was proposed**, often near towns. They cover about 2% of England's farmland. The hills are hardly tested. Where
  the new map says grade 4 or 5, the tool and the page say "Take care". Where both maps say grade 5, they give no chance.
- **Far from a survey it is weaker.** 38% of farmland is more than 5 km from any survey, and 14% is more than 10 km away. The tool and the page say how far the nearest one is.
  Surveys up to 30 km away still count in the chance, the nearer the more. The tool also gives the figure from the two maps alone.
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
