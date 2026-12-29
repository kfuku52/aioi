# Keeping DTL workers between SPR blocks

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · RQ-05–06, RQ-08–12,
RQ-14 and RQ-20

An unrestricted 10,000-tip SPR scan can have over 48,000 refills.
Launching up to seven new threads per refill costs time even when the
score is available by [reusing a dot product](graft-dots-20261229.md).
The stream now keeps up to seven sleeping helpers and the owner still
scores one lane. Each helper continues to use its own model and factor.
It borrows scratch only for the active dispatch.

## Dispatch and correctness

Eligibility starts at a full block of 8,192 moves in an unrestricted
binary stream with room for at least two such blocks. Shorter later
blocks can use fewer lanes. Direct calls, restricted searches, explicit
memory plans, nonstandard floating-point controls and unsupported
targets keep the previous launch behavior. Controls are checked on
GNU-compatible x86-64 and AArch64 compilers. A serial solve needs no
helpers. An explicit memory plan releases an existing team even during
readout. A disabled or destroyed stream also releases its helpers.

The owner polls its CPU budget during waits. Unwinding waits for
all borrowers and propagates the owner's error first, followed by the
first failing lane. A partial launch leaves idle workers available on
a retry. Tests use thread-local lifetimes to distinguish reuse from
new threads with recycled IDs. They cover shrinking and growing widths,
rounding changes, memory plans, a blocked helper, owner timeout or
clock exception, allocation faults in the owner and a helper, scoring
after retry and teardown. Direct and serial controls check ordered
score bits, charges, dot hits and sister reuse.

The Mac Release build passed 121/121 CTests and the isolated Linux
build passed 92/92. Mac ASan/UBSan passed the DTL neighborhood and
stream tests in a later build with identical DTL code. All 560 fresh
[five-method controls](../five_method_comparison.md) agreed on
scientific outputs.

## Reconciliation alone

Use the [whole-stream driver](graft-vectors-20261229.md#checking-the-dtl-score-stream)
with Mosaic and Skew. The Mac control includes the cached DNA branch
trial. The candidate also includes the LG source cache. Neither
sequence path runs here. SHA-256 of the 399,507,456 Mosaic and
399,471,516 Skew binary64 scores in order matched the Mac control,
including all 798,978,972 streamed scores. Mosaic's remaining 682
scalar placements are outside these digests.

| Input | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (MiB) | Instructions A / B (billions) |
| --- | ---: | ---: | ---: | ---: |
| Mosaic | 926.04 / 1294.84 | 2960.02 / 2841.30 | 797.92 / 794.86 | 16166.36 / 16157.07 |
| Skew | 426.80 / 478.85 | 1198.71 / 1150.03 | 731.67 / 691.95 | 6777.35 / 6767.92 |

On the shared Apple M2 Max the candidate used 4.03% less CPU and
retired 0.08% fewer instructions, but took 31.11% longer on the clock.
The two runs had different concurrent loads and were not interleaved.

Shirokane job 137596709 used the [late interval](spr-cursor-rollback-20261230.md)
of 16,777,216 moves starting at 301,989,888 on each tree. All eight
runs finished on eight pinned AMD EPYC 9654 cores. All digests matched
the previous Linux values for this interval. A and B use trees
`cbfab721` and `6f31ef62` throughout the Linux comparison. Only
the DTL implementation and tests differ. Other busy seconds estimate
the CPU time on the same cores outside the measured process, including
digest computation and other jobs.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 79.57 / 76.99 | 217.36 / 220.57 | 526.89 / 530.11 | 264.10 / 229.56 |
| Skew | BA | 52.15 / 50.88 | 134.13 / 131.70 | 430.42 / 430.48 | 202.45 / 174.96 |
| Mosaic | BA | 84.12 / 82.17 | 221.47 / 226.70 | 527.45 / 527.23 | 303.16 / 280.46 |
| Skew | AB | 50.63 / 51.99 | 132.86 / 133.13 | 429.92 / 429.96 | 193.61 / 188.74 |

The interval used 1.67% less wall time and 0.89% more CPU. The shared
host measurements alone give weak evidence of a speed advantage.

Job 137596913 used the complete Linux streams on eight pinned AMD
EPYC 9654 cores. All four runs finished. All 798,978,972 values in
the two ordered streams matched between arms and the earlier Linux
control. Elapsed time decreased on each, by 2.35% overall, and CPU
time fell 1.09%. The measured load from other processes was higher
for B in both pairs. This single pair per input measures the DTL
scorer alone.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 1365.02 / 1329.33 | 3358.39 / 3319.71 | 768.04 / 767.33 | 4807.05 / 4855.11 |
| Skew | BA | 757.48 / 743.39 | 1869.01 / 1850.97 | 694.27 / 693.82 | 2344.86 / 2526.83 |

## Search with sequence scoring

Use the [two fixed-root panels](deferred-dtl-moves-20261230.md#effect-on-10k-searches)
with the specified input digests, starting parameters and limits.
GCC 13.2 Release builds 137595690 and 137596707 ran sequentially
on eight pinned cores per task with GNU time and local XFS. DNA tasks
2 and 3 used EPYC 9654, the others Xeon 6966P-C. The two builds omit
the separate DNA kernel and LG source cache trials. The joint score
and RF to truth are common to both arms. RF counts differing unrooted
splits. Round time spans primary `round_start` through `search_end`.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137596722.1 | Mosaic GTR+R4 | BA | 1057.93 / 1065.08 | 3054.93 / 3010.24 | 11.587 / 11.590 | 917.33 / 917.00 | -4897168.248389 | 142 |
| 137596722.2 | Mosaic GTR+R4 | AB | 1890.81 / 1710.54 | 4847.86 / 4541.08 | 11.591 / 11.594 | 1621.30 / 1467.88 | -4897168.248389 | 142 |
| 137596722.3 | Skew GTR+R4 | AB | 1601.86 / 1478.56 | 3194.08 / 3103.24 | 11.514 / 11.515 | 1281.69 / 1169.23 | -4839774.681974 | 324 |
| 137596722.4 | Skew GTR+R4 | BA | 898.78 / 864.60 | 2192.33 / 2158.95 | 11.508 / 11.507 | 750.85 / 705.60 | -4839774.681974 | 324 |
| 137596723.1 | Mosaic LG+R4 | AB | 1035.34 / 1025.62 | 3583.28 / 3645.51 | 7.545 / 7.547 | 881.51 / 882.10 | -4247381.512406 | 186 |
| 137596723.2 | Mosaic LG+R4 | BA | 1086.64 / 950.49 | 3595.13 / 3505.27 | 7.543 / 7.541 | 954.12 / 816.77 | -4247381.512406 | 186 |
| 137596723.3 | Skew LG+R4 | BA | 927.92 / 934.65 | 3196.79 / 3180.67 | 7.440 / 7.441 | 785.00 / 789.32 | -4184075.509149 | 446 |
| 137596723.4 | Skew LG+R4 | AB | 1035.48 / 1012.56 | 3715.90 / 3789.02 | 7.439 / 7.439 | 885.62 / 860.49 | -4184075.509149 | 446 |

All 16 runs returned partial results as planned (exit 6). None failed,
timed out or were missing. The DNA runs completed one full unrestricted
round before the 420,000,000 ceiling and the 19,000 s safety timeout.
The LG runs stopped at 84,021,000 evaluations with a 6,500 s timeout.
The verified archives agree within pairs on the two likelihood
components, joint score, model parameters, reconciliation state, tree
including lengths, trace and search record. Mutual RF was zero.

GTR+R4 elapsed time fell from 5,449.38 to 5,118.78 s (6.07%) and
CPU fell 3.58%. LG+R4 elapsed time fell from 4,085.38 to 3,923.32 s
(3.97%) and CPU rose 0.21%. Three of four pairs in each panel were
faster. Peak RSS across the runs changed by less than 5 MiB per model.
This comparison covers only the specified round or prefix. It does
not estimate time to normal stopping with automatic roots and η.
