# Eight-worker FreeRate model fitting on 10,000-tip trees

In two independent simulations with 1,000 species and 10,000 gene copies, the eight-worker model fit reduced full-process time by 14% on GTR+R4 and 7–10% on LG+R4 at fixed search work. On the 10,000-species empirical Kew locus the speedup was 1.025× for DNA and 0.970× for protein. All 18 allocation-matched pairs returned identical trees with branch lengths, models, native likelihoods, search traces, accepted moves and evaluation counts. [Run evidence, input and output digests](large-freerate-workers-20261202.json.gz)

## Fixed evaluation budgets

| Cohort and model | Sites / patterns | Evaluations | Workers 4 → 8, s | Paired speedup (range) | Median peak RSS 4 → 8, MiB | Unrooted RF |
| --- | --- | --- | --- | --- | --- | --- |
| Simulation A, GTR+R4 | 768 / 768 | 500,000 | 145.0 → 124.4 | 1.166× (1.156–1.169) | 1,663 → 1,663 | 66 |
| Simulation A, LG+R4 | 256 / 256 | 481,325 | 195.1 → 180.1 | 1.082× (1.079–1.084) | 2,213 → 2,213 | 66 |
| Simulation B, GTR+R4 | 768 / 768 | 500,000 | 172.5 → 148.3 | 1.163× (1.100–1.199) | 1,662 → 1,662 | 66 |
| Simulation B, LG+R4 | 256 / 256 | 481,325 | 200.5 → 180.6 | 1.112× (1.088–1.114) | 2,212 → 2,212 | 66 |
| Kew 4471, GTR+R4 | 1,416 / 1,414 | 2,000,000 | 623.2 → 605.8 | 1.025× (1.020–1.040) | 2,859 → 2,860 | 1040 |
| Kew 4471, LG+R4 | 472 / 472 | 2,000,000 | 1192.8 → 1216.1 | 0.970× (0.963–1.016) | 3,956 → 3,955 | 1108 |

Each cell comprises three paired repetitions. Both executables requested eight threads on the same eight physical Linux cores within each Shirokane allocation. The order alternated. The four-worker column uses the preceding model-fit implementation. Commit `acbb8562` splits contiguous site patterns into two groups, evaluates four rate categories for each group, and accumulates root contributions in the original order. The gate requires an eligible FreeRate fit, at least 8,192 tips, at least 128 compressed patterns and eight requested workers. Peak RSS is per process. Wall columns show separate medians. The speedup column summarizes the three within-allocation time ratios.

Simulations A and B started at unrooted RF 106 and 120 from their respective known generating trees. Of 9,997 internal splits, 53 in the first starting tree and 60 in the second differed from the truth. Both used adaptive radius-four-to-unrestricted SPR, screened sequence starts, DTL and all-edge root search. The DNA and protein analyses reached their evaluation ceiling after accepting a change in the starting topology, before completing a search round or scanning every root. The Kew release 4 locus 4471 (D2HGDH) retained 10,000 single-copy species. Kew used sequence-only ML, the fixed-root setting and the pruned published tree. Its RF measures difference from that starting tree. Both simulations used 768 nucleotide sites for DNA and 256 amino-acid sites for protein. Kew had 1,416 nucleotides or 472 amino acids. At the fixed-work endpoint, both alphabets recovered 21 true splits and lost one correct starting split on simulation A. On simulation B they recovered 27 true splits and retained every correct starting split. Each final tree missed 33 of the 9,997 generating splits.

| Cohort and model | Sequence log L | DTL log L | Native objective | SPR candidates | Accepted moves | Completed rounds |
| --- | --- | --- | --- | --- | --- | --- |
| Simulation A, GTR+R4 | -2,720,941.5010 | -25,889.4445 | -2,746,830.9454 | 13 | 1 | 0 |
| Simulation A, LG+R4 | -1,287,695.7270 | -25,889.4445 | -1,313,585.1715 | 8 | 1 | 0 |
| Simulation B, GTR+R4 | -2,794,666.6031 | -25,937.7473 | -2,820,604.3504 | 9 | 1 | 0 |
| Simulation B, LG+R4 | -1,282,542.2718 | -25,937.7473 | -1,308,480.0190 | 12 | 1 | 0 |
| Kew 4471, GTR+R4 | -1,521,913.1544 | — | -1,521,913.1544 | 80,008 | 6 | 4 |
| Kew 4471, LG+R4 | -578,769.3582 | — | -578,769.3582 | 100,005 | 8 | 5 |

Average active cores are process user plus system CPU seconds divided by process wall seconds, computed per run and summarized by the median. All allocations assigned eight physical cores. Kew protein consumed 14% more CPU seconds and took 3% longer with the eight-worker model fit.

| Cohort and model | CPU seconds, 4 → 8 | Average active cores, 4 → 8 |
| --- | --- | --- |
| Simulation A, GTR+R4 | 352.4 → 406.2 | 2.43 → 3.26 |
| Simulation A, LG+R4 | 512.0 → 764.3 | 2.65 → 4.27 |
| Simulation B, GTR+R4 | 462.9 → 536.8 | 2.68 → 3.62 |
| Simulation B, LG+R4 | 548.8 → 823.2 | 2.74 → 4.55 |
| Kew 4471, GTR+R4 | 748.0 → 768.3 | 1.20 → 1.27 |
| Kew 4471, LG+R4 | 1,380.6 → 1,578.7 | 1.16 → 1.30 |

All 36 outputs have the budget-exhausted status, exit 6 and one final verification. All 36 processes returned a verified partial tree. Zero failed, timed out or were missing. The wall ceilings were 1,800 s for simulation A, 3,600 s for simulation B and 7,200 s for Kew. The common comparison variable was the number of logical evaluations consumed. Those include branch-length trials that reuse cached likelihoods. The separate SPR-candidate and completed-round counts show how much topology search the same budget reached. The independent archive check recomputed RF against the corresponding input tree or known truth, verified all tip sets, and compared the stored arguments, input hashes, traces, scores, model, substitution matrix and reconciliation state.

## What the earlier 400-second searches reached

The archived four-core runs set a 400-second search-wall budget on simulation A. The full process also paid for independent verification and output. All twelve runs stopped at that time limit. Each accepted at least one topology change. The 10,000-tip tree began at RF 106.

| Case | Process wall, s (median and range) | SPR candidates (range) | Root candidates | Rounds | RF to truth |
| --- | --- | --- | --- | --- | --- |
| GTR+R4, radius 4 then full | 416.0 (415.7–416.1) | 1,609–2,501 | 19,997 | 1 | 68 |
| GTR+R4, adaptive SPR | 420.5 (417.6–426.0) | 4,875–4,886 | 19,997 | 1 | 68 |
| LG+R4, radius 4 then full | 420.5 (419.3–426.4) | 9–9 | 0 | 0 | 66 |
| LG+R4, adaptive SPR | 420.0 (419.1–421.1) | 8–8 | 0 | 0 | 66 |

The 400-second DNA outputs differ by RF 2 from the later fixed-evaluation DNA output. The corresponding protein trees have RF 0 between experiments. Search effort, branch lengths and model fits can differ at identical topology. These simulations contain one alignment with 10,000 gene copies across 1,000 species. They include four to 16 copies per species (median ten) and 1.36–1.44% missing cells, marked by a question mark. Every simulated sequence is distinct. Kew has one copy per species and 21.40% unobserved cells, including 16.64% gaps and 4.77% unknown states. The empirical alignment includes 9,946 distinct DNA sequences and 9,801 distinct protein sequences.

## Independent likelihood of the same tree and model

For one fixed-work endpoint from each of the six cohort/model combinations, IQ-TREE 3.1.4 independently evaluated the complete Aioi fit. Each run fixed the topology, all branch lengths, base frequencies and exchangeabilities or LG matrix, and all four FreeRate weights and rates. IQ-TREE reported zero free parameters and zero tree-search iterations. The maximum absolute sequence log-likelihood difference was 0.00004120, within the rounding of IQ-TREE's four-decimal output. An uncached dense-LU DTL calculation on the four simulated endpoints also reproduced each native reconciliation score at the exact root and estimated event rates. Maximum absolute difference in the ascertainment correction was 1.11e-16.

All six initial IQ-TREE calls on the raw quoted trees failed taxon matching. IQ-TREE interpreted the single quotes emitted around each alphanumeric leaf label as characters in its name. The successful evaluations retain every raw Aioi tree and input hash. They remove the two quotes surrounding each of 10,000 verified safe labels in a separate IQ-TREE input. An independent parser checked every branch length, node degree and leaf in rooted traversal order before scoring, and all six IQ-TREE output trees had unrooted RF zero to the respective input. The independent profiles also use this conversion when starting from native Aioi lengths.

## Fixed-tree and regression checks

An independent Apple arm64 run compared one, four and eight requested workers at fixed topology over 17 model-fit evaluations. All 36 processes completed their assigned budget. The 12 matched worker triplets agreed exactly on fitted parameters, start and end scores, and independent scores. Maximum absolute discrepancy between the optimized end score and fresh ordinary likelihood was 1.40e-09. On simulation B the within-repetition four-to-eight time ratios were 1.093× (DNA) and 1.002× (protein). On Kew they were 1.040× and 1.069×. The fit-only and whole-process timings measure different work and run on different machines.

The selected source passed all 108 reference-enabled macOS tests, 84 sanitizer tests and 75 native Linux tests. The standing one-worker five-method suite reproduced the preceding 560 trees, objectives and accuracy records, with 112/112 successes per method and 1,120 independent RF checks. The 224 GeneRax rows used inventory-verified December 2 timings. [Five-method comparison](../five_method_comparison.md)
