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
