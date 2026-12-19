# Local X1 reconciliation for radius-four SPR

## Calculation

A cut changes the path from its parent to an ancestor of the
candidate attachment points. For a radius of four this ancestor
is at most five edges above the parent. The scorer reuses the
original outside weights above it. Two rotation terms can bypass
that local ancestor, so the scorer also seeds its parent's context
and child projections. The residual inside pass only rebuilds the
path to the local ancestor. The outside pass stops at the parents
of eligible targets.

A radius-four ball in a binary tree has at most 46 nodes. This
upper bound determines how many cuts can be scheduled concurrently
toward the end of a scan. A local cut retains its own targets.
A mapped equivalent cut can have a corresponding edge outside
the representative's radius, forcing the ordinary scorer to run
again. The unrestricted path still uses equivalent cuts and
symmetric subtrees.

The implementation requires a positive η with a factored species
solver, more than 511 species-tree nodes, eight scoring workers,
a supported four-category sequence batch on 4,096–10,000 gene tips,
standard cache settings, no MAD or local MSC, and no explicit CPU
or memory limit. The optional workspace is capped at 4 GiB. The
ordinary scorer remains available for individual rechecks.

## Shirokane on December 20, 2026

Use [the registered simulation inputs](../../benchmarks/streamed_spr/large_freerate_20261219.json)
and profile `positive-spr16` with `--spr-radius 4`. Each family
has 10,000 tips in 1,000 species. B uses 768 nt or 256 amino acids.
X1 B uses 1,536 nt and X1 A uses 768 amino acids. DTLX used GTR+R4
and η = 0.35 on DNA, LG+R4 and η = 0.45 on protein. D = 0.1, T = 0.1
and L = 0.2. The root, branch lengths and parameters stayed fixed.

Each serial pair used the same eight Neoverse-N1 cores, GCC 13.2
Release and aioi 0.1.57-dev. Each arm reached 80,000 evaluations
in its first round with a 2,500 s wall ceiling. These measurements
include final verification of partial trees. They do not establish
time to convergence or speed in full ML. AB or BA gives execution
order. A → B follows control to candidate. Other cores estimates
concurrent load within the assignment. Ratios divide A wall time
by B wall time. Hashes are SHA-256 prefixes.

All 16 pairs matched on component and joint scores, tree including
lengths, model, counts and ordered trace. Pair RF was zero in every
case. Distinct endpoint scores passed independent BEAGLE replay
within 10⁻⁸. Identical endpoint inputs, arguments and verifier
binaries can share a replay. Inference times were measured anew.
Ordinary reconciliation calls include rechecks and verification.
A dash indicates an uninstrumented counter.

### Parallel ordinary reconciliation

Build 136541979, binaries `76064adaee277412` → `ca8996abea3f459b`.
This intermediate approach split ordinary reconciliation and sequence work between workers. The implementation uses the local scorer below instead.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B grafts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136541981.1 | B DNA | Fixed | AB | 1342.63 → 335.66 | 1422.37 → 1370.32 | 3825.25 → 3825.56 | 2.69 → 1.89 | 4.000× | 0 |
| 136541985.2 | B AA | Fixed | BA | 1398.95 → 391.87 | 1546.30 → 1469.00 | 5202.06 → 5202.00 | 2.95 → 1.19 | 3.570× | 0 |
| 136541987.3 | X1 B DNA | Fixed | BA | 1451.90 → 399.30 | 1579.08 → 1556.87 | 4062.44 → 4064.12 | 2.68 → 1.30 | 3.636× | 0 |
| 136541990.4 | X1 A AA | Fixed | AB | 1781.25 → 592.02 | 2175.93 → 2042.11 | 6911.19 → 6913.31 | 2.78 → 1.71 | 3.009× | 0 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,989,453.806915 | -36,536.778382 | -3,025,990.585297 | 8 | 112 |
| B AA | Fixed | -1,321,413.908776 | -36,627.103338 | -1,358,041.012114 | 8 | 112 |
| X1 B DNA | Fixed | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | Fixed | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

| Job | Graft calls | Ordinary reconciliation calls | Unusable local scores | Graft wall s |
| --- | ---: | ---: | ---: | ---: |
| 136541981.1 | 0 → 0 | 60,043 → 60,050 | — → — | 0 → 0 |
| 136541985.2 | 0 → 0 | 60,039 → 60,065 | — → — | 0 → 0 |
| 136541987.3 | 0 → 0 | 60,039 → 60,194 | — → — | 0 → 0 |
| 136541990.4 | 0 → 0 | 60,044 → 60,157 | — → — | 0 → 0 |

### Local outside weights

Build 136542804, binaries `ca8996abea3f459b` → `60dd607288db2b96`.
This step replaces the ordinary worker pool from the preceding comparison.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B grafts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136542805.1 | B DNA | Fixed | AB | 328.34 → 186.62 | 1367.52 → 283.36 | 3825.50 → 4037.38 | 0.83 → 1.07 | 1.759× | 59696 |
| 136542806.2 | B AA | Fixed | BA | 407.21 → 236.71 | 1496.60 → 395.87 | 5201.69 → 6083.62 | 1.42 → 1.66 | 1.720× | 59696 |
| 136542808.3 | X1 B DNA | Fixed | BA | 377.24 → 220.68 | 1533.84 → 381.27 | 4062.75 → 4273.12 | 0.35 → 0.71 | 1.709× | 59698 |
| 136542810.4 | X1 A AA | Fixed | AB | 1731.37 → 1079.46 | 2052.49 → 777.35 | 6910.94 → 7780.88 | 5.25 → 5.46 | 1.604× | 59701 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,989,453.806915 | -36,536.778382 | -3,025,990.585297 | 8 | 112 |
| B AA | Fixed | -1,321,413.908776 | -36,627.103338 | -1,358,041.012114 | 8 | 112 |
| X1 B DNA | Fixed | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | Fixed | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

| Job | Graft calls | Ordinary reconciliation calls | Unusable local scores | Graft wall s |
| --- | ---: | ---: | ---: | ---: |
| 136542805.1 | 0 → 59,696 | 60,050 → 2,350 | — → — | 0 → 34.15 |
| 136542806.2 | 0 → 59,696 | 60,065 → 2,365 | — → — | 0 → 33.96 |
| 136542808.3 | 0 → 59,698 | 60,194 → 3,099 | — → — | 0 → 33.86 |
| 136542810.4 | 0 → 59,701 | 60,157 → 2,774 | — → — | 0 → 108.53 |

### Size the final groups by radius

Build 136545639, binaries `60dd607288db2b96` → `ee40617e86e323af`.
The diagnostic build also counted missing target scores.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B grafts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136545642.1 | B DNA | Fixed | AB | 335.51 → 274.72 | 285.36 → 281.17 | 4030.56 → 4054.69 | 3.42 → 3.41 | 1.221× | 60003 |
| 136545644.2 | B AA | Fixed | BA | 213.99 → 184.81 | 385.18 → 379.99 | 6083.94 → 6109.56 | 0.63 → 0.59 | 1.158× | 60003 |
| 136545645.3 | X1 B DNA | Fixed | BA | 236.40 → 216.60 | 377.71 → 379.52 | 4272.94 → 4297.75 | 1.43 → 1.21 | 1.091× | 60003 |
| 136545647.4 | X1 A AA | Fixed | AB | 357.46 → 331.10 | 764.97 → 763.62 | 7782.19 → 7811.38 | 1.32 → 1.84 | 1.080× | 60003 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,989,453.806915 | -36,536.778382 | -3,025,990.585297 | 8 | 112 |
| B AA | Fixed | -1,321,413.908776 | -36,627.103338 | -1,358,041.012114 | 8 | 112 |
| X1 B DNA | Fixed | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | Fixed | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

| Job | Graft calls | Ordinary reconciliation calls | Unusable local scores | Graft wall s |
| --- | ---: | ---: | ---: | ---: |
| 136545642.1 | 59,696 → 60,003 | 2,350 → 2,043 | — → 1,996 | 62.43 → 15.47 |
| 136545644.2 | 59,696 → 60,003 | 2,365 → 2,058 | — → 1,996 | 33.15 → 10.06 |
| 136545645.3 | 59,698 → 60,003 | 3,099 → 2,813 | — → 2,626 | 35.81 → 12.16 |
| 136545647.4 | 59,701 → 60,003 | 2,774 → 2,493 | — → 2,340 | 34.33 → 11.22 |

### Keep local targets in their own cut

Build 136545851, binaries `ee40617e86e323af` → `891eedd51485c5e4`.
Both arms include the same diagnostic counters. The installed code omits this instrumentation and avoids building the unused subtree index.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B grafts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136545852.1 | B DNA | Fixed | AB | 186.06 → 92.85 | 278.48 → 228.31 | 4060.56 → 4055.62 | 1.82 → 1.16 | 2.004× | 60003 |
| 136545854.2 | B AA | Fixed | BA | 194.09 → 121.76 | 378.27 → 328.84 | 6110.81 → 6100.94 | 1.64 → 1.34 | 1.594× | 60003 |
| 136545855.3 | X1 B DNA | Fixed | BA | 201.69 → 121.00 | 378.47 → 310.35 | 4299.44 → 4291.00 | 0.67 → 0.62 | 1.667× | 60003 |
| 136545856.4 | X1 A AA | Fixed | AB | 352.18 → 256.60 | 781.47 → 703.04 | 7812.12 → 7801.56 | 0.84 → 0.56 | 1.372× | 60003 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,989,453.806915 | -36,536.778382 | -3,025,990.585297 | 8 | 112 |
| B AA | Fixed | -1,321,413.908776 | -36,627.103338 | -1,358,041.012114 | 8 | 112 |
| X1 B DNA | Fixed | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | Fixed | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

| Job | Graft calls | Ordinary reconciliation calls | Unusable local scores | Graft wall s |
| --- | ---: | ---: | ---: | ---: |
| 136545852.1 | 60,003 → 60,003 | 2,043 → 47 | 1,996 → 0 | 19.52 → 17.46 |
| 136545854.2 | 60,003 → 60,003 | 2,058 → 62 | 1,996 → 0 | 12.72 → 16.17 |
| 136545855.3 | 60,003 → 60,003 | 2,813 → 191 | 2,626 → 0 | 11.48 → 15.97 |
| 136545856.4 | 60,003 → 60,003 | 2,493 → 154 | 2,340 → 0 | 17.09 → 18.90 |

The four tests use different allocations. Multiplying speed ratios
would combine different host loads. In particular the long protein
pair in the second test shared more than five assigned cores with
other processes. Its wall time is a poor estimate for a dedicated
node. The earlier local scorer also used up to 882 MiB more peak
RSS than the parallel ordinary scorer.

## Correctness coverage

Direct tests compare legal radius-four placements with a full
reconciliation for several species counts. A ladder checks bypass
terms, mapped sisters and the boundary η = 1. Unrestricted and
dense-size tests remain in place.
