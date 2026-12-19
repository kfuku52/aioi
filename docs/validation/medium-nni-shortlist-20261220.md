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

The same binaries were tested on all seven eligible families and
both models with 10¹² evaluations, 100,000 rounds and 7,200 s per
arm. Each job ran two fresh searches. Order AB means control first.
RF pair compares the outputs, RF start compares each to the input
gene tree and RF truth applies only to simulations. Deltas are B
minus A. The NNI timer covers sequence scoring. An Index trace
agrees on every action and objective with differences confined to
evaluation numbers. Exact traces match on those numbers too.

Build 136553488, 12/14 pairs verified. Binaries `1aa614244c00409f` → `47b53f4aecfb37df`.

| Job | Input | Tips | Model | Order | Wall s | CPU s | NNI s | Peak MiB | Other cores | Ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136554483.7 | OG0000067 | 401 | GTR+R4 | AB | 921.21 → 796.25 | 2,375.60 → 2,255.84 | 0.00 → 17.72 | 1,028.19 → 1,028.19 | 1.06 → 0.97 | 1.157× |
| 136554483.8 | OG0000067 | 401 | LG+R4 | AB | 1,809.50 → 1,652.97 | 6,589.96 → 6,382.41 | 0.00 → 65.07 | 1,965.06 → 2,085.75 | 0.80 → 1.45 | 1.095× |
| 136554484.9 | OG0000057 | 431 | GTR+R4 | BA | 561.36 → 511.83 | 1,184.66 → 1,134.43 | 0.00 → 6.81 | 891.12 → 890.00 | 0.64 → 0.57 | 1.097× |
| 136554484.10 | OG0000057 | 431 | LG+R4 | BA | 1,065.89 → 1,008.66 | 3,871.89 → 3,804.32 | 0.00 → 43.12 | 2,285.31 → 2,290.62 | 0.51 → 0.59 | 1.057× |
| 136554487.11 | OG0000068 | 400 | GTR+R4 | AB | 459.90 → 410.64 | 927.12 → 891.79 | 0.00 → 6.48 | 906.44 → 908.00 | 0.99 → 1.06 | 1.120× |
| 136554487.12 | OG0000068 | 400 | LG+R4 | AB | 1,269.76 → 1,163.56 | 4,510.88 → 4,425.43 | 0.00 → 51.59 | 1,824.44 → 1,823.38 | 0.81 → 0.42 | 1.091× |
| 136554488.13 | OG0000065 | 407 | GTR+R4 | BA | 780.03 → 601.36 | 1,492.41 → 1,431.75 | 0.00 → 11.15 | 913.00 → 912.44 | 1.66 → 0.56 | 1.297× |
| 136554488.14 | OG0000065 | 407 | LG+R4 | BA | 1,431.46 → 1,338.15 | 5,265.02 → 5,134.41 | 0.00 → 57.68 | 1,926.75 → 2,047.44 | 0.44 → 0.58 | 1.070× |
| 136554489.15 | OG0000056 | 434 | GTR+R4 | AB | 1,690.50 → 1,452.50 | 2,160.23 → 2,027.98 | 0.00 → 31.93 | 1,801.31 → 1,801.94 | 4.04 → 4.08 | 1.164× |
| 136554490.17 | OG0000043 | 493 | GTR+R4 | BA | 1,824.70 → 1,417.87 | 3,693.12 → 3,326.68 | 0.00 → 24.47 | 1,315.94 → 1,316.56 | 2.20 → 1.64 | 1.287× |
| 136554491.19 | OG0000050 | 457 | GTR+R4 | AB | 2,243.92 → 1,873.15 | 3,535.15 → 3,326.38 | 0.00 → 42.61 | 2,173.56 → 2,170.62 | 3.26 → 3.27 | 1.198× |
| 136554491.20 | OG0000050 | 457 | LG+R4 | AB | 2,916.33 → 2,570.23 | 10,585.57 → 10,221.28 | 0.00 → 119.53 | 3,737.94 → 3,735.56 | 0.90 → 0.66 | 1.135× |

| Job | Evaluations | Joint log L | Δ sequence | Δ reconciliation | RF pair | RF start | RF truth | Trace | Stop |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 136554483.7 | 12,736,453 → 12,738,132 | -272,847.97911682 | +0.00000000 | +0.00000000 | 0 | 430 | — | Index | two-small-unrestricted-spr-rounds |
| 136554483.8 | 7,960,023 → 7,959,324 | -192,633.68583309 | +0.00000000 | +0.00000000 | 0 | 338 | — | Index | two-small-unrestricted-spr-rounds |
| 136554484.9 | 7,958,910 | -97,633.30633348 | +0.00000000 | +0.00000000 | 0 | 274 | — | Exact | free-rate-small-continuous-gain |
| 136554484.10 | 5,672,723 | -49,854.50657945 | +0.00000000 | +0.00000000 | 0 | 188 | — | Exact | two-small-unrestricted-spr-rounds |
| 136554487.11 | 5,928,889 | -75,570.14673865 | +0.00000000 | +0.00000000 | 0 | 344 | — | Exact | two-small-unrestricted-spr-rounds |
| 136554487.12 | 8,480,954 | -44,047.26845073 | +0.00000000 | +0.00000000 | 0 | 316 | — | Exact | two-small-unrestricted-spr-rounds |
| 136554488.13 | 11,940,858 | -83,037.19408055 | +0.00000000 | +0.00000000 | 0 | 598 | — | Exact | two-small-unrestricted-spr-rounds |
| 136554488.14 | 8,656,899 | -59,964.10301774 | +0.00000000 | +0.00000000 | 0 | 520 | — | Exact | two-small-unrestricted-spr-rounds |
| 136554489.15 | 7,352,132 | -203,722.08158902 | +0.00000000 | +0.00000000 | 0 | 514 | — | Exact | two-small-unrestricted-spr-rounds |
| 136554490.17 | 15,413,822 | -102,166.48060090 | +0.00000000 | +0.00000000 | 0 | 824 | — | Exact | two-small-unrestricted-spr-rounds |
| 136554491.19 | 8,146,165 | -338,885.67521451 | +0.00000000 | +0.00000000 | 0 | 444 | — | Exact | two-small-unrestricted-spr-rounds |
| 136554491.20 | 7,498,324 | -199,087.77900962 | +0.00000000 | +0.00000000 | 0 | 420 | — | Exact | two-small-unrestricted-spr-rounds |

Awaiting a verified pair

- 136554489.16 (og). A normal (2,975.15 s, 3,749 MiB), B running.
- 136554490.18 (og). B normal (3,576.02 s, 2,558 MiB), A running.


### Ordered traces on OG0000067

On DNA the controlled NNI build made 1,679 more evaluations, with nine
more branch updates and 1,598 more root candidates. The first
index change is in entry 258 of 272. Both searches recorded the
same 272 actions and objective values. Likelihoods, tree with
lengths and model parameters agreed and RF was zero.

On protein the NNI build made 699 fewer evaluations. Entry 135
was the first index difference. Both traces contained the same
165 actions and objectives. Both components of the final score,
the model, branches and splits agreed.

## Smaller simulation

A separate prototype lowered the admission threshold from 400 to
250 tips. Two fresh pairs per model on the [registered 253-copy
simulation](../../benchmarks/streamed_spr/zero_length_20261219.json)
use the same panel search policy and the registered 6,800 s limit.
The 10¹²-evaluation and 100,000-round limits are unchanged. The
two models each use one input with two orders of execution.

Build 136555372, 4/4 pairs verified. Binaries `1aa614244c00409f` → `9d23e0ce00d341f0`.

| Job | Input | Tips | Model | Order | Wall s | CPU s | NNI s | Peak MiB | Other cores | Ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136555374.1 | dtl-250-dna | 253 | GTR+R4 | AB | 334.14 → 332.05 | 611.42 → 605.51 | 0.00 → 2.34 | 411.38 → 408.19 | 1.65 → 1.70 | 1.006× |
| 136555375.2 | dtl-250-dna | 253 | GTR+R4 | BA | 319.67 → 307.16 | 611.46 → 599.97 | 0.00 → 2.37 | 389.81 → 395.62 | 1.36 → 1.32 | 1.041× |
| 136555377.3 | dtl-250-aa | 253 | LG+R4 | BA | 960.32 → 940.20 | 2,427.01 → 2,412.46 | 0.00 → 21.89 | 570.25 → 583.62 | 0.04 → 0.04 | 1.021× |
| 136555378.4 | dtl-250-aa | 253 | LG+R4 | AB | 1,745.00 → 1,735.94 | 2,439.81 → 2,424.69 | 0.00 → 39.80 | 582.00 → 586.50 | 2.97 → 3.06 | 1.005× |

| Job | Evaluations | Joint log L | Δ sequence | Δ reconciliation | RF pair | RF start | RF truth | Trace | Stop |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 136555374.1 | 2,810,738 | -118,482.81312244 | +0.00000000 | +0.00000000 | 0 | 62 | 12 | Exact | two-small-unrestricted-spr-rounds |
| 136555375.2 | 2,810,738 | -118,482.81312244 | +0.00000000 | +0.00000000 | 0 | 62 | 12 | Exact | two-small-unrestricted-spr-rounds |
| 136555377.3 | 3,621,277 | -77,835.02342202 | +0.00000000 | +0.00000000 | 0 | 88 | 24 | Exact | two-small-unrestricted-spr-rounds |
| 136555378.4 | 3,621,277 | -77,835.02342202 | +0.00000000 | +0.00000000 | 0 | 88 | 24 | Exact | two-small-unrestricted-spr-rounds |


Both ARM variants passed 79 native tests. The integrated Apple
Release build passed all 113 tests, including the Python references.
The [common comparison](../five_method_comparison.md) covers five
methods on a separate workload.
