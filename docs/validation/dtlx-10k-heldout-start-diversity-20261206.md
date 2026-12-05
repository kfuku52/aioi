# Initial-tree allocation on two held-out 10,000-copy families

One full-budget start reached a higher independently verified joint objective and lower unrooted RF than either two-start order in all four panels when selecting the better full-start reference. Every controlled comparison exceeded its registered competing-load ceiling. The observed direction does not establish a matched-resource effect. The default search policy was retained.

## Inputs and budget

Simulation D and E each contain 10,000 gene copies and 1,000 species, with 768 DNA sites and 256 amino-acid sites. Each family uses two seeded within-species randomizations of the same scaffold for its A and B starts. D has about 1.4% missing data with species clade structure. E has 16 synthetic genealogy grafts and about 8.6–8.9% missing data. Aioi 0.1.47-dev at source revision 41debb538928e7b4a06b5623824b06700e62b851 ran automatic-eta ML DTLX with GTR+R4 or LG+R4, all-root search, branch optimization and SPR. Each Shirokane Xeon 6966P-C panel retained its own eight physical cores on one NUMA node. This experiment compares Aioi search allocations on paired sequence types from two synthetic families.

Each arm targeted 1,800 seconds of whole elapsed. A full run used one start with an internal wall cap of 1,771 seconds. The two-start arms capped each start at 872.5 seconds and selected by independently verified joint objective, with A breaking an exact tie. Both run orders were registered. All 16 arms completed with 24 independently verified application exit-6 endpoints at their internal wall limits. All fitted eta values were zero. The table reports outer GNU elapsed and peak child RSS for each arm. The evaluation count sums the actual paid search work across the fit or fits within each arm. RF is the symmetric difference in unrooted splits against the generating tree. Lower RF is better. Its normalized denominator is 19,994.

| Panel | Allocation | Selected start | Verified joint objective | RF | Evaluations | Wall s | Peak GiB | Competing load |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| D DNA | full-A | A | -3562424.1536488417 | 14,862 | 8,161,296 | 1775.25 | 1.791 | 42.89% |
| D DNA | full-B | B | -3562254.2391626844 | 14,852 | 8,034,479 | 1775.21 | 1.784 | 27.96% |
| D DNA | half-AB | A | -3563001.917085425 | 14,868 | 10,959,969 | 1754.62 | 1.792 | 30.10% |
| D DNA | half-BA | A | -3563001.9074082077 | 14,868 | 10,959,989 | 1753.65 | 1.790 | 23.13% |
| D protein | full-A | A | -1579866.1575320794 | 14,992 | 4,983,664 | 1776.74 | 2.463 | 27.17% |
| D protein | full-B | B | -1577252.4943918253 | 14,964 | 5,067,567 | 1777.02 | 2.467 | 23.71% |
| D protein | half-AB | B | -1593582.8518512934 | 14,984 | 6,222,684 | 1761.43 | 2.468 | 35.46% |
| D protein | half-BA | B | -1593582.8518512934 | 14,984 | 6,307,270 | 1759.75 | 2.468 | 23.90% |
| E DNA | full-A | A | -3297027.834364132 | 15,258 | 7,752,543 | 1775.59 | 1.820 | 34.65% |
| E DNA | full-B | B | -3302621.9254744551 | 15,334 | 8,316,335 | 1775.90 | 1.854 | 28.29% |
| E DNA | half-AB | A | -3298715.9516729778 | 15,274 | 11,154,939 | 1754.30 | 1.803 | 30.35% |
| E DNA | half-BA | A | -3298718.5372762815 | 15,274 | 11,154,961 | 1754.88 | 1.801 | 28.14% |
| E protein | full-A | A | -1528907.5477729598 | 15,336 | 4,690,377 | 1777.47 | 2.480 | 43.85% |
| E protein | full-B | B | -1532602.5109524394 | 15,408 | 4,435,158 | 1776.93 | 2.478 | 36.90% |
| E protein | half-AB | B | -1545738.2983365627 | 15,418 | 5,747,151 | 1761.32 | 2.478 | 49.30% |
| E protein | half-BA | A | -1544343.6593410906 | 15,374 | 5,879,116 | 1760.86 | 2.480 | 31.90% |

All 16 full-versus-half comparisons met the 1,836-second arm maximum and 36-second consumed-time-pair gate. Actual estimated competing activity ranged from 23.13% to 49.30% against the registered 10% maximum, so zero of 16 comparisons qualified. Against the higher-objective full start, splitting reduced the objective by 747.67–16,830.75 and increased RF by 16–82 across the eight observed contrasts. In E DNA both split orders improved the observed objective and RF relative to the weaker full-B start. The recorded fit searches stopped at their wall ceilings, with zero convergence endpoints.

## Model fitting in the four higher-objective full runs

All four runs requested eight threads. Their runtime records reported one fitting worker, compact pattern classes and the shared native likelihood backend. The current branch-on path uses the serial fitting workspace. The timings below attribute time within each run. The sequence fit column includes its pruning work.

| Panel | Start | Sequence fitting, s | All native preparation, exclusive s | Serial fitting pruning, lower bound s |
| --- | --- | ---: | ---: | ---: |
| D DNA | B | 994.0 | 1,241.5 | 945.3 |
| D protein | B | 986.8 | 1,182.4 | 967.7 |
| E DNA | A | 1,040.1 | 1,260.3 | 992.1 |
| E protein | A | 1,006.6 | 1,193.0 | 987.0 |

The lower bound subtracts the exclusive fitting time and all exclusive sequence-evaluation time from the inclusive fit interval. This charges sequence evaluation outside fitting against the bound as well. The fit uses a compact pruning workspace, so the bound accounts for 76–83% of native preparation and at least 53% of whole elapsed across the four runs. The recorded attribution motivates a comparison of the existing four-category worker path on the same ordinary branch-on searches.

Jobs 134481081 and 134481113 collected the D panels. Initial E jobs 134481114 and 134481115 omitted all arms during NUMA placement setup. Their single registered replacements, 134481189 and 134481190, used the same inputs, runtime, commands and fit order, and ran all eight planned E arms. The initial omission receipts are retained. All four terminal archives and their 544 inventoried members passed SHA-256 verification. The first local aggregation used a Python version that lacks strict zip support. The same collector reran under Python 3.12, verified all 16 arm inventories and then sealed the full objective and resource ledger. Only after that seal was the independent truth archive opened for RF scoring.

[Machine-readable evidence](dtlx-10k-heldout-start-diversity-20261206.json.gz)
