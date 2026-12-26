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

Counties are the ones people know, built from councils. Greater London includes the City. There are 47.

## What Defra's report already shows

The report on the new map (project RDE118, version 2, July 2025, pages 42 to 51) compares it with the same surveys, by grade, for England as a whole. It
treats the surveys as independent of the map. They may not be wholly so. A first version of the map was compared with other data and then adjusted, and the report quotes two
surveys in west Cornwall to confirm a rule about wind. If that shaped the final map, the map will look a little better on these surveys than it would elsewhere. The report does not
say whether the version it scored was the final one. It has no figures by county, for "3a or better", or for a site.

## The sums

**1. A table.** For each pair of grades, new map and old map, we take the share of surveyed land that was 3a or better. Each survey gives at most
100 squares, drawn at random, and each square stands for its share of the survey. Pairs with little surveyed land are pulled towards the
share for the new map's grade alone. The pull weighs as much as 2,000 squares (500 hectares).

**2. Surveys near by.** Each survey is cut into pieces of 2 km. For each piece we work out how much more or less best land it found than the table said. The
chance at a place moves by the average of those differences. A piece counts less with distance: it falls by 63% over 6 km, and beyond 30 km it does not count.
Where there are few pieces the move shrinks towards nothing. Chances are kept between 1% and 99%.

**3. Whole sites.** The chance is averaged over the farmland of the site. Then we take the 150 past surveys most like it, in expected share and in size. A tenth in
share counts as much as a doubling in size. What those surveys found is the answer: how many found half or more, how many next to none, and
the range that held 8 in 10 of them. The expected share of each past survey was worked out with that survey held back.

If a survey lies on the site itself, the tool shows what it found and leaves it out of the sums.

## The test

Two tests, because there are two situations.

- **Whole county held back.** Every county in turn, with every survey in it and all others within 5 km. This is a place where nobody has surveyed.
- **Surveys held back.** A tenth of the surveys at a time, with everything within 500 m. This is a place with other surveys near by.

The Brier score is the average squared gap between the chance and what was found (1 or 0). Lower is better. Land counts by area.

| Method | Whole county held back | Surveys held back |
|---|---|---|
| Knowing nothing: one number for all land | 0.251 | 0.250 |
| Believe the new map as it stands | 0.335 | 0.335 |
| New map, turned into chances | 0.218 | 0.217 |
| Old map, turned into chances | 0.221 | 0.220 |
| Surveys near by, no map | 0.238 | 0.219 |
| New map and surveys near by | 0.210 | 0.199 |
| Old map and surveys near by | 0.213 | 0.201 |
| Both maps, turned into chances | 0.205 | 0.204 |
| **This tool** | **0.199** | **0.190** |

Ranges come from drawing whole counties, or whole surveys, again 1,000 times.

| The tool's error is lower than | Whole county held back | Surveys held back |
|---|---|---|
| the new map, turned into chances | 8% (6% to 11%) | 12% (11% to 14%) |
| the old map and surveys near by | 7% (4% to 9%) | 5% (4% to 7%) |
| both maps, turned into chances | 3% (1% to 5%) | 7% (5% to 8%) |

- Before the work began we set a tenth as the least gain worth having over the simple method. The tool passes that near other surveys and misses it where a whole county is held back.
- The strongest plain rival is both maps turned into chances. Where a whole county is held back, the surveys further away add only 3% to it.
- The plain table of the new map did as well as the tool in Hampshire, Northamptonshire and Oxfordshire when they were held back, and in Hertfordshire and Leicestershire
  in the other test. That is out of 41 counties with at least 20 surveys.
- The tool was on the right side of the 3a line on 69% and 71% of the land. The new map alone managed 66%.

### Whole sites

There are 3,929 surveys with a hectare or more to compare. The table scores the chance that a site is best farmland on half or more. Counties are held back four at a time here,
to keep the run short.

| Method | Whole counties held back | Surveys held back |
|---|---|---|
| Size of the site only | 0.251 | 0.250 |
| Believe the new map as it stands | 0.322 | 0.322 |
| New map, turned into chances | 0.208 | 0.205 |
| **This tool** | **0.189** | **0.173** |

- The gain over the new map's chances is 9% (6% to 13%) and 16% (14% to 18%).
- The 8 in 10 range held the result on 91% and 92% of the sites. It holds more than 80% because many sites are all best farmland or have none, and the range then ends exactly at 0% or 100%.
- With 75 or 300 similar surveys instead of 150 the scores hardly move: 0.189 and 0.188 with counties held back.
- When the tool said a thing was likely, it happened about that often. The tables are under `calibration` in `results/metrics.json`.

## Choosing the settings

There are three settings: the pull of the table, the reach of the surveys, and the shrinking where they are few. **They were chosen after first trials on all counties,
so the choice had seen the test.** To see what an honest choice would have scored, we picked the best of 18 settings on half of the counties and scored it on the other
half, 40 times over. The picked settings scored 0.199 and 0.191. The ones we use scored 0.199 and 0.190 on the same halves, and the new map's table 0.217 and 0.216.
Over all 18 settings the scores ran from 0.197 to 0.206 and from 0.189 to 0.193. So the choice makes little difference.

## Machine learning

Boosted trees were given both grades and the grades round about, and then moved by the surveys near by in the same way. They scored 0.197 with counties held back and
0.189 with surveys held back, against 0.199 and 0.190 for the plain sums on the same land. That is too little to give up a table anyone can read.

## Where it is weak

- **Land unlike the surveyed land.** Surveys were made where development was proposed. The middle distance from farmland to a survey is 3.7 km, 38% of farmland is more than 5 km
  away and 14% more than 10 km. The test cannot say how good the chances are in the uplands, because hardly anyone surveyed there.
- **Grades 4 and 5.** Little of that land was surveyed, and what was lies near towns.
- **An old climate.** The new map follows the grading rules of 1988 and the climate figures issued with them, which describe 1941 to 1980. Nothing here allows for the climate
  since then.
- **Slope** was not tried as an extra, because the new map already uses it. The open National Soil Map would be the next thing to try, once its licence is clear.
- **The page** works by square kilometre and keeps chances to half a percent. For 150 squares drawn at random we compared it with the tool: 148 agreed closely. In the other
  two the number of similar surveys differed by 3 and by 4 of 150.

## About the court case in the README

*Lullington Solar Park Ltd v Secretary of State* [2024] EWHC 295 (Admin) was about one site and its evidence. The map in it was made by consultants before Defra's new map
existed. Another judgment, *Bramley* [2023] EWHC 2842 (Admin), found no general duty to look for other sites. Nothing here is legal advice.
