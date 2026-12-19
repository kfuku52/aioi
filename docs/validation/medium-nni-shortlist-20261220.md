# Reuse NNI scores on medium FreeRate trees

## Selection and safeguards

In a mixed SPR and NNI pass the two move types compete for the
same branch refinement slots. For 400–499 tips a streamed GTR+R4
or LG+R4 search can now reuse child likelihoods across NNI candidates.
The pass requires full patterns, a binary tree, adaptive SPR fitting,
at least four workers, the ordinary root policy without MAD or local
MSC, and no explicit memory budget. It requires enough evaluations
for the whole NNI pass. Existing SPR eligibility stays separate.

The first implementation reused NNI scores but only recomputed the
SPR entries near a shortlist boundary. At two million evaluations
the DNA search on OG0000067 gained 0.75182 log units and differed
by 18 unrooted splits. We traced the changed trajectory to a tie
in the mixed shortlist. For selected NNIs the revised implementation
replays the original cursor and obtains the ordinary sequence score
before ordering refinements. A score recheck does not count as a
second proposal. The new 400-tip unit test exercises both a serial
scan and the four-worker path with repeated patterns. It compares
the final tree and branch lengths, score, candidate count and
evaluation count.

## Paired results

Four Triphyophyllum–Ancistrocladus orthogroups from the
[registered panel](../../benchmarks/streamed_spr/zero_length_20261219.json)
cover 400–431 tips. Both GTR+R4 and LG+R4 used DTLX with ML
parameters and automatic η, all root positions, branch fitting,
screened sequence seeding, adaptive radius-four and unrestricted SPR,
SPR batching, positive-start NNI batching and a gain threshold of 1.
The two builds ran sequentially in each allocation of eight bound
Neoverse-N1 cores on Shirokane on December 20, 2026 JST.
Both were GCC 13.2 Release, aioi 0.1.57-dev. A is the common control
and B the candidate. Order is the execution order. Wall and CPU
are seconds. RSS is peak resident memory. Other cores estimates
concurrent use on the allocation. Speed ratio divides A by B.

The ceiling was 2,000,000 evaluations, 100,000 rounds and 2,700 s
per arm. Every one of the 32 runs reached the evaluation limit.
Each distinct endpoint was checked by a CPU BEAGLE score replay
with absolute error below 5 × 10⁻¹⁰. Only identical inputs, tree,
model, evaluation options and verifier could share a score replay.
All timings were fresh. RF is unnormalized and unrooted. There is
no known true tree for these real families.

### Recompute selected NNIs

All eight pairs agreed on the final tree with lengths, parameters,
ordered trace, evaluation count, both likelihood components and
joint objective. Pairwise RF was zero. Wall time fell by 7.2–17.6%
and CPU by 2.0–8.3%. The largest increase in peak RSS was about
209 MiB for protein OG0000065. The other seven pairs differed by
less than 2 MiB. These measurements cover the search prefix.

Build 136553488, 8/8 pairs verified. Binaries `1aa614244c00409f` → `47b53f4aecfb37df`.

| Job | OG | Tips | Data | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 136553489.7 | OG0000067 | 401 | DNA | AB | 352.13 → 313.60 | 675.49 → 619.53 | 1027.75 → 1027.75 | 2.34 → 2.47 | 1.123× |
| 136553489.8 | OG0000067 | 401 | AA | AB | 596.55 → 534.06 | 2180.92 → 2134.79 | 1958.75 → 1958.81 | 0.59 → 0.37 | 1.117× |
| 136553491.9 | OG0000057 | 431 | DNA | BA | 240.21 → 197.88 | 400.54 → 377.98 | 891.00 → 889.44 | 1.10 → 0.97 | 1.214× |
| 136553491.10 | OG0000057 | 431 | AA | BA | 612.47 → 550.53 | 1856.01 → 1799.93 | 2026.06 → 2025.81 | 0.94 → 0.85 | 1.113× |
| 136553493.11 | OG0000068 | 400 | DNA | AB | 342.23 → 303.10 | 411.21 → 389.88 | 906.81 → 905.94 | 3.55 → 3.53 | 1.129× |
| 136553493.12 | OG0000068 | 400 | AA | AB | 935.18 → 867.40 | 1830.52 → 1793.52 | 1624.44 → 1623.94 | 3.31 → 3.32 | 1.078× |
| 136553496.13 | OG0000065 | 407 | DNA | BA | 411.46 → 363.00 | 560.95 → 532.74 | 911.38 → 911.31 | 3.50 → 3.64 | 1.133× |
| 136553496.14 | OG0000065 | 407 | AA | BA | 545.16 → 486.07 | 1952.88 → 1897.08 | 1720.25 → 1929.12 | 0.35 → 0.36 | 1.122× |

| OG | Data | Evaluations | Sequence log L | Reconciliation log L | Objective | RF to start | Stop |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| OG0000067 | DNA | 2,000,000 | -270,717.017454 | -2,283.498544 | -273,000.515998 | 358 | Budget |
| OG0000067 | AA | 2,000,000 | -190,423.680441 | -2,282.904011 | -192,706.584451 | 274 | Budget |
| OG0000057 | DNA | 2,000,000 | -96,272.789301 | -1,445.373083 | -97,718.162384 | 252 | Budget |
| OG0000057 | AA | 2,000,000 | -48,375.062043 | -1,482.157815 | -49,857.219858 | 182 | Budget |
| OG0000068 | DNA | 2,000,000 | -74,122.236018 | -1,487.839424 | -75,610.075442 | 332 | Budget |
| OG0000068 | AA | 2,000,000 | -42,556.493810 | -1,509.232595 | -44,065.726404 | 300 | Budget |
| OG0000065 | DNA | 2,000,000 | -81,084.403108 | -2,270.242372 | -83,354.645480 | 520 | Budget |
| OG0000065 | AA | 2,000,000 | -57,810.803864 | -2,278.658357 | -60,089.462221 | 420 | Budget |

## Earlier variant without the NNI shortlist check

This variant was excluded. Deltas are B minus A. RF compares the
two resulting trees. The per-arm limits are the same as above.

Build 136552323, 8/8 pairs verified. Binaries `1aa614244c00409f` → `c7b0883ff50bef86`.

| Job | OG | Tips | Data | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 136552325.7 | OG0000067 | 401 | DNA | AB | 295.64 → 247.93 | 706.93 → 657.82 | 1027.62 → 1027.56 | 0.78 → 0.73 | 1.192× |
| 136552325.8 | OG0000067 | 401 | AA | AB | 602.01 → 538.99 | 2184.28 → 2123.05 | 2080.62 → 2080.56 | 0.61 → 0.43 | 1.117× |
| 136552328.9 | OG0000057 | 431 | DNA | BA | 212.58 → 190.65 | 395.68 → 371.27 | 888.00 → 888.31 | 1.58 → 2.01 | 1.115× |
| 136552328.10 | OG0000057 | 431 | AA | BA | 611.98 → 549.24 | 1863.10 → 1817.07 | 2285.00 → 2025.69 | 1.06 → 0.46 | 1.114× |
| 136552330.11 | OG0000068 | 400 | DNA | AB | 225.27 → 197.04 | 414.66 → 384.67 | 906.88 → 907.25 | 1.30 → 1.23 | 1.143× |
| 136552330.12 | OG0000068 | 400 | AA | AB | 549.35 → 504.34 | 1825.55 → 1792.90 | 1624.06 → 1624.94 | 1.23 → 1.08 | 1.089× |
| 136552334.13 | OG0000065 | 407 | DNA | BA | 413.65 → 366.68 | 569.45 → 539.93 | 911.31 → 911.44 | 3.65 → 3.85 | 1.128× |
| 136552334.14 | OG0000065 | 407 | AA | BA | 582.90 → 546.85 | 1944.81 → 1889.63 | 1927.50 → 2046.75 | 1.62 → 1.75 | 1.066× |

| OG | Data | Δ sequence | Δ reconciliation | Δ objective | RF between | Same trace | Stop |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| OG0000067 | DNA | +0.78068496 | -0.02886255 | +0.75182241 | 18 | False | Budget |
| OG0000067 | AA | +0.00000000 | +0.00000000 | +0.00000000 | 0 | True | Budget |
| OG0000057 | DNA | +0.00000000 | +0.00000000 | +0.00000000 | 0 | True | Budget |
| OG0000057 | AA | +0.00000000 | +0.00000000 | +0.00000000 | 0 | True | Budget |
| OG0000068 | DNA | +0.00000000 | +0.00000000 | +0.00000000 | 0 | True | Budget |
| OG0000068 | AA | +0.00000000 | +0.00000000 | +0.00000000 | 0 | True | Budget |
| OG0000065 | DNA | +0.00000000 | +0.00000000 | +0.00000000 | 0 | True | Budget |
| OG0000065 | AA | +0.00000000 | +0.00000000 | +0.00000000 | 0 | True | Budget |

## Full search follow-up

The same two binaries from the revised test have been submitted for
all seven eligible families and both models with the original panel
settings, 10¹² evaluations, 100,000 rounds and 7,200 s per arm.
These results are separate from the two-million-evaluation panel.

As of 05:03 JST, 0/14 pairs had completed replay.

Awaiting a verified pair

- 136554483.7 (og). queued or awaiting the first record.
- 136554483.8 (og). queued or awaiting the first record.
- 136554484.9 (og). queued or awaiting the first record.
- 136554484.10 (og). queued or awaiting the first record.
- 136554487.11 (og). queued or awaiting the first record.
- 136554487.12 (og). queued or awaiting the first record.
- 136554488.13 (og). queued or awaiting the first record.
- 136554488.14 (og). queued or awaiting the first record.
- 136554489.15 (og). queued or awaiting the first record.
- 136554489.16 (og). queued or awaiting the first record.
- 136554490.17 (og). queued or awaiting the first record.
- 136554490.18 (og). queued or awaiting the first record.
- 136554491.19 (og). queued or awaiting the first record.
- 136554491.20 (og). queued or awaiting the first record.


Both ARM variants passed 79 native tests. The integrated Apple
Release build passed all 113 tests, including the Python references.
The [common comparison](../five_method_comparison.md) covers five
methods on a separate workload.
