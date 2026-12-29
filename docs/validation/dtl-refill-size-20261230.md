# Larger warm refills for unrestricted positive-transfer SPR

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

## Scope

A larger block amortizes the anchor solve, changed inside paths,
per-lane tables and dispatch. Keep 8,192 moves for the cold block
and use 65,536 only on a warm unrestricted binary stream with
transactional rollback, eight workers, at least 8,191 gene nodes
and 511 species states, and at least 65,536 moves remaining in
the allowance. Explicit memory plans keep the smaller block.
The optional pending dot buffer is sized inside the existing ceiling.

Polling still occurs at the first and every 256th subsequent move.
A wide read at the end of the tree hands the same sub-1,024 tail
back to scalar evaluation as ordinary blocks. The regression test
cancels beyond placement 8,192, retries at the same cursor and
checks ordinary scores, the candidate counter, the short final
refill and the 682-move scalar handoff.

## Picking the block size

Exploratory Shirokane late-stream runs used four pairs per variant,
two inputs and both orders. The first four comparisons used the
earlier `c47f2742` base and the last two used `ee91b7a6` with
65,536 moves. All scores agreed. The larger cut cache had little
CPU benefit. The final doubling saved less than 2% CPU and
increased the amount of speculative work per request.

| Job | Variant | Wall change | CPU change |
| --- | --- | ---: | ---: |
| 137599154 | 16,384 moves | −0.66% | −7.19% |
| 137599086 | 32,768 moves | −9.23% | −11.11% |
| 137599155 | 65,536 moves | −21.55% | −15.65% |
| 137599087 | 64 cut slots | +2.06% | −0.29% |
| 137599309 | 131,072 moves | −10.99% | −1.54% |
| 137599310 | Smaller lane chunks | −5.77% | +4.55% |

## Ordered DTL scores

Use the [ordered comparison protocol](dtl-weighted-targets-20261230.md#ordered-dtl-scores).
The Mac used a shared M2 Max and Apple Clang Release. Each arm
processed 16,777,216 moves per tree from offset 301,989,888 in both
orders. All eight runs finished. The two execution orders gave
identical streams for each arm and input. All paired scores matched bitwise.
Total wall time fell 38.58% and CPU time fell 20.78%.
Retired instructions fell 16.34%.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) | Max absolute difference |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 58.61 / 38.38 | 103.33 / 86.23 | 835.45 / 848.22 | 568.09 / 497.64 | 0 |
| Skew | BA | 29.83 / 15.75 | 47.61 / 32.72 | 766.48 / 776.78 | 243.93 / 181.53 | 0 |
| Mosaic | BA | 54.82 / 33.62 | 106.04 / 87.55 | 834.94 / 848.61 | 567.36 / 497.54 | 0 |
| Skew | AB | 23.89 / 14.91 | 43.94 / 31.90 | 766.86 / 773.89 | 243.93 / 181.36 | 0 |

Shirokane job 137599267 compared source snapshots `2785d625` and
`ee91b7a6` on eight pinned Xeon 6966P-C cores with GCC 13.2 Release.
All four runs finished. Each pair covered the full streamed part
of one tree, 399,507,456 Mosaic moves and 399,471,516 Skew moves.
Other busy time estimates competing CPU seconds on those cores.
The shared nodes make small elapsed differences uncertain.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 557.56 / 355.11 | 1537.95 / 1216.12 | 1067.38 / 1071.85 | 1056.52 / 394.23 |
| Skew | BA | 310.24 / 190.60 | 769.51 / 498.07 | 996.38 / 1001.33 | 565.54 / 444.36 |

All 798,978,972 paired log likelihoods were bitwise identical.
Total wall time fell 37.12% and CPU time fell 25.71%.
These are stream timings, excluding alignment likelihood and fitting.

SHA-256 for the new Linux streams

- Mosaic `c313fa46d8f007909b9e8da32fc25d832248401c462ccd7365a20fae99ad60f6`
- Skew `8464d501d5ecf03c71d0c1c3099ab7ff93bce52d5bf873fe7a413bce80a1cce4`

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
| 137599361.1 | Mosaic GTR+R4 | BA | 949.20 / 750.96 | 2536.56 / 2181.09 | 11.886 / 11.895 | 803.62 / 597.63 | -4897168.248389 | 142 |
| 137599361.2 | Mosaic GTR+R4 | AB | 915.21 / 698.99 | 2433.28 / 2088.83 | 11.879 / 11.894 | 765.83 / 552.76 | -4897168.248389 | 142 |
| 137599361.3 | Skew GTR+R4 | AB | 710.84 / 569.16 | 1766.61 / 1454.77 | 11.805 / 11.817 | 571.32 / 416.28 | -4839774.681974 | 324 |
| 137599361.4 | Skew GTR+R4 | BA | 729.53 / 577.95 | 1747.99 / 1438.38 | 11.807 / 11.818 | 565.87 / 431.88 | -4839774.681974 | 324 |
| 137599362.1 | Mosaic LG+R4 | AB | 1139.75 / 1166.02 | 4303.50 / 4363.30 | 7.837 / 7.840 | 987.79 / 1010.51 | -4247381.512406 | 186 |
| 137599362.2 | Mosaic LG+R4 | BA | 936.07 / 968.48 | 3621.36 / 3849.61 | 7.846 / 7.845 | 805.42 / 833.29 | -4247381.512406 | 186 |
| 137599362.3 | Skew LG+R4 | BA | 848.85 / 811.81 | 3097.14 / 2920.18 | 7.739 / 7.748 | 704.82 / 659.33 | -4184075.509149 | 446 |
| 137599362.4 | Skew LG+R4 | AB | 957.51 / 1030.22 | 3493.50 / 3369.57 | 7.740 / 7.752 | 820.89 / 882.98 | -4184075.509149 | 446 |

| Model | Wall | Faster | CPU | Round | Exclusive search | Peak A / B (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | −21.42% | 4/4 | −15.57% | −26.16% | −33.14% | 11.886 / 11.895 |
| LG+R4 | +2.43% | 1/4 | −0.09% | +2.02% | −27.34% | 7.846 / 7.845 |

All pairs used Xeon 6966P-C. The larger refills reduced exclusive
search time in all eight pairs, with a clear elapsed gain in DNA.
Protein total time rose 94.35 s. Its midpoint phase rose 193.43 s,
while exclusive search fell 99.57 s. This test isolates the DTL
change on the earlier sequence kernel, so it does not establish
a protein speedup. The 65,536 cap also lets the scorer prepare
more candidates than the caller eventually consumes if it stops
partway through a refill. The accepted move budget is unchanged.

## Verification

The Mac Release build passed 121/121 CTests with the independent
references enabled. Shirokane build 137599263 passed 92/92.
The Mac AddressSanitizer and UndefinedBehaviorSanitizer build passed
`spr_dtl_neighborhood`, `candidate_dp_correctness` and `spr_stream_correctness`.
The [registered control](../five_method_comparison.md) completed
560/560 fresh fits and matched all scientific records. These small
controls do not enter the large coefficient-table path.
