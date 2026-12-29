# Extending the DTL outside table within the same two storage allowances

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12, RQ-14 and RQ-20

## Where reuse stopped

Mac worker counters on the [late intervals](dtl-weighted-targets-20261230.md#ordered-dtl-scores)
identified two different limits. The instrumented baselines matched
both score hashes. On Mosaic, only 18,456 of 19,999 reference rows
fit. Missing rows accounted for 955,266 of 1,160,689 fresh child
solves. On Skew, all reference rows fit, but 1,058 of 5,177 distinct
inside rows exceeded the allowance of 16 recipient corrections. This
forced ordinary source calculation 2,094,446 times on eligible targets.

Giving the outside table another 128 MiB in an exploratory run
reduced Mosaic solves to 232,851. Allowing 48 recipient corrections
reduced Skew fallbacks to 245,963. Checking exact matches against
compressed rows saved only 199 and 2,078 solves. We did not add that
standalone check. Shirokane late intervals gave these changes in
aggregate time across the four pairs in each job.

| Job | Trial | Wall | CPU |
| --- | --- | ---: | ---: |
| 137599372 | Larger outside table | −15.26% | −22.03% |
| 137599373 | 48 recipient corrections | +0.10% | +0.03% |

The correction change alone had no measurable Linux benefit. The
two platforms use different precision in the recipient calculation.
For the combined version we first budget the full coefficient table
and all 48-entry correction lists. Only the unused part of the
384 MiB coefficient allowance can supplement the 384 MiB row
allowance. All guard and fallback rules still apply. The two
allowances cover these tables only. The optional dot cache,
workspaces and sequence likelihood consume additional memory.
The `spr_dtl_outside_rows` counter tracks the actual coverage. Tests
check reference coverage, allocation failure, the normal work path
and late installation of an explicit memory plan.

## Ordered DTL scores

Use the [ordered comparison protocol](dtl-weighted-targets-20261230.md#ordered-dtl-scores).
The Mac used a shared M2 Max and Apple Clang Release. Each arm
processed 16,777,216 moves per tree from offset 301,989,888 in both
orders. All eight runs finished. The two execution orders gave
identical streams for each arm and input. The largest absolute
log-likelihood difference was 1.091e-11.
Total wall time fell 46.59% and CPU time fell 51.65%.
Retired instructions fell 53.90%.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Instructions A / B (billions) | Max absolute difference |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 43.21 / 17.27 | 87.12 / 32.05 | 847.47 / 886.00 | 497.59 / 175.24 | 7.276e-12 |
| Skew | BA | 19.93 / 14.73 | 32.96 / 25.93 | 776.84 / 778.28 | 181.53 / 137.81 | 1.091e-11 |
| Mosaic | BA | 38.76 / 17.67 | 87.30 / 32.56 | 860.61 / 883.09 | 497.27 / 175.08 | 7.276e-12 |
| Skew | AB | 13.80 / 12.12 | 33.31 / 25.83 | 776.61 / 780.91 | 181.45 / 137.82 | 1.091e-11 |

Shirokane job 137599399 compared source snapshots `ee91b7a6` and
`683bf3b7` on eight pinned EPYC 9654 cores with GCC 13.2 Release.
All four runs finished. Each pair covered the full streamed part
of one tree, 399,507,456 Mosaic moves and 399,471,516 Skew moves.
Other busy time estimates competing CPU seconds on those cores.
The shared nodes make small elapsed differences uncertain.

| Tree | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (MiB) | Other busy A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | AB | 691.60 / 525.14 | 2231.88 / 1336.62 | 1079.57 / 1088.36 | 1077.73 / 1182.38 |
| Skew | BA | 377.04 / 372.66 | 891.08 / 966.21 | 1006.25 / 1008.46 | 1233.77 / 726.56 |

Of 798,978,972 comparisons, 9,318 differed in binary64.
The maximum absolute log-likelihood difference was 3.638e-12.
Total wall time fell 15.99% and CPU time fell 26.26%.
These are stream timings, excluding alignment likelihood and fitting.

SHA-256 for the new Linux streams

- Mosaic `b4d0638bc9bb43ffd4bf53f07fabef11fdc32c7dabfcf429e9df2af812bbbd01`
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
| 137599449.1 | Mosaic GTR+R4 | BA | 667.14 / 585.59 | 2059.79 / 1591.67 | 11.891 / 11.901 | 523.34 / 441.75 | -4897168.248389 | 142 |
| 137599449.2 | Mosaic GTR+R4 | AB | 673.94 / 602.77 | 2073.56 / 1589.80 | 11.894 / 11.905 | 530.98 / 455.25 | -4897168.248389 | 142 |
| 137599449.3 | Skew GTR+R4 | AB | 522.78 / 529.75 | 1366.41 / 1361.31 | 11.815 / 11.822 | 380.22 / 388.94 | -4839774.681974 | 324 |
| 137599449.4 | Skew GTR+R4 | BA | 573.16 / 563.63 | 1505.51 / 1492.22 | 11.817 / 11.815 | 423.38 / 410.89 | -4839774.681974 | 324 |
| 137599450.1 | Mosaic LG+R4 | AB | 1032.20 / 960.55 | 3473.30 / 3313.80 | 7.847 / 7.857 | 887.03 / 821.19 | -4247381.512406 | 186 |
| 137599450.2 | Mosaic LG+R4 | BA | 862.84 / 851.29 | 3185.93 / 3042.62 | 7.847 / 7.856 | 727.72 / 720.89 | -4247381.512406 | 186 |
| 137599450.3 | Skew LG+R4 | BA | 917.54 / 891.81 | 3122.91 / 3089.95 | 7.751 / 7.755 | 753.11 / 739.13 | -4184075.509149 | 446 |
| 137599450.4 | Skew LG+R4 | AB | 962.93 / 940.96 | 3333.29 / 3253.51 | 7.751 / 7.755 | 804.80 / 793.85 | -4184075.509149 | 446 |

| Model | Wall | Faster | CPU | Round | Exclusive search | Peak A / B (GiB) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | −6.37% | 3/4 | −13.85% | −8.67% | −14.44% | 11.894 / 11.905 |
| LG+R4 | −3.47% | 4/4 | −3.17% | −3.08% | −13.63% | 7.847 / 7.857 |

All pairs used Xeon 6966P-C. The new counter recorded all 19,999
outside rows on every B run. Mosaic weighted-target hits rose from
111,288,233 to 113,634,928 for DNA and from 47,878,793 to 48,964,936
for protein. Skew had no hit-count change on Linux. The two Skew DNA
pairs together changed little, with one wall increase of 1.33%.
All eight pairs used less process CPU time. This is strongest evidence
for families where the reference table was previously incomplete.

## Verification

The Mac Release build passed 121/121 CTests with the independent
references enabled. Shirokane build 137599394 passed 92/92.
The Mac AddressSanitizer and UndefinedBehaviorSanitizer build passed
`spr_dtl_neighborhood`, `candidate_dp_correctness` and `spr_stream_correctness`.
The [registered control](../five_method_comparison.md) completed
560/560 fresh fits and matched all scientific records. These small
controls do not enter the large coefficient-table path.
