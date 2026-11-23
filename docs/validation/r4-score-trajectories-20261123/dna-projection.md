# Reusing unchanged DNA subtree contributions after a branch edit

On the multicopy 10,000-tip GTR+R4 family A, caching the unchanged child's transition-matrix product reduced whole-process CPU from 223.10 to 213.71 seconds at a ceiling of 554,103 evaluations. Both versions returned the same branch lengths, tree, parameters, likelihoods and search work. The 180,000-evaluation runs saved more CPU on Kew locus 4471 (13.6%) than on independent multicopy family B (1.5%).

The study starts from the implementation in a42ce118. After an accepted branch-length edit, only one child changes at most ancestors of the edited edge. The prototype retains products for up to 32 ancestors with up to 12 MiB of numeric storage per eligible workspace. Its keys include the node, child's content and incident length, site classes and fitted substitution model. The benchmark covers the native unblocked path for DNA with four FreeRate categories on at least 1,000 tips and at least 64 patterns. The protein and explicit-memory controls exercise their usual paths.

## Fixed work

Each row summarizes whole processes on shared Apple silicon. A and B each have 10,000 tips mapped to 1,000 species and use four workers with all-root DTL. The two empirical Kew loci each have 10,000 tips, a fixed root and one worker. Times are arithmetic means where an order-reversed repeat was registered. Peak RSS is the maximum within each arm. Every fixed-work group matched in logical evaluations, all raw counters, scores, diagnostics and tree including lengths.

| Case and model | Evaluation cap | Pairs | Parent → prototype CPU s | CPU change | Parent → prototype wall s | Parent → prototype peak GiB |
|---|---:|---:|---:|---:|---:|---:|
| Kew 4757 GTR+R4 | 100,000 | 2 | 18.08 → 16.11 | -10.9% | 55.14 → 48.82 | 1.82 → 1.82 |
| A GTR+R4 | 180,000 | 2 | 49.53 → 46.21 | -6.7% | 125.82 → 108.53 | 2.16 → 2.16 |
| Kew 4757 LG+R4 | 1,000 | 1 | 4.88 → 4.79 | -1.8% | 11.96 → 12.95 | 2.77 → 2.77 |
| B GTR+R4 | 180,000 | 2 | 44.17 → 43.53 | -1.4% | 76.32 → 82.15 | 2.16 → 2.16 |
| Kew 4471 GTR+R4 | 180,000 | 1 | 45.31 → 39.17 | -13.5% | 95.25 → 83.72 | 3.25 → 3.23 |
| Kew 4757 GTR+R4 (6GiB limit) | 1,000 | 1 | 2.23 → 2.29 | +2.9% | 4.88 → 4.61 | 3.52 → 3.52 |
| A GTR+R4 | 554,103 | 1 | 223.10 → 213.71 | -4.2% | 408.86 → 375.82 | 2.30 → 2.43 |

## Equal search CPU ceilings

The score change is the joint objective on A and the sequence log likelihood on Kew. RF is measured to simulation truth on A and to the starting tree on Kew. The last column compares the early part of each prototype trajectory with the historical 899a80c8 terminal score at the same ceiling. Historical multicopy fits used one worker. Wall time for these shared-host runs includes contention.

| Case | Search CPU limit s | Terminal score change | RF, parent → prototype | First topology change, CPU s | Whole CPU s | First reach of parent / historical score, search CPU s |
|---|---:|---:|---:|---:|---:|---:|
| A GTR+R4 | 15 | +1,321.25 | 106 → 106 | — → — | 40.68 → 40.36 | 13.69 / 1.75 |
| Kew 4757 GTR+R4 | 15 | +87.79 | 0 → 0 | — → — | 15.62 → 15.63 | 13.14 / 0.91 |
| A GTR+R4 | 120 | +442.28 | 66 → 66 | 59.89 → 51.52 | 148.11 → 147.44 | 120.04 / 18.57 |
| Kew 4757 GTR+R4 | 120 | +1,589.18 | 0 → 0 | — → — | 120.66 → 120.65 | 120.03 / 0.88 |

All 28 search processes returned independently verified partial fits at their respective ceilings, with zero failures or wall timeouts. All 40 direct kernel processes completed and matched their paired traces byte for byte, including repeated/zero rates, topology and taxon-label changes, model replacement and an independent terminal scorer. The exact study build passed 107/107 CTests and all five methods completed 112/112 inputs on the standing suite. These results cover the macOS prototype. A separate GNU/Linux component trial retained 25 successful direct probes before a parent process was killed. Its independent retry uses the original memory ceiling. [Commands, kernel source and patch, all per-arm measurements, historical targets and five-method inventory](dna-projection.json.gz)

## GNU/Linux component replication

Under GCC 13 on AArch64 Linux, the cached DNA projection reproduced all 40 registered branch-edit traces. Each comparison matched the trace digest and the independently evaluated endpoint. Six 10,000-tip GTR+R4 conditions used 1.17–1.36 times less kernel CPU per trace (parent CPU divided by candidate CPU). The LG+R4 control ratio was 1.009. The first attempt completed 25 direct measurements before a Kew 4471 parent process received signal 9. The original attempt lacked cgroup OOM counters. The retry revalidated the 25 completed records and ran the remaining 15 at the same 5,000 MiB limit. Three targeted correctness tests passed.

| Ordinary one-worker fit | Evaluations allowed | Mean process CPU s, parent → candidate | Mean wall s, parent → candidate | Maximum peak GiB, parent → candidate | Objective in both arms | RF in both arms |
|---|---:|---:|---:|---:|---:|---:|
| Kew locus 4757, GTR+R4 sequence only | 100,000 | 15.62 → 13.61 (−12.8%) | 15.64 → 13.64 | 1.100 → 1.102 | −788,157.73049 | 0 to input |
| Multicopy A, GTR+R4 with DTL | 180,000 | 78.88 → 76.07 (−3.6%) | 78.92 → 76.10 | 1.550 → 1.549 | −2,917,357.20479 | 106 to truth |

All eight order-reversed CLI runs returned verified partial fits at the requested evaluation ceiling. For each family, model, full tree with lengths, diagnostics, scores and all logical counters were identical across the four processes. This component experiment used its own frozen parent and a two-CPU container quota. The whole-process percentages above apply to that pair of executables. [Commands, binary hashes, budgets, first interruption and full recovery records](dna-projection-gnu-component.json.gz)

## Reuse during fixed-tree model optimization

A separate experiment retained a child transition-matrix product within a single node and rate category while evaluating a fixed topology. Multiple parent site patterns can use the same child pattern. All 52 direct processes agreed on the complete root-category vectors, baseline likelihood, 12 perturbed likelihoods and six slopes. The registered panel included nine 10,000-tip fitted states and four tied/zero-rate controls. GTR+R4 kernel CPU ratios ranged from 1.22 to 1.36 (stock CPU divided by projected CPU). LG+R4 ratios ranged from 0.95 to 1.02.

| Fixed-tree fit | 40 evaluations, stock / projected process CPU | 112 evaluations, stock / projected process CPU |
|---|---:|---:|
| Multicopy B, GTR+R4 | 1.17 | 1.22 |
| Kew, GTR+R4 | 1.17 | 1.20 |
| TL17, GTR+R4 | 1.15 | 1.28 |
| Multicopy B, LG+R4 | 1.00 | 0.94 |
| Kew, LG+R4 | 0.97 | 0.99 |
| TL17, LG+R4 | 0.96 | 1.00 |

All 24 optimizer processes agreed within each pair on the returned model (including Q, four rates and weights), number of evaluations, stopping state and final score. The independent final scorer agreed within 0.0000001 log units. Each cell measured one process per arm. The DNA improvement supports an ordinary inference test with this optimization enabled for GTR+R4. The protein fits took up to 6% more process CPU with reuse. [Matched fits, direct traces, experimental kernel and input hashes](fixed-child-classes.json.gz)

## Two-platform whole-search comparison on the integrated parent

The unchanged child's four-state transition product can be reused while successive certified branch edits visit the same ancestor. This prototype caches at most 32 ancestors and 12 MiB of projections. It requires an unblocked four-category DNA FreeRate fit with at least 64 compressed patterns. It bypasses protein and explicit-memory-limit fits. Multicopy A and B each have 10,000 tips mapped to 1,000 species. The Kew controls have 10,000 distinct species. The macOS comparison added the cache to the integrated repeated-leaf reconciliation verifier. The AArch64 GNU/Linux comparison used its frozen GTR-start parent with the same scalar-transition arithmetic repair on both arms.

At fixed evaluation counts, both executables returned identical trees including lengths, scores, fitted model, search and logical/physical counters within each comparison. With an explicit memory limit on Linux the cache sizes derived from process memory differed, and the actual streaming/block configuration and its scientific results agreed. The table gives whole-process arithmetic means on the shared host. RSS uses the largest process in each arm.

| Platform | Case | Fixed evaluations | Runs per arm | CPU s, stock → cache | Wall s, stock → cache | Peak GiB, stock → cache |
|---|---|---:|---:|---:|---:|---:|
| macOS | Kew 4757 GTR | 100,000 | 2 | 16.16 → 14.01 | 49.47 → 42.04 | 1.63 → 1.82 |
| macOS | Multicopy B GTR | 180,000 | 2 | 37.44 → 34.77 | 96.54 → 85.87 | 2.16 → 1.78 |
| macOS | Multicopy A GTR | 554,103 | 1 | 221.11 → 205.25 | 827.89 → 668.38 | 1.55 → 1.58 |
| macOS | Kew 4471 GTR | 180,000 | 1 | 44.78 → 37.94 | 156.82 → 127.29 | 2.65 → 2.66 |
| macOS | Multicopy B LG | 1,000 | 1 | 21.39 → 22.25 | 61.73 → 64.41 | 2.17 → 2.03 |
| macOS | Kew 4757 GTR 6GiB | 1,000 | 1 | 2.33 → 2.42 | 8.41 → 7.99 | 3.04 → 2.21 |
| macOS | A, true start GTR | 180,000 | 1 | 35.81 → 33.23 | 115.63 → 110.90 | 1.58 → 1.59 |
| GNU/Linux | Multicopy B GTR | 180,000 | 2 | 80.86 → 78.29 | 41.23 → 38.36 | 1.55 → 1.55 |
| GNU/Linux | Kew 4757 GTR | 100,000 | 2 | 14.73 → 12.90 | 14.79 → 12.97 | 1.10 → 1.10 |
| GNU/Linux | Multicopy A GTR | 180,000 | 1 | 121.11 → 104.03 | 64.71 → 50.43 | 1.55 → 1.55 |
| GNU/Linux | Kew 4757 LG | 1,000 | 1 | 7.12 → 6.69 | 7.32 → 6.84 | 1.55 → 1.55 |
| GNU/Linux | Kew 4757 GTR 2GiB | 1 | 1 | 2.25 → 2.35 | 2.55 → 2.51 | 0.52 → 0.52 |
| GNU/Linux | Multicopy A GTR | 554,103 | 1 | 372.44 → 323.26 | 304.49 → 269.69 | 1.62 → 1.62 |

At 120 search CPU seconds the first recorded improvement in topology occurred 6.63–7.88 seconds sooner with the cache in the three multicopy DNA comparisons. The macOS LG control reached its first SPR later and returned a lower joint score. Each row is one pair. The historical 899a80c8 target comes from one-worker macOS fits. The timed multicopy pairs used four workers, Kew used one, and the Linux rows also differ in platform from the historical target. Recorded crossing times have the resolution of emitted search snapshots.

| Platform and dataset | Δ sequence and joint log L¹ | RF, stock → cache | First move CPU s, stock → cache | First CPU s reaching 899, stock → cache | First CPU s reaching paired stock, cache |
|---|---:|---:|---:|---:|---:|
| macOS Multicopy B GTR | +156.25 | 66 → 66 | 58.70 → 52.07 | 41.65 → 36.53 | 120.10 |
| macOS Kew 4757 GTR | +473.48 | 0 → 0 | — → — | 0.78 → 0.86 | 120.02 |
| macOS Multicopy A GTR | +34.27 | 66 → 66 | 58.00 → 50.12 | 27.97 → 24.70 | 120.11 |
| macOS Multicopy B LG | -2,239.71 | 66 → 66 | 96.70 → 110.23 | 98.23 → 111.73 | — |
| GNU/Linux Multicopy B GTR | +31.73 | 66 → 66 | 75.45 → 68.16 | 42.17 → 37.08 | 120.06 |
| GNU/Linux Kew 4757 GTR | +609.68 | 0 → 0 | — → — | 1.31 → 0.91 | 120.04 |

¹ Sequence-only for Kew. The paired reconciliation score on each multicopy dataset was unchanged. RF is relative to simulated truth for multicopy and to the starting tree for Kew. A dash indicates no recorded event or crossing. A separate actual-checkout study repeats the four-worker LG control and adds a heterogeneous empirical LG control.

All 26 macOS and 20 Linux fits returned independently verified budget-limited results, with zero missing fits, wall timeouts or fit failures. An earlier uncorrected Linux parent failed one of three native correctness tests before running an inference. The corrected parent and candidate passed all three, and the macOS candidate passed 107/107 reference-enabled CTests. On the frozen macOS candidate, the five-method comparison completed 112/112 datasets per method at a shared 60-second wall ceiling. GeneRax DL and DTL reused 224 verified timings from November 22, and all 336 aioi DL, DTL and DTLX fits were measured on November 23. [Inputs, source changes, processes, baseline crossings, resources, test logs and standing comparison](combined-dna-projection.json.gz)

## Recovering scalar transition accuracy and CPU efficiency

AArch64 GCC 13 changed the floating-point contraction of the cached-decay reversible transition loop. On 1,200 historical scalar entries the current Release binary differed in 343 entries. A barrier on the accumulator restored all 1,200 entries both with the release flags and with contraction disabled. Forcing fused multiply-add produced 307 mismatches in the latter build. Restoring scalar order raised the cost of the 20-state GNU LG kernel, motivating a separate protein optimization.

The first experiment computed the decay-weighted source row once. Its results matched the corrected scalar in all seven tested model traces on both platforms. A second experiment accumulated four distinct output entries together in eigenmode order. Both tested layouts reproduced all seven GNU reference traces. On AppleClang they changed bits in LG, WAG and the codon model. The table shows median kernel CPU seconds over four interleaved 200-repetition processes per arm. The weighted-row and four-source-row studies had independent scalar controls. Times measure matrix construction.

| Platform, model | Scalar → weighted row (s) | Scalar → four source rows (s) | Four-source-row trace matches scalar |
|---|---:|---:|---|
| macOS AppleClang, Kew GTR | 0.986 → 1.167 | 0.972 → 0.991 | Yes |
| macOS AppleClang, LG | 1.424 → 1.229 | 1.429 → 0.770 | No |
| macOS AppleClang, WAG | 1.423 → 1.142 | 1.392 → 0.789 | No |
| macOS AppleClang, GY94 | 2.298 → 1.979 | 2.235 → 1.100 | No |
| GNU/Linux GCC 13, Kew GTR | 0.608 → 0.722 | 0.638 → 0.766 | Yes |
| GNU/Linux GCC 13, LG | 1.547 → 1.227 | 1.654 → 0.675 | Yes |
| GNU/Linux GCC 13, WAG | 1.546 → 1.316 | 1.645 → 0.676 | Yes |
| GNU/Linux GCC 13, GY94 | 2.902 → 2.586 | 3.084 → 0.974 | Yes |

The combined prototype calls a separate large-state routine. It uses the weighted row on AppleClang AArch64 and four source rows on GNU AArch64 GCC 13+, with the scalar path for fewer than 20 states. We tested the public transition function and the internal path with cached frequency factors on JC, GTR, skewed GTR, empirical Kew GTR, LG, WAG and GY94. Each compiler and contraction mode compared 9,767,928 matrix entries against its own corrected scalar. All 39,071,712 entries agreed bit for bit across the four builds, and all 56 processes completed. The long timing studies above measured the component implementations, while the broad agreement study tested the combined dispatch. Whole-tree inference with the dispatch is a separate experiment. [Builds, seeded length and rate inputs, negative controls, timings and complete trace inventories](transition-output-kernels.json.gz)

## Adopted DNA branch-projection cache

The native branch sweep now reuses the unchanged child's projected likelihood under GTR+R4. Reuse requires a matching ancestor, model, pattern classes, child subtree and branch length. The cache holds at most 32 ancestors and 12 MiB of projected values. Explicit memory budgets and blocked-site evaluation retain their existing paths. On AArch64 GCC 13+ the transition accumulator preserves the historical scalar arithmetic.

The Release binary built from the adopted inference sources passed all 107 reference-enabled CTests. In an order-reversed pair of pairs on Kew 4757 at 100,000 evaluations, mean whole-process CPU fell from 15.80 to 14.02 seconds (11.3%), mean wall from 53.87 to 49.10 seconds, and the largest peak RSS was 1.75 versus 1.82 GiB. The emitted trees with branch lengths, fitted model, sequence score, counted work and profiling counters were identical. In a four-worker LG+R4 negative control on multicopy family B at 478,940 evaluations, the joint score and full tree also matched. CPU was 134.12 versus 134.36 seconds. These are the first six completed fits from an 18-run actual-binary calibration. The earlier timed LG comparison above returned a lower endpoint at 120 CPU seconds.

All 560 five-method fits were newly executed on November 23, including GeneRax DL and DTL. Each method completed all 112 inputs. All scientific results and counted evaluations matched the preceding release control. No method failed, timed out, returned partial output or lacked a result. [Adopted source and executable fingerprints, calibration, complete tests and five-method inventories](checkout-sibling-projection.json.gz)

## Reusing DNA child projections during fixed-tree model fitting

The prototype computes a child's transition product once per distinct child pattern class during each fixed-tree model trial. The measured benefit depended on the platform. We tested the same 10,000-tip multicopy family A, all-root DTL, GTR+R4, four workers and exactly 554,103 evaluations. The reference arm in each comparison already had the branch-sweep projection cache. Parent and candidate returned identical trees including lengths, fitted models, likelihoods, reconciliation and counted work within each platform.

| AArch64 platform | Runs per arm | Whole CPU s | CPU change | Wall s | Largest peak RSS GiB | Joint log likelihood for both arms |
|---|---:|---:|---:|---:|---:|---:|
| macOS AppleClang, factorial study | 2 | 206.49 → 177.93 | −13.8% | 682.34 → 580.64 | 2.07 → 2.09 | −2,742,555.25044 |
| Linux GCC 13.3, checkout-based study | 1 | 292.33 → 308.08 | +5.4% | 250.19 → 264.81 | 1.62 → 1.62 | −2,742,556.15602 |

On the shared Mac, all nine runs in this factorial cell agreed on the scientific outputs. Mean CPU was 213.41 seconds with both caches off and 192.14 seconds with only the fixed-tree cache. The separately built checkout control used 214.62 seconds. Seven runs were new and two reused verified November 23 outputs from the same commands and binaries. The Linux parent and candidate were built from the adopted checkout sources and its experimental patch. On empirical Kew 4757 at 100,000 evaluations, their order-reversed mean CPU was 12.83 → 12.66 seconds. The two platforms have separate builds and execution conditions. Each Linux executable passed the three targeted correctness tests. All 28 isolated Linux processes in ten groups matched the reference on root conditionals, scales, 13 likelihood traversals and six model-direction slopes. The extra fixed-tree cache remains experimental.

A separate prototype for LG+R4 precomputed transition-column sums for tip observations inside the general kernel. All 34 fixed-tree processes agreed with their controls. Mean kernel CPU seconds increased on each of the four fitted data sets, from 10.29 to 10.91 on B, 10.28 to 11.07 on A, 7.42 to 8.03 on Kew 4757 and 5.43 to 6.12 on TL17. These measurements cover fixed-tree scoring only. [Builds, fixed-work outputs, correctness checks and per-process timings](fixed-model-projection-platforms.json.gz)

## Whole-search effect of faster protein transition matrices

The 20-state transition-matrix experiment above used separate arithmetic paths for AppleClang and GCC. At a fixed evaluation cap, the approximately 2.45-fold GNU improvement in matrix construction produced little change in whole-process CPU. The table compares the corrected scalar control and the optimized version at each fixed workload. All outputs matched within platform, including the tree and lengths, model, reconciliation, likelihood and counted work. B has 10,000 tips and 1,000 species, uses four workers and all-root DTL. TL17 uses one worker and sequence likelihood.

| Case, LG+R4 | Evaluation ceiling | Runs per arm and platform | Apple whole CPU s | GNU whole CPU s |
|---|---:|---:|---:|---:|
| Kew TL17 | 100,000 | 2 | 17.56 → 17.74 | 31.47 → 30.78 |
| Multicopy B | 160,000 | 2 | 51.19 → 51.91 | 131.76 → 131.50 |
| Multicopy B | 478,958 | 1 | 149.29 → 142.59 | 258.04 → 258.29 |

At a 120-second search CPU ceiling the LG sequence score on TL17 increased by 433.41 on macOS and 12.86 on Linux. The B joint score changed by 0.00 and +143.79 respectively. On the Kew 4757 DNA control the changes were −6.46 and +0.59. These timed cells have one pair per platform. Their realized work and wall time differ. The 160,000 ceiling on GNU B returned 159,999 counted evaluations in both arms. All 40 search processes returned feasible budget-limited results with a final verification. The three targeted correctness programs passed on both executables on each platform (12/12). The host-side replays used 20 fresh model/tree score pairs and 20 verified exact reuses. IQ-TREE agreed within 0.000051 with every reported sequence likelihood. [All fixed-work and timed cells, shared-host CPU, wall, peak RSS, RF, and recorded reaches of control and historical targets](transition-ordinary-platforms.json.gz)

## How many child pattern classes justify reuse?

At each internal node the experiment applied projection reuse when the sum of the two children's distinct pattern-class counts was at most a chosen multiple of the parent's count. Five fitted GTR+R4 states tested four thresholds from 0.25 to 1.5 plus the unmodified dense calculation. Zero rates, ties, skewed weights and a protein control supplied four further groups. All 52 processes per platform agreed with the dense reference at every score, model-direction slope and root fingerprint. The table shows kernel CPU seconds for 13 traversals per process. B, Kew 4757 and A have two runs per setting, TL17 and the B 600-second endpoint have one.

| Fitted state | AppleClang dense → ratio 1.5 | GCC dense → ratio 1.5 |
|---|---:|---:|
| Multicopy B | 1.485 → 1.253 | 1.252 → 1.360 |
| Kew 4757 | 0.725 → 0.629 | 0.640 → 0.681 |
| Multicopy A | 1.466 → 1.164 | 1.276 → 1.377 |
| Kew TL17 | 0.699 → 0.548 | 0.607 → 0.588 |
| Multicopy B, 600-second endpoint | 1.469 → 1.241 | 1.245 → 1.334 |

The widest tested threshold had the lowest observed CPU on all five fitted Apple states. It increased CPU on four of five GNU states. The GNU whole-search study completed 24/24 inferences, including 18 fixed-ceiling runs with identical models, trees, scores and work. At 120 search CPU seconds the candidate's endpoint differences were −3.33 joint log units on B, −0.05 sequence log units on Kew 4757 and −6.03 on TL17. Every final sequence likelihood passed independent aioi and IQ-TREE checks. The new Apple-only prototype preprocesses to the always-on implementation on the tested AppleClang 21 Release target and to its parent on GCC 13 AArch64. Its macOS reference-enabled build passed 107/107 CTests. Ordinary calibration of this guarded executable is a separate study. [All thresholds, 24 GNU fits, external replays, build comparisons and standing inventories](fixed-model-projection-selectivity.json.gz)

## Exact kernels for observed protein tips and changed branches

On four 10,000-tip LG+R4 states, constructing transition columns for observed leaves at every eligible node increased kernel CPU in all four comparisons. Restricting the same operation to nodes with two observed children produced smaller, mixed differences. Retaining only the transposed transition matrices of the most recent 32 ancestors also took more CPU across all four fitted branch-edit traces. Each number averages two runs per arm in alternating order on shared Apple arm64. The two column studies measured 13 fixed-tree likelihood traversals, and the last study measured 1,536 confirmed edits, including reversions. The arms have separate controls because they ran at different times.

| Fitted protein alignment | All observed leaves, stock → trial CPU s | Two observed children, stock → trial CPU s | Ancestor matrices, stock → trial CPU s |
|---|---:|---:|---:|
| Multicopy B | 10.29 → 10.91 | 10.61 → 10.55 | 2.63 → 2.76 |
| Kew 4757 | 7.42 → 8.03 | 7.75 → 7.96 | 4.15 → 4.42 |
| Multicopy A | 10.28 → 11.07 | 11.14 → 10.82 | 2.51 → 2.88 |
| Kew TL17 | 5.43 → 6.12 | 5.81 → 5.80 | 3.71 → 3.87 |

All 34 runs in each column study agreed with their controls on root fingerprints, likelihoods and six directional slopes. All 30 branch-edit runs reproduced the complete reference trace and independently checked their terminal score. The two-child shortcut improved kernel CPU from 12.58 to 12.00 seconds on a protein ambiguity control and took 8.81 versus 8.04 seconds on the explicit zero-rate control. These measurements support retaining the current protein kernels. [Protocols, source differences, input and executable fingerprints, numerical traces and resources](protein-kernel-controls.json.gz)

## Complete calibration of the adopted DNA branch cache

On multicopy B DNA, the adopted 831dae40 executable reached the 899a80c8 final joint score after 34.77 search CPU seconds. The earlier 3fdf046b executable reached it after 43.68 seconds. Each used the same 10,000 gene tips, 1,000 species, 768 sites, starting tree, fitted GTR+R4/DTL model, all-root search, one worker and 120-search-CPU-second limit. The 899a80c8 measurement was inventory-verified and reused from 08:12 JST on November 23. The two subsequent measurements were fresh and ran under contention on the same host.

| Executable | Sequence log L | DTL log L | Joint log L | RF to truth | First accepted topology, search CPU s | Whole CPU s | Wall s | Peak GiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Historical 899a80c8 | −2,817,157.66 | −36,424.60 | −2,853,582.26 | 120 | None | 144.48 | 293.84 | 4.81 |
| Previous 3fdf046b | −2,795,282.51 | −25,937.75 | −2,821,220.26 | 66 | 61.09 | 140.69 | 599.40 | 1.58 |
| Adopted 831dae40 | −2,792,858.46 | −25,937.75 | −2,818,796.20 | 66 | 49.32 | 139.98 | 472.70 | 1.59 |

The adopted build gained 34,786.06 joint units over 899a80c8 and 2,424.06 over its immediate code predecessor. The latter gain came from the sequence term. At the end of its CPU allowance the adopted run performed 561,692 evaluations, versus 561,573 for the predecessor. At fixed work the DNA outputs, counted work, model, branch vector, tree and numerical diagnostics matched in every group. Whole-process CPU fell from 211.51 to 200.83 seconds on A with 554,103 evaluations and four workers, and from 36.25 to 34.06 seconds on B with 180,000 evaluations and four workers. The two reversed-order Kew 4757 pairs at 100,000 evaluations averaged 15.80 versus 14.02 CPU seconds.

All 18 registered searches returned a verified budget-limited result. The four-worker B LG control at 478,940 evaluations used 134.12 versus 134.36 CPU seconds with identical output. At 120 CPU seconds its two adopted runs differed from the previous executable by −8.66 and 0.00 joint units, both at RF 66. The empirical TL17 LG pair differed by +0.34 sequence units at RF 0 to the supplied tree. Every endpoint was independently verified in aioi and IQ-TREE, with ten fresh and eight exact reused replay pairs, plus a fresh pair for historical B DNA. Wall times reflect other processes sharing the host. [Sources, all endpoints, old-target and predecessor-target crossings, execution inventories and independent scores](adopted-dna-calibration.json.gz)

## Whole-search calibration of the Apple-arm64 class projection

A release build using AppleClang 21 applied the fixed-tree DNA child-class projection at a child-to-parent class count ratio of at most 1.5, with a 2 MiB scratch bound. A preprocessing check verified that this build selected the previously timed arithmetic and GNU/Linux selected the original implementation. All 107 CTests passed and all 560 default standing results matched the reference.

On simulation A, each inference used four workers, GTR+R4 and DTL with 10,000 tips in 1,000 species and stopped after 554,103 counted evaluations. The candidate used 178.41 and 180.67 whole-process CPU seconds. The intervening two production runs used 199.76 and 200.53 seconds. Mean CPU fell 10.30%, from 200.15 to 179.54 seconds. Mean elapsed time on the shared host fell from 735.01 to 684.66 seconds. The four runs returned the same tree, branch lengths, model, objective (−2,742,555.25044), search history counters and reconciliation state. The observed peak RSS ranged from 1.57 to 2.10 GiB across the four runs.

The first fixed-work pair on empirical Kew 4757, GTR+R4 with one worker and 693,674 evaluations, used 108.02 seconds for production and 110.04 for the candidate. Both returned the same fitted result. All six endpoints passed independent native and IQ-TREE sequence rescoring. This snapshot covers six of 20 planned ordinary fits, including one complete four-run reversed-order condition. The Kew repetition and remaining datasets were pending at this snapshot. [Commands, output digests, independent scores, resources, dispatch checks and full tests](apple-projection-first-calibrations.json.gz)

## Full macOS and Linux search calibration for the unconditional projection

The fixed-tree model-fitting kernel projects each sufficiently reused child pattern once. A separately linked version with this option enabled on both platforms completed 14 macOS and 24 GNU/Linux 10,000-tip inferences. At matched work all ten macOS and eighteen Linux runs reproduced the corresponding platform's stock fitted state, counted work, tree and scores. On macOS, A GTR+R4/DTL used 200.98 versus 176.52 whole-process CPU seconds at 554,103 evaluations and four threads. On Linux arm64 the corresponding pair used 292.33 versus 308.08 seconds. The empirical Kew 4757 GTR fixed-work comparison at 693,674 evaluations used 111.08 versus 109.13 seconds on macOS (two observations per arm) and 94.94 versus 94.74 on Linux (one per arm). Each row used the native executable built for that platform.

At the 120-search-CPU-second limit, Kew improved by 435.88 sequence units on macOS and lost 0.05 on Linux. B GTR improved by 22.56 joint units on macOS and lost 3.33 on Linux. The 24 Linux runs also included TL17, protein and explicit-memory controls. All 38 returned states were independently rescored in aioi and IQ-TREE. All 28 direct Linux probes reproduced the reference fingerprints. The separate AppleClang-only calibration above uses a different executable. [All 38 inferences, 28 direct checks, state equality, target crossings, RAM and compiler configuration](fixed-class-ordinary-platforms.json.gz)

## Completed calibration of the AppleClang-gated DNA projection

All 20 registered 10,000-tip inferences returned independently verified endpoints. All 16 fixed-work runs produced identical scientific outputs, fitted branch lengths, substitution models, reconciliation results and counted work within each comparison. The table gives whole-process CPU seconds measured on a shared Apple arm64 host. The two A runs per arm and the two Kew 4757 runs per arm were measured in opposite orders.

| Input and matched evaluations | Workers | Stock CPU s | Candidate CPU s |
|---|---:|---:|---:|
| A GTR+R4/DTL, 554,103 | 4 | 200.15 | 179.54 |
| Kew 4757 GTR+R4, 693,674 | 1 | 112.57 | 113.00 |
| TL17 GTR+R4, 180,000 | 1 | 15.62 | 15.80 |
| B GTR+R4/DTL, 180,000 | 4 | 34.39 | 35.06 |
| B LG+R4/DTL control, 478,940 | 4 | 138.88 | 136.68 |
| TL17 LG+R4 control, 1,000 | 1 | 4.52 | 4.03 |

The performance effect was dataset-dependent. Mean whole CPU fell by 10.30% on A, where the search reached the repeated fixed-tree GTR model fits. In the two 120-search-CPU-second conditions, B GTR gained 2,440.16 joint units at RF 66 and Kew 4757 lost 43.74 sequence units at RF 0 to the supplied topology. These are single pairs at a CPU boundary. All 20 endpoints passed fresh or exact-inventory-reused aioi and IQ-TREE fixed-state checks.

The formatted working-checkout implementation produced a byte-identical compiled likelihood object to the calibrated executable. AppleClang Release and Debug each matched their intended reference preprocessing tokens, and the inactive GCC 13 arm64 release translation unit matched the baseline after preprocessing. The actual working-checkout executable has a distinct hash and its own ordinary, held-out C and five-method comparisons. [Fully registered process timings, independent scores, build identities, preprocessor evidence and 107 study CTests](apple-class-full-calibration.json.gz)

## Adoption in native GTR+R4 model fitting

On optimized AppleClang 21 arm64 builds, the fixed-tree GTR+R4 fitter now computes each eligible child's transition projection once per distinct child pattern and rate category. Parent patterns reuse those projections. The fitter selects internal nodes with at least eight parent classes and at most 1.5 child classes per parent class across both children. It requests at most 2 MiB of projection rows per node. The state summation order and category-specific normalization are identical to the original calculation.

The first two matched-work pairs on the working release executable were as follows. These are whole-process times and peak RSS, including final verification. Each arm was run once per input in this snapshot, candidate first. Wall times reflect concurrent machine load.

| 10,000-tip GTR+R4/DTL input | Workers | Evaluations | Joint log L, both | RF, both | CPU s, previous → new | Wall s, previous → new | GiB, previous → new |
|---|---:|---:|---:|---:|---:|---:|---:|
| A | 4 | 554,103 | −2,742,555.25 | 66 | 216.08 → 191.90 | 1,193.76 → 1,065.25 | 1.55 → 1.30 |
| C, independent family | 1 | 529,497 | −2,912,074.33 | 76 | 144.27 → 128.12 | 841.88 → 709.09 | 1.54 → 1.41 |

Whole CPU fell 11.19% on A and 11.20% on C. Within each pair the output tree hashes, scores, fitted parameters, reconciliation, search records and work counters agreed exactly. All four fits passed native and IQ-TREE fixed-state scoring. These are four verified fits of 16 enrolled on the checkout. Reverse-order repeats and additional GTR and LG controls were outstanding at adoption. The preceding 20-fit study used a byte-identical compiled likelihood object. All 107 checkout CTests passed, and all 560 fresh standing five-method results matched the reference. [Checkout measurements, build identity, verification and registration](checkout-dna-class-adoption.json.gz) · [Five-method comparison](checkout-dna-class-standing.json.gz)

The independent family C comparison subsequently completed its registered four runs in candidate–parent–parent–candidate order. Whole CPU was 128.12 and 123.52 seconds for the adopted kernel and 144.27 and 140.13 seconds for its parent, an 11.52% reduction in the two-run means (142.20 → 125.82 seconds). Mean wall was 775.84 → 642.63 seconds and peak RSS averaged 1.55 → 1.49 GiB. All four trees, joint scores (−2,912,074.33), fitted models, work counters and stopping records matched at 529,497 evaluations. Every output passed independent scoring. [All four process timings, fixed-state replays and comparison to the historical target](checkout-dna-class-c-complete.json.gz)
