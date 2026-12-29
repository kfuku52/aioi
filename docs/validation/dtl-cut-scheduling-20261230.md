# Balancing the work around a DTL cut

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

## What changed

Targets close to a cut require many new outside solves. Equal numbers
of targets leave one worker with a large fraction of that work. On
repeated positive-transfer refills with the target table enabled
and at least 32,768 moves, split cuts of at least 4,096 targets by
distance in traversal order. Inside 768 ranks use groups of at most
384 targets, otherwise 8,192. Schedule near groups first. Share
the inside path from the cut's grandparent to the common anchor,
built once per cut and published only when complete. The row payload
estimate is capped at 16 MiB per refill. Unfunded paths keep the
original groups. The plan and thread checks run on the coordinator.
Each lane writes to the original score indexes.

Lay out the coefficient table in the same order as the target
traversal. Tests exercise warm sharing, the cold start, an explicit
memory plan, and the handoff from a wide refill to a scalar suffix.

## Separating the changes

Each of the following initial Xeon probes used the two late 16,777,216
move intervals in both orders. We measured wall and process CPU
separately. All four score streams matched per comparison.

| Job | Trial | Wall change | CPU change |
| --- | --- | ---: | ---: |
| 137599834 | Smaller groups near the cut | −9.75% | +8.96% |
| 137599928 | Shared path alone | +6.68% | +1.36% |
| 137599929 | Both changes | −16.46% | −3.42% |

The Mac saved 9.38% wall and 3.65% CPU with both changes in this
short test. The complete Linux stream checks follow. The coefficient
order alone helped Mac CPU time but did not give a reliable Linux
speedup. Job 137600291 also isolated the table order with sharing
active. Over two orders of 67,108,864 moves per tree it matched
all scores, saved 0.43% CPU and took 6.94% longer on Xeon. Competing
CPU time rose from 137.57 to 262.96 seconds. We report the combined
end-to-end effect below.

## Traversal order alone

Use the [ordered comparison protocol](dtl-weighted-targets-20261230.md#ordered-dtl-scores).
The Mac used a shared M2 Max and Apple Clang Release. Each arm
processed 16,777,216 moves per tree from offset 301,989,888 in both
orders. All eight runs finished. The two execution orders gave
identical streams for each arm and input. All paired scores matched bitwise.
Total wall time rose 2.40% and CPU time fell 10.33%.
Retired instructions fell 0.01%.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) | Max absolute difference |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 17.59 / 17.32 | 27.15 / 24.09 | 882.39 / 884.58 | 135.91 / 135.83 | 0 |
| Skew | BA | 15.02 / 14.95 | 23.68 / 21.50 | 778.28 / 780.81 | 115.90 / 115.94 | 0 |
| Mosaic | BA | 13.76 / 12.81 | 26.22 / 23.32 | 880.88 / 883.41 | 135.86 / 135.84 | 0 |
| Skew | AB | 12.73 / 15.44 | 23.26 / 21.04 | 778.27 / 780.53 | 115.93 / 115.96 | 0 |

Shirokane job 137600102 compared source snapshots `eaad0dcc` and
`63a5d877` on eight pinned Xeon 6966P-C cores with GCC 13.2 Release.
All four runs finished. Each pair covered the full streamed part
of one tree, 399,507,456 Mosaic moves and 399,471,516 Skew moves.
Other busy time estimates competing CPU seconds on those cores.
The shared nodes make small elapsed differences uncertain.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 208.19 / 218.45 | 560.76 / 561.49 | 1082.45 / 1079.82 | 321.61 / 528.19 |
| Skew | BA | 168.21 / 168.17 | 439.04 / 444.55 | 1001.55 / 1001.28 | 404.23 / 386.49 |

All 798,978,972 paired log likelihoods were bitwise identical.
Total wall time rose 2.72% and CPU time rose 0.62%.
These are stream timings, excluding alignment likelihood and fitting.

SHA-256 for the new Linux streams

- Mosaic `9e59b0be56901fc53ea1578f7555e7f99a3b12d5900ab9cce7ffbce01262ab84`
- Skew `c03b3cf32dfdf7349462dc2104a2802d6b4e020d1869c721b78d93db1a9303b8`

## Adding grouped cuts with shared paths

Use the [ordered comparison protocol](dtl-weighted-targets-20261230.md#ordered-dtl-scores).
The Mac used a shared M2 Max and Apple Clang Release. Each arm
processed 16,777,216 moves per tree from offset 301,989,888 in both
orders. All eight runs finished. The two execution orders gave
identical streams for each arm and input. All paired scores matched bitwise.
Total wall time fell 13.67% and CPU time fell 0.49%.
Retired instructions fell 4.17%.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) | Max absolute difference |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 14.46 / 14.80 | 23.65 / 23.40 | 881.58 / 880.53 | 135.70 / 130.16 | 0 |
| Skew | BA | 16.25 / 13.13 | 21.79 / 21.21 | 778.61 / 777.50 | 115.88 / 110.86 | 0 |
| Mosaic | BA | 15.77 / 13.90 | 23.40 / 23.59 | 884.02 / 883.02 | 135.72 / 130.21 | 0 |
| Skew | AB | 16.30 / 12.37 | 20.96 / 21.16 | 777.53 / 781.69 | 115.79 / 110.85 | 0 |

Shirokane job 137600105 compared source snapshots `63a5d877` and
`51924cdb` on eight pinned Xeon 6966P-C cores with GCC 13.2 Release.
All four runs finished. Each pair covered the full streamed part
of one tree, 399,507,456 Mosaic moves and 399,471,516 Skew moves.
Other busy time estimates competing CPU seconds on those cores.
The shared nodes make small elapsed differences uncertain.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 191.90 / 140.48 | 506.00 / 477.17 | 1084.28 / 1088.83 | 182.39 / 228.55 |
| Skew | BA | 149.33 / 116.34 | 398.78 / 372.40 | 1000.41 / 1005.56 | 191.94 / 165.63 |

All 798,978,972 paired log likelihoods were bitwise identical.
Total wall time fell 24.74% and CPU time fell 6.10%.
These are stream timings, excluding alignment likelihood and fitting.

SHA-256 for the new Linux streams

- Mosaic `9e59b0be56901fc53ea1578f7555e7f99a3b12d5900ab9cce7ffbce01262ab84`
- Skew `c03b3cf32dfdf7349462dc2104a2802d6b4e020d1869c721b78d93db1a9303b8`

## Paired 10k searches

We used the [same two-cohort protocol](dtl-weighted-targets-20261230.md#paired-10k-searches)
with Linux source snapshots `e81ab7b2` and `09eeb794`. Each job ran both
arms in succession on eight pinned cores. These are positive-transfer
DTLX fits at fixed root and η zero. All 16 runs reached their
intended caps, with eight GTR+R4 first-round limits and eight LG+R4
prefixes of 84,021,000 evaluations. All were partial by design.
Normal stops, failures, timeouts and missing results were zero.
The external ceilings were 19,000 and 6,500 seconds respectively.
Final likelihoods, trees, model, reconciliation and trace agreed
within every pair. Mutual RF was zero.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137600132.1 | Mosaic GTR+R4 | BA | 540.89 / 472.54 | 1402.19 / 1377.90 | 11.885 / 11.887 | 386.18 / 323.46 | -4897168.248389 | 142 |
| 137600132.2 | Mosaic GTR+R4 | AB | 572.33 / 524.42 | 1493.16 / 1474.08 | 11.882 / 11.889 | 418.07 / 372.70 | -4897168.248389 | 142 |
| 137600132.3 | Skew GTR+R4 | AB | 456.71 / 448.11 | 1262.08 / 1244.00 | 11.798 / 11.800 | 320.07 / 301.79 | -4839774.681974 | 324 |
| 137600132.4 | Skew GTR+R4 | BA | 484.11 / 461.27 | 1304.10 / 1295.84 | 11.796 / 11.804 | 341.99 / 313.31 | -4839774.681974 | 324 |
| 137600133.1 | Mosaic LG+R4 | AB | 703.21 / 688.94 | 2096.82 / 2099.84 | 13.774 / 13.775 | 501.00 / 470.99 | -4247381.512406 | 186 |
| 137600133.2 | Mosaic LG+R4 | BA | 463.43 / 436.37 | 1568.62 / 1598.94 | 13.770 / 13.769 | 335.07 / 303.29 | -4247381.512406 | 186 |
| 137600133.3 | Skew LG+R4 | BA | 466.80 / 494.84 | 1739.59 / 1734.18 | 13.656 / 13.656 | 324.16 / 341.07 | -4184075.509149 | 446 |
| 137600133.4 | Skew LG+R4 | AB | 434.45 / 409.28 | 1553.07 / 1544.15 | 13.658 / 13.659 | 295.82 / 265.94 | -4184075.509149 | 446 |

| Model | Wall | Faster | CPU | Round | Exclusive search | Peak A / B (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | −7.19% | 4/4 | −1.28% | −10.57% | −20.12% | 11.885 / 11.889 |
| LG+R4 | −1.86% | 3/4 | +0.27% | −5.13% | −19.61% | 13.774 / 13.775 |

The paired searches include the same sequence and cursor changes in
both arms. The only difference between them is the combined patch
above. Task 137600133.1 ran on EPYC 9654 and the rest on Xeon
6966P-C. In Mosaic and Skew respectively, the new counter recorded
101,776 and 83,038 path reuses for GTR+R4, 20,719 and 16,098 for
LG+R4. Exclusive search time fell in all eight pairs. Overall LG
CPU rose slightly and one LG fit took longer. The results support a
smaller elapsed cost of the DTL work on these inputs, with limited
effect when protein sequence scoring dominates.

## Verification

Each stage passed 121/121 Mac Release CTests with reference tests
and 92/92 on Shirokane (137599998, 137600033). The Mac build with
AddressSanitizer and UndefinedBehaviorSanitizer passed
`spr_dtl_neighborhood`, `candidate_dp_correctness` and
`spr_stream_correctness` on the combined change. Both new
[five-method runs](../five_method_comparison.md) completed 560/560
and reproduced the scientific records. The small controls do not
exercise shared paths.

## Combined effect of the DTL changes

This comparison holds the sequence scorer, SPR cursor and gap-buffer
implementation fixed. The earlier arm uses the same DTL source as
the parent of the [target coefficient change](dtl-weighted-targets-20261230.md).
The later arm matches the compiled sources and tests of `37cce969`.
It includes those coefficients, [wider refills](dtl-refill-size-20261230.md),
[increased reference coverage](dtl-coverage-20261230.md),
[componentwise rejoining](dtl-outside-rejoin-20261230.md),
[ordered AVX-512 sums](dtl-ordered-avx512-20261230.md) and the two
changes described above. This measures their combined effect directly.

### Design and results

We used the [same two-cohort protocol](dtl-weighted-targets-20261230.md#paired-10k-searches)
with Linux source snapshots `566d2581` and `09eeb794`. Each job ran both
arms in succession on eight pinned cores. These are positive-transfer
DTLX fits at fixed root and η zero. All 16 runs reached their
intended caps, with eight GTR+R4 first-round limits and eight LG+R4
prefixes of 84,021,000 evaluations. All were partial by design.
Normal stops, failures, timeouts and missing results were zero.
The external ceilings were 19,000 and 6,500 seconds respectively.
Final likelihoods, trees, model, reconciliation and trace agreed
within every pair. Mutual RF was zero.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137600199.1 | Mosaic GTR+R4 | BA | 1069.69 / 475.91 | 2914.16 / 1365.96 | 11.569 / 11.890 | 916.40 / 328.96 | -4897168.248389 | 142 |
| 137600199.2 | Mosaic GTR+R4 | AB | 1630.50 / 746.02 | 4397.78 / 1962.75 | 11.577 / 11.895 | 1389.57 / 508.84 | -4897168.248389 | 142 |
| 137600199.3 | Skew GTR+R4 | AB | 695.44 / 452.59 | 1939.58 / 1239.42 | 11.482 / 11.803 | 550.83 / 311.97 | -4839774.681974 | 324 |
| 137600199.4 | Skew GTR+R4 | BA | 739.03 / 469.04 | 1994.09 / 1282.95 | 11.483 / 11.802 | 591.77 / 322.76 | -4839774.681974 | 324 |
| 137600198.1 | Mosaic LG+R4 | AB | 572.76 / 499.67 | 2041.07 / 1664.63 | 13.459 / 13.770 | 436.02 / 360.11 | -4247381.512406 | 186 |
| 137600198.2 | Mosaic LG+R4 | BA | 959.13 / 779.39 | 2469.99 / 1809.59 | 13.462 / 13.776 | 733.43 / 554.11 | -4247381.512406 | 186 |
| 137600198.3 | Skew LG+R4 | BA | 496.78 / 437.21 | 1752.02 / 1475.57 | 13.345 / 13.657 | 354.17 / 297.21 | -4184075.509149 | 446 |
| 137600198.4 | Skew LG+R4 | AB | 871.67 / 824.79 | 2538.08 / 2110.23 | 13.346 / 13.664 | 632.92 / 564.83 | -4184075.509149 | 446 |

| Model | Wall | Faster | CPU | Round | Exclusive search | Peak A / B (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | −48.16% | 4/4 | −47.97% | −57.30% | −73.85% | 11.577 / 11.895 |
| LG+R4 | −12.39% | 4/4 | −19.78% | −17.63% | −70.73% | 13.462 / 13.776 |

Tasks 137600199.2, 137600198.2 and 137600198.4 ran on EPYC 9654.
The rest used Xeon 6966P-C. Both CPU and elapsed time fell in all
eight pairs. The largest peak increased by about 0.32 GiB in each
model. The new arm used 114,452,953 and 92,590,203 weighted targets
per DNA search and 49,160,003 and 39,439,226 per protein prefix,
in Mosaic and Skew respectively. Exclusive search wall fell by over
70% in each model. LG midpoint scoring increased 8.18% in aggregate
and took longer in all four pairs. This limits the saving in the
protein run. A full search can change rates, revisit roots and enter
different scoring paths. The paired caps do not measure that workload.
