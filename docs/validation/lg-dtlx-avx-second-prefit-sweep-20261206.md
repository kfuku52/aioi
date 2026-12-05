# Clean native timing of the second prefit LG256 branch sweep

The native stage completed all four exact captures and all eight clean timing arms. One of the four registered pairs qualified. On the loaded D/B AB pair, the ordered AVX left projection saved 3.354 seconds in second-pass assembly and 3.342 seconds in complete second-pass elapsed time. The three other pairs missed the registered three-percentage-point activity match. The full gate remains unmet.

## Native science and work

Job 134499726 ran the sealed D/B and E/A inputs within the ordinary original two-pass nonadaptive DTLX-auto LG+R4 branch initialization on b77285d7. It used HC014 Xeon 6966P-C, GCC 13.2, glibc 2.28, matching pinned BEAGLE libraries and the same selected CPUs 47, 48, 50, 51, 55, 57, 62 and 63 on package 0, NUMA node 1. The two consecutive branch passes used the same private branch scope and retained evolving branch lengths and likelihood workspace between pass one and pass two.

Every arm completed 19,998 coordinates on each pass and returned verified output at the normal budget-limited exit 6. The scalar/AVX science captures matched at all four registered contiguous 256-coordinate windows of each pass. Both families matched earlier sealed native scalar first-pass records byte-for-byte. The independently verified scores, model and Q, Newick, ordered trace and work all matched between computations. The native AVX control passed 7,680 finite, signed-zero and subnormal coefficients with the four rounding modes and three FTZ/DAZ gates. The timed runs retained one assembly per coordinate without capture and matched the exact captured endpoint.

| Family and start | First-pass evaluations | First-pass commits | Second-pass evaluations | Second-pass commits | Cumulative evaluations | Cumulative commits |
|---|---:|---:|---:|---:|---:|---:|
| D/B | 396,135 | 19,997 | 229,263 | 15,620 | 625,399 | 35,617 |
| E/A | 389,280 | 19,998 | 212,690 | 15,656 | 601,971 | 35,654 |

The cumulative totals include one initialization evaluation. D/B pass two recorded 74,152 derivative calls, 127,833 fresh likelihood queries, 11,658 cached queries, 4,688 unchanged-length requests and 15,620 branch verifications. E/A recorded 83,668 derivatives, 104,793 fresh queries, 8,573 cached queries, 4,616 unchanged-length requests and 15,656 verifications. The verified pair work receipts preserve the corresponding pass-one counts.

## Registered clean timing

A is scalar and B is AVX. Figures in each baseline-to-candidate column are always in algorithm order. Activity was measured within the second pass. The registered gate requires the same activity stratum with at most 3 percentage points between arms, at least 0.592 seconds saved in each second-pass timing, and at most 16 MiB incremental peak RSS.

| Family and order | Second assembly s, scalar → AVX | Second elapsed s, scalar → AVX | Competing load %, scalar → AVX | Load difference pp | GNU peak RSS change MiB | Disposition |
|---|---:|---:|---:|---:|---:|---|
| D/B AB | 5.868 → 2.515 | 19.234 → 15.892 | 15.93 → 16.75 | 0.82 | −0.004 | Loaded, passed |
| D/B BA | 5.863 → 2.499 | 19.238 → 15.857 | 38.37 → 28.28 | 10.09 | 0.000 | Activity mismatch |
| E/A AB | 5.882 → 2.604 | 19.087 → 15.669 | 32.81 → 26.11 | 6.70 | −1.500 | Activity mismatch |
| E/A BA | 5.889 → 2.601 | 19.068 → 15.639 | 15.72 → 26.21 | 10.49 | 0.000 | Activity mismatch |

All eight timing arms completed. There were no preview omissions, timeouts or missing arms. Whole GNU elapsed was 48.45 and 41.94 seconds for D/B AB, 48.69 and 41.92 for D/B BA, 48.62 and 41.95 for E/A AB, and 48.50 and 41.77 for E/A BA, listed scalar then AVX. These totals include both passes, setup and final independent verification. Only second-pass activity was used to qualify a timing pair. The earlier clean first-sweep comparison remains at zero of four matched pairs.

Scheduler accounting recorded stage and scheduler failure status 0, 601.764 elapsed seconds and eight allocated slots. The terminal archive and linked runtime inventories passed verification. A local recomputation reproduced both native exact receipts and all timing verdicts. This closes the approved prefit scope without a repeat or fitted-model run.

[Machine-readable evidence](lg-dtlx-avx-second-prefit-sweep-20261206.json.gz) · [Paired assembly-only timings](lg-dtlx-avx-paired-live-assembly-20261206.md)
