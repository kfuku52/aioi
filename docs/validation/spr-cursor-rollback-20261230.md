# Avoiding copies of the private SPR cursor

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · RQ-05–06, RQ-08–12,
RQ-14 and RQ-20

## Retry without two tree copies

After [deferring endpoint generation](deferred-dtl-moves-20261230.md)
almost all the remaining cursor cost in a late 10k slice was copying
the iterator and destroying the old copy. The positive-transfer stream
can now advance its private cursor directly on a warm unrestricted
binary tree with unique labels and at least 4,096 tips. Cold, smaller,
restricted and explicitly memory-planned refills retain the independent
trial cursor.

The new guard records the old cut and target positions, flags, current
move and validity of the traversal. A deferred bulk run does not modify
the candidate tree. The only growing set stores the adjacent clades
used for NNI deduplication. Because every successful new insertion is
followed by an append to a pre-reserved endpoint vector, that same
vector can roll back the set. The guard reconstructs the exact clade
keys, erases just those inserted during this attempt and restores the
cursor if the block fails. The success path disarms the guard before
the nonthrowing moves that publish the score block. Scalar iteration
is excluded during the transaction. Endpoint charges, budget polling
and caller views are unchanged.

## Eight-core Shirokane audit

Run the [late positive-transfer driver](deferred-dtl-moves-20261230.md#paired-linux-score-streams)
at offset 301,989,888 for 16,777,216 placements, eight workers, on
each of the two 10,000-tip gene trees from 1,000 species. A is
`d447c342` with deferred endpoints. B is `cbfab721`, the rollback
change in isolation. Both use GCC 13.2 Release. Shirokane job
137595697 kept the same eight pinned Xeon 6966P-C cores, ran each
pair sequentially and measured process times and peak RSS with GNU
time. Other busy time uses Linux busy ticks on those cores minus
process CPU, including the concurrent hash and other host load.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 46.09 / 40.74 | 146.62 / 145.10 | 527.02 / 519.52 | 72.85 / 37.31 |
| Skew | BA | 32.22 / 29.13 | 91.55 / 87.43 | 429.53 / 423.53 | 64.47 / 57.57 |
| Mosaic | BA | 42.97 / 41.92 | 147.96 / 144.21 | 528.41 / 522.41 | 29.35 / 58.79 |
| Skew | AB | 29.39 / 24.94 | 89.41 / 85.27 | 432.34 / 425.04 | 32.03 / 27.97 |

All eight runs completed. Both orderings on both trees gave identical
SHA-256 values for the stream of finite binary64 scores. Those values
also agreed with the [older driver results](graft-vectors-20261229.md).
All four comparisons used less elapsed time and CPU. Wall fell
9.25% from 150.67 to 136.73 s, CPU fell 2.85% from 475.54 to 462.01 s
and peak RSS fell by 6.00 MiB. Shared load varied. Direct comparisons apply within
this job. Each separate job had different load conditions.

## Complete Mac streams

Mac Release with Apple Clang 21 used the same
[raw score driver](graft-vectors-20261229.md#checking-the-dtl-score-stream)
on all unrestricted placements. Both executables also include the
same DNA branch trial and compact-tip identity kernel. The driver
does not use those paths. The two pairs had identical ordered
SHA-256 values for all 798,978,972 streamed binary64 scores. The
682 remaining scalar placements on Mosaic were checked for cursor
handoff, outside the score digest.

| Tree | Count | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (MiB) | Instructions A / B (billions) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | 399,507,456 | 1569.75 / 926.04 | 2985.58 / 2960.02 | 808.08 / 797.92 | 16832.04 / 16166.36 |
| Skew | 399,471,516 | 719.01 / 426.80 | 1325.32 / 1198.71 | 742.53 / 731.67 | 7443.12 / 6777.35 |

Total instructions fell 5.48% and CPU fell 3.53%. Wall fell by
40.89%. The A run coincided with heavier load and brief sampling.
Use the within-job Linux comparisons for elapsed-time evidence.

## Checks

The allocation regression counts full node-array copies against the
cold path, compares ordered scores to an eager control, forces clade
hash collisions and tests twelve refills at varying widths from a nonzero start.
It injects failures in the endpoint reservation, clade insertions and
a worker after generation, polls a synthetic CPU budget through the
refill, retries across a cut and at EOF, and covers plan changes,
radius limits and duplicate labels.

Mac Release passed 121/121 CTests including reference checks. The
[registered control](../five_method_comparison.md) passed 560/560
fresh fits with equal tree hashes, objectives, fitted η and accuracy
records. Shirokane Release 137595690 passed 92/92. Ubuntu arm64
GCC 13.3 ASan/UBSan passed the DTL neighborhood test. The dedicated
stream test also passed in both Release builds. Arrays 137596016
and 137596018 were still testing full GTR+R4 first rounds and LG+R4
prefixes, respectively, on the cluster.

## Paired 10k searches

Reproduce the [bulk endpoint study](deferred-dtl-moves-20261230.md#effect-on-10k-searches)
on the same inventories, starting parameters and fixed-root ML command.
A is tree `d447c342` with bulk generation and B is `cbfab721` with the
rollback change. Builds 137593187 and 137595690 used GCC 13.2 Release.
Each task ran A and B consecutively on eight pinned physical cores and
local XFS, with GNU time on a shared host. DNA task 4 and protein tasks
2 and 3 ran on AMD EPYC 9654. The other five used Xeon 6966P-C.

The 420,000,000 DNA ceiling let each fit finish a full unrestricted
round. The protein ceiling stopped each run after 84,021,000 evaluations.
The safety limits were 19,000 and 6,500 s per arm respectively. All
16 results are partial by design (exit 6), with zero failures, missing
runs or timeouts. The archive inventories passed verification. Both
arms gave identical search traces, work counts, trees with lengths,
parameters, scores, search records and reconciliation hashes. Mutual
RF was zero everywhere. The table gives the common joint objective and
unrooted RF split count to truth.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137596016.1 | Mosaic GTR+R4 | BA | 1423.64 / 1334.01 | 3302.20 / 3260.70 | 11.609 / 11.586 | 1270.26 / 1174.09 | -4897168.248389 | 142 |
| 137596016.2 | Mosaic GTR+R4 | AB | 1328.25 / 1089.51 | 3460.89 / 3253.20 | 11.608 / 11.584 | 1176.86 / 950.16 | -4897168.248389 | 142 |
| 137596016.3 | Skew GTR+R4 | AB | 944.77 / 843.61 | 2312.24 / 2197.33 | 11.526 / 11.507 | 800.32 / 693.55 | -4839774.681974 | 324 |
| 137596016.4 | Skew GTR+R4 | BA | 1461.58 / 1374.74 | 3356.79 / 3187.65 | 11.533 / 11.513 | 1233.91 / 1139.61 | -4839774.681974 | 324 |
| 137596018.1 | Mosaic LG+R4 | AB | 1017.59 / 1057.33 | 3654.28 / 3747.76 | 7.546 / 7.543 | 880.84 / 916.30 | -4247381.512406 | 186 |
| 137596018.2 | Mosaic LG+R4 | BA | 1787.15 / 1852.08 | 4849.99 / 4924.10 | 7.553 / 7.552 | 1526.21 / 1598.87 | -4247381.512406 | 186 |
| 137596018.3 | Skew LG+R4 | BA | 1502.60 / 1597.38 | 4326.11 / 4273.37 | 7.445 / 7.443 | 1266.61 / 1345.70 | -4184075.509149 | 446 |
| 137596018.4 | Skew LG+R4 | AB | 1029.20 / 990.59 | 3637.88 / 3543.67 | 7.443 / 7.437 | 880.40 / 841.40 | -4184075.509149 | 446 |

GTR+R4 used 10.01% less wall time (5,158.24 to 4,641.87 s) and
4.29% less process CPU, with savings on both measures in 4/4 pairs.
LG+R4 used 3.01% **more** wall time (5,336.54 to 5,497.38 s) and
0.13% more CPU. Only one protein pair was faster. Peak RSS decreased
slightly for both models.

On the protein pairs, exclusive search time fell from 867.89 to
823.40 s (5.13%) but the separate midpoint time rose from 3,554.61 to
3,738.97 s (5.19%). The changed cursor does not compute midpoint
likelihoods. These single pairs per order on shared nodes cannot assign
the cause of that increase. The measured gain in the isolated DTL
stream therefore translates more clearly to total wall time on DNA.
