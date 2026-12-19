# Terminal targets in a positive-η SPR scan

## Calculation

An internal target needs an outside message to score all targets
below it. At a leaf there are no descendants. The
[factored scorer](factored-x1-spr-20261219.md) can use the parent's
and grandparent's outside messages directly. The terms that bypass
the graft or the parent still contribute. All leaves mapped to the
same species have the same inside row for a given cut, so we also
cache that row. Each target keeps its own context and sequence score.

Each lane reserves space for an index per species-tree node. Only
observed terminal states can require two numerical rows apiece.
A first implementation allocated as if all states could be occupied
and failed the existing small-workspace test in build 136515287
(78/79 tests, no measured arms). The corrected bound uses the
smaller of the two leaf counts. Build 136516167 passed 79/79
native tests with the same workspace limit.

## Fixed-parameter searches on Shirokane

We repeated the [10,000-tip panel](../../benchmarks/streamed_spr/large_freerate_20261219.json)
using profile `positive-spr16-820000`. All searches include NNI and
the start of unrestricted SPR, with the root, branches and model
parameters fixed. The ceiling is one round, 820,000 evaluations or
3,200 s per run. The simulations have 1,000 species and use GTR+R4
or LG+R4 with D = 0.1, T = 0.1, L = 0.2 and η of 0.35 or 0.45,
respectively. See [the baseline](factored-x1-spr-20261219.md#experiment)
for lengths and provenance.

On December 19, 2026, each pair ran serially on eight physical
Neoverse-N1 cores, using GCC 13.2.0 Release, aioi 0.1.57-dev. A is
the factored build with message reuse (SHA-256 prefix `d1f8ba6c488a6ace`). B
adds direct terminal scores and the per-cut cache (`4c320dc5fada0b10`). The
ratio divides A wall time by B wall time. Other cores estimates
concurrent work on the assigned cores.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B graft scores |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136516168.1 | B DNA | Fixed | AB | 364.70 → 327.79 | 2089.69 → 1859.40 | 4070.12 → 4305.00 | 0.03 → 0.01 | 1.113× | 800003 |
| 136516168.2 | B DNA | Fixed | BA | 370.35 → 332.90 | 2094.42 → 1868.38 | 4070.19 → 4305.00 | 0.13 → 0.15 | 1.113× | 800003 |
| 136516169.1 | B AA | Fixed | BA | 416.76 → 375.29 | 2246.38 → 1999.28 | 6221.94 → 6434.56 | 0.43 → 0.32 | 1.111× | 800003 |
| 136516169.2 | B AA | Fixed | AB | 424.60 → 385.78 | 2235.72 → 2002.21 | 6221.94 → 6430.75 | 0.70 → 0.69 | 1.101× | 800003 |
| 136516170.3 | X1 B DNA | Fixed | BA | 481.93 → 417.36 | 2318.97 → 2070.71 | 4306.94 → 4543.75 | 1.28 → 0.98 | 1.155× | 800003 |
| 136516171.4 | X1 A AA | Fixed | BA | 496.34 → 457.10 | 2661.42 → 2422.35 | 7930.12 → 8148.25 | 0.68 → 0.76 | 1.086× | 800003 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,989,619.229547 | -36,536.768534 | -3,026,155.998080 | 2 | 118 |
| B AA | Fixed | -1,321,508.981077 | -36,627.397219 | -1,358,136.378296 | 2 | 118 |
| X1 B DNA | Fixed | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | Fixed | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

All 12 runs stopped at the evaluation limit. None were missing,
failed or timed out. Within every pair, the two scores, model, trace
and tree with branch lengths matched and RF was 0. Independent
full-site replays agreed within 4 × 10⁻⁹. Wall time fell by 7.9–13.4%
with 208.8–236.8 MiB of additional peak RSS. These times cover
partial searches.

## Direct score comparison

On Apple M2 Max with X1 A protein, all 949,000 scores from 48 cuts
were finite and each build repeated its scores exactly in reverse run
order. The two implementations differed in 79,576
positions, by at most 1.46 × 10⁻¹¹ log units. The best position was
the same. The largest absolute difference from 49 direct tree
evaluations was also 1.46 × 10⁻¹¹.
