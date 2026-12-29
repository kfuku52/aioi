# Deferred endpoint generation for positive-transfer SPR

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · RQ-05–06, RQ-08–12,
RQ-14 and RQ-20

## What changed

The private reconciliation cursor generated the same SPR proposals
as the outer search and built a tree for each proposal. The block
scorer only reads the two endpoint IDs. It now requests endpoints in
runs of up to 256 from the existing deferred iterator. A scalar probe
handles the end of a run, radius limits and non-binary inputs that need
canonicalization. A copy of the committed cursor still protects a
refill from cancellation or an exception. Publication follows the
complete score block. The search and likelihood formulas are unchanged.

Budget polling follows positions 1, 257, 513 and so on, as before.
Candidate totals include generated prefixes even if a clade allocation
fails. The generation timer can now cover many endpoints in one call.
The regression compares eager and deferred starts at offset 73,
checks a held view, crosses cuts and block boundaries, exercises the
partial tail, forces cancellation and allocation failure, and checks
retry scores, timing counts, radius four and disabled cases.

## Isolated endpoint cost

Use the [two 10k late trees](graft-vectors-20261229.md#checking-the-dtl-score-stream)
from the fitted protein simulations. Start an unrestricted cursor at
301,989,888, then emit 16,777,216 moves in blocks of 8,192. Time each
mode from the first trial copy through the final pair of rolling
64-bit digests over cut and target IDs. The driver used a shared
Apple M2 Max with Apple Clang 21 Release. It exercised existing cursor
APIs, without the DTL solve or budget polling. A calls `next()`, B
calls `next_deferred()` and C calls `append_deferred()` in groups
of 256. D moves the cursor out instead of copying it, which loses the
retry guarantee and serves only to isolate copying overhead. The
order was ABCDDCBA per tree. All eight runs for each tree had the
same counts and digests.

| Tree | Order | Eager A (s) | Bulk C (s) | Copy + disposal in C (s) |
| --- | --- | ---: | ---: | ---: |
| Mosaic | AC | 19.066 | 2.850 | 2.743 |
| Mosaic | CA | 19.836 | 3.794 | 3.699 |
| Skew | AC | 25.529 | 6.740 | 6.548 |
| Skew | CA | 25.412 | 6.650 | 6.492 |

The four runs per mode took 89.84, 20.02, 20.03 and 0.37 s in total.
Avoiding tree construction accounted for almost all of the measured
savings. Copying the cursor dominated the remaining endpoint cost.
This test gives no estimate of time to convergence.

## Mac DTL results

The eight-worker [DTL driver](graft-vectors-20261229.md#checking-the-dtl-score-stream)
compares A with [dot reuse](graft-dots-20261229.md) and B with the
new refill. Both builds include the DNA branch trial, and B also has
the DNA identity kernel trial. The driver calls no sequence code.
The SHA-256 digests of all 798,978,972 finite binary64 values agreed
in order. The driver separately checked the handoff of Mosaic's
682 remaining scalar placements.

| Tree | Count | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (MiB) | Instructions A / B (billions) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | 399,507,456 | 1028.01 / 1569.75 | 3046.26 / 2985.58 | 827.36 / 808.08 | 18256.82 / 16832.04 |
| Skew | 399,471,516 | 604.24 / 719.01 | 1342.61 / 1325.32 | 745.62 / 742.53 | 8983.30 / 7443.12 |

These whole-stream runs took place at different times under variable
load including builds, tests and brief process sampling. The candidate
used 10.88% fewer instructions and 1.78% less CPU, but took **40.22%
more wall time**. A second pass alternated the binaries on the same
late slice as the cursor experiment. Both trees ran in each arm of
an ABBA sequence, with fresh processes and a cold score cache.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 99.18 / 79.15 | 186.46 / 178.92 | 574.55 / 575.00 | 1077.79 / 1017.30 |
| Skew | AB | 68.09 / 48.61 | 102.93 / 91.30 | 484.38 / 477.94 | 609.72 / 545.39 |
| Mosaic | BA | 81.20 / 89.16 | 185.34 / 172.41 | 572.97 / 574.03 | 1077.19 / 1016.74 |
| Skew | BA | 59.56 / 60.61 | 100.74 / 90.13 | 480.11 / 480.38 | 608.91 / 544.39 |

The paired runs also had identical score digests with no failures or
missing arms. They used less CPU and fewer instructions in every pair,
7.42% and 7.40% less in aggregate. Elapsed time fell from 308.03 to
277.53 s (9.90%) but both AB pairs favored B and both BA pairs
favored A. This supports the reduction in work. The size and even
the direction of the elapsed-time effect in a fit remain uncertain.

## Independent checks

Mac Release passed 121/121 CTests both on the isolated tree
`d447c342` against `bdd801da` and with the two DNA trials present.
Each build passed the [five-method check](../five_method_comparison.md)
with 560/560 fresh fits. All tree digests, objectives, accuracy
metrics and fitted η values matched the recorded control. Shirokane
build 137593187 passed 92/92 CTests.

## Paired Linux score streams

Shirokane job 137593645 repeated the late slice with GCC 13.2 Release
and GNU time on eight pinned Xeon 6966P-C cores. The runtime sources
differ only in the refill. A uses tree `4545ac41` and B `d447c342`.
The input, driver and bindings stayed fixed within each pair. All
eight runs finished. The score digests matched A, B and the previous
Linux control for this slice.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 70.09 / 61.64 | 172.75 / 163.28 | 531.71 / 528.41 | 53.50 / 89.44 |
| Skew | BA | 49.78 / 41.77 | 107.96 / 99.09 | 431.31 / 431.05 | 47.16 / 50.17 |
| Mosaic | BA | 64.81 / 60.89 | 169.68 / 164.13 | 527.21 / 528.39 | 70.21 / 74.74 |
| Skew | AB | 46.03 / 37.29 | 105.11 / 98.47 | 431.30 / 431.04 | 59.54 / 23.22 |

Both elapsed and CPU time decreased in every pair. Summed wall fell
from 230.71 to 201.59 s (12.62%) and CPU from 555.50 to 524.97 s
(5.50%). Peak RSS fell by 3.30 MiB. Other busy time uses the busy
ticks on the pinned CPUs less process CPU time, including hashing and
other load on the shared node. This measures DTL scoring in isolation.
Arrays 137594176 and 137594178 were submitted to check the effect on
searches with GTR+R4 and LG+R4.

## Effect on 10k searches

Shirokane builds 137592112 and 137593187 correspond to the runtime
sources in `5751d31b` (A) and `f6834174` (B). They differ only in
the refill. The GCC 13.2 Release binaries ran sequentially on the
same eight pinned physical cores per pair, with local XFS scratch
and GNU time. Other work can share these hosts. Array 137594176 used
DNA and 137594178 used protein. Each repeated Mosaic and Skew in both
orders. DNA tasks 3 and 4 and protein task 2 used AMD EPYC 9654.
The remaining five pairs used Intel Xeon 6966P-C.

Use the [late trees](spr-paths-rescue-20261229.md) with 10,000 gene
tips, 1,000 species, 1,536 nt or 768 amino acids. The input inventory
SHA-256 digests are

- DNA `3bbb23978c019a0d921be12d92a2a702d95173925e5fdb2d08fa81b0c371a2f2`
- Protein `4fd683164b59dbf44032207148404d9a532bca1223fcc37607f776613955de21`

Use the [positive-transfer ML protocol](lg-cut-balance-20261229.md#paired-cluster-runs)
with fixed root and η = 0, fitted DTL and FreeRate starts, branch
optimization and a single unrestricted SPR round. For GTR+R4 also
supply the fitted frequencies and exchangeabilities. Set a ceiling
of 420,000,000 evaluations and 19,000 s per DNA run. For LG+R4 use
84,021,000 evaluations and 6,500 s. Round time spans `round_start`
to `search_end` in the primary search. RF counts differing unrooted
splits against the simulation truth. The objective and RF are common
to A and B in each pair.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137594176.1 | Mosaic GTR+R4 | BA | 1578.93 / 1531.17 | 3474.18 / 3444.16 | 11.611 / 11.608 | 1426.27 / 1375.05 | -4897168.248389 | 142 |
| 137594176.2 | Mosaic GTR+R4 | AB | 1680.28 / 1306.74 | 3578.60 / 3241.43 | 11.610 / 11.607 | 1518.32 / 1159.08 | -4897168.248389 | 142 |
| 137594176.3 | Skew GTR+R4 | AB | 1718.52 / 1573.82 | 3631.11 / 3448.25 | 11.534 / 11.534 | 1487.09 / 1323.77 | -4839774.681974 | 324 |
| 137594176.4 | Skew GTR+R4 | BA | 1792.99 / 1481.24 | 3542.02 / 3296.47 | 11.533 / 11.534 | 1557.72 / 1248.38 | -4839774.681974 | 324 |
| 137594178.1 | Mosaic LG+R4 | AB | 1107.11 / 1026.84 | 3826.99 / 3624.46 | 7.543 / 7.547 | 962.09 / 884.05 | -4247381.512406 | 186 |
| 137594178.2 | Mosaic LG+R4 | BA | 1583.86 / 1448.36 | 4614.88 / 4586.89 | 7.553 / 7.552 | 1370.26 / 1242.45 | -4247381.512406 | 186 |
| 137594178.3 | Skew LG+R4 | BA | 969.19 / 1053.39 | 3314.90 / 3485.48 | 7.439 / 7.436 | 827.09 / 898.04 | -4184075.509149 | 446 |
| 137594178.4 | Skew LG+R4 | AB | 1068.00 / 1054.22 | 3651.19 / 3689.68 | 7.440 / 7.440 | 914.27 / 909.37 | -4184075.509149 | 446 |

All eight DNA fits completed one round after 401,384,648 or 401,389,899
evaluations. All eight protein fits reached the evaluation limit during
that round. All 16 were partial (exit 6). None were missing, failed
or timed out. After verifying archive and output digests, the paired
trees including lengths, component scores, parameters, search records,
traces and reconciliation hashes agreed exactly. Mutual RF was zero.

DNA elapsed time fell in 4/4 pairs, from 6,770.72 to 5,892.97 s in
total (12.96%). Process CPU fell 5.59% and round time fell 14.74%.
Protein elapsed time fell in 3/4 pairs, from 4,728.16 to 4,582.81 s
(3.07%). Protein process CPU was nearly flat (−0.14%) and the two
Skew orders gave opposite signs. Peak RSS changed by less than 4 MiB
per model. Neither panel estimates time to normal stopping.
