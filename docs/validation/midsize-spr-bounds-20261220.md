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

## Combined search on ten orthogroups

The complete input panel uses the
[registered alignments and options](../../benchmarks/streamed_spr/zero_length_20261219.json).
Each real family from the Triphyophyllum–Ancistrocladus project
was run as GTR+R4 and LG+R4, fitting DTLX parameters including η,
all root positions, topology, branch lengths and substitution model
parameters. The stopping rule used a gain of 1 on unrestricted
rounds, up to 10¹² evaluations, 100,000 rounds and 10,800 wall
seconds per arm. Root support and traceback were disabled.

The comparison covers the eight-worker cut assignment from 400
tips, the sequence ceiling and the revised site order. Both arms
used aioi 0.1.57-dev, GCC 13.2 Release on eight bound Shirokane
Neoverse-N1 cores on December 20, 2026 JST. A and B ran in series
on the same allocation. An arrow goes from control to candidate,
regardless of order. CPU is process time. Other cores estimates
simultaneous use of the allocation. Peak MiB is RSS. Median speed
ratios divide control seconds by candidate seconds for each pair.

| Alignment | Verified normal pairs | Faster | Median wall ratio | Median CPU ratio | Largest peak RSS increase |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 10/10 | 10/10 | 1.163× | 1.199× | 545.9 MiB |
| LG+R4 | 9/10 | 9/9 | 1.673× | 1.486× | 532.1 MiB |

All 19 normal pairs matched on likelihoods, parameters, tree
including branch lengths, unrooted RF (zero), evaluation count
and ordered trace. RF to start is the unnormalized unrooted
distance to the input tree. These are real data with no known
generating tree. Every distinct completed endpoint passed CPU
BEAGLE scoring within 10⁻⁸. Evaluation inputs, arguments and
verifier had to agree for score replay reuse. Each timing was
a fresh execution. The summary excludes the time-limited pair.

Build 136540917, control `76064adaee277412`, candidate `561b35530296b098`.

| Job | OG | Tips | Data | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | Joint log L | RF to start |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136540919.1 | OG0000042 | 502 | DNA | BA | 3,674.68 → 3,525.91 | 8,441.09 → 7,899.94 | 914.69 → 920.38 | 3.79 → 3.78 | 1.042× | -154,238.9801219 | 634 |
| 136540919.2 | OG0000042 | 502 | AA | BA | 2,205.97 → 1,906.34 | 8,477.42 → 6,317.90 | 1,311.38 → 1,319.94 | 0.49 → 0.63 | 1.157× | -80,258.7021857 | 542 |
| 136540920.3 | OG0000038 | 524 | DNA | AB | 4,456.77 → 4,334.74 | 10,765.98 → 9,916.66 | 1,271.81 → 1,281.81 | 1.10 → 0.97 | 1.028× | -159,580.9932532 | 940 |
| 136540921.5 | OG0000035 | 600 | DNA | BA | 1,359.98 → 1,350.06 | 2,913.08 → 2,767.79 | 781.50 → 787.31 | 0.88 → 0.94 | 1.007× | -20,389.7641976 | 1056 |
| 136540921.6 | OG0000035 | 600 | AA | BA | 3,501.32 → 3,416.71 | 13,555.92 → 12,889.73 | 1,645.56 → 1,645.56 | 0.78 → 0.75 | 1.025× | -14,711.2709941 | 968 |
| 136540926.7 | OG0000067 | 401 | DNA | AB | 1,200.77 → 1,043.02 | 2,808.67 → 2,327.80 | 845.75 → 1,029.75 | 1.58 → 1.37 | 1.151× | -272,847.9791168 | 430 |
| 136540926.8 | OG0000067 | 401 | AA | AB | 2,833.14 → 1,850.88 | 8,875.13 → 6,610.94 | 1,797.56 → 1,963.25 | 1.96 → 1.48 | 1.531× | -192,633.6858331 | 338 |
| 136540927.9 | OG0000057 | 431 | DNA | BA | 1,230.29 → 1,062.18 | 1,377.65 → 1,167.61 | 758.94 → 890.31 | 3.56 → 3.75 | 1.158× | -97,633.3063335 | 274 |
| 136540927.10 | OG0000057 | 431 | AA | BA | 1,860.38 → 1,074.71 | 6,202.79 → 3,933.91 | 2,092.00 → 2,285.00 | 0.31 → 0.30 | 1.731× | -49,854.5065795 | 188 |
| 136540928.11 | OG0000068 | 400 | DNA | AB | 902.64 → 729.17 | 1,152.85 → 947.44 | 779.94 → 905.69 | 3.74 → 3.70 | 1.238× | -75,570.1467387 | 344 |
| 136540928.12 | OG0000068 | 400 | AA | AB | 2,345.49 → 1,210.73 | 8,071.30 → 4,492.93 | 1,688.38 → 1,823.44 | 0.16 → 0.12 | 1.937× | -44,047.2684507 | 316 |
| 136540929.13 | OG0000065 | 407 | DNA | BA | 828.45 → 621.67 | 2,132.43 → 1,516.21 | 789.44 → 912.94 | 0.62 → 0.58 | 1.333× | -83,037.1940806 | 598 |
| 136540929.14 | OG0000065 | 407 | AA | BA | 2,627.43 → 1,435.92 | 8,853.42 → 5,305.89 | 1,769.69 → 1,721.06 | 0.37 → 0.22 | 1.830× | -59,964.1030177 | 520 |
| 136540932.15 | OG0000056 | 434 | DNA | AB | 1,232.00 → 1,020.76 | 2,725.24 → 2,115.85 | 1,367.56 → 1,802.81 | 1.21 → 1.74 | 1.207× | -203,722.0815890 | 514 |
| 136540932.16 | OG0000056 | 434 | AA | AB | 4,916.61 → 2,932.46 | 16,365.07 → 10,997.54 | 3,210.75 → 3,742.81 | 0.45 → 0.53 | 1.677× | -128,828.2279801 | 444 |
| 136540933.17 | OG0000043 | 493 | DNA | BA | 1,968.91 → 1,687.43 | 4,662.05 → 3,834.43 | 1,022.50 → 1,318.69 | 1.34 → 1.14 | 1.167× | -102,166.4806009 | 824 |
| 136540933.18 | OG0000043 | 493 | AA | BA | 6,296.18 → 4,069.77 | 19,253.64 → 13,299.67 | 2,375.56 → 2,555.50 | 0.62 → 0.42 | 1.547× | -62,241.8554494 | 740 |
| 136540934.19 | OG0000050 | 457 | DNA | AB | 2,949.73 → 2,463.77 | 4,204.86 → 3,527.96 | 1,626.69 → 2,172.62 | 4.08 → 4.19 | 1.197× | -338,885.6752145 | 444 |
| 136540934.20 | OG0000050 | 457 | AA | AB | 4,605.67 → 2,753.39 | 15,737.16 → 10,587.48 | 3,780.88 → 4,161.25 | 0.07 → 0.10 | 1.673× | -199,087.7790096 | 420 |

### Time-limited OG0000038 protein pair

On 524 tips the control reached the wall limit after 35,628,156
evaluations and 190 rounds. The 775 SPR moves reflect batching.
The inclusive SPR midpoint timer accounted for 5,736 s and branch
optimization for 2,572 s. Coordinate verification alone took
1,650 s inside branch optimization. The timers overlap.

As of 05:11 JST the pair was awaiting completion and independent replay.

Awaiting a verified pair

- 136540920.4 (og). A partial (10,805.47 s, 1,970 MiB), B running.


## Separate test of subtree scaling

The branch workspace variant below enabled BEAGLE subtree scaling
from 400 tips on 64 or more patterns and retained the branch
optimization route for these trees. The same 10,800 s limit applied.
This build was excluded. It reduced median wall time slightly,
but three of eight normal pairs differed in topology and had lower
joint log likelihood. DNA OG0000067 lost 2.57527 units with RF 86.
Deltas are B minus A. These runs used another control binary.

Build 136538286, 8/8 pairs verified. Binaries `27ba585765c6044c` → `6ce74e7d529254bd`.

| Job | OG | Tips | Data | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 136538287.7 | OG0000067 | 401 | DNA | AB | 911.08 → 903.97 | 2875.05 → 2523.85 | 862.88 → 511.50 | 0.26 → 0.39 | 1.008× |
| 136538287.8 | OG0000067 | 401 | AA | AB | 1956.09 → 1933.46 | 8275.54 → 8346.20 | 1799.75 → 704.88 | 1.17 → 1.49 | 1.012× |
| 136538288.9 | OG0000057 | 431 | DNA | BA | 553.23 → 548.30 | 1366.12 → 1288.97 | 777.50 → 481.69 | 0.19 → 0.39 | 1.009× |
| 136538288.10 | OG0000057 | 431 | AA | BA | 1353.00 → 1339.64 | 5906.76 → 5542.44 | 2093.75 → 803.12 | 0.48 → 0.99 | 1.010× |
| 136538289.11 | OG0000068 | 400 | DNA | AB | 499.38 → 462.52 | 1137.26 → 1052.69 | 801.38 → 495.62 | 0.80 → 1.06 | 1.080× |
| 136538289.12 | OG0000068 | 400 | AA | AB | 1875.48 → 1783.72 | 7790.32 → 7381.46 | 1690.56 → 685.69 | 1.88 → 1.92 | 1.051× |
| 136538290.13 | OG0000065 | 407 | DNA | BA | 716.86 → 699.96 | 2154.90 → 2018.01 | 804.44 → 503.38 | 0.36 → 0.34 | 1.024× |
| 136538290.14 | OG0000065 | 407 | AA | BA | 1815.29 → 1714.95 | 8475.92 → 8109.35 | 1771.62 → 726.19 | 0.39 → 0.45 | 1.059× |

| OG | Data | Δ sequence | Δ reconciliation | Δ objective | RF between | Same trace | Stop |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| OG0000067 | DNA | -3.35614953 | +0.78087729 | -2.57527224 | 86 | False | Two rounds |
| OG0000067 | AA | -0.00000338 | -0.00156447 | -0.00156786 | 4 | False | Two rounds |
| OG0000057 | DNA | +0.00000009 | +0.00000000 | +0.00000009 | 0 | False | Continuous |
| OG0000057 | AA | +0.00000113 | +0.00000000 | +0.00000113 | 0 | False | Two rounds |
| OG0000068 | DNA | +0.00000008 | +0.00000000 | +0.00000008 | 0 | False | Two rounds |
| OG0000068 | AA | +0.00000138 | +0.00000000 | +0.00000138 | 0 | False | Two rounds |
| OG0000065 | DNA | -0.00022917 | +0.00000000 | -0.00022917 | 0 | False | Two rounds |
| OG0000065 | AA | -0.17659902 | -0.11536162 | -0.29196064 | 2 | False | Two rounds |
