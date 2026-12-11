# Two BEAGLE site bands for large LG+R4 model fits on AArch64

Eligible GCC 13 Linux AArch64 builds split a fixed-tree LG+R4
fit across two contiguous site ranges. Each range has a private
BEAGLE backend and returns its per-site log-likelihoods. Aioi sums
the site values in the original order. The path requires the
ordinary unshared likelihood workspace, at least 8,192 gene copies,
256 site patterns, four requested threads and the default memory
and floating-point modes.

## Shirokane fixed-work comparisons

The eight-core runs stopped at 350 evaluations with branch lengths
held fixed. All model parameters, likelihood components, trees and
ordered traces matched within each pair. Simulation B has 10,000
copies and 256 amino-acid columns. X1 A has 10,000 copies and 768
amino-acid columns. Kew 4.0 locus 4471 has 10,000 tips and 472
amino-acid columns.

| Job | Input | Wall s | Sequence parameter fitting s | Process CPU s | Peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135266202 | Simulation B, prototype | 770.42 → 452.91 | 733.88 → 416.55 | 796.18 → 892.18 | 3801.62 → 3801.25 | 120 |
| 135266203 | Kew, prototype | 1168.09 → 692.45 | 1154.35 → 678.71 | 1167.53 → 1279.66 | 6162.31 → 6169.62 | — |
| 135266204 | Simulation X1 A, prototype | 1001.42 → 547.79 | 963.94 → 510.47 | 1027.84 → 1078.59 | 5478.62 → 5705.25 | 122 |
| 135267053 | Simulation B, installed kernel | 757.25 → 446.89 | 721.84 → 411.74 | 779.81 → 878.09 | 3805.12 → 3784.50 | 120 |
| 135267054 | Kew, installed kernel | 1173.14 → 701.27 | 1159.44 → 687.46 | 1172.46 → 1294.64 | 6162.31 → 6169.25 | — |

The candidate reported two active model-fit workers. The extra
matrix work increased process CPU time while reducing elapsed time.
The empirical Kew pair has paired RF zero. In the prototype, the
four-band option fell back to the single-band workspace and had
similar elapsed time to its reference.

The native standing comparison (135267055) reproduced 560 scientific
rows and 336 paired fitted aioi states and ordered traces. The latest
installed variant passed 78 native CTests in job 135267988. The
paired Simulation B run 135267989 took 768.70 → 456.64 seconds and
matched the fitted state, likelihood, tree, RF 120 and ordered
trace at the same 350 evaluations. Job 135267990 verified all 560
standing rows and all 336 matched diagnostic and trace records.

[Standing five-method comparison](../five_method_comparison.md)

## Eight concurrent trials on 16 AArch64 cores

On eligible GNU AArch64 initial LG+R4 fits with recycled site bands,
16 or more requested cores allow eight simultaneous finite-difference
trials. Each trial still uses two site bands. Admission requires at
most 5,120,000 tip-pattern pairs. The trials keep independent mutable
partial and transition buffers and consume scores in optimizer order.

The Shirokane jobs each ran both installed builds on the same 16 pinned
physical cores. They kept branches fixed and ended with verified
outputs at 350 evaluations. Simulation B used DTL with 256 amino-acid
patterns and retained RF 120 to truth. Kew 4.0 locus 4471 used sequence
likelihood with 472 patterns and had zero paired RF. Both reproduced
the fitted coefficients, likelihoods, branch-labelled trees and ordered
traces. The candidate reported 16 active fit workers, up from four.

| Job | Input | Initial sequence fit s | Whole wall s | Process CPU s | GNU peak RSS MiB | Other busy core equivalents |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135281146 | Simulation B | 196.43 → 119.17 | 231.24 → 153.59 | 713.31 → 756.53 | 3803.19 → 10903.81 | 3.88 → 1.30 |
| 135281147 | Kew locus 4471 | 441.84 → 329.45 | 455.76 → 343.17 | 1136.03 → 1133.94 | 6186.38 → 22581.00 | 4.41 → 2.50 |

Simulation B ran candidate first on pca31. Kew ran baseline first on
pca07. The gradient phase took 146.24 → 68.74 seconds on Simulation B
and 191.48 → 83.94 seconds on Kew. Line-search times were similar. The
prototype pairs with closer competing activity (135280591 and
135280592) also matched their fitted outputs and improved whole wall
from 229.20 to 154.33 and from 435.16 to 331.01 seconds. The timing
benefit comes with more private buffers and higher peak memory.

All measured installed output inventories passed independent digest
checks. The GNU AArch64 installed build passed 78 CTests (135281145).
The integrated Mac executable passed 111 Release/reference CTests and
matched all 560 five-method scientific records, including 336 fresh
fitted aioi states, diagnostics and traces.
[Standing five-method comparison](../five_method_comparison.md)

A Simulation B control with DTLX, branch and parameter optimization
and fixed eta 0.35 used the shared native sequence backend in both arms
(135281864). Both runs reported 16 model-fit workers and reproduced
1,460,428 evaluations, RF 122 and the fitted tree, likelihoods and
trace. Whole elapsed on 16 pinned pca23 cores was 598.28 → 600.82
seconds and peak RSS 3175.94 → 3151.00 MiB. The run completed the
configured single NNI round. This workload uses a different initial
fit path from the private fixed-branch bands.

The fitted-branch, sequence-only Kew control (135281865) also used
the shared native sequence backend with 16 fit workers in both
arms. It matched the 1,599,999-evaluation endpoint and the paired
tree RF was zero. Whole time was 1022.55 → 1018.06 seconds and peak
RSS was 4001.38 → 4002.00 MiB on pca07. The native one-worker
standing suite (135281148) verified all 560 rows and all 336 paired
fitted models, diagnostics and ordered traces.

## Share exact branch lengths in private AArch64 site bands

Each eligible private fixed-tree LG+R4 site band uses one transition
matrix per distinct binary64 branch length. The first edge in the
original postorder publishes the matrix. Fit replicas share the
matrix index layout and keep private mutable matrices. The existing
admission rule requires at least about one eighth of the edges to
share an exact length. It preserves the ordinary allocation for
near-unique trees.

These comparisons fixed branch lengths and ended at the common
350-evaluation ceiling. The fitted coefficients, likelihoods, output
trees with branch lengths, and ordered traces matched in every pair.
Kew 4.0 locus 4471 had 10,000 tips and 472 amino-acid columns. The
paired Kew trees had RF zero. The 10,000-copy near-unique Simulation B
control had 256 amino-acid columns and retained RF 120 to truth.

| Job | Input and pinned cores | Wall s | CPU s | Peak RSS MiB | Other busy core equivalents |
| ---: | --- | ---: | ---: | ---: | ---: |
| 135284034 | Kew, 8 | 361.56 → 356.76 | 1115.42 → 1092.13 | 11357.75 → 10679.56 | 0.67 → 1.59 |
| 135284035 | Kew, 16 | 332.51 → 311.74 | 1161.10 → 1071.83 | 22580.88 → 21221.38 | 0.00 → 0.19 |
| 135284036 | Simulation B, 16 | 147.55 → 146.38 | 752.67 → 748.33 | 10903.62 → 10903.69 | 1.86 → 0.89 |

Earlier native repeats 135283340 and 135283341 also matched their
outputs. Eight-core Kew time was 1019.18 → 970.88 seconds with about
5.2 other busy cores in each arm. Sixteen-core Kew time was
341.18 → 322.36 seconds. The installed GNU build 135284033 passed
78 native CTests. macOS passed 111 CTests and matched the [560
standing results](../five_method_comparison.md).

## Concurrent initial fit trials on 16 cores

For the same eligible AArch64 banded workspace, an initial fit with 16
requested threads can evaluate two independent gradient perturbations at
once. Each trial owns private mutable BEAGLE buffers. The optimizer still
accepts scores in its original order. This change reuses the existing
thread budget and trial workspace controls.

Both quiet Shirokane comparisons used 16 pinned physical cores, the same
350-evaluation ceiling, and fixed branch lengths. The fitted model, all
likelihood components, tree and ordered trace matched. Simulation B had
RF 120 to truth and Kew had paired RF zero. The fits returned verified
endpoints at the evaluation ceiling.

| Job | Input | Reported model-fit workers | Initial sequence fit s | Total wall s | Process CPU s | GNU peak RSS MiB |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135267910 | Simulation B, 256 aa | 2 → 4 | 409.57 → 241.09 | 444.84 → 276.20 | 875.41 → 887.67 | 3786.19 → 5906.31 |
| 135267911 | Kew locus 4471, 472 aa | 2 → 4 | 679.37 → 479.51 | 693.16 → 493.14 | 1286.01 → 1284.01 | 6169.25 → 11482.31 |

Gradient evaluation wall time fell from 347.53 to 178.46 seconds on
Simulation B and from 401.34 to 203.33 on Kew. Line-search times stayed
similar. These results measure the initial fit and capped CLI elapsed
time. The measured memory cost includes the independent trial buffers.
The Shirokane archive digests and output inventories were independently
verified. The integrated macOS reference suite passed 111 CTests.
The installed X1 A LG+R4/DTL control (job 135268780) reproduced all 350
evaluations, RF 122 and the same fitted output. Sequence model fitting
took 515.89 → 301.43 seconds and whole wall 552.74 → 338.29 seconds.
Process CPU was 1083.36 → 1103.07 seconds and peak RSS was 5696.56 →
10996.81 MiB. Competing activity was 4.41 → 2.09 equivalent cores.
Job 135268782 verified all 560 one-worker standing rows and all
336 matched fitted diagnostics and ordered traces.

## Concurrent initial fit trials on eight cores

When eligible AArch64 site bands report two active workers, the initial
fit budgets each trial from that measured width. Eight requested cores
admit two independent trials by default, for four active fit workers
in these measurements. The lower-memory policy leaves the established
32-core width unchanged.

The three arms in each Shirokane comparison used the same eight pinned
cores, fixed branches and 350 evaluations. The trees, fitted parameters,
likelihoods and traces matched. Simulation B retained RF 120. The paired
Kew trees had RF zero.

| Job | Input | Trials | Active fit workers | Initial sequence fit s | Whole wall s | CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135268099 | Simulation B, 256 aa | 1 | 2 | 1220.92 | 1331.92 | 895.65 | 3753.31 |
| Same | Same | 2 | 4 | 690.31 | 800.96 | 905.29 | 5906.31 |
| Same | Same | 4 | 8 | 460.73 | 572.52 | 960.71 | 11883.81 |
| 135268100 | Kew locus 4471, 472 aa | 1 | 2 | 1217.34 | 1243.59 | 1299.35 | 6169.19 |
| Same | Same | 2 | 4 | 856.20 | 881.36 | 1305.52 | 11482.25 |
| Same | Same | 4 | 8 | 686.26 | 711.37 | 1343.42 | 22832.00 |

Competing activity was 5.06–5.19 equivalent cores on Simulation B and
3.12–3.21 on Kew. The two-trial configuration saved 29–40% of elapsed
time and used 5.8 GiB on Simulation B and 11.2 GiB on Kew. The four-trial
experiment saved 43–57% and reached 22.3 GiB on Kew. The archive and each
member digest were verified for both comparisons.

The installed macOS executable passed all 111 CTests and reproduced the
560 verified standing scientific records. The installed two-trial
default matched the original Simulation B endpoint with RF 120 at
350 evaluations in job 135269919. Whole wall fell from 1326.43 to
800.19 seconds, process CPU was 891.90 → 902.50 seconds and peak
RSS was 3783.50 → 5906.38 MiB. Mean competing activity was 5.15 →
5.07 core equivalents. Job 135269920 repeats Kew. Native job
135269921 verified 560 standing rows and 336 exact fitted states,
diagnostics and search traces.

## Shared transition construction in AArch64 LG bands

Two eligible LG+R4 site bands use the same transition matrices for
each fixed-tree model trial. They can construct one ordered sequence
of rows and upload it to their separate BEAGLE instances. The
independent pruning and ordered site-likelihood sum are unchanged.
Admission is limited to the tested short-to-medium regime of 256
through 512 distinct site patterns on the ordinary AArch64
CPU-double backend and default floating-point and memory settings.

The prototype comparisons used eight pinned physical cores and
the same 350-evaluation ceiling with fixed branches. All fitted
parameters, likelihoods, trees, RF and ordered traces matched.
Matrix timings sum the measured intervals across workers and may
exceed whole wall time.

| Job | Input | Patterns | Model fit wall s | Whole wall s | Process CPU s | Peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135270972 | Simulation B | 256 | 254.98 → 223.16 | 290.97 → 259.36 | 934.69 → 801.22 | 5906.31 → 5909.69 | 120 |
| 135270973 | Kew locus 4471 | 472 | 486.33 → 443.59 | 500.08 → 457.57 | 1300.28 → 1176.35 | 11482.38 → 11485.56 | — |
| 135270974 | Simulation X1 A | 768 | 299.19 → 302.21 | 334.38 → 337.59 | 1093.12 → 1095.63 | 10981.06 → 11000.50 | 122 |

Shared construction was used in 344, 347 and 344 trials,
respectively. Competing activity was 0.38 → 0.84, 0.05 → 0.31 and
0.69 → 0.85 core equivalents. Matrix work fell substantially on
the shortest two inputs. The X1 A prototype finished close to its
reference wall time, so the default excludes its pattern width.

The installed 256-pattern comparison (135275404) matched the
same 350-evaluation endpoint and exercised 344 shared trials.
Whole wall was 278.49 → 236.25 seconds, process CPU was
896.59 → 740.13 seconds and peak RSS was 5906.38 → 5909.62 MiB.
The candidate ran first. Competing activity was 0.46 → 0.17 core
equivalents. The 768-pattern control 135275406 confirmed zero
shared matrix trials and identical scientific results.

The installed Kew pair (135275405) matched all 350 evaluations,
the fitted model, verified likelihoods and ordered trace, with
zero paired RF. On eight pinned cores, model fit wall fell from
894.38 to 798.54 seconds and whole wall from 920.04 to 824.33
seconds. Process CPU fell from 1293.48 to 1130.40 seconds.
Peak RSS was 11482.75 → 11485.56 MiB. The candidate shared 347
matrix trials. Competing activity was 3.59 → 3.70 core equivalents.
The compact experiment archive SHA-256 is
`5097bb1ded08f4b4ec0fb659855392757da6c33ecb42399f5c4d303f5318fd9d`.

The installed GNU AArch64 build (135275403) passed 78 CTests.
Native job 135275407 verified all 560 standing records and matched
all 336 fitted diagnostics and ordered traces. The integrated Mac
build passed 111 CTests and independently verified all 560
standing runs.

Keeping the two matrix-band workers and tile alive across trials
gave similar elapsed times on the installed build. At 350 evaluations,
Simulation B took 674.63 → 678.91 seconds with 731.73 → 730.71
process CPU seconds (135276468). Kew took 447.31 → 451.25
seconds with 1142.65 → 1156.34 process CPU seconds (135276469).
Each pair returned the same fitted state, reported likelihood,
ordered trace and tree. Both used the existing two concurrent
gradient trials. The pool experiment remains outside the default.

Four concurrent gradient trials on eight cores were tested with
the installed matrix-sharing build. The two- and four-trial arms
matched all 350 evaluations and fitted results.

| Job | Input | Patterns | Initial fit wall s | Whole wall s | CPU s | Peak RSS GiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135276418 | Simulation B | 256 | 374.83 → 227.72 | 440.59 → 286.46 | 734.34 → 779.60 | 5.77 → 11.60 | 120 |
| 135276424 | Simulation X1 A | 768 | 303.12 → 203.35 | 339.14 → 239.68 | 1106.99 → 1210.02 | 10.74 → 21.09 | 122 |

Competing activity was 3.82 → 2.98 equivalent cores on
Simulation B and 0.08 → 0.18 on X1 A. The eight-core
memory cost increases with the number of replicas. The
installed-default candidate limits the larger fit width by
workspace size, with separate empirical and exclusion controls.

### Four trials on eligible eight-core fits

The installed default can use four gradient trials on eight
AArch64 cores when two site bands are available and the product
of tip count and distinct pattern count fits the tested working
range of 10,000 × 512. The cap covers the measured
10,000-tip Kew input at 472 patterns. The existing memory-budget
path keeps its own limits.

| Job | Input | Initial fit wall s | Whole wall s | Process CPU s | Peak RSS GiB | Trial workers |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135277379 | Simulation B, 256 patterns | 209.26 → 156.15 | 247.33 → 191.39 | 726.34 → 744.30 | 5.77 → 11.60 | 4 → 8 |
| 135277380 | Kew locus 4471, 472 patterns | 444.44 → 370.20 | 458.60 → 384.24 | 1160.63 → 1202.11 | 11.22 → 22.30 | 4 → 8 |
| 135277381 | Simulation X1 A, 768 patterns | — | 329.65 → 332.75 | — | 10.74 → 10.74 | 4 → 4 |

Each pair matched 350 evaluations, fitted parameters, likelihoods,
tree with branch lengths and ordered trace. Competing activity
was 2.02 → 1.12 equivalent cores on Simulation B, 1.23 → 0.92 on
Kew and 0.01 → 0.02 on the 768-pattern control. The separate Kew
trial-width replay (135276423) used the same registered input and
matched its fitted state at 1336.50 → 1095.80 seconds, with
5.29 → 5.31 equivalent competing cores and the same memory cost.

Native build 135277378 passed 78 CTests. Native job 135277382
verified all 560 one-worker standing records and all 336
paired fitted diagnostics and ordered search traces.
The integrated Mac build passed 111 CTests and independently
verified the 560 reused exact standing keys and inventories.

## Reuse retired partial slots in private AArch64 site bands

An eligible private LG+R4 band can recycle internal partial slots as
soon as its immutable tree schedule has consumed them. Each trial keeps
its own mutable pruning state, scaling rows and transition matrices.
The two bands and their trial replicas share the immutable slot layout.
The layout requires a synchronous AArch64 CPU-double resource, the
existing band admission conditions and a fixed rooted binary tree.

Shirokane job 135280582 compared the installed executable on eight
pinned physical cores on pca20. Simulation B has 10,000 copies and
256 amino-acid patterns. Both arms kept branches fixed, used eight
model-fit workers and returned the exact fitted model, likelihood,
rooted tree, diagnostics and ordered trace at 350 evaluations, with
RF 120 to truth. Every archive and listed member passed its digest
check. This comparison ended at the evaluation ceiling.

| Metric | Baseline | Recycled slots |
| --- | ---: | ---: |
| Whole wall s | 376.82 | 360.21 |
| Initial sequence fit s | 319.44 | 300.46 |
| Process CPU s | 793.37 | 745.46 |
| GNU peak RSS MiB | 11885.94 | 5514.12 |
| Other busy core equivalents | 3.72 | 3.67 |

The installed X1 A pair (135280584) used the same 350-evaluation
protocol, 768 amino-acid patterns and eight pinned pca12 cores.
Both arms used four active fit workers and matched likelihoods, fitted
parameters, trees, traces and RF 122. Whole wall fell from 332.56 to
314.59 seconds and process CPU from 1089.05 to 1027.49 seconds.
Peak RSS fell from 10996.00 to 5477.06 MiB, with other activity of
0.06 → 0.00 equivalent cores. The complete outputs passed the
same digest and fitted-state checks.

The installed Kew comparison (135280583) used eight pinned pca32
cores and matched the 350-evaluation endpoint at paired RF zero.
Whole wall was 411.35 → 403.73 seconds, process CPU was 1241.33 →
1187.51 seconds and peak RSS was 22838.25 → 11357.88 MiB. Other
activity was 2.13 → 1.95 equivalent cores. The candidate ran first.

The older two-trial prototype used the same 350-evaluation workload
on three inputs. It reproduced their scientific endpoints. Kew used
less memory during the candidate-first fit and had slightly more
competing activity.

| Job | Input | Whole wall s | Process CPU s | Peak RSS MiB | Other busy core equivalents |
| ---: | --- | ---: | ---: | ---: | ---: |
| 135280477 | Simulation B, 256 patterns | 249.21 → 229.15 | 782.32 → 715.09 | 5909.62 → 3801.50 | 0.33 → 0.32 |
| 135280478 | Kew locus 4471, 472 patterns | 756.90 → 767.24 | 1137.13 → 1117.16 | 11485.94 → 6186.44 | 2.66 → 3.03 |
| 135280479 | Simulation X1 A, 768 patterns | 350.80 → 327.33 | 1094.82 → 1057.20 | 11003.44 → 5483.12 | 2.37 → 1.85 |

The prototype jobs used source `8b2986d2`. An earlier Kew attempt
(135280292) supplied DTL rates to a sequence-only command. Both arms
rejected that configuration before fitting. The table uses the valid
rerun. The installed GNU AArch64 executable passed 78 CTests in
job 135280581. The integrated Mac build passed 111 Release/reference
CTests and reproduced all 560 verified standing results.
[Standing five-method comparison](../five_method_comparison.md)
