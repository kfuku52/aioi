# Eight workers for unrestricted FreeRate scans on 400–499 tips

The scorer previously capped the worker count at four below 500
tips. For an unrestricted scan with at least eight requested
threads, 400–499 tips, four FreeRate categories and no memory
budget, use the medium-tree worker limit. This also increases the
protein site block from 16 to 128. Bounded scans keep the previous
limits. The number of independent cuts can still limit occupancy.

The candidate test compares the one-worker and eight-worker
scores against an independent tree evaluation. It checks worker
counts immediately below and at the size boundary for DNA and
protein, both with radius two and without a radius limit.

## Four real orthogroups on Shirokane

The [Triphyophyllum panel](../../benchmarks/streamed_spr/zero_length_20261219.json)
provides the four consecutive OGs in tasks 7–14, each under
GTR+R4 and LG+R4. Positive-length starts, ML parameters,
DTLX with automatic η, root search, adaptive SPR, seed 0 and
`--spr-stop-gain 1` are common to both arms. The ceilings were
21,600 seconds, 10¹² evaluations and 100,000 rounds per arm.
The job pairs ran in December 2026 using 0.1.57-dev, GCC 13.2
Release and eight Neoverse-N1 cores. Each arm used all eight
assigned cores in turn. A caps cut scoring at four workers. B uses
the new limit of eight. AB or BA indicates the order. The speed
ratio is A wall time divided by B wall time. Other cores estimates
simultaneous work on those cores.

The stop labels Continuous and Two rounds refer to a small
continuous FreeRate gain and two small-gain unrestricted SPR
rounds, respectively. The two trees in each verified pair agree
including lengths (RF 0). All fitted states, scores, ordered traces
and evaluation counts matched. Independent score replay of each
distinct endpoint agreed to within 10⁻⁸. A replay can be shared
only for identical inputs, options and verifier binaries. Each
timing was measured directly. The reference tree for RF to start
is the input tree. These real OGs have no known true tree.

In 8/8 verified pairs, the new worker policy finished sooner. Wall-time
ratios ranged from 1.038× to 1.459× with a median of
1.180×. The median process CPU ratio was
1.018×.

Build 136532610, 8/8 pairs verified. Binaries `e95303ed5d6a91b2` → `27ba585765c6044c`.

| Job | OG | Tips | Data | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 136532611.7 | OG0000067 | 401 | DNA | AB | 2173.05 → 1848.73 | 2882.30 → 2886.61 | 843.81 → 863.62 | 4.06 → 4.18 | 1.175× |
| 136532611.8 | OG0000067 | 401 | AA | AB | 2710.02 → 1924.15 | 8701.99 → 8359.90 | 1797.38 → 1799.75 | 0.65 → 0.07 | 1.408× |
| 136532612.9 | OG0000057 | 431 | DNA | BA | 689.12 → 664.07 | 1354.14 → 1372.73 | 756.62 → 784.06 | 1.59 → 1.33 | 1.038× |
| 136532612.10 | OG0000057 | 431 | AA | BA | 3406.97 → 2335.31 | 6234.54 → 5936.24 | 2091.88 → 2093.38 | 3.39 → 3.36 | 1.459× |
| 136532613.11 | OG0000068 | 400 | DNA | AB | 547.20 → 484.56 | 1115.60 → 1128.98 | 780.69 → 799.12 | 1.55 → 1.26 | 1.129× |
| 136532613.12 | OG0000068 | 400 | AA | AB | 4318.12 → 2966.82 | 8210.99 → 7799.57 | 1652.81 → 1690.12 | 3.33 → 3.50 | 1.455× |
| 136532615.13 | OG0000065 | 407 | DNA | BA | 906.28 → 764.85 | 2118.00 → 2163.35 | 789.94 → 804.06 | 1.30 → 1.30 | 1.185× |
| 136532615.14 | OG0000065 | 407 | AA | BA | 2665.51 → 2463.79 | 8832.60 → 8505.33 | 1769.62 → 1772.00 | 0.72 → 0.96 | 1.082× |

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
