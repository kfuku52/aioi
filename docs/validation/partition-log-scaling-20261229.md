# Log scaling in partitioned BEAGLE pruning

29 December 2026 JST · M1/M4/M6 · RQ-08–12, RQ-14, RQ-20

In a paired test on four Triphyophyllum orthogroups at eight threads,
the sum of elapsed times fell **5.82% for GTR+R4 and 4.66% for LG+R4**.
Seven of eight pairs ran faster and all eight used less process CPU.
Each fit stopped at a round limit. These measurements cover early work.

## Partition contract

The pinned BEAGLE CPU overlay already used SIMD to find each site's
maximum and rescale four categories over a full alignment. When callers
split the sites among workers, BEAGLE used a separate scalar loop.
The [CMake overlay](../../cmake/Beagle.cmake) now dispatches the same
vector kernel over each partition's half-open bounds, retaining the
original full-buffer stride between categories. Only the site offset,
local scaler and optional cumulative scaler advance. Empty ranges return
before pointer arithmetic. The original architecture, vector capability,
state count (4 or 20), double precision, log scaler, category and padding
checks remain. The pinned source and its audit digests are unchanged.

The [kernel regression](../../tests/unit/beagle_kernel_tests.cpp)
compares every partial, local scale and cumulative scale to a scalar
calculation, including untouched sites. It covers uneven, interior,
empty and one-site ranges, absent cumulative scales, maxima of zero,
one and subnormal values, plus category and state fallbacks.

## Paired Shirokane tests

Job 137589971 used the [normal-search real panel](normal-search-timing-20261229.md#conditions),
with `--max-rounds 5` (ten rounds across the two searches) and a
3,200 s external timeout per arm. Input inventory SHA-256
`b9403439b6845a2318c6a4f3b56ac9a1df188aeda5277b0d7a85286858f1fb94`.
The 0.1.74-dev builds used GCC 13.2 Release on x86-64. A used the runtime
source of `b8399609` and B used tree `08992186`. Builds 137589564 and
137589900 each passed 92/92 CTests. The CLI binaries matched, as did all
runtime libraries except the BEAGLE CPU plugin. The launcher checked
the mapped library directory of each process. The plugin SHA-256 values
were

- A `5b09c712e1290113e3408a6ad621f648e8835810d01774a31f91818e1987ff5d`
- B `60dc053c30344222142e6e4f85491ad6159debb449c6e8cc40f017b4a65fb8b0`

Both arms of each task ran consecutively on the same eight pinned
physical cores of a shared Xeon 6966P-C with XFS scratch. GNU time
measured elapsed time, CPU and process peak RSS. The number at the left
is the suffix of the OG identifier. DNA and protein lengths count columns.

| OG | Tips | Model | Sites | Order | Wall A / B (s) | CPU A / B (s) | RSS A / B (GiB) | Joint objective | Evaluations |
| --- | ---: | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 35 | 600 | GTR+R4 | 1752 | AB | 98.97 / 91.90 | 168.98 / 143.22 | 0.389 / 0.389 | −21862.7608 | 518401 |
| 38 | 524 | GTR+R4 | 2241 | BA | 88.38 / 81.78 | 130.09 / 128.81 | 0.568 / 0.569 | −166780.2196 | 506137 |
| 43 | 493 | GTR+R4 | 1569 | BA | 62.67 / 61.67 | 114.27 / 110.06 | 0.839 / 0.838 | −113390.7585 | 485006 |
| 65 | 407 | GTR+R4 | 1803 | BA | 39.53 / 37.34 | 64.19 / 62.39 | 0.576 / 0.575 | −85039.2435 | 359849 |
| 35 | 600 | LG+R4 | 584 | BA | 256.38 / 236.88 | 575.13 / 444.65 | 0.787 / 0.788 | −15795.0725 | 300019 |
| 38 | 524 | LG+R4 | 747 | AB | 116.23 / 113.36 | 262.23 / 240.42 | 0.882 / 0.882 | −123800.7013 | 298936 |
| 43 | 493 | LG+R4 | 523 | AB | 102.60 / 95.88 | 239.20 / 218.17 | 2.123 / 2.125 | −64973.5671 | 278801 |
| 65 | 407 | LG+R4 | 601 | AB | 63.89 / 67.87 | 155.93 / 141.05 | 1.620 / 1.618 | −60935.5053 | 197068 |

All 16/16 fits reached the round limit (exit 6), with zero missing,
failed, timed-out or normal runs. The model and rate parameters,
component log likelihoods, objective, reconciliation state and event
output, tree with lengths, ordered trace and charged work were identical
within all eight pairs. Mutual unrooted RF was zero. True trees are
unknown for these OGs. Each archive, member inventory and stdout was
checked against the run record.

CPU fell 6.92% for DNA and 15.27% for protein. The inclusive branch
verification timer fell 7.39% and 15.44%. OG65 protein took 6.2% longer.
For that pair, other activity on the assigned cores averaged 2.3 and 3.8
core equivalents in A and B. This can confound a single timing. A
separate normal-stop panel uses all ten OGs with both models.

## Mac controls

On a shared Apple M2 Max, AppleClang 21, CMake 3.31.8 and the pinned
CPU BEAGLE, the integrated Release build passed 121/121 CTests including
benchmarks and reference tests. Ubuntu arm64 GCC 13.3, ASan/UBSan at
`-O1`, passed `beagle_kernel_exact_regression` (1/1). The
[five-method control](../five_method_comparison.md) used a fresh cache.

A separate serial driver used eight uneven site partitions in order
7, 1, 5, 0, 4, 6, 2, 3. For each input it first ran ten updates, checked
all partials and per-site log likelihoods against a full update, then
timed repeated calls to `beagleUpdatePartialsByPartition`. A and B used
the same driver, with the loaded plugin checked per process. Two
series each excluded one warm-up pair then measured four pairs in each
order. All 64 measured pairs ran faster in B. Binary partial and per-site
likelihood dumps matched, including three-category controls. Savings
are medians of paired ratios. These measure updates in isolation.

| States | Input | Sites | Updates | Median A / B (s) | Saved |
| ---: | --- | ---: | ---: | ---: | ---: |
| 4 | Dense | 1106 | 5000 | 0.131661 / 0.090482 | 30.83% |
| 4 | Sparse, identity matrices | 1106 | 5000 | 0.142514 / 0.086547 | 38.46% |
| 20 | Dense | 385 | 1200 | 0.156982 / 0.118621 | 24.32% |
| 20 | Sparse, identity matrices | 385 | 1200 | 0.074129 / 0.034208 | 52.78% |

The same five-round OG protocol also ran locally with two pairs per
case. All 16/16 fits reached the cap. No missing, failed, timed-out or
normal fits. Each input gave identical scores, model, tree, trace,
reconciliation output and charges in both orders (mutual RF zero).
Concurrent tests and profiling affected elapsed time and memory
pressure. The table uses per-arm mean times and maximum peak RSS.

| OG | Model | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) |
| --- | --- | --- | ---: | ---: | ---: |
| 43 | GTR+R4 | ABBA | 84.33 / 65.05 | 98.77 / 85.58 | 1124 / 1087 |
| 43 | LG+R4 | BAAB | 134.43 / 108.70 | 241.66 / 222.92 | 2838 / 2401 |
| 65 | GTR+R4 | ABBA | 70.44 / 70.81 | 59.84 / 55.03 | 809 / 777 |
| 65 | LG+R4 | BAAB | 80.90 / 78.25 | 152.88 / 139.10 | 2119 / 2011 |
