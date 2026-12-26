# Method

## The question

A detailed soil survey grades farmland as 1, 2, 3a, 3b, 4 or 5. Grades 1, 2 and 3a are the "best and most versatile". This tool gives the chance that a
survey of a site would find 3a or better. It learns from surveys that were made, on land where two national maps said the same as they say here.
It never gives a grade.

## Data

| Data | What we take from it |
|---|---|
| Defra's Predictive Agricultural Land Classification Map, final version of March 2026 ("the new map") | grades 1, 2, 3a, 3b, 4 and 5 |
| Provisional Agricultural Land Classification, published from 1967 to 1974 ("the old map", called the 1970s map elsewhere) | grades 1 to 5, with one grade 3 |
| Detailed surveys made after 1988, Natural England | 46,981 outlines from 4,405 surveys |

Everything is put on squares of 50 m. The middle of the square decides. A square with two surveys takes the later one. This happened on
1,328 squares of farmland, and the two surveys were on the same side of the 3a line on 96% of them. That is about as well as anything could do.

The surveys name years from 1988 to 1999. Two have an odd year, which we show as unknown. There are 4,111 surveys, on 2,006 km², where both the survey and the
new map give a grade. On 13% of the surveyed farmland the new map gives no grade, because it shows woodland, water or built-up land. That land is not
scored, and the tool gives no chance for it.

Two checks of the reading. The shares of England in each grade match Table 1 of Defra's summary report to 0.1 points. The method report says the map has the same grade
as the surveys on 44% of the land, and we get 44%.

What a survey found is counted on every one of its squares, in each table, on the page and in the scores for whole sites. For the sums we use the land that the new map
grades too, because the chance is about that land. The dots on the page, and the tool's answer for a site already surveyed, count all the farmland of the survey. The two
figures are more than 5 points apart for 475 of the 4,111 surveys. Both are in `data/surveys.csv.gz`, as `found` and `found_all`.

Counties are the ones people know, built from councils. Greater London includes the City. There are 47.

## What Defra's report already shows

The report on the new map (project RDE118, version 2, July 2025, pages 42 to 51) compares it with the same surveys, by grade, for England as a whole. It
treats the surveys as independent of the map. They may not be wholly so. A first version of the map was compared with other data and then adjusted, and the report quotes two
surveys in west Cornwall to confirm a rule about wind. If that shaped the final map, the map will look a little better on these surveys than it would elsewhere. The report does not
say whether the version it scored was the final one. It has no figures by county, for "3a or better", or for a site.

## The sums

**1. A table.** For each pair of grades, new map and old map, we take the share of surveyed land that was 3a or better. To fit the sums, each survey gives at most
100 squares, drawn at random, and each square stands for its share of the survey. Pairs with little surveyed land are pulled towards the
share for the new map's grade alone. The pull weighs as much as 100 squares (25 hectares), which is the most that one survey gives. So this table, in `data/rates.json`, is not quite what the surveys found.
That is in `data/both_maps.csv`, counted on every square and not pulled, and it is the one on the page.

**Where there is no answer.** A pair of grades gets no chance from the tool if fewer than 10 surveys looked at such land, or if they covered less than 1 km² of it. There are five such pairs. Two of them matter:
grade 5 on both maps (9 surveys, on 0.5 km²), and grade 5 on the new map with no grade on the old one (35 surveys, on 0.4 km²). The other three are 1 with 5, 3a with 5 and 5 with 1, new map first. Together the five are
about 8% of England's farmland. The surveys near by are not carried on to such land. If it is more than half of the farmland on a site, or of a square on the page, no chance is given. If it is less, it is left out and the
answer says how much it was. The page's table still shows what surveys found for a pair with 10 surveys or more, with its range and its area.

**2. Surveys near by.** Each survey is cut into pieces of 2 km. For each piece we work out how much more or less best land it found than the table said. The
chance at a place moves by the average of those differences. A piece counts less with distance: it falls by 63% over 6 km, and beyond 30 km it does not count.
Where there are few pieces the move shrinks towards nothing. Chances are kept between 1% and 99%. So even where the nearest survey is more than 10 km away, surveys can move the
chance by many points. The command line gives the figure from the two maps alone beside it.

**3. Whole sites.** The chance is averaged over the farmland of the site. Then we take the 150 past surveys most like it, in expected share and in size. A tenth in
share counts as much as a doubling in size. What those surveys found is the answer: how many found half or more, how many next to none, and
the range that held 8 in 10 of them. The expected share of each past survey was worked out with that survey held back.

If a survey lies on the site itself, the tool shows what it found and leaves it out of the sums.

## The test

Two tests, because there are two situations.

- **Whole county held back.** Every county in turn, with every survey in it and all others within 5 km. This is a place where nobody has surveyed.
- **Surveys held back.** A tenth of the surveys at a time, with everything within 500 m. This is a place with other surveys near by.

The gap is measured from every square of the held-back surveys. The Brier score is the average squared gap between the chance and what was found (1 or 0). Lower is better.
It is worked out on at most 100 squares of each survey, weighted so that land counts by area. Whole sites, below, use every square.

| Method | Whole county held back | Surveys held back |
|---|---|---|
| Knowing nothing: one number for all land | 0.251 | 0.250 |
| Believe the new map as it stands | 0.335 | 0.335 |
| New map, turned into chances | 0.218 | 0.217 |
| Old map, turned into chances | 0.221 | 0.220 |
| Surveys near by, no map | 0.238 | 0.220 |
| New map and surveys near by | 0.211 | 0.199 |
| Old map and surveys near by | 0.213 | 0.201 |
| Both maps, turned into chances | 0.204 | 0.203 |
| **This tool** | **0.199** | **0.190** |

Ranges come from drawing whole counties, or whole surveys, again 1,000 times.

| The tool's error is lower than | Whole county held back | Surveys held back |
|---|---|---|
| both maps, turned into chances | 2.8% (0.9% to 4.8%) | 6.4% (4.7% to 8.0%) |
| both maps, every survey counted once | 0.6% (-0.8% to 2.1%) | 4.8% (4.0% to 5.8%) |
| the old map and surveys near by | 7.0% (5.0% to 9.0%) | 5.5% (4.2% to 6.8%) |
| the new map, turned into chances | 8.8% (6.3% to 11.3%) | 12.3% (10.5% to 14.1%) |
| the new map, every survey counted once | 5.7% (3.6% to 7.8%) | 9.9% (8.6% to 11.1%) |

A figure below nought means that the tool did worse.

- **The strongest plain rival is both maps turned into chances.** It uses the same data, without the surveys near by. About seven tenths
  of the gain over the new map comes from it where a whole county is held back, and about half in the other test.
- Before the work began we set a tenth as the least gain worth having over the simple method, which was then the table of the new map alone. Over that, the tool passes a tenth
  near other surveys and misses it where a whole county is held back. Over both maps it misses a tenth in both tests.
- Where a whole county is held back, the surveys further away hardly add to both maps. With every survey counted once, the range takes in nothing at all.

Three other ways of holding back, to see whether this depends on the draw. The gain is over both maps turned into chances:

| Held back | By area | Every survey counted once |
|---|---|---|
| Tenths of the surveys, another draw | 6.5% (4.9% to 8.1%) | 4.8% (3.9% to 5.7%) |
| Tenths, another draw, everything within 5 km left out | 3.9% (2.4% to 5.6%) | 1.5% (0.5% to 2.4%) |
| Blocks of 100 km, everything within 5 km left out | 0.8% (-0.5% to 2.2%) | -0.4% (-1.3% to 0.6%) |

The further the nearest survey, the less the surveys add. With blocks of 100 km held back they add nothing we can measure.

By region, over both maps turned into chances, by area. The ranges come from drawing surveys again. Regions are made of whole counties, so all of Lincolnshire is in the East Midlands:

| Region | Surveys | Whole county held back | Surveys held back |
|---|---|---|---|
| East Midlands | 305 | 0.2% (-0.9% to 1.1%) | 0.8% (-1.6% to 3.2%) |
| East of England | 327 | 4.2% (1.8% to 6.9%) | 6.2% (3.2% to 10.0%) |
| London and South East | 1,194 | -1.1% (-3.1% to 0.7%) | 5.5% (1.9% to 8.7%) |
| North East | 318 | 8.5% (4.3% to 12.6%) | 15.3% (8.9% to 22.0%) |
| North West | 259 | 1.8% (-0.4% to 4.1%) | 3.2% (-3.1% to 9.3%) |
| South West | 624 | 4.8% (1.2% to 8.4%) | 10.0% (6.4% to 13.7%) |
| West Midlands | 382 | 3.8% (2.4% to 5.4%) | 5.8% (3.0% to 8.7%) |
| Yorkshire | 702 | 2.2% (0.4% to 4.6%) | 1.2% (-1.9% to 4.2%) |

- Both maps turned into chances did as well as the tool, or better, in 10 counties when they were held back and in 10 in the other test.
- The plain table of the new map did as well as the tool in Northamptonshire and Oxfordshire when they were held back, and in Hertfordshire and Leicestershire
  in the other test. That is out of 41 counties with at least 20 surveys.
- The tool was on the right side of the 3a line on 69% and 72% of the land. The new map alone managed 66%.

### Whole sites

There are 3,929 surveys with a hectare or more to compare. The table scores the chance that a site is best farmland on half or more. Counties are held back four at a time here,
to keep the run short.

| Method | Whole counties held back | Surveys held back |
|---|---|---|
| Size of the site only | 0.251 | 0.250 |
| Believe the new map as it stands | 0.325 | 0.325 |
| New map, turned into chances | 0.209 | 0.206 |
| Both maps, turned into chances | 0.193 | 0.191 |
| **This tool** | **0.190** | **0.174** |

- The gain over both maps' chances is 1.8% (-0.7% to 4.5%) and 9.1% (7.3% to 11.0%). So where no survey is near, a site gets no clear gain from the surveys further away.
- The gain over the new map's chances is 9.1% (5.1% to 12.7%) and 15.9% (13.8% to 18.2%).
- The 8 in 10 range held the result on 90% and 91% of the sites. It holds more than 80% because many sites are all best farmland or have none, and the range then ends exactly at 0% or 100%.
- With 75 or 300 similar surveys instead of 150 the scores hardly move: 0.191 and 0.190 with counties held back.
- When the tool said a thing was likely, it happened about that often. The tables are under `calibration` in `results/metrics.json`.

## Choosing the settings

There are three settings: the pull of the table, the reach of the surveys, and the shrinking where they are few. **They were chosen after first trials on all counties,
so the choice had seen the test.** To see what an honest choice would have scored, we picked the best of 30 settings on half of the counties and scored it on the other
half, 40 times over. The picked settings scored 0.198 and 0.191. The ones we use scored 0.198 and 0.190 on the same halves, and the new map's table 0.217 and 0.216.
Over all 30 settings the scores ran from 0.197 to 0.206 and from 0.189 to 0.193. So the choice makes little difference.

### Changed after a review

The first version pulled the table twenty times as hard, by 2,000 squares, and gave a chance everywhere. **A reviewer then found that it expected best farmland on about 40% to 60% of some hill tops.** Both maps
put them at grade 5. The hard pull had moved them to the average of all surveyed grade 5 land, most of which the old map had called 2 or 3, and surveys some kilometres away had raised it further. So two things were
changed, with the scores already seen: the tool gives no chance on land that was hardly surveyed, and the pull is lower. At first we refused only where there were fewer than 10 surveys, as in our tables. Moors and other land with no grade on the old map then still got about 45%, from slivers of about a
hectare in each of 35 surveys. So we added the limit of 1 km². This is what the pull does to the error, with everything else the same:

| The pull weighs as much as | Counties held back, all land | Counties held back, grade 4 or 5 | Surveys held back, all land | Surveys held back, grade 4 or 5 |
|---|---|---|---|---|
| 20 squares | 0.199 | 0.174 | 0.190 | 0.168 |
| 100 squares, used now | 0.199 | 0.175 | 0.190 | 0.168 |
| 500 squares | 0.199 | 0.180 | 0.190 | 0.169 |
| 2,000 squares, used before | 0.199 | 0.186 | 0.190 | 0.172 |
| 8,000 squares | 0.201 | 0.192 | 0.191 | 0.176 |

On all land it hardly matters. On land that the new map calls grade 4 or 5, less pull is better. It helps the simple rival, both maps turned into chances, a little more than the tool. So the tool's gain over that fell from 2.9% to 2.8% with counties held back, and from 6.7% to 6.4% near other
surveys. The new map alone is now on the right side more often in 11 counties, and it was 9 before. We took 100 and not 20 because it is
the weight of one survey. The other settings were left alone. Leaving the land without an answer out of the test changes no score by as much as 0.001, because so little of it was surveyed. That is also why no
test can say what is right there.

## Machine learning

Boosted trees were given both grades and the grades round about, and then moved by the surveys near by in the same way. They scored 0.197 with counties held back and
0.189 with surveys held back, against 0.199 and 0.190 for the plain sums on the same land. (Counties were held back four at a time here, to keep the run short.) That is too little to give up a table anyone can read.

## Where it is weak

- **Land unlike the surveyed land.** Surveys were made where development was proposed. The middle distance from farmland to a survey is 3.7 km, 38% of farmland is more than 5 km
  away and 14% more than 10 km. The test cannot say how good the chances are in the uplands, because hardly anyone surveyed there.
- **Grades 4 and 5.** Little of that land was surveyed, and only where development was proposed. On land that the new map calls grade 4 or 5, and where the tool gives a chance, the tool scores 0.174 and 0.167, and both maps turned into chances 0.176 and 0.176.
  With the land where it gives no chance put back in, the tool scores 0.175 and 0.168, as in the table of pulls above. Those scores are for the few such places that were surveyed, not for hills and moors. The tool and the page say "Take care" there.
- **An old climate.** The new map follows the grading rules of 1988 and the climate figures issued with them, which describe 1941 to 1980. Nothing here allows for the climate
  since then.
- **Slope** was not tried as an extra, because the new map already uses it. The open National Soil Map would be the next thing to try, once its licence is clear.
- **The page** works by square kilometre and keeps chances to half a percent. For 150 squares drawn at random we compared it with the tool, and all of them agreed closely.

## About the court case in the README

The judgment is [2024] EWHC 295 (Admin). It was about one site and its evidence. What the README says is in paragraphs 6, 7, 9, 19, 20, 40 and 45. The council had refused permission, and
the inspector dismissed the appeal. Another judgment, [2023] EWHC 2842 (Admin), found no general duty to look for other sites. Nothing here is legal advice.
