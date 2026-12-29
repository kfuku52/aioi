# Reusing DTL vectors for unrestricted SPR

29 December 2026 JST · 0.1.74-dev · M4/M6 · RQ-05–06, RQ-08–12,
RQ-14 and RQ-20

## Work saved

[Positive-transfer SPR](transfer-graft-work-20261226.md) can revisit a
normalized outside row after pruning a different subtree. The traversal
stack now stores the row ID and the updated path scale for those visits.
The worker reads immutable full vectors directly and expands a delta
with actual changes into one private contiguous vector. The stack
retains no references to this scratch space. The sum of the normalization
increments preserves the original order. A fresh solve still produces
its own vector. Each worker can also overwrite a scratch graft right-hand
side at each target. With an explicit memory plan that buffer keeps its
former lifetime. No new cache admission, search or likelihood rule
is involved.

## Checking the DTL score stream

Use the two 10,000-tip late protein trees from the
[ML panels](lg-ml-panels-20261229.md), 1,000 species, known mapping,
detection one, and the positive duplication, transfer and loss rates
from each fitted parameter file. A standalone Release driver on an
Apple M2 Max constructs an `UndatedDtl` and `SprNeighborhoodStream`
from a fresh unrestricted `SprCandidates`. For each `next_deferred()`,
call `stream.next(cursor.move(), remaining)` with eight workers and
write the finite `log_likelihood` as a native little-endian binary64.
The sender hashes this ordered byte stream in blocks of 8,192. For
Mosaic, 682 placements remain for scalar evaluation after the final
full block. The driver checks the handoff and cursor exhaustion and
excludes those 682 from the hash.

A and B agree on all **798,978,972** streamed scores. The SHA-256
digests are

- Mosaic, 399,507,456 scores, `88c3c4e4b497b0bec732ceda52c5379c082c841ff718b1f66d7ef17c51dbe7d0`
- Skew, 399,471,516 scores, `0973eeaac8b2b68c402e8152ee9269c6d63114255e02308c922abc798c2e978a`

The control links the DTL core built at `b8399609`. The intervening
CPU plugin change affects sequence calculations, which this driver
never calls. Process counters come from `/usr/bin/time -l`.
Shared load varied between these long runs, including concurrent
verification and compilation. Only the instruction counts give a
direct measure of work saved.

| Input | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (MiB) | Instructions A / B (billions) |
| --- | ---: | ---: | ---: | ---: |
| Mosaic | 1243.73 / 1279.99 | 4423.89 / 4344.02 | 498.53 / 489.23 | 27478.25 / 25676.48 |
| Skew | 958.72 / 817.19 | 2778.66 / 2608.47 | 426.84 / 419.23 | 17302.82 / 15867.86 |

The combined retired instruction count fell 7.23%, cycles fell 4.32%
and process CPU fell 3.47%. Mosaic ran longer under load.

A shorter counterbalanced repeat initializes a new stream after skipping
301,989,888 placements and hashes the next 16,777,216. Each pair of
short runs also matches the earlier reference for that slice. In AB
order Mosaic took 49.80 / 42.94 s and Skew 36.57 / 30.14 s. In BA
order the A / B times were 45.34 / 42.39 s and 30.72 / 29.54 s.
All four pairs used fewer instructions and less CPU. Total wall fell
10.72% (162.43 to 145.01 s), CPU fell 9.66% and max RSS fell 3.51%.
These times include startup and hashing through a pipe.

The same AB and BA exercise over the first 33,554,432 placements
gave equal prefix hashes. Wall times were mixed. Mosaic A / B took
91.50 / 90.50 and 89.71 / 94.18 s. Skew took 62.02 / 74.32 and
73.05 / 68.31 s. Together wall rose 3.49%, CPU fell 1.90% and
instructions fell 7.19%.

Shirokane job 137591075 repeated the 16,777,216-placement **late**
slice on eight pinned Xeon 6966P-C cores with GCC 13.2 Release. Masks,
inputs and the driver stayed fixed. GNU time includes the driver
startup and output to the hash process. The two builds agree within
Linux on both hashes. Floating-point behavior differs by toolchain, so
the hashes are compared only within a platform.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) |
| --- | --- | ---: | ---: | ---: |
| Mosaic | AB | 71.94 / 70.36 | 183.91 / 177.12 | 447.71 / 446.21 |
| Skew | BA | 51.41 / 50.65 | 126.82 / 123.30 | 368.30 / 364.29 |
| Mosaic | BA | 75.08 / 60.89 | 180.56 / 176.46 | 447.70 / 444.51 |
| Skew | AB | 58.11 / 54.41 | 128.49 / 127.04 | 363.29 / 366.77 |

All four repeats took less wall time and CPU. Wall fell from 256.54 to
236.31 s (7.89%), CPU from 619.78 to 603.92 s (2.56%). The largest
wall reduction comes from the second Mosaic pair.

## Matched search prefixes

Shirokane builds 137589900 and 137590552 passed their Release
checks with GCC 13.2. A uses the production code in `18fb9a23` and B
uses tree `97d0d1b9`. The only differences in source and tests are
`src/reconciliation/undated.cpp` and the SPR DTL neighborhood test.
Each pair used the same eight pinned cores, one arm at a time, shared
hosts, local XFS scratch, a 3,600 s timeout per arm and GNU time.
The joint log likelihood and unrooted RF to the simulation tree are
common to both arms in each row.

Repeat the [fixed-root ML protocol](lg-cut-balance-20261229.md#paired-cluster-runs)
with 1,536 nucleotides under GTR+R4 or 768 amino acids under LG+R4,
input-specific fitted parameters including DNA frequencies and
exchangeabilities, positive transfer, η fixed at zero and exactly
32,021,000 charged evaluations per run. Round time runs from
`round_start` through `search_end` of the primary search. The two
input inventory SHA-256 digests are

- DNA `3bbb23978c019a0d921be12d92a2a702d95173925e5fdb2d08fa81b0c371a2f2`
- AA `4fd683164b59dbf44032207148404d9a532bca1223fcc37607f776613955de21`

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137590641.1 | Mosaic GTR+R4 | BA | 308.68 / 288.96 | 856.01 / 831.78 | 11.234 / 11.231 | 154.04 / 144.37 | -4897232.736694 | 146 |
| 137590641.2 | Mosaic GTR+R4 | AB | 267.52 / 276.43 | 792.64 / 770.41 | 11.231 / 11.228 | 116.44 / 116.46 | -4897232.736694 | 146 |
| 137590641.3 | Skew GTR+R4 | AB | 257.36 / 260.54 | 692.31 / 675.93 | 11.159 / 11.156 | 113.40 / 100.03 | -4839815.825433 | 324 |
| 137590641.4 | Skew GTR+R4 | BA | 253.63 / 247.94 | 698.96 / 705.89 | 11.158 / 11.158 | 110.66 / 107.17 | -4839815.825433 | 324 |
| 137590642.1 | Mosaic LG+R4 | AB | 458.10 / 478.78 | 1650.17 / 1630.89 | 7.258 / 7.256 | 337.37 / 340.55 | -4247386.035549 | 190 |
| 137590642.2 | Mosaic LG+R4 | BA | 493.95 / 503.46 | 1615.49 / 1616.05 | 7.258 / 7.260 | 358.78 / 362.57 | -4247386.035549 | 190 |
| 137590642.3 | Skew LG+R4 | BA | 478.53 / 464.25 | 1562.76 / 1565.97 | 7.237 / 7.234 | 335.89 / 322.61 | -4184091.311764 | 446 |
| 137590642.4 | Skew LG+R4 | AB | 449.48 / 489.13 | 1429.60 / 1468.09 | 7.236 / 7.237 | 310.85 / 344.57 | -4184091.311764 | 446 |

All 16 partial returns reached their evaluation limit with no
timeouts, missing outputs or failed tasks. Within each pair, the full
scientific output, fitted parameters, substitution matrix, scores,
reconciliation digest, search record including charges and trace
matched. Mutual RF was zero. Each archived file was checked against
its recorded digest.

For DNA, round time fell by 5.36% and total wall by 1.23%. For
protein they rose by 2.04% and 2.96%. Together the two panels used
0.35% less CPU, 0.05% more round time and 1.42% more elapsed time.
Exclusive search time fell in seven of eight pairs (628.61 to 605.39 s)
while sequence midpoint time rose from 1001.78 to 1026.16 s. The
component timings include shared-host variation. This change reduces
DTL work and memory traffic. The integrated prefixes give no evidence
for consistent end-to-end acceleration or a different time to convergence.

## Verification

Release CTests passed 121/121 on Apple Clang 21 and 92/92 on
Shirokane. Both focused Ubuntu arm64 GCC 13.3 ASan/UBSan tests
passed. The new coverage includes a direct uncached comparison, full
and delta rows, mixed unavailable and finite scores, retry after
interruption, worker changes and the explicit memory plan.
The [five-method reference](../five_method_comparison.md) completed
560/560 fresh fits with unchanged trees, scores, η and accuracy.
