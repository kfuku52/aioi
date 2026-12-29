# Reading retained LG source projections directly

30 December 2026 JST · aioi 0.1.74-dev · M1/M4/M6 · RQ-04–06,
RQ-08–12, RQ-14 and RQ-20

## Why this helps

After [retaining LG+R4 projections](lg-source-bank-20261230.md),
3,323 of 5,571 sampled `prepare_inside` stacks on Mosaic and 3,798 of
6,611 on Skew still included a memory copy. Each worker copied panel
hits to scratch even when the retained row was already in the right
layout. The new code resolves rows once per edge or block and borrows
completed projections for the duration of that block.

Only rows published before this block are readable through the view.
Misses use the existing computation and active buffers. A partial
write cannot create a hit. Restored roots can lack a saved row, so
lookup for both full and midpoint projections falls back independently.
Views expire before the next block. Admission, order of operations,
score checks, protected paths and the 6 GiB cache limit are unchanged.
No additional cache is allocated.

Tests mark scratch on known hits and check that the sentinel survives
and the results still match ordinary scoring, including a new active
set, incomplete pattern blocks and warm workers. The Mac Release
binary passed 121/121 CTests and the Shirokane build passed 92/92.
All [560 fresh five-method fits](../five_method_comparison.md)
matched the decoded-input control on scientific results.

## Shirokane, eight cores

Use the [fixed-root protocol](lg-source-bank-20261230.md#paired-searches).
Mosaic and Skew are simulated trees with 10,000 tips, 1,000 species and
768 amino acid sites. DTLX uses η = 0 and positive transfer, fitting
reconciliation and LG+R4 parameters and branches. On Shirokane A
uses the first cache implementation (tree `6711ae45`, build 137596096)
and B adds the views (`5c2a182f`, 137597584). Only the projection
implementation and tests differ. GCC 13.2 Release, local XFS, GNU
time and the same eight pinned Xeon 6966P-C cores per pair. Round
times measure the primary search from `round_start` to `search_end`.
RF is the unnormalized unrooted distance to the simulated truth.

The limits were one unrestricted round, 84,021,000 evaluations and
6,500 s per arm. All eight fits stopped at the evaluation limit
(exit 6), with none missing, failed or timed out. All four pairs
agreed on scores, tree with lengths, reconciliation state, model,
trace and search record. Mutual RF was zero.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137597585.1 | Mosaic LG+R4 | AB | 842.70 / 682.15 | 3177.69 / 2498.10 | 13.346 / 13.349 | 700.17 / 546.85 | -4247381.512406 | 186 |
| 137597585.2 | Mosaic LG+R4 | BA | 794.08 / 693.72 | 2803.71 / 2430.68 | 13.347 / 13.345 | 658.22 / 561.29 | -4247381.512406 | 186 |
| 137597585.3 | Skew LG+R4 | BA | 635.10 / 558.09 | 2411.60 / 2083.45 | 13.233 / 13.234 | 497.93 / 421.16 | -4184075.509149 | 446 |
| 137597585.4 | Skew LG+R4 | AB | 834.94 / 661.62 | 2935.86 / 2401.98 | 13.234 / 13.232 | 679.67 / 517.06 | -4184075.509149 | 446 |

Elapsed time fell from 3,106.82 to 2,595.58 s (16.46%), CPU from
11,328.86 to 9,414.21 s (16.90%) and midpoint time from 1,874.70
to 1,402.38 s (25.19%). All three measures improved in every pair.
Peak RSS differed by 0.002 GiB. These are partial searches on shared
hosts. They do not predict a time to convergence.

## Apple M2 Max, eight workers

Mac A and B use the branch verification, identity kernel, DTL worker
and neutral DNA trials in both arms. Only B has the views. The same
search inputs were limited to 16,021,000 evaluations. All eight runs
reached that limit and the same comparison checks passed. Each tree
had identical scores, outputs and traces across both orders and arms.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Instructions A / B (billions) | Midpoint A / B (s) | Joint log L |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 423.13 / 325.04 | 933.89 / 880.48 | 7.890 / 13.258 | 6774.77 / 6716.90 | 105.17 / 101.89 | -4247386.035551 |
| Skew | BA | 522.74 / 379.90 | 867.51 / 804.57 | 13.008 / 12.227 | 6311.04 / 6260.90 | 161.09 / 83.47 | -4184095.242109 |
| Mosaic | BA | 590.84 / 420.53 | 890.83 / 875.08 | 13.230 / 13.264 | 6768.22 / 6716.27 | 202.25 / 112.65 | -4247386.035551 |
| Skew | AB | 598.11 / 295.91 | 842.73 / 765.73 | 12.817 / 13.047 | 6307.42 / 6259.29 | 168.88 / 91.00 | -4184095.242109 |

Wall time fell by 33.42%, CPU time by 5.92% and retired instructions
by 0.80%. These measures and midpoint time improved in all four pairs.
Uncontrolled concurrent load varied substantially between runs. The
first Mosaic A process recorded a peak footprint of 13.215 GiB even
though its maximum resident set was 7.890 GiB. Peak footprint in
the other seven runs ranged from 13.052 to 13.211 GiB. For capacity
planning use the full peak footprint and the Linux observations.

## Complete unrestricted rounds

Job 137597759 repeated the Shirokane comparison on 30 December 2026
JST with the same builds and simulated trees, on eight pinned Xeon
6966P-C cores. The 420,000,000 evaluation limit and 19,000 s safety
limit per run allowed all four fits to finish the first unrestricted
round. Mosaic used 401,222,857 evaluations and Skew 401,272,532.
All four runs stopped at one round (exit 6), with none missing, failed
or timed out. The same scientific comparisons passed, including
branch lengths, likelihood components, trace and zero mutual RF.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137597759.1 | Mosaic LG+R4 | AB | 3584.62 / 3051.74 | 12143.17 / 10066.92 | 13.444 / 13.443 | 3446.59 / 2891.01 | -4247339.342099 | 186 |
| 137597759.2 | Skew LG+R4 | BA | 2964.58 / 2401.38 | 10355.02 / 8499.02 | 13.383 / 13.380 | 2819.75 / 2250.14 | -4184068.766019 | 446 |

Total elapsed time fell 16.74%, CPU time 17.48% and midpoint time
23.24%. Each improved on both trees. The fixed root and η and the
single round limit still exclude a comparison to convergence.
