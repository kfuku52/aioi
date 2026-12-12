# Medium DTLX verification on Shirokane

These paired runs test individual changes. The published 0.1.56 and
0.1.57 comparison uses separate binaries and wall limits. Each pair
here shared eight pinned physical cores and the same inputs. The
builds used GCC 13.2 Release and the same double CPU BEAGLE library
within each comparison. Each timed command included model fitting,
topology search, branch optimization and final diagnostics. Both
versions requested eight threads with seed 0, ML, automatic η,
all roots, a screened sequence seed, adaptive radius-four SPR staging
and stop gain one. SPR batching was on for protein only.

Tables show baseline → candidate. Wall and process CPU times are in
seconds. Peak RSS is the largest per-process GNU time measurement in
MiB. Other CPU is estimated competing activity on the assigned cores.
RF is unrooted distance to truth for the 253-tip simulations and to the
initial tree for empirical Triphyophyllum / Ancistrocladus families.
All within-pair RF distances were zero. The [run records](linux-medium-freerate-20261213.json)
include the arguments, input and binary fingerprints, scores,
evaluation counts, tree and trace digests and individual times.

## x86-64 deferred branch partials

Build 135386122 compared `830cf5c0` against the source and test
changes in [`04d431c6`](flat-branch-defer-20261212.md). The
replacement measurement scripts checked the actual x86-64 architecture.
The original scripts required AArch64 and exited before measuring.
The retries used the original binaries. Each condition had one pair.

### Ordinary stops

Both methods stopped after two small unrestricted SPR rounds.
The 6,800 s wall and trillion-evaluation limits did not bind. Both
runs per model returned the same objective, fitted parameters and
search trace. DNA used 3,999,221 evaluations and reached
−118486.93821461417. Protein used 4,164,375 and reached
−77830.2756472904.

| Job | Tips | Model | Wall s | Saved | CPU s | Peak MiB | Other CPU | RF |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135400917.0 | 253 | GTR+R4 | 336.98 → 299.66 | 11.1% | 677.8 → 639.2 | 450.1 → 454.6 | 2.1 → 2.2 | 18 |
| 135400919.0 | 253 | LG+R4 | 536.86 → 477.02 | 11.1% | 988.2 → 914.8 | 609.3 → 599.0 | 3.3 → 2.8 | 18 |

### Empirical fixed budgets

All 14 pairs reached the 45,000-evaluation ceiling before 300 s, with
equal evaluation counts per pair. Observed wall time fell in all 14
pairs and CPU time fell by 5.1–23.4%. Other CPU activity differed,
so small elapsed differences are uncertain. The separate 493-tip
ordinary-stop comparisons were still in progress or queued at this
snapshot and contribute no timings to the table.

| Job | Tips | Model | Wall s | Saved | CPU s | Peak MiB | Other CPU | RF |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135400915.11 | 400 | GTR+R4 | 28.38 → 25.87 | 8.8% | 49.8 → 45.4 | 955.9 → 955.7 | 3.1 → 3.4 | 4 |
| 135400915.12 | 400 | LG+R4 | 57.40 → 52.15 | 9.1% | 80.4 → 75.9 | 1,573.9 → 1,573.8 | 2.4 → 2.3 | 78 |
| 135400916.17 | 493 | GTR+R4 | 40.24 → 29.65 | 26.3% | 64.6 → 49.5 | 1,390.5 → 1,390.5 | 2.7 → 3.3 | 2 |
| 135400916.18 | 493 | LG+R4 | 70.66 → 62.53 | 11.5% | 104.9 → 92.8 | 2,177.4 → 2,174.5 | 2.5 → 3.5 | 8 |
| 135400920.10 | 431 | LG+R4 | 45.41 → 44.20 | 2.7% | 69.5 → 66.0 | 1,956.2 → 1,955.0 | 3.3 → 4.1 | 6 |
| 135400920.7 | 401 | GTR+R4 | 40.03 → 35.14 | 12.2% | 77.0 → 68.9 | 1,090.4 → 1,090.2 | 3.0 → 1.3 | 6 |
| 135400920.8 | 401 | LG+R4 | 52.35 → 50.45 | 3.6% | 87.8 → 79.4 | 1,696.3 → 1,699.4 | 2.8 → 3.7 | 84 |
| 135400920.9 | 431 | GTR+R4 | 15.69 → 14.74 | 6.1% | 30.3 → 27.1 | 924.0 → 924.0 | 2.3 → 0.4 | 6 |
| 135400921.13 | 407 | GTR+R4 | 29.12 → 27.30 | 6.2% | 59.4 → 53.4 | 944.9 → 945.5 | 3.7 → 2.7 | 4 |
| 135400921.14 | 407 | LG+R4 | 49.81 → 46.61 | 6.4% | 79.5 → 70.7 | 1,658.5 → 1,659.1 | 2.8 → 3.8 | 92 |
| 135400921.15 | 434 | GTR+R4 | 42.83 → 40.46 | 5.5% | 87.5 → 77.5 | 1,949.3 → 1,949.3 | 2.5 → 2.0 | 6 |
| 135400921.16 | 434 | LG+R4 | 86.03 → 83.18 | 3.3% | 136.0 → 125.9 | 3,014.4 → 3,013.4 | 0.9 → 1.3 | 8 |
| 135400922.19 | 457 | GTR+R4 | 72.87 → 67.42 | 7.5% | 145.8 → 129.1 | 2,366.8 → 2,370.7 | 2.5 → 0.9 | 4 |
| 135400922.20 | 457 | LG+R4 | 89.69 → 86.10 | 4.0% | 148.2 → 134.0 | 3,652.5 → 3,656.5 | 2.4 → 3.5 | 80 |

## Neoverse N1 model fitting and branch checks

Build 135401026 compared `7cc994df` against a Linux AArch64 prototype
that partitions BEAGLE site patterns among eight workers. It applies
to eligible scalar and line-search model evaluations on 250–499 tips
with at least 256 patterns. Branch verification additionally requires
at least 400 tips, two million tip × pattern × state entries, and five
or more partial updates. Each worker prunes its own range. Scale
accumulation, root reductions and acceptance decisions stay ordered.
The 253-tip pairs exercise model fitting alone.

Each row averages two pairs in opposite orders. The empirical cases
had a 45,000-evaluation and 300 s limit. The simulations had a 120,000-
evaluation and 420 s limit. All 32 runs stopped on evaluation count.
All 16 pairs finished sooner with the prototype, at the cost of
3.4–25.7% more CPU time by condition. The largest peak RSS per
condition rose by less than 2 MiB. The 253-tip protein comparison
shared almost six cores with other work. The 400- and 493-tip DNA
pairs saw less than 0.4 competing cores per run.

| Job | Tips | Model | Wall s | Saved | CPU s | Peak MiB | Other CPU | RF |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135401027.11 | 400 | GTR+R4 | 40.43 → 29.04 | 28.2% | 80.2 → 100.8 | 956.6 → 957.2 | 0.3 → 0.2 | 4 |
| 135401027.12 | 400 | LG+R4 | 136.45 → 88.90 | 34.9% | 141.5 → 155.0 | 1,596.3 → 1,597.6 | 2.0 → 2.4 | 78 |
| 135401028.17 | 493 | GTR+R4 | 43.89 → 33.19 | 24.4% | 81.2 → 99.0 | 1,391.6 → 1,392.9 | 0.1 → 0.0 | 2 |
| 135401028.18 | 493 | LG+R4 | 144.24 → 100.59 | 30.3% | 213.1 → 232.1 | 2,234.2 → 2,235.6 | 0.6 → 0.7 | 8 |
| 135401029.7 | 401 | GTR+R4 | 126.00 → 89.67 | 28.8% | 141.6 → 165.8 | 1,091.2 → 1,091.9 | 3.7 → 3.7 | 6 |
| 135401029.8 | 401 | LG+R4 | 214.03 → 136.93 | 36.0% | 204.0 → 224.6 | 1,705.9 → 1,706.5 | 2.7 → 2.8 | 84 |
| 135401030.0 | 253 | GTR+R4 | 54.83 → 47.03 | 14.2% | 48.7 → 51.8 | 278.4 → 278.9 | 3.8 → 3.8 | 42 |
| 135401031.0 | 253 | LG+R4 | 292.01 → 258.94 | 11.3% | 106.4 → 110.0 | 424.9 → 425.9 | 5.9 → 5.9 | 52 |

Archive and member hashes were verified for every row of both
experiments. Branch-labelled trees and ordered traces were identical
within each condition, as were scores, fitted parameters, search work,
seed and rate diagnostics. The ARM prototype passed all 78 native
tests. These fixed-budget measurements do not establish ordinary-stop
speedups for ARM.
