# SPR shortlist checks and site ordering on medium trees

Extend the [sequence bound](spr-bounds-20261216.md) to
400–499 tips for eligible unrestricted FreeRate scans with η = 0.
Three heaps track the best candidates by sequence, reconciliation
and joint log likelihood. This size range rechecks near ties with
ordinary likelihood arithmetic. Each heap threshold can only rise
as new entries arrive. Keeping placements within 10⁻⁶ of a
threshold at insertion therefore preserves every possible tie at
the end. The final recheck and the initial nomination both use
the original four exploration positions. The replay after a fit
also keeps its near ties.

For eligible medium searches on eight workers, order site blocks
by the expected improvement in the bound, as in the
[large-tree scan](ordered-spr-blocks-20261220.md). The assembled
surviving scores retain the original summation order.

## Full searches on four real orthogroups

The [Triphyophyllum cohort](../../benchmarks/streamed_spr/zero_length_20261219.json)
uses the same inputs and options as the [worker comparison](midsize-spr-workers-20261220.md).
These are tasks 7–14 with 400–431 tips, GTR+R4 or LG+R4, ML DTLX,
root search, adaptive unrestricted SPR, η auto, a gain threshold
of one and seed 0. The ceilings were 21,600 s, 10¹² evaluations
and 100,000 rounds per arm. The two normal stop labels refer to
a small continuous FreeRate gain and two small-gain unrestricted
SPR rounds. These real orthogroups have no known true tree.

Each job measured both 0.1.57-dev GNU 13.2 Release builds in
sequence on the same eight Shirokane Neoverse-N1 cores in
December 2026. The order column shows which arm ran first.
Arrows indicate A to B. Speed ratios divide the A wall time by
B wall time. Other cores estimates concurrent work. All 24 verified
pairs in the three experiments matched on tree with lengths (RF 0),
fitted parameters, scores, evaluations and trace. Independent score
replay agreed within 10⁻⁸. Replay sharing requires identical inputs,
scoring options and verifier. There is no timing reuse.

### Extend screening and protect near ties

A uses the wider worker team. B adds screening. Both arms stopped
normally in all eight cases. The new path rejected 36,542,068 placements
across the eight scans. Every rejection still consumes one evaluation.

Wall time improved in 7/8 cases, with a median speed ratio
of 1.057×. The median CPU ratio was 1.188×.
OG0000067 protein was 1.5% slower. Process CPU time fell in all eight.

Build 136533182, 8/8 pairs verified. Binaries `27ba585765c6044c` → `398372bbce463634`.

| Job | OG | Tips | Data | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 136533183.7 | OG0000067 | 401 | DNA | BA | 981.67 → 965.22 | 2875.64 → 2560.68 | 864.56 → 1023.31 | 0.79 → 1.06 | 1.017× |
| 136533183.8 | OG0000067 | 401 | AA | BA | 2167.59 → 2200.18 | 8275.49 → 7286.09 | 1799.81 → 1963.75 | 1.78 → 2.66 | 0.985× |
| 136533185.9 | OG0000057 | 431 | DNA | AB | 652.82 → 624.01 | 1369.76 → 1192.17 | 777.50 → 886.50 | 0.64 → 0.83 | 1.046× |
| 136533185.10 | OG0000057 | 431 | AA | AB | 1416.31 → 1255.10 | 5893.80 → 4479.99 | 2093.94 → 2291.31 | 1.47 → 1.63 | 1.128× |
| 136533186.11 | OG0000068 | 400 | DNA | BA | 419.55 → 410.70 | 1145.18 → 1030.89 | 802.06 → 902.12 | 0.75 → 0.60 | 1.022× |
| 136533186.12 | OG0000068 | 400 | AA | BA | 1723.58 → 1548.03 | 7787.89 → 6119.96 | 1690.62 → 1824.56 | 0.93 → 0.75 | 1.113× |
| 136533187.13 | OG0000065 | 407 | DNA | AB | 1373.43 → 1286.14 | 2164.37 → 1763.59 | 806.56 → 907.31 | 4.11 → 4.13 | 1.068× |
| 136533187.14 | OG0000065 | 407 | AA | AB | 3348.60 → 2930.01 | 8527.23 → 6657.29 | 1771.56 → 2046.19 | 3.58 → 3.50 | 1.143× |

| OG | Data | Evaluations | Sequence log L | Reconciliation log L | Objective | RF to start | Stop |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| OG0000067 | DNA | 12,736,453 | -270,566.056082 | -2,281.923035 | -272,847.979117 | 430 | Two rounds |
| OG0000067 | AA | 7,960,023 | -190,355.313362 | -2,278.372471 | -192,633.685833 | 338 | Two rounds |
| OG0000057 | DNA | 7,958,910 | -96,205.315852 | -1,427.990482 | -97,633.306333 | 274 | Continuous |
| OG0000057 | AA | 5,672,723 | -48,375.084720 | -1,479.421860 | -49,854.506579 | 188 | Two rounds |
| OG0000068 | DNA | 5,928,889 | -74,073.234271 | -1,496.912468 | -75,570.146739 | 344 | Two rounds |
| OG0000068 | AA | 8,480,954 | -42,542.577805 | -1,504.690646 | -44,047.268451 | 316 | Two rounds |
| OG0000065 | DNA | 11,940,858 | -80,782.015020 | -2,255.179061 | -83,037.194081 | 598 | Two rounds |
| OG0000065 | AA | 8,656,899 | -57,690.673306 | -2,273.429712 | -59,964.103018 | 520 | Two rounds |

## Separate trials through two million evaluations

Both arms used the same settings except for a limit of 2,700 s
and two million evaluations per arm. Each pair stopped at the
evaluation limit. These trials measure prefixes of the searches.

### Order the blocks

Wall time improved in 7/8 cases, with a median speed ratio
of 1.034×. The median CPU ratio was 1.056×.
The sole wall-time regression was less than 0.2%. Process CPU
time fell in all eight. The complete cohort comparison will
check whether the gain persists through normal stopping.

Build 136537649, 8/8 pairs verified. Binaries `398372bbce463634` → `ed8d2cf4565c2d0b`.

| Job | OG | Tips | Data | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 136537650.7 | OG0000067 | 401 | DNA | AB | 301.29 → 296.06 | 692.19 → 690.42 | 1021.44 → 1027.69 | 1.12 → 1.07 | 1.018× |
| 136537650.8 | OG0000067 | 401 | AA | AB | 1045.91 → 1010.83 | 2276.25 → 2161.16 | 1958.00 → 1958.94 | 3.10 → 3.03 | 1.035× |
| 136537651.9 | OG0000057 | 431 | DNA | BA | 237.81 → 238.13 | 416.44 → 407.99 | 885.94 → 891.62 | 1.00 → 1.15 | 0.999× |
| 136537651.10 | OG0000057 | 431 | AA | BA | 639.37 → 618.28 | 2054.44 → 1934.45 | 2025.00 → 2285.00 | 0.47 → 0.49 | 1.034× |
| 136537652.11 | OG0000068 | 400 | DNA | AB | 226.98 → 220.54 | 429.91 → 405.93 | 902.19 → 907.25 | 0.90 → 1.37 | 1.029× |
| 136537652.12 | OG0000068 | 400 | AA | AB | 566.22 → 546.77 | 2008.26 → 1836.49 | 1870.69 → 1624.19 | 0.16 → 0.41 | 1.036× |
| 136537654.13 | OG0000065 | 407 | DNA | BA | 274.87 → 256.27 | 576.82 → 557.01 | 906.75 → 911.50 | 1.10 → 1.34 | 1.073× |
| 136537654.14 | OG0000065 | 407 | AA | BA | 569.10 → 544.10 | 2117.78 → 1948.45 | 2046.56 → 2046.69 | 0.46 → 0.51 | 1.046× |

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

### Test conditional target bounds separately

Wall time improved in 6/8 cases, with a median speed ratio
of 1.011×. The median CPU ratio was 1.019×.
The DNA regressions include a 4.9% increase in elapsed time on
OG0000067. This version remains experimental at these sizes.

Build 136537674, 8/8 pairs verified. Binaries `398372bbce463634` → `e75f623267f53037`.

| Job | OG | Tips | Data | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 136537675.7 | OG0000067 | 401 | DNA | AB | 306.84 → 321.94 | 706.90 → 706.42 | 1021.44 → 1026.69 | 0.99 → 1.64 | 0.953× |
| 136537675.8 | OG0000067 | 401 | AA | AB | 663.50 → 660.23 | 2276.03 → 2263.47 | 1960.12 → 1960.06 | 0.69 → 1.01 | 1.005× |
| 136537678.9 | OG0000057 | 431 | DNA | BA | 205.03 → 204.11 | 415.81 → 404.95 | 885.88 → 890.31 | 0.65 → 0.51 | 1.005× |
| 136537678.10 | OG0000057 | 431 | AA | BA | 613.90 → 595.28 | 2010.59 → 1904.10 | 2026.12 → 2025.50 | 0.77 → 0.61 | 1.031× |
| 136537679.11 | OG0000068 | 400 | DNA | AB | 400.19 → 407.34 | 439.33 → 427.14 | 901.19 → 897.94 | 4.50 → 4.55 | 0.982× |
| 136537679.12 | OG0000068 | 400 | AA | AB | 565.61 → 554.06 | 1999.83 → 1932.17 | 1623.81 → 1624.12 | 1.07 → 0.84 | 1.021× |
| 136537680.13 | OG0000065 | 407 | DNA | BA | 249.54 → 241.99 | 581.68 → 586.29 | 905.94 → 910.62 | 0.37 → 0.38 | 1.031× |
| 136537680.14 | OG0000065 | 407 | AA | BA | 579.52 → 570.12 | 2104.38 → 2079.54 | 2046.69 → 2046.69 | 0.46 → 0.43 | 1.016× |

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
