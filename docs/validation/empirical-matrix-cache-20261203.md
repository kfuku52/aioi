# Empirical protein transition matrices on 502 and 10,000 gene copies

Caching a transposed protein eigensystem shortened the full LG+R4/DTL search on Triphyophyllum OG0000042 from 373.40 to 364.52 seconds on Shirokane. The three within-allocation speedups were 1.030×, 1.010× and 1.033×. Each matched pair returned the same tree with branch lengths, substitution model, fitted DTL state, likelihoods, accepted move trace and search counts. The GTR+R4 control used the existing four-state calculation and measured 1.004× across two pairs. [Execution records, source and binary digests, endpoint checks and run status](empirical-matrix-cache-20261203.json.gz)

## Eight-core searches on the plant family

The family has 502 copies from 24 species, 1,503 nucleotide positions (1,500 patterns) and 501 amino-acid positions (501 patterns). Both programs started from the alphabet-specific IQ-TREE 3.1.4 tree with fitted branch lengths, rooted on g0048, and used the same alignment, mapping and species tree. Aioi ran DTL with all-root scoring, screened sequence seeds, adaptive radius-four and unrestricted SPR, and the one-log-unit stopping threshold. DNA used individual SPR moves and protein used grouped moves. GeneRax 2.1.3 ran its native SPR/UndatedDTL search with seed zero and its own stopping rule, under GTR+FO+R4 or LG+R4. The timed command included native SPR radii one through five and final gene-tree reconciliation.

| Model | Executable and allocation | Runs | Median wall s | Median CPU s | Median process peak MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| LG+R4 | Aioi before, same allocations | 3 | 373.40 | 1,085.73 | 801.43 |
| LG+R4 | Aioi after, same allocations | 3 | 364.52 | 1,031.90 | 801.34 |
| LG+R4 | GeneRax, same allocations | 3 | 1028.05 | 8,146.82 | 173.94 |
| GTR+R4 | Aioi before, same allocations | 2 | 174.49 | 528.88 | 569.67 |
| GTR+R4 | Aioi after, same allocations | 2 | 173.74 | 528.60 | 570.06 |
| GTR+FO+R4 | GeneRax, earlier separate allocations | 3 | 265.28 | 2,096.64 | 120.98 |

On December 3, 2026 JST, all nine protein and four DNA commands completed normally. Each repetition ran sequentially on the same eight physical cores of one Shirokane node. Protein rotated all three executables, while DNA reversed the Aioi pair. The GeneRax DNA row reuses three December 2 measurements on the same inputs and binary from the registered stopping study. The time comparison within the December 3 DNA allocations covers the two Aioi versions. [Earlier DNA stopping study](og502-dna-stopping-20261202.md)

Aioi requested eight threads and reported up to eight SPR scoring workers and four fixed-model fitting workers. GeneRax used Open MPI 4.1.6 with eight local ranks. The hostname probe confirmed all eight on the allocated node. Each rank inherited the same eight-CPU affinity mask, with one logical CPU selected per physical core and OpenMP/BLAS set to one. GNU time measured program elapsed time and user plus system CPU. For MPI, peak RSS reports the high-water mark observed by GNU time across the process tree. Aggregate simultaneous rank memory was unmeasured. The GeneRax process ceilings were 2,080 seconds for the December 3 protein series and four hours for the historical DNA series, and every run ended before its ceiling.

The two Aioi versions stopped after two low-gain unrestricted SPR rounds. Their final native joint log likelihoods were −154,190.5737033185 after 5,010,096 evaluations on DNA and −80,196.51447579717 after 4,515,403 evaluations on protein. Every emitted tree and fitted native state matched the byte-identified endpoint of an earlier independent fixed-topology rescore. The GeneRax tree and final-stage checkpoint bytes also matched. On the common IQ-TREE sequence profile, the Aioi endpoint scored 6.3911 log units above GeneRax on DNA and 27.1630 above on protein. On the common sequence-plus-fixed-DTL profile the differences were 9.1611 and 27.3116. The biological topology is unknown. [DNA endpoint profiles](og502-dna-stopping-20261202.md) and [protein endpoint profiles](og502-protein-stopping-20261202.md)

## Large-tree model fitting and bounded topology search

On December 2, a shared arm64 Mac ran three counterbalanced LG+R4 pairs on each 10,000-tip alignment. With the supplied topology and branches fixed, the 17-evaluation model-fitting loop took 3.137 → 2.254 seconds on simulation B and 3.132 → 2.392 seconds on Kew locus 4471. The paired speedups were 1.388× and 1.329×. The fitted score, Q, rates, weights and evaluation count matched the control, and a separate engine evaluated the fitted state after timing. Eight workers were requested. All 24 planned model fits across both alphabets completed their budgets.

On December 3 JST, Shirokane ran a separate whole inference comparison on eight allocated physical cores. Simulation B has 10,000 gene copies in 1,000 species, 768 nucleotides or 256 amino acids, known generating topology, DTL and all-root search. Kew release 4 locus 4471 has 10,000 species, one copy per species, 1,416 nucleotides or 472 amino acids. Kew used sequence-only ML and a fixed root. The timing includes model and branch optimization, topology proposals and final verification. Each pair used identical logical evaluation ceilings. The RF column in the run inventory uses the generating topology for simulation B and the starting topology for Kew. [Large-tree input and search protocol](large-freerate-workers-20261202.md)

| Cohort | Model | Evaluation ceiling | Archived pairs | Median wall s, before → after | Paired speedup | Success / partial / failed arms |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Simulation B | GTR+R4 | 500,000 | 3/3 | 139.18 → 137.85 | 1.008× | 0 / 6 / 0 |
| Simulation B | LG+R4 | 481,325 | 3/3 | 183.24 → 162.09 | 1.149× | 0 / 6 / 0 |
| Kew 4471 | GTR+R4 | 2,000,000 | 3/3 | 605.73 → 599.38 | 1.005× | 0 / 6 / 0 |
| Kew 4471 | LG+R4 | 2,000,000 | 3/3 | 1099.76 → 1103.53 | 0.997× | 0 / 6 / 0 |

At the 02:08 JST December 3 snapshot, 12/12 paired allocations had verified result archives. They contained 0 successful, 24 budget-limited partial and 0 failed commands. Every archived pair agreed on the fitted model, tree, search trace, likelihood, evaluation count and RF distance. Both Simulation B alphabets reached RF 66 from an initial RF of 120. Kew ended at RF 1,040 for DNA and 1,108 for protein relative to its starting tree. On Kew protein the three paired speed ratios were 0.997×, 1.006× and 0.993×. The model-only Mac gain did not translate into a whole-search wall-time gain on this input. A budget-limited endpoint measures progress at that ceiling. A converged three-program comparison at 10,000 tips remains open.

## Measured and integrated executables

The timed Shirokane products were `projship` and `matrixship`. Their sources differ in the empirical transition calculation and an independent test fixture. The integrated Release candidate applies the cache to `cff809b7`, including the parallel DTLX changes and a compiler-mode guard. The optimized code preserves the scalar reduction used by the verified Linux x86-64 and AppleClang 21 arm64 configurations. Other Apple compiler modes use the scalar implementation. The integrated source SHA-256 begins `00af01daa910`. It passed 109 macOS reference tests, 85 Release ASan/UBSan tests and 76 native Shirokane tests. All 1,572,800 native transition values checked on Shirokane matched the scalar reference bit-for-bit across LG, an equivalent sign-flipped LG eigensystem, WAG and LG again. The six SPR proposal streams from two starting trees and three radii matched the integration baseline. The standing five-method suite verified all 560 outputs, including 224 reused GeneRax runs. [Source and verification records](empirical-matrix-cache-20261203.json.gz)

A separate Mac prototype split the fixed-tree model calculation between two tree regions for each rate category. Its 18 OG0000042 DTL searches reproduced the control scores and accepted moves within each alphabet. Across three rotations its paired speedups were 1.118× for LG and 1.070× for DNA. The process CPU and host load in the inventory document substantial variability in Mac wall time. That experiment uses its own binary and timing series. The matrix-only integrated executable retains the established model-fit worker schedule.
