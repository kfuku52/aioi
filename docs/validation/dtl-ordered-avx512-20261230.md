# AVX-512 evaluation of eight independent DTL sums

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

## Implementation and alternatives

After [outside reuse](dtl-outside-rejoin-20261230.md) the largest
active stack in two Mac samples was the weighted target dot.
Use an AVX-512 register for the existing eight independent sums
on supported x86 CPUs. Accumulate in the original lane order,
keep multiplication and addition separate, and handle an incomplete
last vector in scalar order. This uses the existing compile-time SIMD
switch and runtime CPU check. The extra x86 test compares an
independent scalar computation using shifted data at 11 sizes from
one through 4,095. Other CPUs retain the generic loop.

On Xeon 6966P-C the following independent probes each processed
16,777,216 late scores per input in both orders. The four-accumulator
version saved slightly more CPU but changed 951 Mosaic and 2,474
Skew scores per order by at most 3.638e-12. We kept the simpler
single-vector reduction. The different layout in the third trial
is separate from the vector change.

| Job | Trial | Wall change | CPU change | Exact score streams |
| --- | --- | ---: | ---: | ---: |
| 137599731 | One vector | −5.30% | −12.59% | 4/4 |
| 137599732 | Four vectors with fused multiply-add | −6.38% | −15.69% | 0/4 |
| 137599718 | Traverse coefficient rows in visit order | −1.99% | −1.30% | 4/4 |

The Mac comparison below tests the fallback and the change in
function layout. It does not exercise the x86 vector path.

## Ordered DTL scores

Use the [ordered comparison protocol](dtl-weighted-targets-20261230.md#ordered-dtl-scores).
The Mac used a shared M2 Max and Apple Clang Release. Each arm
processed 16,777,216 moves per tree from offset 301,989,888 in both
orders. All eight runs finished. The two execution orders gave
identical streams for each arm and input. All paired scores matched bitwise.
Total wall time rose 18.34% and CPU time rose 1.49%.
Retired instructions rose 0.00%.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) | Max absolute difference |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 17.28 / 20.42 | 27.89 / 27.63 | 880.39 / 880.02 | 135.99 / 136.03 | 0 |
| Skew | BA | 10.06 / 13.67 | 23.17 / 24.75 | 776.89 / 778.92 | 116.00 / 116.11 | 0 |
| Mosaic | BA | 10.55 / 11.67 | 26.80 / 26.47 | 881.06 / 881.98 | 135.85 / 135.77 | 0 |
| Skew | AB | 9.34 / 10.13 | 23.73 / 24.25 | 778.61 / 778.97 | 116.01 / 115.93 | 0 |

Shirokane job 137599822 compared source snapshots `b653a857` and
`15e75744` on eight pinned Xeon 6966P-C cores with GCC 13.2 Release.
All four runs finished. Each pair covered the full streamed part
of one tree, 399,507,456 Mosaic moves and 399,471,516 Skew moves.
Other busy time estimates competing CPU seconds on those cores.
The shared nodes make small elapsed differences uncertain.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 204.81 / 204.94 | 568.33 / 536.14 | 1082.95 / 1081.56 | 299.67 / 439.23 |
| Skew | BA | 160.22 / 147.46 | 448.78 / 411.95 | 1000.63 / 1003.35 | 265.73 / 26.69 |

All 798,978,972 paired log likelihoods were bitwise identical.
Total wall time fell 3.46% and CPU time fell 6.79%.
These are stream timings, excluding alignment likelihood and fitting.

SHA-256 for the new Linux streams

- Mosaic `9e59b0be56901fc53ea1578f7555e7f99a3b12d5900ab9cce7ffbce01262ab84`
- Skew `c03b3cf32dfdf7349462dc2104a2802d6b4e020d1869c721b78d93db1a9303b8`

## Paired 10k searches

We used the [same two-cohort protocol](dtl-weighted-targets-20261230.md#paired-10k-searches)
with the Linux snapshots above. Both trees ran in both orders on
eight pinned cores. Of 16 runs, eight GTR+R4 fits reached the
one-round limit and eight LG+R4 fits reached 84,021,000 evaluations.
All 16 were partial by design, with no normal stops, missing results,
failures or timeouts. The ceilings were 19,000 and 6,500 s per arm.
Every pair matched in final tree, likelihoods, fitted model,
reconciliation state and search trace. Mutual RF was zero.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137599904.1 | Mosaic GTR+R4 | BA | 608.25 / 573.05 | 1505.49 / 1458.91 | 11.901 / 11.901 | 456.75 / 421.77 | -4897168.248389 | 142 |
| 137599904.2 | Mosaic GTR+R4 | AB | 602.10 / 557.48 | 1451.58 / 1409.74 | 11.901 / 11.903 | 451.25 / 394.42 | -4897168.248389 | 142 |
| 137599904.3 | Skew GTR+R4 | AB | 527.59 / 535.18 | 1345.96 / 1323.76 | 11.819 / 11.822 | 369.96 / 385.77 | -4839774.681974 | 324 |
| 137599904.4 | Skew GTR+R4 | BA | 506.24 / 482.95 | 1303.34 / 1280.06 | 11.821 / 11.820 | 363.08 / 345.45 | -4839774.681974 | 324 |
| 137599907.1 | Mosaic LG+R4 | AB | 897.35 / 871.58 | 3148.42 / 3106.83 | 7.857 / 7.859 | 750.28 / 725.30 | -4247381.512406 | 186 |
| 137599907.2 | Mosaic LG+R4 | BA | 1339.83 / 1284.94 | 4275.05 / 3885.97 | 7.860 / 7.860 | 1135.64 / 1065.74 | -4247381.512406 | 186 |
| 137599907.3 | Skew LG+R4 | BA | 862.35 / 859.02 | 3038.69 / 3022.44 | 7.751 / 7.754 | 719.92 / 715.20 | -4184075.509149 | 446 |
| 137599907.4 | Skew LG+R4 | AB | 812.74 / 774.20 | 2947.75 / 2889.45 | 7.754 / 7.753 | 672.34 / 640.81 | -4184075.509149 | 446 |

| Model | Wall | Faster | CPU | Round | Exclusive search | Peak A / B (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | −4.26% | 3/4 | −2.39% | −5.71% | −8.16% | 11.901 / 11.903 |
| LG+R4 | −3.13% | 4/4 | −3.77% | −4.00% | −5.44% | 7.860 / 7.860 |

GTR+R4 ran on Xeon 6966P-C. LG+R4 task 137599907.2 ran on EPYC
9654 and the other three ran on Xeon. The numbers of weighted
targets agreed in both arms, 114,452,953 and 92,590,203 in DNA
and 49,160,003 and 39,439,226 in protein (Mosaic then Skew).
Exclusive search wall fell in all eight pairs. CPU also fell in each,
though competition on the pinned cores and changes outside the dot
product affect the totals. For example the LG midpoint phase also
fell 3.90%. The Mac fallback retired essentially the same number of
instructions and took more wall time under shared load. The speed
claim concerns the supported x86 path only.

## Verification

The Mac Release build passed 121/121 CTests with the independent
references enabled. Shirokane build 137599820 passed 92/92.
The Linux tests include a direct comparison on AVX-512 hardware.
The [registered control](../five_method_comparison.md) completed
560/560 fresh fits and matched all scientific records. These small
controls do not enter the large coefficient-table path.
