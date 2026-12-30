# Four-rate protein site products on Arm64

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

A sample on the M2 Max during repeated LG+R4 scoring found 4,944
frames in site products and 355 in ldexp. Eighty serial maximum
updates delay the rescaling decision. Use two independent NEON
maxima, then combine them. If scaling is needed and the power of
two is representable, construct it once and multiply. The largest
result stays below one. Keep individual ldexp calls for extreme
exponents. The change is confined to the existing ordered Arm
protein build. The DNA path is unchanged.

## Fixed 10,000-tip scorer

Use the [same fixture](lg-full-source-20261230.md#screening-alternatives)
with 515 distinct amino-acid patterns and eight workers on Apple
M2 Max, Apple Clang 21 Release. Run 30 passes over the first
160,000 unrestricted moves (nine cuts). Vary protected moves and
ties on each pass. Every retained score matched exhaustive scoring
bitwise, every omitted score was strictly below its floor and the
4,800,000 decisions per process matched the reference bytes.
All 16 processes finished.

Run each set forward then in reverse. Warm seconds cover passes
3–30 after the ordinary and complete source fills. Wall and CPU
are sums over the two runs, including setup and exhaustive checks.
RSS is the larger high-water mark. Other jobs shared the host.

| Panel | Snapshot | Warm s | Wall s | CPU s | Peak GiB | Instructions (10⁹) |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Pilot | `d4c21705` | 14.42 | 45.85 | 172.64 | 13.99 | 1105.71 |
| Pilot | `7f087119` | 10.63 | 38.92 | 155.84 | 13.99 | 1040.36 |
| Pilot | `40f94052` | 10.26 | 37.61 | 153.08 | 13.99 | 1013.36 |
| Pilot | `adf0ef48` | 12.36 | 43.98 | 169.71 | 13.99 | 1079.63 |
| Overlapping | `d4c21705` | 28.31 | 85.03 | 184.26 | 14.00 | 1122.40 |
| Overlapping | `f1c34185` | 28.09 | 85.02 | 173.54 | 13.98 | 1041.09 |
| Repeat | `d4c21705` | 19.92 | 60.63 | 173.36 | 14.00 | 1106.06 |
| Repeat | `f1c34185` | 18.03 | 52.74 | 152.79 | 14.00 | 1013.39 |

The pilot compared the original, vector maxima alone, both changes
and power-of-two scaling alone. The narrower final variant f1c34185
was flat in wall time in the first two pairs but reduced CPU 5.82%.
With fewer overlapping measurements, both orders improved in warm
time, wall, CPU and instructions. Elapsed time fell 13.01% and CPU
11.87%. These are scorer measurements.

## Real data check

Use the [three Triphyophyllum OGs](lg-identity-partials-20261230.md#three-triphyophyllum-protein-alignments)
and the same round limit on Mac, grid1 versus pml1. Each pair
matched likelihoods, substitution parameters, tree and search
trace hashes. Mutual RF was zero. All 12 fits were partial by
design, with no failed, missing, normal or timed-out fits.
The installations used the same CPU plugin. Timings varied under
load. The results do not establish a speedup on every family.

| OG | Pairs | Total wall s | Total CPU s | Peak RSS MiB | Retired instructions (10⁹) | Evaluations | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 2/2 | 253.45 → 253.75 | 245.17 → 248.75 | 1058 → 1027 | 3282 → 3270 | 105510 | -15795.100498 |
| 65 | 2/2 | 96.34 → 107.65 | 163.66 → 160.86 | 1956 → 1824 | 1638 → 1632 | 65109 | -61135.821330 |
| 42 | 2/2 | 148.95 → 125.43 | 141.68 → 137.92 | 874 → 772 | 1642 → 1631 | 93261 | -81424.404382 |

The product regression compares exponents and the bits of all 80
outputs for 800 cases, including subnormals, signed zeros
and both sides of the threshold. Release CTest passed 121/121 on
Mac. The cumulative x86 build passed 92/92 on Shirokane (137601149)
on its fallback path. The [five-method control](../five_method_comparison.md)
completed 560/560 fresh fits.
