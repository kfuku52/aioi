# Known amino acids on a zero-length tip

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

When the compact tip matrix is exactly identity and the other
matrix is dense, only one parent state can be nonzero at a known
tip. Evaluate that dot product in even/odd order. Clear the other
19 outputs only after checking the matrix and partials are finite
and between positive zero and two. This bound keeps the omitted
products finite and nonnegative. Missing states use all rows and
their uploaded padding. Above one missing site in eight, use the
existing kernel. An overlapping buffer or a failed check requires
the original computation. Exact identity on the partial side
continues to take precedence.

## Direct CPU plugin check

Mac M2 Max, Apple Clang 21 Release. Load the installed CPU plugin
and verify the mapped path and SHA-256. Use 584 patterns, four
categories, 32 warm-ups and 6,000 updates per arm. Twelve pairs
per row balanced both orders. Times sum all twelve runs per arm.
The first diagnostic used a noncontracted scalar reference and
found last-bit differences in the original build too. In the
installed Apple plugin both builds use fused products in each
even/odd sum. The explicit fused reference matched all 46,720
outputs in each of the 120 timed cases. This check is specific to
the Mac compiler and plugin.

| Tip matrix | Missing sites | Wall s | CPU s | Faster by wall | Faster by CPU |
| --- | ---: | ---: | ---: | ---: | ---: |
| Identity | 0 | 6.3405 → 1.4458 | 5.6224 → 1.2674 | 12/12 | 12/12 |
| Identity | 7 | 6.1082 → 1.5864 | 5.5835 → 1.3951 | 12/12 | 12/12 |
| Identity | 73 | 6.1219 → 2.5101 | 5.5882 → 2.3112 | 12/12 | 12/12 |
| Identity | 84 | 6.0756 → 6.7534 | 5.5493 → 5.5743 | 6/12 | 6/12 |
| Dense | 0 | 5.7331 → 6.7521 | 5.4146 → 5.6383 | 4/12 | 3/12 |

The eligible cases saved 59–77% elapsed. The two fallback controls
showed higher elapsed times and 0.4% and 4.1% more CPU respectively,
so this is a targeted optimization with a possible fallback cost.

## First-round checks

Use the [same three Triphyophyllum OGs and settings](lg-identity-partials-20261230.md#three-triphyophyllum-protein-alignments).
In the first panel Shirokane (137601096) compared 42706090 and
ac982200. Mac compared 4448fc8f and 0c4e0b30. For Mac the CLI
digest was identical, while the plugin changed from 60e8c6df to
345da255. Both runners verified loaded libraries. Each row sums the
two execution orders, with maximum RSS. Each pair agreed on
likelihoods, tree and trace hashes, with zero mutual RF.

| CPU | OG | Pairs | Wall s | CPU s | Peak MiB | Sequence s | Instructions (10⁹) | Evaluations | Joint log likelihood |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Shirokane | 35 | 2/2 | 146.05 → 138.49 | 241.53 → 238.47 | 808 → 806 | 76.83 → 69.81 | — | 105510 | -15795.100497 |
| Shirokane | 65 | 2/2 | 67.46 → 64.97 | 159.23 → 159.00 | 1661 → 1661 | 87.16 → 85.05 | — | 65190 | -61135.821324 |
| Shirokane | 42 | 2/2 | 77.21 → 68.57 | 159.81 → 158.27 | 638 → 638 | 22.78 → 21.04 | — | 93251 | -81424.404382 |
| M2 Max | 35 | 2/2 | 189.22 → 223.39 | 161.45 → 162.17 | 1085 → 1037 | 121.15 → 138.69 | 1944 → 1944 | 105510 | -15795.100498 |
| M2 Max | 65 | 2/2 | 89.09 → 106.61 | 152.41 → 156.60 | 2112 → 2117 | 59.53 → 69.71 | 1631 → 1631 | 65109 | -61135.821330 |
| M2 Max | 42 | 2/2 | 96.67 → 89.69 | 140.19 → 133.33 | 958 → 946 | 43.05 → 39.90 | 1631 → 1631 | 93261 | -81424.404382 |

Shirokane elapsed fell 6.43% and CPU fell 0.86%. On Mac elapsed
rose 11.92% while CPU fell 0.43%. We repeated the Mac panel to
check the discrepancy, keeping both sets of timings.

| OG | Pairs | Total wall s | Total CPU s | Peak RSS MiB | Retired instructions (10⁹) | Evaluations | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 2/2 | 140.88 → 152.23 | 154.89 → 152.28 | 891 → 1043 | 1943 → 1943 | 105510 | -15795.100498 |
| 65 | 2/2 | 92.11 → 94.09 | 148.20 → 153.04 | 2062 → 1895 | 1631 → 1631 | 65109 | -61135.821330 |
| 42 | 2/2 | 114.26 → 100.03 | 136.35 → 135.34 | 938 → 684 | 1632 → 1631 | 93261 | -81424.404382 |

The repeat took 347.25 → 346.35 s wall and 439.44 → 440.66 s CPU.
Changes in retired instructions were below 0.1% per family.
These OGs show little total CPU effect. Do not extrapolate the
isolated speedup to the entire fit. Across both sets all 36 runs
were partial at one round, with zero failures, missing runs, timeouts
or normal stops. Every repeat matched the original scientific outputs.

Release CTest passed 121/121 on Mac and 92/92 on Shirokane
(137601095). Both exact BEAGLE tests passed with ASan and UBSan
on Ubuntu arm64, Clang 18.1.3. The [registered comparison](../five_method_comparison.md)
passed 560/560 fresh control fits on DNA.
