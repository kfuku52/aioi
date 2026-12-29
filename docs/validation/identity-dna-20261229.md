# Exact DNA identity projections in the CPU backend

29–30 December 2026 JST · aioi 0.1.74-dev · M1/M4/M6 · RQ-08–12,
RQ-14 and RQ-20

## Operation

When a compact DNA state meets a partial, the second transition
matrix can be the identity, for example at a zero-length edge. The
CPU-4State-Double plugin can then multiply the selected tip column
by the incoming partial directly. It checks all 16 entries of the
partial-side category bitwise. Padding is excluded from that test.
The fifth tip column still handles ambiguity. There is no tolerance,
topology contraction or change to the branch optimization.

The x86 AVX loop leaves flush-to-zero evaluation on the original
projection. An exceptional value, including minus zero, goes to the
ordinary loop with the unprocessed suffix. On ARM64 NEON an initial
screen avoids packing short ranges and ordinary categories. The
kernel retains the addition of zero before the last multiply and can
fall back for the whole category on disjoint input. Existing overlap
checks and CPU4 fallback cover unsupported layouts.

## Single-worker kernel

Use the installed BEAGLE API with four categories, four states, 1,106
patterns, CPU double, no vector resource or threading requested,
manual log scaling and either one range or eight partitions. Drive
`beagleUpdatePartials` and its partitioned variant with compact or
partial first inputs, a partial second input, and on/off rescaling.
The compact input uses state 4 for every 17th pattern. Include uniform
ambiguity, zero and subnormal partials, and a separate signed-zero
test. Compare dense, both identity, partial-side identity, only the
first category identity and a near-identity perturbation of
2⁻⁴⁸. Check all 40 output arrays, warm up one pair, then alternate
AB and BA for ten pairs with 1,800 repetitions per condition.

A and B used the same executable on each machine and different CPU
plugins. Linux job 137594198 used one pinned Xeon 6966P-C core and
checked the library mappings. Both Mac and Linux had identical
output digests between versions within platform, with and without
signed-zero inputs. Selected median times at 1,800 repetitions
use compact states with identity only on the partial side. The
relative change is the median of the paired ratios.

| Platform | Ranges | Rescale | A (ms) | B (ms) | Change | B faster |
| --- | ---: | --- | ---: | ---: | ---: | ---: |
| Apple M2 Max | 1 | off | 16.785 | 6.494 | −58.69% | 10/10 |
| Apple M2 Max | 1 | on | 35.659 | 19.030 | −42.83% | 9/10 |
| Apple M2 Max | 8 | off | 21.050 | 8.253 | −59.50% | 9/10 |
| Apple M2 Max | 8 | on | 35.263 | 22.528 | −31.66% | 8/10 |
| Xeon | 1 | off | 64.088 | 19.218 | −70.03% | 10/10 |
| Xeon | 1 | on | 113.770 | 68.829 | −39.49% | 10/10 |
| Xeon | 8 | off | 64.853 | 19.936 | −69.27% | 10/10 |
| Xeon | 8 | on | 114.364 | 69.504 | −39.23% | 10/10 |

The dense x86 compact-state controls changed by −0.04% to −0.22%
and the near-identity controls by −0.12% to −0.50%. An isolated
identity category out of four saved 10.53–17.69% on that CPU.
Mac load varied substantially, including on dense control timings.

## Paired empirical searches

A used tree `0ec0e21e`, B `0dc45c6b`, built by Shirokane jobs
137591571 and 137592332 with GCC 13.2 Release. Both included the
trial branch checks. The command-line program was identical. The
runner checked loaded library paths for each arm. Use the
[Triphyophyllum OG panel](normal-search-timing-20261229.md)
on OG35, OG38, OG42 and OG65, GTR+R4 DTLX with ML, all roots,
automatic η, the adaptive radius-four SPR schedule, batching off,
seed zero and eight pinned cores. Set `--max-rounds 12` with a
3,000 s ceiling per arm. Sequence is the inclusive
`sequence_evaluate` time. The paired values come from GNU time on
shared hosts with local XFS scratch.

| Task | OG | Patterns | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Sequence A / B (s) | Joint log L |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 137592567.1 | 35-dna | 1106 | AB | 765.74 / 761.66 | 1758.59 / 1743.95 | 0.484 / 0.484 | 500.60 / 496.74 | -20856.234411 |
| 137592567.2 | 35-dna | 1106 | BA | 1265.59 / 1237.65 | 2659.13 / 2465.80 | 0.492 / 0.492 | 984.24 / 949.64 | -20856.234411 |
| 137592567.3 | 38-dna | 2239 | BA | 341.57 / 341.14 | 967.61 / 980.05 | 0.835 / 0.835 | 99.55 / 98.13 | -165542.419878 |
| 137592567.4 | 38-dna | 2239 | AB | 361.45 / 338.21 | 947.32 / 939.26 | 0.835 / 0.837 | 118.22 / 103.62 | -165542.419878 |
| 137592567.5 | 42-dna | 1500 | AB | 246.47 / 246.93 | 804.14 / 813.85 | 0.589 / 0.564 | 58.74 / 55.98 | -157056.138721 |
| 137592567.6 | 42-dna | 1500 | BA | 273.96 / 254.54 | 840.42 / 840.96 | 0.592 / 0.563 | 74.40 / 56.87 | -157056.138721 |
| 137592567.7 | 65-dna | 1281 | BA | 145.03 / 144.81 | 380.86 / 377.86 | 0.725 / 0.726 | 41.89 / 42.07 | -84116.656433 |
| 137592567.8 | 65-dna | 1281 | AB | 141.24 / 139.25 | 376.71 / 371.77 | 0.726 / 0.725 | 41.24 / 40.14 | -84116.656433 |

All 16 runs stopped at the requested round ceiling. None were missing,
failed or timed out. The final trees including lengths, scores, model,
substitution matrix, reconciliation digest, search record and trace
agreed between A and B, with mutual unrooted RF zero. Truth is unknown.

Total elapsed time fell 2.17% from 3,541.05 to 3,464.19 s and CPU
fell 2.30% from 8,734.78 to 8,533.50 s. Seven of eight pairs were
faster. Inclusive sequence time fell 3.95%, while SPR midpoint time
changed by +0.02%. Peak RSS was 0.835 / 0.837 GiB. Server job
137594305 is a separate comparison to normal stopping.

## Mac OG35

The same 600-tip OG35 GTR+R4 input on the M2 Max used the two
installed Release builds, the same analysis options and a smaller
round limit. A and B again denote the original and new CPU plugins.
Each row shows **sums** except for maximum RSS. The calls and joint
score refer to a single run. The 12 fits stopped at their round
limits. There were no failures or other incomplete arms.

| Limit per stage | Order | Sequence calls | Joint log L | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 7 | ABBA | 905,206 | −20901.347884 | 2657.51 / 3292.52 | 2014.41 / 1703.02 | 682.69 / 662.55 | 28668.68 / 20185.77 |
| 2 | BAAB then ABBA | 36,866 | −21906.367785 | 232.94 / 184.74 | 209.54 / 190.96 | 525.66 / 622.03 | 2623.66 / 2242.20 |

At each limit all scientific outputs above agreed across runs, including
trace and final tree hashes. The larger test used 29.59% fewer
instructions and 15.46% less CPU, yet took **23.89% longer** on a
machine shared with builds and tests. The shorter test used 14.54%
fewer instructions and 8.87% less CPU, with 20.69% less elapsed time.
Its two sets of four runs favored different versions on wall time.
Peak RSS increased by 96.37 MiB in the shorter test. Neither test
establishes the change in time to convergence on the Mac.

## Regression checks

Apple Clang 21 Release passed 121/121 CTests and the Shirokane
candidate passed 92/92. The CPU4, compact-state and mixed-tip tests
passed with GCC 13.3 ASan/UBSan on Ubuntu arm64. Cases include one,
four and five categories, mixed matrices, near-identity changes to
each matrix element, padding, odd tails, overlap and exceptional
values. All 560 fresh [five-method fits](../five_method_comparison.md)
agreed on tree hashes, scores, fitted η and accuracy metrics.

## Normal stopping on the four OGs

30 December 2026 JST. Shirokane job 137594305 used the same
paired builds and settings as the empirical comparison above,
with 100,000 rounds, 10¹² evaluations and 30,000 s per fit as
safety ceilings. All eight searches stopped normally. No missing
runs, failures, partial results or timeouts. Every pair agreed on
component and joint scores, η, tree with lengths, trace, evaluation
count and event counts. Mutual unrooted RF was zero. The 600-tip
OG35 with many zero edges benefited most. OG38 took 6.19% longer.

| Task | OG | Patterns | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Sequence A / B (s) | Joint log L |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 137594305.1 | 35-dna | 1106 | AB | 10407.87 / 9083.31 | 22169.01 / 20913.38 | 0.592 / 0.585 | 6239.98 / 5417.83 | -20449.212904 |
| 137594305.2 | 38-dna | 2239 | BA | 10646.13 / 11305.34 | 29968.94 / 30356.18 | 0.874 / 0.871 | 4004.11 / 4377.38 | -159754.560898 |
| 137594305.3 | 42-dna | 1500 | AB | 3672.31 / 3456.90 | 11361.00 / 10819.50 | 1.053 / 1.050 | 1126.60 / 1010.70 | -154285.662227 |
| 137594305.4 | 65-dna | 1281 | BA | 1299.96 / 1302.25 | 2626.59 / 2636.32 | 0.753 / 0.754 | 445.95 / 457.91 | -83026.126598 |

Across these inputs, total elapsed time fell 3.38% from 26,026.27
to 25,147.80 s, CPU fell 2.12% and inclusive sequence time fell
4.68%. Peak RSS was 1.053 / 1.050 GiB. Two of four pairs were
faster. Differences in other CPU use varied by task and order.
For example, on OG38 the other activity averaged 1.9 / 2.5 core
equivalents on the selected cores. These runs predate the separate
[neutral score reuse](neutral-spr-20261230.md) experiment.
