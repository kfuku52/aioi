# First-round throughput across ten Triphyophyllum orthogroups

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

## Published build and integrated build

Shirokane mjobs 137602652 compared the published `1e727af1` (A)
and source tree `8b28cbd1` (B), built with GCC 13.2 Release by
137586275 and 137602551. B includes the four-site AVX DNA scaling
change in `bc087ffd`. This panel measures all changes together. Each input ran
once per build on eight pinned cores in the recorded order. Each
model had five AB and five BA tasks.

The [real-data panel](normal-search-timing-20261229.md) uses a
positive-branch start, DTLX ML, automatic η, seed 0, all roots,
no support, Viterbi derivation, screened sequence start, unrestricted
SPR with radius-four adaptive staging, stop gain one, SPR batching
on for protein only, NNI batching off and no FreeRate scale step.
Both arms used `--max-rounds 1`, 10¹² evaluations and an external
1,800 s ceiling. All 40/40 reached the round cap. Zero reached
a normal stop, were missing, failed or timed out.

The input manifest SHA-256 was
`b9403439b6845a2318c6a4f3b56ac9a1df188aeda5277b0d7a85286858f1fb94`.
Checks covered inputs, program and library inventories, mapped
CPU plugins, outputs, search traces and independently calculated
unrooted split distances. Every pair had mutual RF zero and equal
sequence, reconciliation and joint scores, tree, model parameters,
reconciliation state, outputs, trace and evaluation counts. These
real families have no known true tree. A / B entries are per arm.
Shared values are given once.

| Task | OG | Model | Tips × sites | Order | Wall s | CPU s | Peak GiB | Evaluations | Joint log L |
| ---: | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 35 | GTR+R4 | 600 × 1752 | AB | 32.11 / 24.41 | 53.16 / 41.40 | 0.389 / 0.389 | 162542 | -21924.698171 |
| 2 | 35 | LG+R4 | 600 × 584 | BA | 103.81 / 73.09 | 196.76 / 117.44 | 0.787 / 0.783 | 105510 | -15795.100497 |
| 3 | 38 | GTR+R4 | 524 × 2241 | BA | 48.16 / 40.53 | 67.16 / 64.73 | 0.567 / 0.566 | 157125 | -167035.266925 |
| 4 | 38 | LG+R4 | 524 × 747 | AB | 87.99 / 83.96 | 174.51 / 166.91 | 0.886 / 0.881 | 95419 | -124135.669721 |
| 5 | 43 | GTR+R4 | 493 × 1569 | BA | 75.16 / 78.35 | 96.90 / 98.18 | 0.841 / 0.841 | 148062 | -113815.325352 |
| 6 | 43 | LG+R4 | 493 × 523 | AB | 57.38 / 43.99 | 132.22 / 109.95 | 2.126 / 2.127 | 90097 | -65351.936713 |
| 7 | 42 | GTR+R4 | 502 × 1503 | AB | 29.44 / 26.41 | 46.28 / 44.82 | 0.399 / 0.397 | 141581 | -159099.718328 |
| 8 | 42 | LG+R4 | 502 × 501 | BA | 30.46 / 28.10 | 72.95 / 66.93 | 0.617 / 0.614 | 93251 | -81424.404382 |
| 9 | 65 | GTR+R4 | 407 × 1803 | BA | 19.49 / 17.55 | 37.04 / 35.33 | 0.569 / 0.569 | 100896 | -85156.793416 |
| 10 | 65 | LG+R4 | 407 × 601 | AB | 29.93 / 30.02 | 85.74 / 75.41 | 1.618 / 1.623 | 65190 | -61135.821324 |
| 11 | 50 | GTR+R4 | 457 × 2889 | AB | 43.69 / 41.09 | 98.64 / 92.10 | 1.374 / 1.375 | 115181 | -340720.648434 |
| 12 | 50 | LG+R4 | 457 × 963 | BA | 64.23 / 62.11 | 182.13 / 163.98 | 3.568 / 3.571 | 78184 | -200445.886997 |
| 13 | 67 | GTR+R4 | 401 × 1500 | AB | 32.29 / 24.22 | 63.58 / 60.77 | 0.645 / 0.646 | 91490 | -274287.762527 |
| 14 | 67 | LG+R4 | 401 × 500 | BA | 33.50 / 29.63 | 88.22 / 79.72 | 1.656 / 1.661 | 58713 | -193619.809630 |
| 15 | 56 | GTR+R4 | 434 × 2502 | BA | 31.64 / 29.92 | 67.19 / 63.26 | 1.152 / 1.154 | 125378 | -206330.875278 |
| 16 | 56 | LG+R4 | 434 × 834 | AB | 52.88 / 50.68 | 148.00 / 129.30 | 2.944 / 2.947 | 82327 | -130114.580643 |
| 17 | 57 | GTR+R4 | 431 × 2094 | AB | 12.79 / 12.69 | 26.49 / 25.42 | 0.571 / 0.569 | 129356 | -99492.273182 |
| 18 | 57 | LG+R4 | 431 × 698 | BA | 61.47 / 63.91 | 111.70 / 106.21 | 1.918 / 1.918 | 85493 | -50575.332954 |
| 19 | 68 | GTR+R4 | 400 × 1389 | BA | 33.18 / 28.26 | 39.92 / 43.12 | 0.576 / 0.575 | 103238 | -76832.447845 |
| 20 | 68 | LG+R4 | 400 × 463 | AB | 26.18 / 25.82 | 77.74 / 67.51 | 1.533 / 1.533 | 62212 | -44677.401496 |

| Model | Faster | Total wall s | Δ wall | Total CPU s | Δ CPU | Peak GiB | Exclusive sequence s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 9/10 | 357.95 / 323.43 | −9.64% | 596.36 / 569.13 | −4.57% | 1.374 / 1.375 | 97.19 / 76.25 |
| LG+R4 | 8/10 | 547.83 / 491.31 | −10.32% | 1269.97 / 1083.36 | −14.69% | 3.568 / 3.571 | 527.14 / 465.91 |

Exclusive sequence timings can include simultaneous workers.
Elapsed time rose for OG43 DNA and OG65 and OG57 protein.
OG35 contributed 30.72 s of the 56.52 s protein reduction.
Interpret the summed times as workload totals on shared nodes.
The round cap leaves convergence speed unresolved.

## Independent Apple silicon check

A separate M2 Max panel measured the [DNA identity change](dna-identity-neon-20261230.md)
alone. The source and build files match `ee1d9b30` and `97d45480`.
The same ten DNA cases used the settings above with eight threads,
alternating AB and BA from the first row, with a 15 s progress
interval. Each arm loaded its verified installed CPU plugin.
All 20/20 fits reached the round cap. There were no normal stops,
failures, timeouts or missing fits. Each pair matched on joint,
sequence and reconciliation scores, tree, search, evaluation counts,
model, state and output documents. Mutual RF was zero. Sequence
seconds are exclusive. Comparisons are within the platform.

| OG | Wall s | CPU s | Max MiB | Sequence s | Evaluations | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 15.81 → 15.17 | 23.08 → 22.36 | 520 → 524 | 7.30 → 6.67 | 162568 | -21924.698171 |
| 38 | 18.62 → 18.21 | 32.11 → 31.65 | 818 → 642 | 6.24 → 5.82 | 157326 | -167035.266939 |
| 43 | 14.23 → 14.24 | 30.25 → 30.35 | 1108 → 1046 | 4.48 → 4.42 | 147911 | -113815.325347 |
| 42 | 12.42 → 12.56 | 21.91 → 21.86 | 590 → 602 | 4.10 → 4.04 | 141372 | -159099.718328 |
| 65 | 9.17 → 8.90 | 18.57 → 18.34 | 734 → 825 | 2.34 → 2.19 | 101118 | -85156.811088 |
| 50 | 20.05 → 20.32 | 45.02 → 45.13 | 1641 → 1732 | 5.18 → 5.27 | 115008 | -340720.648432 |
| 67 | 11.32 → 11.24 | 27.35 → 27.38 | 751 → 711 | 2.00 → 1.89 | 91858 | -274287.730384 |
| 56 | 15.50 → 15.55 | 31.54 → 31.90 | 1370 → 1289 | 4.02 → 4.02 | 125200 | -206330.875293 |
| 57 | 7.12 → 7.24 | 14.12 → 14.40 | 773 → 742 | 1.66 → 1.66 | 129268 | -99492.273185 |
| 68 | 7.22 → 7.42 | 14.61 → 14.72 | 704 → 787 | 1.81 → 1.76 | 103427 | -76832.447852 |

Exclusive sequence time fell in nine of ten pairs, from 39.13 to
37.75 s in total (−3.53%). Wall fell from 131.46 to 130.85 s (−0.46%),
and CPU from 258.56 to 258.09 s (−0.18%). Only four pairs improved
in wall time. Peak RSS grew from 1,641 to 1,732 MiB. This confirms a
small sequence-phase saving with little change to overall elapsed time.
