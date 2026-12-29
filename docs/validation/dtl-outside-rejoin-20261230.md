# Reusing outside messages below an unchanged subtree

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

## Eligibility and numerical scope

After a changed path, an outside solve can return nearly the same
normalized values as the original tree. Test this only with an
active [target coefficient table](dtl-weighted-targets-20261230.md)
and outside the changed inside path. Keep the just-computed score
at that node and retain the actual path scale. Reuse the saved
weights below it only if **every** normalized component differs by
at most 1e-12 of its saved value. An exact zero must remain zero.
Read compressed corrections in order and reject at the first miss.

In exact arithmetic a componentwise relative enclosure is preserved
by each nonnegative outside operator and final graft source.
All descendants of the unchanged node retain their original inside
rows. The remaining traversal therefore uses the same reference
subtree without adding another tolerance at each level. The actual
implementation rounds each operation. We measured the resulting
log-likelihood differences separately. A memory plan, a missing
table, or incompatible thread controls keep ordinary checks.
Tests require the new `spr_dtl_outside_rejoins` counter to activate
on the large fixture and remain unchanged on allocation failure
and after an explicit plan. They compare with direct scoring.

## Choosing the check

A Mac trial at 1e-14 saved 5.07% CPU across two late intervals.
At 1e-12 it saved 13.43%. The latter changed 156 Mosaic scores and
13 Skew scores, with a maximum absolute difference of 7.276e-12.
Applying the shortcut also at the current node saved 14.41% CPU
but changed 210 and 45 scores. On Linux the two variants saved
9.98% and 10.17% CPU over four pairs each (137599595, 137599606).
We kept the descendant-only version. It changed 42 and 23 values
in the two Linux intervals, compared with 77 and 55 for the other
version. Both had a maximum difference of 3.638e-12 there.

## Ordered DTL scores

Use the [ordered comparison protocol](dtl-weighted-targets-20261230.md#ordered-dtl-scores).
The Mac used a shared M2 Max and Apple Clang Release. Each arm
processed 16,777,216 moves per tree from offset 301,989,888 in both
orders. All eight runs finished. The two execution orders gave
identical streams for each arm and input. The largest absolute
log-likelihood difference was 7.276e-12.
Total wall time fell 16.31% and CPU time fell 12.59%.
Retired instructions fell 19.59%.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) | Max absolute difference |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 16.62 / 15.26 | 31.79 / 26.98 | 886.75 / 883.94 | 175.28 / 135.82 | 7.276e-12 |
| Skew | BA | 14.87 / 13.76 | 26.86 / 24.12 | 781.34 / 778.17 | 137.86 / 116.04 | 3.638e-12 |
| Mosaic | BA | 19.76 / 13.95 | 32.71 / 27.50 | 884.92 / 880.42 | 175.25 / 135.81 | 7.276e-12 |
| Skew | AB | 15.58 / 12.96 | 26.19 / 24.15 | 780.61 / 778.95 | 137.88 / 115.94 | 3.638e-12 |

Shirokane job 137599750 compared source snapshots `683bf3b7` and
`b653a857` on eight pinned Xeon 6966P-C cores with GCC 13.2 Release.
All four runs finished. Each pair covered the full streamed part
of one tree, 399,507,456 Mosaic moves and 399,471,516 Skew moves.
Other busy time estimates competing CPU seconds on those cores.
The shared nodes make small elapsed differences uncertain.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 318.13 / 237.86 | 836.57 / 675.74 | 1081.97 / 1083.35 | 777.98 / 421.44 |
| Skew | BA | 222.67 / 177.57 | 588.42 / 510.05 | 1001.28 / 1001.90 | 600.72 / 301.70 |

Of 798,978,972 comparisons, 7,429 differed in binary64.
The maximum absolute log-likelihood difference was 3.638e-12.
Total wall time fell 23.18% and CPU time fell 16.79%.
These are stream timings, excluding alignment likelihood and fitting.

SHA-256 for the new Linux streams

- Mosaic `9e59b0be56901fc53ea1578f7555e7f99a3b12d5900ab9cce7ffbce01262ab84`
- Skew `c03b3cf32dfdf7349462dc2104a2802d6b4e020d1869c721b78d93db1a9303b8`

## Paired 10k searches

We used the [same two-cohort protocol](dtl-weighted-targets-20261230.md#paired-10k-searches)
with the Linux snapshots above. Both trees ran in both orders on
eight pinned cores. Of 16 runs, eight GTR+R4 fits reached the
one-round limit and eight LG+R4 fits reached 84,021,000 evaluations.
All 16 were partial by design, with no normal stops, missing results,
failures or timeouts. The ceilings were 19,000 and 6,500 s per arm.
Every pair matched in final tree, likelihoods, fitted model,
reconciliation state and search trace. Mutual RF was zero.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137599827.1 | Mosaic GTR+R4 | BA | 1026.04 / 946.43 | 2474.86 / 2141.57 | 11.909 / 11.910 | 779.48 / 681.43 | -4897168.248389 | 142 |
| 137599827.2 | Mosaic GTR+R4 | AB | 661.45 / 578.44 | 1631.03 / 1481.81 | 11.902 / 11.905 | 509.03 / 427.34 | -4897168.248389 | 142 |
| 137599827.3 | Skew GTR+R4 | AB | 528.14 / 512.05 | 1388.78 / 1319.32 | 11.819 / 11.818 | 386.22 / 368.17 | -4839774.681974 | 324 |
| 137599827.4 | Skew GTR+R4 | BA | 875.20 / 797.66 | 2055.99 / 1900.70 | 11.826 / 11.827 | 638.65 / 583.10 | -4839774.681974 | 324 |
| 137599828.1 | Mosaic LG+R4 | AB | 1270.34 / 1270.64 | 3841.11 / 3902.73 | 7.862 / 7.862 | 1043.90 / 1051.56 | -4247381.512406 | 186 |
| 137599828.2 | Mosaic LG+R4 | BA | 1341.26 / 1360.49 | 3839.50 / 3878.37 | 7.861 / 7.862 | 1117.76 / 1148.08 | -4247381.512406 | 186 |
| 137599828.3 | Skew LG+R4 | BA | 829.75 / 835.72 | 3092.05 / 3050.43 | 7.754 / 7.752 | 691.59 / 699.10 | -4184075.509149 | 446 |
| 137599828.4 | Skew LG+R4 | AB | 1324.60 / 1258.95 | 3935.32 / 3817.28 | 7.760 / 7.760 | 1089.31 / 1051.71 | -4184075.509149 | 446 |

| Model | Wall | Faster | CPU | Round | Exclusive search | Peak A / B (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | −8.29% | 4/4 | −9.37% | −10.95% | −21.10% | 11.909 / 11.910 |
| LG+R4 | −0.84% | 1/4 | −0.40% | +0.20% | −16.22% | 7.862 / 7.862 |

GTR+R4 tasks 137599827.1 and .4 ran on EPYC 9654, .2 and .3
on Xeon 6966P-C. The LG+R4 tasks used EPYC except 137599828.3
on Xeon. The new counter recorded 80,206 and 31,764 outside
matches in DNA, 12,964 and 5,781 in protein (Mosaic then Skew).
Exclusive search time fell in all eight pairs. Three of four LG
runs took longer overall. The sequence midpoint phase varied by
more than the time saved there. We see no reliable overall LG
speedup for this change alone. The isolated DTL and first-round
DNA measurements give the clearest evidence.

## Verification

The Mac Release build passed 121/121 CTests with the independent
references enabled. Shirokane build 137599627 passed 92/92.
The Mac AddressSanitizer and UndefinedBehaviorSanitizer build passed
`spr_dtl_neighborhood`, `candidate_dp_correctness` and `spr_stream_correctness`.
The [registered control](../five_method_comparison.md) completed
560/560 fresh fits and matched all scientific records. These small
controls do not enter the large coefficient-table path.
