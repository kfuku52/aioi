# Parallel branch profiles on medium FreeRate trees

The native inside rows needed by branch profiles now use up to four
site workers in eligible flat-scale BEAGLE searches with 400–499 copies.
The workers use the existing dirty-row order and arithmetic. The
standard branch acceptance verifier still uses BEAGLE and its original
scaling and summation.

## Shirokane Triphyophyllum panel

Ten registered empirical OGs span 400–600 copies and both GTR+R4
and LG+R4. The pairs use the same normalized start, auto-eta DTLX,
eight pinned physical cores, and a 45,000-evaluation ceiling. The
candidate in the table is the four-worker profile trial. The
500–600-copy comparisons exercise the earlier admission decision
under the same budget. All 20 pairs matched the likelihoods, fitted
coefficients, branch-labelled output trees, RF, search trace and
evaluation counts. This was fixed-work screening.

| OG | Copies | Model | Baseline s | Trial s | Elapsed reduction | Peak RSS MiB | Shirokane job.task |
| --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| OG0000042 | 502 | GTR+R4 | 14.74 | 14.83 | -0.6% | 398 → 398 | 135143166.1 |
| OG0000042 | 502 | LG+R4 | 34.77 | 34.98 | -0.6% | 627 → 627 | 135143166.2 |
| OG0000038 | 524 | GTR+R4 | 20.67 | 20.44 | +1.1% | 580 → 580 | 135143166.3 |
| OG0000038 | 524 | LG+R4 | 54.09 | 53.05 | +1.9% | 899 → 899 | 135143166.4 |
| OG0000035 | 600 | GTR+R4 | 4.63 | 4.47 | +3.5% | 325 → 325 | 135143166.5 |
| OG0000035 | 600 | LG+R4 | 20.46 | 20.68 | -1.1% | 696 → 696 | 135143166.6 |
| OG0000067 | 401 | GTR+R4 | 54.90 | 49.87 | +9.2% | 790 → 786 | 135143166.7 |
| OG0000067 | 401 | LG+R4 | 78.44 | 72.91 | +7.0% | 1189 → 1188 | 135144107.8 |
| OG0000057 | 431 | GTR+R4 | 25.26 | 24.13 | +4.5% | 672 → 668 | 135143166.9 |
| OG0000057 | 431 | LG+R4 | 54.83 | 56.72 | -3.4% | 1371 → 1369 | 135144107.10 |
| OG0000068 | 400 | GTR+R4 | 33.67 | 29.91 | +11.2% | 693 → 689 | 135143166.11 |
| OG0000068 | 400 | LG+R4 | 60.68 | 59.26 | +2.3% | 1099 → 1098 | 135144107.12 |
| OG0000065 | 407 | GTR+R4 | 39.64 | 34.49 | +13.0% | 689 → 684 | 135143166.13 |
| OG0000065 | 407 | LG+R4 | 71.97 | 68.52 | +4.8% | 1163 → 1162 | 135144107.14 |
| OG0000056 | 434 | GTR+R4 | 62.15 | 53.90 | +13.3% | 1414 → 1405 | 135142567.15 |
| OG0000056 | 434 | LG+R4 | 130.87 | 121.04 | +7.5% | 2110 → 2107 | 135142567.16 |
| OG0000043 | 493 | GTR+R4 | 42.95 | 38.57 | +10.2% | 1005 → 999 | 135142567.17 |
| OG0000043 | 493 | LG+R4 | 87.13 | 86.95 | +0.2% | 1521 → 1519 | 135142567.18 |
| OG0000050 | 457 | GTR+R4 | 92.33 | 76.81 | +16.8% | 1716 → 1706 | 135142567.19 |
| OG0000050 | 457 | LG+R4 | 125.69 | 108.09 | +14.0% | 2556 → 2553 | 135142567.20 |

The median elapsed reduction in the seven eligible GTR+R4 cases was
11.2% (range +4.5% to +16.8%). For the
seven eligible LG+R4 cases the median was 4.8% (range
-3.4% to +14.0%). The first attempt to use wider
site teams on the 500–600-copy subset returned identical scientific
outputs and mixed wall-time changes. The selected
admission uses the flat-scale branch profile below 500 copies.

The ordered scale-prefix prototype also reproduced all 14 eligible
45,000-evaluation endpoints. It shortened the shorter LG+R4
OG0000057 run from 64.17 to 57.15 seconds. A reverse-order
120,000-evaluation repeat took 92.74 and 93.09 seconds.
The retained implementation uses the site-parallel profiles.
The scale-prefix arms also both stopped normally in job 135142825.10
with 5,673,127 evaluations and identical scientific outputs. The
reference took 1,351.05 seconds and the prefix arm took 1,388.72 seconds.
In the separate site-parallel ordinary-stop check (135143170.15),
OG0000056 GTR+R4 took 6,289.49 → 5,128.35 seconds on the same eight
cores, an 18.5% reduction. Both arms stopped after 26,543,737
evaluations with identical likelihood, fitted model and tree including
branch lengths. The independently calculated paired unrooted RF was 0.
Peak RSS was 1,478 → 1,468 MiB.
The reciprocal-order repeat (135165187.15) used the same measured
work and returned the same scientific outputs, with paired RF zero.
Whole wall time was 6934.95 → 6682.79 seconds, branch optimization
was 2082.42 → 1716.14 seconds and peak RSS was 1478.20 → 1469.90 MiB.
Other activity averaged 5.10 → 5.07 equivalent pinned cores.
[Ordinary-stop comparisons](freerate-ordinary-stop-20261211.md)

## Validation

The macOS Release/reference suite passed 111 tests, and the 401/1,000-copy
branch correctness cases passed following the test update. The focused Shirokane GCC build in job 135144145 passed both branch
and parallel SPR tests. On OG0000067 GTR+R4 the actual combined default
reproduced the 45,000-evaluation endpoint at 55.33 → 50.40 seconds in
job 135144161.7. The LG+R4 counterpart took 87.60 → 78.13 seconds
with the same full endpoint (135144161.8). The exact macOS binary and library hashes matched the previously measured
SPR candidate. The standing runner verified and reused all 560 exact
output inventories, including 1,120 independent RF checks. Executable
path and build source are recorded in the logs.
[Five-method comparison](../five_method_comparison.md)

Receipts are archived under
`/opt/benchmark/user/local-benchmarks/aioi-next-performance.84rToAEE`.
