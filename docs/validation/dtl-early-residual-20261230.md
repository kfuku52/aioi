# Checking both child equations at the parent

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

For a transposed transfer solve, each child's incoming transfer sum
and parent term are available at the same time. Check both child
equations immediately. This removes the write and reread of the
parent-term array and a second pass over the leaves. Check the root
separately. Keep the signed equation, addition order and extended
precision. Return zero on success or the magnitude of the first
failed equation. A nonfinite value fails even when the tolerance
times the right-hand side norm overflows. The [proposal and replay
thresholds](dtl-adjoint-20261230.md) are unchanged.

## Isolated score stream

Use the [ordered DTL driver](dtl-weighted-targets-20261230.md#ordered-dtl-scores)
with eight workers on both 10,000-tip trees. The implementation
snapshots are `fc2e9da3` and `3a138d2f`. Snapshot `02fa462f`
adds a row-by-row regression test. On a shared M2 Max with Apple
Clang 21 Release each pair covers 16,777,216 moves from offset
301,989,888. Each of 67,108,864 comparisons matched bitwise. CPU
fell in all four pairs (−2.71%), retired instructions fell 1.88%
and elapsed fell in two pairs (−1.73% overall).

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 9.59 / 8.68 | 20.87 / 19.81 | 883.45 / 882.27 | 112.73 / 110.21 |
| Skew | BA | 8.18 / 7.32 | 18.51 / 17.85 | 776.89 / 775.95 | 94.54 / 92.91 |
| Mosaic | BA | 11.58 / 11.63 | 20.20 / 19.85 | 878.83 / 879.92 | 112.23 / 110.25 |
| Skew | AB | 8.84 / 9.90 | 18.04 / 18.01 | 778.48 / 777.86 | 94.30 / 92.65 |

Shirokane job 137601353 ran GCC 13.2 Release on eight pinned
EPYC 9654 cores. Other busy time estimates co-resident CPU work.
All 399,507,456 Mosaic and 399,471,516 Skew scores matched bitwise
including the previous Linux stream digests. Sum elapsed over both
pairs to get 309.40 → 293.79 s (−5.05%) and CPU 949.97 → 911.01 s
(−4.10%). Both Linux and all four Mac pairs completed. These are
stream timings without sequence fitting, full tree search or event
output.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 172.25 / 163.50 | 550.62 / 516.82 | 1090.03 / 1089.09 | 321.96 / 337.67 |
| Skew | BA | 137.15 / 130.29 | 399.35 / 394.19 | 1012.17 / 1012.37 | 314.66 / 219.35 |

## Other probes

Three independent Xeon 6966P-C trials used the same late intervals
as on Mac, with three alternating repetitions per tree and eight
pinned workers. Each trial used the cumulative `ea878215` as A.
All 100,663,296 comparisons per trial agreed bitwise. No failed or
missing runs. We omitted these changes because elapsed and CPU did
not both improve.

| Shirokane job | Trial | Wall s | CPU s |
| --- | --- | ---: | ---: |
| 137601677 | Precompute transfer probability per recipient | 47.33 → 48.72 | 157.39 → 158.38 |
| 137601691 | Normalize long rows with AVX-512 | 56.71 → 58.89 | 155.14 → 154.76 |
| 137601791 | Use a second stack for newly solved outside rows | 46.66 → 45.84 | 138.53 → 139.19 |

## Verification

A diagonal of 49 at one node in an otherwise exact seven-node
system forces an isolated failure at 1e-19. Repeat for every row
and check that a subsequent ordinary solve still succeeds. The
Mac solver test passed 52,587 checks with maximum scaled matrix
error 2.78e-13 and maximum score error 3.411e-13. Mac ASan and UBSan
passed `tree_transfer_correctness` and `spr_dtl_neighborhood`.
The cumulative Release build `ea878215`, including a separate x86
protein projection trial, passed Mac CTest 121/121, Shirokane
137601667 CTest 92/92 and [560/560 fresh controls](../five_method_comparison.md).
