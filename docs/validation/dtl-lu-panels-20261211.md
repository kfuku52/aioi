# Ordered panels for dense DTL factorization

The optimized dense fallback factors matrices of at least 511 rows in
32-column panels. The panel updates every pivot column before selection,
applies swaps to complete rows, and replays deferred updates in the same
pivot order for each matrix element. AVX512 processes independent trailing
columns together when available. The test suite compares a pivoted,
uneven-width matrix with the frozen scalar factorization bit for bit.
The final reference solver retains its established factorization.

## Fixed-work matrix replay

Each row below compares six factorizations per executable on the same
physical core, in both execution orders. The matrix and RHS were identical
within each pair and the solution digests matched bit for bit. Times
include constructing the factorization and its input copy.

| Site | Matrix rows | Baseline s | Portable panels s | AVX512 panels s |
| --- | ---: | ---: | ---: | ---: |
| Shirokane EPYC 9654 | 511 | 0.01787 | 0.01740 | 0.01262 |
| Shirokane EPYC 9654 | 1,999 | 1.49874 | 0.91621 | 0.28999 |
| Shirokane EPYC 9654 | 3,071 | 6.07787 | 3.34710 | 2.26653 |
| Shirokane Xeon 6966P-C | 511 | 0.01271 | 0.01212 | 0.00791 |
| Shirokane Xeon 6966P-C | 1,999 | 0.95212 | 0.63498 | 0.32997 |
| Shirokane Xeon 6966P-C | 3,071 | 4.16301 | 2.30066 | 1.19143 |
| Local Apple M2 Max | 1,999 | 0.54818 | 0.46172 | — |

The Shirokane replays used GCC 13.2 Release in jobs `135165511`
(EPYC) and `135165513` (Xeon).
The independent final reference and dense residual checks were also
exercised in the GCC and macOS test suites.

## Combined with the direct DTL witness

Jobs `135169126` and `135169129` compared the adopted witness build
with the same build plus the panels, using the three 90-rate replays from the
[witness study](dtl-positive-witness-20261211.md). Every admission and
both likelihoods per accepted rate reproduced in both orders.

| Host | Species tree | Elapsed s, median | Peak RSS MiB, median |
| --- | --- | ---: | ---: |
| EPYC 9654 | Simulation B, 1,000 | 2.34 → 0.79 | 68.10 → 68.00 |
| EPYC 9654 | Random, 1,000 | 2.28 → 0.74 | 67.88 → 67.92 |
| EPYC 9654 | Random, 250 | 0.07 → 0.07 | 8.15 → 8.06 |
| Xeon 6966P-C | Simulation B, 1,000 | 2.05 → 0.82 | 67.69 → 67.70 |
| Xeon 6966P-C | Random, 1,000 | 2.025 → 0.79 | 67.65 → 67.65 |
| Xeon 6966P-C | Random, 250 | 0.05 → 0.05 | 6.00 → 6.00 |

The 250-species replay uses the tree-transfer witness at every affected
proposal. The remaining dense factorizations on the EPYC Simulation B
replay took 2.05 → 0.51 seconds in aggregate. Full inference is measured
separately. The macOS Release/reference suite passed 111/111. The
standing comparison verified 560 complete inventories and 1,120 RF
calculations for the exact executable.
Receipts, build inventories and replay commands are in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
