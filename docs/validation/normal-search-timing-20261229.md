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
