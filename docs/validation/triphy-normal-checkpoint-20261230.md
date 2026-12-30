# Full-search checkpoint across ten Triphyophyllum orthogroups

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-06, RQ-08–12 and RQ-14

## Scope

Shirokane array 137599164 compares published `1e727af1` with
intermediate tree `6e3e1c90` (builds 137586275 and 137599162).
The panel and matched options are those of the
[one-round comparison](triphy-first-round-20261230.md), except
for 100,000 rounds and a 30,000 s external ceiling per fit.
The later integrated build in that report is a different treatment.
We use all completed pairs. Each pair shares eight pinned cores and
runs the two arms in sequence. Each input and model has one pair.

At 10:47 JST, 18/20 pairs had stopped normally and
2 remained open. There were no failed, timed-out,
missing or capped pairs. Open rows do not enter the totals.
Shared scores and rounds are shown once. CPU, elapsed and peak
RSS are A / B. RF is mutual because these real alignments have
no known true tree.

| Task | OG | Model | Tips × sites | Order | Wall s | CPU s | Peak GiB | Rounds | Joint log L |
| ---: | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 35 | GTR+R4 | 600 × 1752 | AB | 11649.79 / 4352.00 | 27535.05 / 9898.74 | 0.667 / 0.589 | 271 | -20449.212904 |
| 2 | 35 | LG+R4 | 600 × 584 | BA | 889.36 / 806.46 | 2882.33 / 2535.00 | 1.607 / 1.605 | 43 | -14711.450645 |
| 3 | 38 | GTR+R4 | 524 × 2241 | BA | running | — | — | — | — |
| 4 | 38 | LG+R4 | 524 × 747 | AB | 2387.86 / 2312.58 | 7977.71 / 7650.49 | 1.892 / 1.891 | 194 | -119824.725446 |
| 5 | 43 | GTR+R4 | 493 × 1569 | BA | 4981.09 / 5138.60 | 10739.46 / 10741.33 | 2.323 / 2.324 | 743 | -102086.846687 |
| 6 | 43 | LG+R4 | 493 × 523 | AB | 1260.46 / 1316.77 | 3440.75 / 3281.90 | 2.445 / 2.445 | 113 | -62236.944158 |
| 7 | 42 | GTR+R4 | 502 × 1503 | AB | 3801.20 / 3350.60 | 10908.06 / 10759.31 | 1.054 / 1.051 | 581 | -154285.662227 |
| 8 | 42 | LG+R4 | 502 × 501 | BA | 601.68 / 549.69 | 1483.54 / 1419.12 | 1.279 / 1.277 | 56 | -80258.702186 |
| 9 | 65 | GTR+R4 | 407 × 1803 | BA | 1121.96 / 1164.02 | 2586.42 / 2541.42 | 0.754 / 0.755 | 370 | -83026.126598 |
| 10 | 65 | LG+R4 | 407 × 601 | AB | 400.85 / 378.00 | 1187.28 / 1112.42 | 1.875 / 1.872 | 58 | -59964.394954 |
| 11 | 50 | GTR+R4 | 457 × 2889 | AB | 3665.49 / 3849.09 | 8180.91 / 8285.02 | 1.560 / 1.560 | 235 | -338872.728897 |
| 12 | 50 | LG+R4 | 457 × 963 | BA | 923.75 / 896.97 | 2750.27 / 2617.92 | 4.031 / 4.034 | 55 | -199087.781157 |
| 13 | 67 | GTR+R4 | 401 × 1500 | AB | 1195.98 / 1276.92 | 3029.77 / 3021.58 | 0.816 / 0.817 | 309 | -272855.536227 |
| 14 | 67 | LG+R4 | 401 × 500 | BA | 575.43 / 521.50 | 1573.41 / 1468.41 | 2.027 / 1.911 | 63 | -192633.687401 |
| 15 | 56 | GTR+R4 | 434 × 2502 | BA | 1770.22 / 1584.30 | 3473.46 / 3392.48 | 1.326 / 1.326 | 211 | -203663.448882 |
| 16 | 56 | LG+R4 | 434 × 834 | AB | 899.13 / 898.48 | 2373.86 / 2220.04 | 3.477 / 3.629 | 65 | -128828.227977 |
| 17 | 57 | GTR+R4 | 431 × 2094 | AB | 411.08 / 377.72 | 797.17 / 782.60 | 0.739 / 0.734 | 109 | -97660.648816 |
| 18 | 57 | LG+R4 | 431 × 698 | BA | 375.20 / 349.99 | 905.66 / 844.13 | 2.200 / 2.198 | 39 | -49854.506579 |
| 19 | 68 | GTR+R4 | 400 × 1389 | BA | running | — | — | — | — |
| 20 | 68 | LG+R4 | 400 × 463 | AB | 427.28 / 405.40 | 1155.81 / 1075.43 | 1.812 / 1.758 | 56 | -44047.268992 |

## Timing

| Model | Complete | Faster | Wall s | Δ wall | CPU s | Δ CPU | Peak GiB | Initial η = 0 search s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 8/10 | 4/8 | 28596.81 / 21093.25 | -26.24% | 67250.30 / 49422.48 | -26.51% | 2.323 / 2.324 | 24135.38 / 16871.29 |
| GTR+R4 excluding OG35 | 7/9 | 3/7 | 16947.02 / 16741.25 | -1.21% | 39715.25 / 39523.74 | -0.48% | 2.323 / 2.324 | 12905.27 / 12904.70 |
| LG+R4 | 10/10 | 9/10 | 8741.00 / 8435.84 | -3.49% | 25730.62 / 24224.86 | -5.85% | 4.031 / 4.034 | 6404.23 / 6180.39 |

The η = 0 interval is measured between search start and end
updates. The sensitivity row separates a family whose large
zero-length component supports [neutral SPR reuse](neutral-spr-20261230.md).
On OG35 DNA, sequence evaluation calls fell from 17,955,927 to
6,210,009 and inclusive sequence time fell from 7,530.2 to
1,585.7 s. Most of the aggregate DNA gain comes from this
family. Inclusive phase timings can overlap. Results from the
separate neutral-only comparison are excluded here.

## Equivalence

Input, runtime, mapped CPU libraries, commands and output archives
were checked. All 18 completed pairs had equal tree files, joint
and component scores, model, substitution parameters, reconciliation
state and output documents. Recomputed mutual RF was zero.
17 pairs also passed strict trace and search equality.

The strict check failed for OG35 DNA. Its final evaluation counter
changed from 118,963,910 to 118,963,844. A separate field-level
comparison found differences in 107 of 718 trace rows, confined to
the evaluation counter. All other trace fields and all other search
summary fields matched. This preserves the observed search at the
given ceiling. A tight evaluation budget can stop at a different
point.
