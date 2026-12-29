# Reusing internal LG+R4 projections in filtered SPR searches

30 December 2026 JST · aioi 0.1.74-dev · M1/M4/M6 · RQ-04–06, RQ-08–12,
RQ-14 and RQ-20

## Where the repeated work was

The search visits successive panels of a single fixed tree and model.
Changing which targets survive a reconciliation filter leaves the
unpruned source partials unchanged. In a Mac profile of the 10,000-tip
Mosaic and Skew protein runs, 4,804/4,839 and 5,268/5,333 sampled
`project<20>` stacks passed through `prepare_inside`. These counts
come from five eight-second samples per input with a 5 ms sampling
interval during the first 16,021,000 evaluations. Stacks from multiple
threads overlap. Sampling only located work, and was off during timing.

## Reuse rules and cost

The cache belongs to one sequence workspace and its immutable source
generation. It only starts on a repeated filtered positive-transfer
panel under the existing large LG FreeRate checks with eight requested
workers, at least 8,192 tips and at least 120,000 selected moves.
The existing scale and target guards and nested subtree cache take
precedence. Cold passes, explicit memory plans and CPU time limits
keep the previous computation.

The additional ceiling is **6 GiB**, including the index. The full
projection of every internal node must fit, otherwise caching stays
off. Spare space can hold up to a quarter as many midpoint projections,
assigned on demand. Each original pattern block and source node has
separate offsets for full and midpoint rows. An absent target or a
skipped subtree leaves the corresponding slot unfilled. A change in
block permutation or in the active targets cannot create a hit.

Only the coordinator assigns offsets. Workers copy completed projections
or produce disjoint sections using the ordinary arithmetic. A block
becomes readable after all preparation workers finish. An exception
discards a partly written allocation. Failure to allocate the optional
table keeps ordinary scoring available. Neither changed paths nor
outside messages are inferred from the presence of a cached row.

Tests compare against uncached scores and independent ordinary scoring,
change the live target set, exercise a final partial block, preserve
protected targets, inject allocation and worker failures, interrupt
preparation and retry. The checks also cover wrong worker counts,
short panels and explicit resource limits. The Mac Release build passed
121/121 CTests. The Shirokane build passed 92/92. The separate Ubuntu
arm64 GCC 13.3 ASan/UBSan runs reached the 4,200 s timeout for
`spr_boundary` and 1,500 s for `spr_stream_correctness`. Both timed
out a second time with eight available CPUs in place of three. No
sanitizer diagnostics appeared before those timeouts. All 560/560 fresh
[five-method controls](../five_method_comparison.md) matched the
decoded-input baseline on scientific results.

## Paired searches

Use the [fixed-root positive-transfer protocol](deferred-dtl-moves-20261230.md#effect-on-10k-searches)
and its protein input digest. Mosaic and Skew each have 1,000 species,
10,000 gene tips and 768 amino acid sites. The search fits LG+R4 and
DTL parameters and branches with DTLX η fixed at zero. Both builds
use the [eight-lane balanced walk](lg-cut-balance-20261229.md) and
[deferred cursor](spr-cursor-rollback-20261230.md). B adds the source
cache. Machine times include initialization, fitting, sequence and
reconciliation work. RF is an unnormalized unrooted split distance.

### Mac

Apple M2 Max, Apple Clang Release, eight workers, macOS time, cap
16,021,000 evaluations per arm. The Mac pair also includes the DNA
branch verification and identity kernel trials on both sides.
Concurrent builds, tests and other processes affected the two arms
unequally. Instruction counts and process CPU help distinguish a change
in work from differences in scheduling. Midpoint is the inclusive
`spr_midpoint_scoring` timer.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Instructions A / B (billions) | Midpoint A / B (s) | Joint log L |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 291.62 / 226.32 | 978.82 / 798.07 | 7.480 / 13.238 | 7585.12 / 6768.45 | 95.45 / 65.66 | -4247386.035551 |
| Skew | BA | 479.32 / 362.97 | 975.47 / 788.96 | 7.390 / 13.037 | 7142.95 / 6305.34 | 162.85 / 157.80 | -4184095.242109 |
| Mosaic | BA | 691.58 / 425.85 | 1062.71 / 936.64 | 7.487 / 13.011 | 7584.62 / 6767.52 | 241.66 / 117.38 | -4247386.035551 |
| Skew | AB | 573.45 / 383.20 | 988.89 / 821.47 | 7.390 / 12.955 | 7139.84 / 6302.15 | 224.24 / 115.96 | -4184095.242109 |

All eight runs reached the evaluation cap, with no missing runs,
failures or timeouts. Each alignment reproduced the same scores,
tree with lengths, search trace, evaluation record, fitted model,
rate matrix and reconciliation digest in both orders. Elapsed time
fell 31.32% and CPU fell 16.49%. Every pair retired fewer instructions
(11.24% across the panel). Peak RSS rose from 7.487 to 13.238 GiB.
Large variations in load make the wall effect on this Mac uncertain.

### Shirokane

A is tree `cbfab721` (137595690), B is `6711ae45` (137596096).
The two runtime sources differ only in the source cache. The isolated
builds omit both DNA trials. Array 137596367 ran each pair sequentially
on eight pinned Xeon 6966P-C cores with GCC 13.2 Release, local XFS
and GNU time. The per-arm ceilings were 84,021,000 evaluations,
one unrestricted round and 6,500 s. Round time runs from
`round_start` to `search_end` in the primary search.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137596367.1 | Mosaic LG+R4 | AB | 1016.34 / 750.00 | 3486.93 / 2669.38 | 7.545 / 13.346 | 867.67 / 613.65 | -4247381.512406 | 186 |
| 137596367.2 | Mosaic LG+R4 | BA | 1008.44 / 839.30 | 3632.65 / 2803.41 | 7.540 / 13.348 | 863.35 / 693.70 | -4247381.512406 | 186 |
| 137596367.3 | Skew LG+R4 | BA | 964.85 / 756.38 | 3656.59 / 2792.36 | 7.440 / 13.232 | 821.61 / 606.07 | -4184075.509149 | 446 |
| 137596367.4 | Skew LG+R4 | AB | 1006.21 / 764.64 | 3378.48 / 2522.87 | 7.437 / 13.233 | 851.45 / 621.89 | -4184075.509149 | 446 |

All eight fits stopped at the evaluation limit (exit 6), with zero
missing, failed or timed-out fits. The paired archives passed digest
and member checks. The scores, output trees, search records, traces,
parameters and reconciliation hashes agreed within every pair.
Mutual RF was zero. The table shows the common objective and RF to
the simulated truth.

Elapsed time fell from 3,995.84 to 3,110.32 s (22.16%) and CPU from
14,154.65 to 10,788.02 s (23.78%). The midpoint phase fell 31.77%,
from 2,741.07 to 1,870.33 s. All three measures fell in all four
pairs, with a peak RSS increase of 5.803 GiB. These measurements
cover the start of a round. Array 137596445 separately checks whole
first rounds.

### Follow-up sampling

Five new Mac samples per input found only 427 and 344 samples of
`project<20>` on `prepare_inside` stacks on Mosaic and Skew. In
the same samples 3,323/5,571 and 3,798/6,611 `prepare_inside`
stacks included `_platform_memmove`. The large copy share motivates
checking whether the scoring pass can read completed rows directly.

## Complete unrestricted rounds

Shirokane array 137596445 used the same two builds and paired search
protocol as above. The ceilings per fit were one full round, 420,000,000
evaluations and 19,000 seconds. Task 3 used eight pinned AMD EPYC 9654
cores. The other tasks used eight pinned Intel Xeon 6966P-C cores.
The two arms ran consecutively on the same cores. Other jobs could
share each host.

All eight fits reached the one-round limit (partial, exit 6), with
zero missing, failed or timed-out runs. Each Mosaic fit used
401,222,857 evaluations and each Skew fit used 401,272,532.
All four pairs matched on sequence, reconciliation and joint scores,
model, reconciliation state, search record, trace and tree including
branch lengths. Archive and member digests passed. Mutual unrooted
RF was zero. The last column is unnormalized unrooted RF to the
simulated truth.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137596445.1 | Mosaic LG+R4 | AB | 4652.48 / 3165.47 | 15761.66 / 11689.69 | 7.632 / 13.437 | 4499.26 / 3026.91 | -4247339.342099 | 186 |
| 137596445.2 | Mosaic LG+R4 | BA | 4590.73 / 3362.39 | 16939.25 / 12249.14 | 7.634 / 13.438 | 4441.24 / 3206.15 | -4247339.342099 | 186 |
| 137596445.3 | Skew LG+R4 | BA | 5776.32 / 4200.06 | 17692.52 / 11968.16 | 7.585 / 13.389 | 5543.97 / 3941.60 | -4184068.766019 | 446 |
| 137596445.4 | Skew LG+R4 | AB | 3871.79 / 2758.59 | 14703.06 / 10398.27 | 7.575 / 13.380 | 3736.93 / 2619.65 | -4184068.766019 | 446 |

All four pairs took less elapsed and CPU time with the cache. Summed
wall time fell from 18,891.32 to 13,486.51 s (28.61%), CPU time from
65,096.49 to 46,305.26 s (28.87%), and midpoint scoring from
14,889.23 to 9,644.47 s (35.23%). Maximum RSS rose by 5.804 GiB.
These are matched amounts of search work at fixed root and η. They
do not estimate the number of rounds to convergence. The separate
[direct read comparison](lg-source-views-20261230.md#complete-unrestricted-rounds)
uses this cache as its baseline.
