# Reusing raw DTL graft dot products

29 December 2026 JST · aioi 0.1.74-dev · M4/M6 · RQ-05–06, RQ-08–12,
RQ-14 and RQ-20

For two simulated gene trees with 10,000 tips from 1,000 species,
the new stream saved 34.43% of instructions and 36.87% of process
CPU on an Apple M2 Max. All **798,978,972** streamed scores matched
the control bit for bit. The cost was an extra 338 MiB at peak for
the standalone scorer. The program enables this cache automatically for eligible workloads
without an explicit memory plan.

## When two dots are equal

Two cuts can have the same ordered inside-row ID but different
attachments, outside scales and final likelihoods. On the Mosaic
input, 17,766 representative cuts have only 6,115 different IDs and
2,113 IDs occur more than once. On Skew the corresponding counts are
15,605, 5,170 and 2,144. The key is the exact inside-row ID of the cut
and the **node ID** of the target. The table is private to one tree
and parameter generation. A hit requires both

- The target still points at its original inside row.
- A replayed step supplies the original normalized outside vector,
  as in [outside replay](transfer-graft-work-20261226.md).

Both operands of the raw dot are then identical. The traversal still
accumulates the normalization increments on the new path. It adds the
cut and target scales, applies the finite and small-dot checks and
forms the score in the original order. It can skip decoding an outside
delta on a hit unless a child needs a new solve.

## Limits and publication

The unrestricted stream requires an outside table, at least 511 gene
nodes and 63 species states, duplicate cut IDs after symmetry checks,
and an initial budget of at least 32 gene-tree lengths. No dot storage
is used with explicit memory planning, for radius-limited work or for
direct NNI and neighborhood calls. A single additional 384 MiB ceiling
covers the dot data, row index and block scratch, separate from the
existing workspace limit. The index counts eligible cuts once. Each
row is allocated only when a usable dot is ready for publication.

During a block, lanes read stable rows and write to disjoint slots in
a temporary vector. After successful completion, the caller commits
positive finite entries and reports hits under `spr_dtl_dot_hits` in
the timing profile. Failed optional allocations leave ordinary scoring
available. An interrupted refill can retry the same cursor. No moves,
ranking rules, evaluation charges or tie breaks changed.

## Mac audit

Use the [eight-worker whole-stream driver](graft-vectors-20261229.md#checking-the-dtl-score-stream)
and the same two late positive-transfer trees. A is the buffer reuse
version. B adds the dot cache. A separate draft for DNA branch checks
was also present when B was built. The driver calls no sequence code.
The two SHA-256 values agree with the previous record, including order.
Mosaic's residual 682 scalar placements are outside these checksums.

| Input | Count | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (MiB) | Instructions A / B (billions) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | 399,507,456 | 1279.99 / 1028.01 | 4344.02 / 3046.26 | 489.23 / 827.36 | 25676.48 / 18256.82 |
| Skew | 399,471,516 | 817.19 / 604.24 | 2608.47 / 1342.61 | 419.23 / 745.62 | 15867.86 / 8983.30 |

Total elapsed time fell 22.17% from 2,097.18 to 1,632.25 s.
Verification and builds shared this machine, and one short sampling
pass examined the Skew candidate. Raw wall times describe these
runs only. A further 4,194,304 placements starting at offset
301,989,888 on each tree gave identical hashes in worker order
1, 4, 8, 8, 4, 1. This short slice starts from a cold cache.

## Independent checks

Tree `4545ac41` on `79a6694d` contains only the new cache, hit
counter and tests. It passed 121/121 Release CTests on Apple Clang 21,
92/92 with GCC 13.2 on Shirokane (137592112) and the
[five-method control](../five_method_comparison.md) with 560/560 fresh
fits. All tree hashes, objective values, fitted η and accuracy metrics
matched the recorded control. The combined draft `0ec0e21e` also
passed 121/121 and 92/92 (137591571) and a second fresh five-method
check on the same 560 fits. Both the DTL neighborhood test and the
sequence branch test passed with Ubuntu arm64 ASan/UBSan, GCC 13.3.

The neighborhood regression checks actual hits and compares serial
and eight-worker results bitwise to the uncached solver, with different
path scales, sibling symmetry, two parameterizations, a changed tree,
short and restricted scans, memory planning, interrupted refills and
allocation failure. The following Linux checks completed on 30 December
2026 JST.

## Linux score stream

Job 137591696 ran the same whole-stream driver with GCC 13.2 Release,
GNU time and eight pinned Xeon 6966P-C cores on Shirokane. A used
tree `a27449ba`, B used `0ec0e21e`. Both include the DNA branch
trial. Only the dot cache, counter and tests differ. The four runs
completed. The SHA-256 values agreed on all 798,978,972 binary64
scores, in order. As on Mac, 682 residual scalar placements on Mosaic
fall outside this comparison.

- Mosaic `4350c05a8cbd046f3da6abf03cd88c02e3684de8451e209f96ea6c2e00e62887`
- Skew `f631e676fa5293d9248902dcb5f04f6c1cef8fe589b31b86c504132a40971eff`

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 1726.64 / 1381.95 | 4665.03 / 2880.81 | 444.51 / 767.97 | 1597.03 / 2462.30 |
| Skew | BA | 1235.53 / 903.78 | 2995.97 / 1704.22 | 367.26 / 697.10 | 2071.14 / 1022.64 |

Across the two trees wall fell from 2,962.17 to 2,285.73 s (22.84%)
and process CPU from 7,661.00 to 4,585.03 s (40.15%). The peak grew
by 323.46 MiB. Other busy time is the increase in Linux busy ticks
on the pinned CPUs minus the measured process CPU. It includes hashing
and concurrent work. It varied between arms, so these are observations
on a shared host. Sequence likelihood, root selection and convergence
time are outside this measurement.

## Whole first rounds on Shirokane

The same runtime sources as in the Linux stream check ran in builds
137590914 and 137591571. See the [positive-transfer ML protocol](deferred-dtl-moves-20261230.md#effect-on-10k-searches)
for the two input digests and model setup. Both alphabets used a
single unrestricted round with a ceiling of 420,000,000 evaluations
and 19,000 s per fit. DTLX used fixed root and η = 0 with branch and
parameter optimization. Each pair used the same eight pinned cores,
local XFS and GNU time on a shared host. Protein tasks 1 and 4 ran
on AMD EPYC 9654. The other six ran on Xeon 6966P-C.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137591689.1 | Mosaic GTR+R4 | BA | 1776.93 / 1556.76 | 4953.04 / 3600.95 | 11.266 / 11.608 | 1628.09 / 1407.78 | -4897168.248389 | 142 |
| 137591689.2 | Mosaic GTR+R4 | AB | 1891.83 / 1575.06 | 4925.24 / 3499.68 | 11.268 / 11.608 | 1739.03 / 1426.94 | -4897168.248389 | 142 |
| 137591689.3 | Skew GTR+R4 | AB | 1723.98 / 1446.23 | 3934.59 / 2785.50 | 11.171 / 11.530 | 1580.67 / 1305.67 | -4839774.681974 | 324 |
| 137591689.4 | Skew GTR+R4 | BA | 1400.72 / 1189.64 | 3666.09 / 2519.89 | 11.171 / 11.530 | 1260.16 / 1050.21 | -4839774.681974 | 324 |
| 137591691.1 | Mosaic LG+R4 | AB | 7279.71 / 6591.89 | 21492.96 / 18727.45 | 7.338 / 7.644 | 7050.26 / 6392.82 | -4247339.342099 | 186 |
| 137591691.2 | Mosaic LG+R4 | BA | 5328.13 / 4913.88 | 18057.02 / 15928.73 | 7.333 / 7.639 | 5173.47 / 4770.06 | -4247339.342099 | 186 |
| 137591691.3 | Skew LG+R4 | BA | 4828.86 / 5108.28 | 16659.83 / 16769.40 | 7.271 / 7.581 | 4696.69 / 4954.69 | -4184068.766019 | 446 |
| 137591691.4 | Skew LG+R4 | AB | 6812.38 / 7370.14 | 18830.77 / 17203.19 | 7.281 / 7.589 | 6591.30 / 7151.42 | -4184068.766019 | 446 |

All 16 runs completed a round (exit 6, round cap). No missing,
failed or timed-out runs. Every pair had identical scores, trees,
reconciliation state, models, traces and search records. RF is
unnormalized unrooted distance to the simulated truth. Within each
pair RF was zero. The archive and output hashes were checked.

| Input | Sister reuses | Further raw dot hits |
| --- | ---: | ---: |
| Mosaic DNA | 62,858,711 | 212,601,464 |
| Skew DNA | 117,216,283 | 186,348,333 |
| Mosaic protein | 62,171,177 | 213,039,257 |
| Skew protein | 116,959,874 | 186,595,876 |

The counts in B were identical across both orders. Sister counts
also matched A. The dot hits only save the raw calculation. The
outside scale and the log likelihood still depend on the placement.

DNA elapsed time fell 15.10% (6,793.46 to 5,767.69 s) and CPU
fell 29.02%. Both declined in all four pairs. Protein took 1.09%
less elapsed time overall (24,249.08 to 23,984.19 s), with two wins
on Mosaic and two losses on Skew. Protein CPU fell 8.54% overall.
Exclusive search time fell in all eight pairs. The separate midpoint
phase took 6.08% longer overall on protein. Peak RSS rose by 0.340
GiB on DNA and 0.306 GiB on protein. Automatic rooting, free η and
later rounds are outside these measurements.
