# Arm LG projections in medium SPR neighborhoods

## Change

Use the ordered Arm protein projection on the native LG FreeRate
path at 400–999 tips with at least four requested cut workers,
radius four or unrestricted SPR, and no explicit RAM limit.
The same floating-point guard and LG matrix check apply. This
workspace reads a removed edge's original sister from an inside
buffer. For a leaf, keep the unprojected observation there even
when its projections are read directly from transition columns.

The Linux AArch64 pilot ran all 79 native tests with the projection
audit enabled. The integrated Apple Release build adds radius-four
protein checks and shortlist replays to the existing 399-, 400-
and 500-tip SPR tests. It passed 113/113 reference-enabled tests.
The [five-method comparison](../five_method_comparison.md) verified
560 scientific records and 336 fitted states and ordered traces.

## Protocol

All ten protein families in the
[Triphyophyllum–Ancistrocladus cohort](../../benchmarks/streamed_spr/zero_length_20261219.json)
enter each panel. Searches used LG+R4, undated DTLX, automatic η,
all root positions, adaptive SPR and a gain threshold of one.
A is the original build and B enables the projection. Both
started from the same tree with positive branch lengths. Each
job used the same eight bound Neoverse-N1 cores for its two
executions on Shirokane, GCC 13.2 Release, aioi 0.1.57-dev,
December 20 JST. The long panel reuses only the executables.
Each timing comes from a separate search.

Ratios divide A by B. Other cores estimates the load from
other processes on the selected cores. Peak MiB is process RSS.
The SPR timer covers midpoint scores. The likelihood columns show
joint log likelihood and B minus A for each component. RF pair
compares outputs and RF start compares to the initial gene tree.
All RF values count unrooted splits. Reference scoring was repeated
for each distinct endpoint. Coverage below is as of 06:42 JST.

## Two million evaluations

The wall limit was 2,700 s with a 100,000-round ceiling. Across
the 10 verified pairs the median wall ratio was 1.194×
and the median CPU ratio was 1.417×. Midpoint scoring
had a median ratio of 1.779×. B took less wall time
in 10/10 pairs. All verified trees with lengths,
model parameters, scores and ordered actions agreed.

Build 136556330, 10/10 pairs verified. Binaries `28df28db995e65c6` → `491fc65a56bbeecd`.

| Job | Input | Tips | Model | Order | Wall s | CPU s | SPR s | Peak MiB | Other cores | Ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136556331.2 | OG0000042 | 502 | LG+R4 | AB | 1,409.64 → 1,257.62 | 1,927.88 → 1,527.26 | 389.65 → 238.01 | 1,318.50 → 1,318.50 | 3.76 → 3.79 | 1.121× |
| 136556332.4 | OG0000038 | 524 | LG+R4 | BA | 1,232.30 → 1,046.48 | 3,378.47 → 2,410.52 | 417.27 → 242.39 | 1,975.50 → 1,975.44 | 1.57 → 1.49 | 1.178× |
| 136556334.6 | OG0000035 | 600 | LG+R4 | AB | 1,517.13 → 1,366.64 | 3,150.45 → 2,125.17 | 308.18 → 151.99 | 837.69 → 837.56 | 0.47 → 0.55 | 1.110× |
| 136556335.8 | OG0000067 | 401 | LG+R4 | BA | 557.34 → 433.82 | 2,119.31 → 1,360.38 | 269.08 → 146.69 | 1,959.38 → 1,958.62 | 0.50 → 0.50 | 1.285× |
| 136556336.10 | OG0000057 | 431 | LG+R4 | AB | 558.90 → 456.65 | 1,829.25 → 1,277.70 | 220.33 → 121.24 | 2,025.56 → 2,285.31 | 1.35 → 1.48 | 1.224× |
| 136556337.12 | OG0000068 | 400 | LG+R4 | BA | 483.44 → 388.33 | 1,796.65 → 1,235.83 | 202.49 → 106.59 | 1,921.38 → 1,815.94 | 0.27 → 0.21 | 1.245× |
| 136556338.14 | OG0000065 | 407 | LG+R4 | AB | 493.50 → 399.38 | 1,884.09 → 1,279.87 | 210.42 → 112.77 | 1,927.06 → 1,720.38 | 0.60 → 0.73 | 1.236× |
| 136556339.16 | OG0000056 | 434 | LG+R4 | BA | 1,784.66 → 1,538.79 | 3,151.49 → 2,450.06 | 631.68 → 370.06 | 3,518.12 → 3,096.44 | 3.65 → 3.79 | 1.160× |
| 136556342.18 | OG0000043 | 493 | LG+R4 | AB | 844.84 → 746.71 | 2,487.60 → 1,963.71 | 264.39 → 157.92 | 2,551.94 → 2,549.50 | 0.48 → 0.71 | 1.131× |
| 136556343.20 | OG0000050 | 457 | LG+R4 | BA | 1,144.92 → 945.59 | 3,879.14 → 2,967.25 | 440.52 → 253.07 | 3,733.00 → 3,740.62 | 0.65 → 0.45 | 1.211× |

| Job | Evaluations | Joint log L | Δ sequence | Δ reconciliation | RF pair | RF start | RF truth | Trace | Stop |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 136556331.2 | 2,000,000 | -80,348.84185984 | +0.00000000 | +0.00000000 | 0 | 500 | — | Exact | max-evaluations |
| 136556332.4 | 2,000,000 | -122,018.73680475 | +0.00000000 | +0.00000000 | 0 | 622 | — | Exact | max-evaluations |
| 136556334.6 | 2,000,000 | -14,853.63325825 | +0.00000000 | +0.00000000 | 0 | 542 | — | Exact | max-evaluations |
| 136556335.8 | 2,000,000 | -192,706.58445108 | +0.00000000 | +0.00000000 | 0 | 274 | — | Exact | max-evaluations |
| 136556336.10 | 2,000,000 | -49,857.21985799 | +0.00000000 | +0.00000000 | 0 | 182 | — | Exact | max-evaluations |
| 136556337.12 | 2,000,000 | -44,065.72640425 | +0.00000000 | +0.00000000 | 0 | 300 | — | Exact | max-evaluations |
| 136556338.14 | 2,000,000 | -60,089.46222118 | +0.00000000 | +0.00000000 | 0 | 420 | — | Exact | max-evaluations |
| 136556339.16 | 2,000,000 | -128,933.61487020 | +0.00000000 | +0.00000000 | 0 | 386 | — | Exact | max-evaluations |
| 136556342.18 | 2,000,000 | -63,142.02848877 | +0.00000000 | +0.00000000 | 0 | 602 | — | Exact | max-evaluations |
| 136556343.20 | 2,000,000 | -199,196.94079418 | +0.00000000 | +0.00000000 | 0 | 384 | — | Exact | max-evaluations |


## Follow-up to normal stopping

Each search has a 7,200 s wall ceiling, 10¹² evaluations and
100,000 rounds. Only complete pairs support a speed comparison
through the stopping rule.

Build 136556330, 0/10 pairs verified.

Awaiting a verified pair

- 136561093.2 (og). A running.
- 136561094.4 (og). B running.
- 136561095.6 (og). A running.
- 136561096.8 (og). B running.
- 136561097.10 (og). A running.
- 136561098.12 (og). B running.
- 136561099.14 (og). A running.
- 136561100.16 (og). B running.
- 136561101.18 (og). A running.
- 136561103.20 (og). B running.
