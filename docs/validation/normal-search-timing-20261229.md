# Time in the initial DTLX search on real and simulated trees

29 December 2026 JST · Shirokane · M4/M6 · RQ-06, RQ-08–12, RQ-14

The first search at η = 0 accounts for **87.35% of GTR+R4** and
**73.90% of LG+R4** elapsed time across the real orthogroups in B.
For synthetic X1-B and X1-A the corresponding shares are 72.70%
and 60.70%. These are ratios of summed times. For each run we measured
the interval between the corresponding `search_start` and `search_end`
updates in `dtlx_eta0_boundary`. Periodic copies of the last update
are excluded. This interval does not include later sequence starts.

The two slowest real DNA fits, OG0000035 and OG0000038, used
21,429 s in this phase. Their profiles differ. In B, OG0000035 made
17,955,927 sequence evaluation calls (6,564 inclusive seconds).
OG0000038 spent 4,991 inclusive seconds in branch optimization,
including 2,540 s verifying branch updates. Inclusive timers can overlap
and cover all phases. They cannot be added to obtain elapsed time.

## Matched normal stops

These are the completed [earlier comparison](spr-paths-rescue-20261229.md)
jobs, distinct from the gzip and subsequent optimization builds.
A is `999aba04` and B is `4c66de80` (build tree `e07541a6`).
Job 137575127 covers the 10 Triphyophyllum OGs under two models.
Job 137575671 covers two simulated 10,000-tip families, each with
1,000 species. All **48/48** searches stopped normally. No missing,
partial, failed or timed-out runs. The 24 matched pairs had identical
component scores, J, η, fitted model, evaluation count, stop reason,
tree including lengths and search trace. Mutual unrooted RF was zero
in every pair. Event output also matched on all 20 real comparisons.
We verified each archive and member checksum, run record and stdout.
RF to truth was recomputed from the saved simulated trees. There is
no known true tree for the real OGs.

| Cohort | Model | Pairs faster in B | Wall A / B (s) | CPU A / B (s) | Change in wall |
| --- | --- | ---: | ---: | ---: | ---: |
| Real OGs | GTR+R4 | 5/10 | 38,747.18 / 38,845.35 | 95,246.98 / 95,478.09 | +0.25% |
| Real OGs | LG+R4 | 6/10 | 9,003.03 / 9,011.83 | 25,593.26 / 25,781.82 | +0.10% |
| X1-B | GTR+R4 | 1/2 | 4,263.53 / 4,192.14 | 10,803.94 / 10,978.94 | −1.67% |
| X1-A | LG+R4 | 2/2 | 10,363.35 / 9,625.10 | 32,199.64 / 31,719.11 | −7.12% |

The real panel shows no overall speed gain. Only three DNA OGs
and no protein OGs reached terminal rescue candidates. The LG+R4 X1-A gain used 16.3–16.4 GiB
peak RAM in B versus 7.3 GiB in A. The X1 simulations have both orders but only one family per model. The
previous fixed-root NNI measurements do not predict full-search speed.

## Conditions

The consecutive arms in each task share eight pinned physical cores
on one Intel Xeon 6966P-C host. Different tasks may use different
shared nodes. The builds used GCC 13.2 Release and the pinned BEAGLE
CPU subset. Each job ran in its own study directory (`qsub -wd`),
with the benchmark in node-local XFS scratch. The completed results
consist of one JSON inventory and one compressed archive per task,
48 shared result files. Wall, CPU and process peak RSS (KiB converted
to GiB) come from GNU time. Each arm had a 30,000 s external timeout.

Both panels used `infer --reconciliation DTLX --parameter-mode ml
--threads 8 --seed 0 --root-search all --root-support off
--topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive
--x-rate auto --max-evaluations 1000000000000 --max-rounds 100000
--freerate-scale-step off` with progress and profiling enabled.
The OGs used `--traceback-mode viterbi_derivation --nni-batching off
--sequence-seed screened --spr-stop-gain 1` in both arms. They used
`--spr-batching off` for DNA and `--spr-batching on` for proteins.
The X1 simulations used `--traceback-mode off --spr-batching on
--nni-batching positive-start --sequence-seed off`. The latter omit
event reconstruction. They exclude the earlier failed history run
and the independent Mosaic and Skew investigations.

## Results by input

| Input | Tips × columns | Model | Order | Wall A / B (s) | Peak A / B (GiB) | First η = 0 search, B (s) | Shared J | RF to truth |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: |
| OG0000065 | 407 × 1803 | GTR+R4 | BA | 1292.19 / 1353.46 | 0.756 / 0.755 | 1181.40 | -83026.126598 | — |
| OG0000067 | 401 × 1500 | GTR+R4 | AB | 1300.49 / 1169.29 | 0.814 / 0.822 | 1047.07 | -272855.536227 | — |
| OG0000065 | 407 × 601 | LG+R4 | AB | 521.37 / 507.70 | 1.873 / 1.872 | 339.24 | -59964.394954 | — |
| OG0000067 | 401 × 500 | LG+R4 | BA | 570.05 / 566.28 | 1.914 / 1.903 | 342.55 | -192633.687401 | — |
| OG0000035 | 600 × 1752 | GTR+R4 | AB | 10436.01 / 10223.34 | 0.588 / 0.580 | 9865.61 | -20449.212904 | — |
| OG0000038 | 524 × 2241 | GTR+R4 | BA | 11601.31 / 12118.26 | 0.873 / 0.869 | 11563.63 | -159754.560898 | — |
| OG0000042 | 502 × 1503 | GTR+R4 | AB | 3984.41 / 3826.94 | 0.568 / 1.050 | 1388.88 | -154285.662227 | — |
| OG0000043 | 493 × 1569 | GTR+R4 | BA | 5012.11 / 5020.07 | 1.028 / 2.322 | 4632.20 | -102086.846687 | — |
| OG0000050 | 457 × 2889 | GTR+R4 | AB | 2518.62 / 2493.92 | 1.556 / 1.555 | 2151.74 | -338872.728897 | — |
| OG0000056 | 434 × 2502 | GTR+R4 | BA | 1680.90 / 1707.75 | 1.329 / 1.326 | 1475.05 | -203663.448882 | — |
| OG0000057 | 431 × 2094 | GTR+R4 | AB | 415.16 / 403.15 | 0.737 / 0.736 | 270.71 | -97660.648816 | — |
| OG0000068 | 400 × 1389 | GTR+R4 | BA | 505.98 / 529.17 | 0.750 / 0.749 | 353.95 | -75567.911114 | — |
| OG0000035 | 600 × 584 | LG+R4 | BA | 893.58 / 913.27 | 1.606 / 1.604 | 531.10 | -14711.450645 | — |
| OG0000038 | 524 × 747 | LG+R4 | AB | 2489.44 / 2563.03 | 1.890 / 1.889 | 2247.85 | -119824.725446 | — |
| OG0000042 | 502 × 501 | LG+R4 | BA | 626.94 / 567.73 | 1.282 / 1.283 | 359.20 | -80258.702186 | — |
| OG0000043 | 493 × 523 | LG+R4 | AB | 1349.67 / 1343.42 | 2.442 / 2.443 | 1100.93 | -62236.944158 | — |
| OG0000050 | 457 × 963 | LG+R4 | BA | 917.31 / 911.90 | 4.031 / 4.027 | 661.15 | -199087.781157 | — |
| OG0000056 | 434 × 834 | LG+R4 | AB | 869.44 / 849.70 | 3.404 / 3.403 | 553.04 | -128828.227977 | — |
| OG0000057 | 431 × 698 | LG+R4 | BA | 363.27 / 381.68 | 2.199 / 2.200 | 229.38 | -49854.506579 | — |
| OG0000068 | 400 × 463 | LG+R4 | AB | 401.96 / 407.12 | 1.569 / 1.753 | 295.04 | -44047.268992 | — |
| X1-B | 10000 × 1536 | GTR+R4 | AB | 2004.31 / 2035.49 | 11.437 / 11.436 | 1476.19 | -6647158.920293 | 4 |
| X1-B | 10000 × 1536 | GTR+R4 | BA | 2259.22 / 2156.65 | 11.395 / 11.408 | 1571.66 | -6647158.920293 | 4 |
| X1-A | 10000 × 768 | LG+R4 | AB | 5474.37 / 5196.56 | 7.288 / 16.325 | 3199.60 | -4208431.124183 | 16 |
| X1-A | 10000 × 768 | LG+R4 | BA | 4888.98 / 4428.54 | 7.312 / 16.435 | 2642.82 | -4208431.124183 | 16 |

## Effect of SPR batching on real OGs

29–30 December 2026 JST. Array 137588539 compared the same 0.1.74-dev
binary (`1e727af1`, build 137586275) with `--spr-batching off` in A
and `--spr-batching on` in B for both models. This experiment changes
the search trajectory. Its purpose is to quantify the cost and risk
of grouping several SPRs in a round.

Use the same ten empirical OG alignments, ML DTLX, automatic η, all
roots, root support off, Viterbi derivation, screened sequence start,
adaptive radius-four SPR, gain threshold one, NNI batching off,
FreeRate scale step off and seed zero. The same limits applied to
both arms at 100,000 rounds, a trillion evaluations and 30,000 s per
fit. The input inventory SHA-256 is
`b9403439b6845a2318c6a4f3b56ac9a1df188aeda5277b0d7a85286858f1fb94`.
Runs used GCC 13.2 Release, local XFS, GNU time and eight pinned cores
per pair on shared Shirokane hosts. Task 15 used AMD EPYC 9654, all
others Xeon 6966P-C. Results include startup, parameter fitting, root
and topology search and output. RF compares the two fitted unrooted
trees, divided by the sum of their nontrivial split counts. The true
trees are unknown. Larger joint log likelihood is better within a pair.

| Task | OG | Model | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Joint log L A / B | B − A | RF between fits |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137588539.1 | 65 | GTR+R4 | BA | 1128.01 / 269.54 | 2583.70 / 660.68 | 0.756 / 0.886 | -83026.127 / -83037.195 | -11.0679 | 0.3911 |
| 137588539.2 | 67 | GTR+R4 | AB | 1316.94 / 466.31 | 3138.36 / 1224.23 | 0.816 / 1.004 | -272855.536 / -272856.323 | -0.7872 | 0.3317 |
| 137588539.3 | 65 | LG+R4 | AB | 3828.98 / 405.97 | 10849.04 / 1208.02 | 1.715 / 1.982 | -59926.719 / -59964.395 | -37.6762 | 0.4059 |
| 137588539.4 | 67 | LG+R4 | BA | 2114.27 / 623.39 | 6694.86 / 1585.43 | 1.753 / 1.921 | -192639.224 / -192633.687 | +5.5363 | 0.2764 |
| 137588539.5 | 35 | GTR+R4 | AB | 8497.96 / 474.70 | 24260.85 / 1158.18 | 0.582 / 0.763 | -20449.213 / -20390.987 | +58.2263 | 0.7454 |
| 137588539.6 | 38 | GTR+R4 | BA | 11854.64 / 1993.95 | 30060.19 / 4832.61 | 0.870 / 1.247 | -159754.561 / -159580.993 | +173.5676 | 0.7102 |
| 137588539.7 | 42 | GTR+R4 | AB | 3812.76 / 735.96 | 11094.11 / 1783.51 | 1.048 / 0.892 | -154285.662 / -154272.750 | +12.9124 | 0.1343 |
| 137588539.8 | 43 | GTR+R4 | BA | 4987.97 / 753.23 | 11001.60 / 1846.12 | 2.318 / 1.281 | -102086.847 / -102164.815 | -77.9686 | 0.3837 |
| 137588539.9 | 50 | GTR+R4 | AB | 2143.13 / 589.25 | 5205.30 / 1574.58 | 1.554 / 2.119 | -338872.729 / -338885.538 | -12.8093 | 0.2004 |
| 137588539.10 | 56 | GTR+R4 | BA | 1523.69 / 446.78 | 3488.98 / 1048.18 | 1.329 / 1.752 | -203663.449 / -203721.672 | -58.2234 | 0.2297 |
| 137588539.11 | 57 | GTR+R4 | AB | 396.39 / 280.26 | 804.31 / 563.30 | 0.734 / 1.645 | -97660.649 / -97633.306 | +27.3425 | 0.0935 |
| 137588539.12 | 68 | GTR+R4 | BA | 460.08 / 156.21 | 1127.09 / 405.48 | 0.750 / 0.883 | -75567.911 / -75570.147 | -2.2356 | 0.0882 |
| 137588539.13 | 35 | LG+R4 | BA | 30000.05 / 857.48 | 128560.40 / 2975.04 | 1.049 / 1.606 | timeout / -14711.451 | — | — |
| 137588539.14 | 38 | LG+R4 | AB | 27822.94 / 2516.16 | 86295.83 / 8092.83 | 1.153 / 1.889 | -119835.911 / -119824.725 | +11.1857 | 0.7428 |
| 137588539.15 | 42 | LG+R4 | BA | 9199.08 / 853.12 | 20489.34 / 1842.14 | 0.806 / 1.287 | -80237.393 / -80258.702 | -21.3096 | 0.2465 |
| 137588539.16 | 43 | LG+R4 | AB | 12378.71 / 1179.51 | 30662.59 / 3441.08 | 2.220 / 2.445 | -62318.672 / -62236.944 | +81.7282 | 0.4163 |
| 137588539.17 | 50 | LG+R4 | BA | 6235.76 / 963.76 | 19628.38 / 2836.06 | 3.707 / 4.036 | -198999.839 / -199087.781 | -87.9424 | 0.2313 |
| 137588539.18 | 56 | LG+R4 | AB | 4896.45 / 916.35 | 13495.56 / 2463.29 | 3.038 / 3.399 | -128842.544 / -128828.228 | +14.3159 | 0.2807 |
| 137588539.19 | 57 | LG+R4 | BA | 1142.84 / 337.17 | 2585.74 / 887.98 | 2.004 / 2.190 | -49852.125 / -49854.507 | -2.3819 | 0.0818 |
| 137588539.20 | 68 | LG+R4 | AB | 1402.81 / 413.08 | 3572.99 / 1124.10 | 1.628 / 1.755 | -44028.135 / -44047.269 | -19.1336 | 0.1083 |

Of 40 runs, 39 stopped normally and one timed out. No missing or
failed runs. For OG35 protein A timed out (exit 124). That pair is
excluded from both time and objective summaries. All 19 completed
pairs ran faster with batching and all 19 produced different trees.

| Model | Complete pairs | Wall total A / B (s) | CPU total A / B (s) | Higher / lower B objective | Median B − A |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 10/10 | 36,121.57 / 6,166.19 | 92,764.49 / 15,096.87 | 4 / 6 | −1.51 |
| LG+R4 | 9/10 | 69,021.84 / 8,208.51 | 194,274.33 / 23,480.93 | 4 / 5 | −2.38 |

Total elapsed time fell by 82.93% on DNA and 88.11% on protein.
The joint objective changed by −77.97 to +173.57 on DNA and by
−87.94 to +81.73 on protein. One run per condition cannot isolate
host variation. With lower likelihood in 11/19 pairs and substantial
topology differences, this comparison gives no basis for enabling
batching unconditionally.
