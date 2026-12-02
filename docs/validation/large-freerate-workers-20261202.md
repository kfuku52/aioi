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

| Cohort and model | Sequence log L | DTL log L | Native objective | Topology candidates | Accepted moves | Rounds entered |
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

All 36 outputs have the budget-exhausted status, exit 6 and one final verification. All 36 processes returned a verified partial tree. Zero failed, timed out or were missing. The wall ceilings were 1,800 s for simulation A, 3,600 s for simulation B and 7,200 s for Kew. The common comparison variable was the number of logical evaluations consumed. Those include branch-length trials that reuse cached likelihoods. The separate topology-candidate and entered-round counts show how much topology search the same budget reached. The independent archive check recomputed RF against the corresponding input tree or known truth, verified all tip sets, and compared the stored arguments, input hashes, traces, scores, model, substitution matrix and reconciliation state.

## What the earlier 400-second searches reached

The archived four-core runs set a 400-second search-wall budget on simulation A. The full process also paid for independent verification and output. All twelve runs stopped at that time limit. Each accepted at least one topology change. The 10,000-tip tree began at RF 106.

| Case | Process wall, s (median and range) | Topology candidates (range) | Root candidates | Rounds entered | RF to truth |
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

## Five-hour search on simulation A

At 22:50 JST on December 2 the first arm of each of four paired allocations had finished, with one DNA and one protein result per implementation. Each requested eight physical cores, a five-hour search ceiling and one trillion evaluations. The four-worker and eight-worker model-fit prototypes ran the same adaptive search with SPR batching disabled. Each entered three rounds, completed the first two and stopped during the third at the wall limit, after 59,991 root-position evaluations. The DNA runs accepted one NNI from the partial third scan. Independent final verification and writing the outputs took the process beyond 18,000 seconds.

| Model | Model-fit workers | Process wall, s | Process CPU, s | Mean active cores | Topology candidates | NNI phase, % | Native objective | RF to truth |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GTR+R4 | 4 | 18,017.0 | 18,106.4 | 1.005 | 46,656 | 98.3 | -2,741,916.1040 | 98 |
| GTR+R4 | 8 | 18,017.0 | 18,166.4 | 1.008 | 46,516 | 98.0 | -2,741,916.1040 | 98 |
| LG+R4 | 4 | 18,017.4 | 18,201.1 | 1.010 | 46,646 | 97.8 | -1,311,238.1180 | 194 |
| LG+R4 | 8 | 18,018.9 | 18,448.2 | 1.024 | 45,993 | 97.8 | -1,311,238.1180 | 194 |

The NNI percentage assigns the time between progress samples to the preceding reported phase. Pairwise unrooted RF was zero between the prototypes within each alphabet. All four final reconciliation likelihoods passed a fresh evaluation at the fitted root and event rates. Starting RF was 106. DNA recovered 25 generating splits and lost 21 correct starting splits. Protein recovered 24 and lost 68. The short fixed-evaluation trees above had RF 66 for both alphabets. The five-hour protein fit improved the native joint likelihood while moving further from the generating topology. These first arms ran on different nodes. The second, reversed-order arms, and the production build at the five-hour setting, were still outstanding at this snapshot.

## External 10,000-tip search status

The four initial external searches shared simulation A, its RF-106 starting gene tree and an eight-core allocation. GeneRax used its undated DTL objective with eight MPI ranks. IQ-TREE optimized sequence likelihood on eight threads. Each search had a six-hour ceiling.

| Method | Model | Wall, s | CPU, s | Observed termination | Eligible trees at 400 s / exit |
| --- | --- | --- | --- | --- | --- |
| GeneRax | GTR+R4 | 439.1 | 3,465.0 | SGE exit 152, 36.384G aggregate maximum RSS | 0 / 0 |
| GeneRax | LG+R4 | 441.7 | 3,483.8 | SGE exit 152, 41.316G aggregate maximum RSS | 0 / 0 |
| IQ-TREE | GTR+R4 | 1,954.7 | 1,944.5 | Exit 143, before alignment opened | 0 / 0 |
| IQ-TREE | LG+R4 | 1,936.4 | 1,926.3 | Exit 143, before alignment opened | 0 / 0 |

The first GeneRax jobs received 4 GiB per slot and exceeded their 32 GiB allocation before writing a usable tree. SGE reports whole-job accounting. The original per-rank RSS cannot be inferred from those values. The same eight-rank commands were queued with 32 GiB per slot (256 GiB total). [Shirokane slot and memory allocation](https://gc.hgc.jp/uge/uge-def-slot/)

The official IQ-TREE 3.1.4 Linux binary stalled after printing its random seed. A four-tip fixed-tree test on Shirokane reproduced this behavior and finished in 0.021 s with log likelihood −41.4361 after setting `OMP_TOOL=disabled`. The two stalled jobs were stopped after checking their process identities and lack of input or checkpoints. Their table entries use full-process GNU time. The corrected 10,000-tip commands use the same executable, input, seed, model, search options and six-hour ceiling. All four corrected external searches were queued at 22:50 JST. No external search likelihood was available for a convergence comparison at this time. [Upstream IQ-TREE startup report](https://github.com/iqtree/iqtree3/issues/221)

The common endpoint evaluation fits IQ-TREE sequence likelihood at fixed topology twice, from the returned branch lengths and from uniform 0.1, and uses the higher completed likelihood. A separate fixed-rate DTL calculation scores every root edge. Unrooted RF is measured independently against the generating tree. The fitted sequence likelihood, fixed-rate DTL, their sum and RF address different questions. The original six-hour runs, their timed checkpoints, and any later native checkpoint continuations are recorded separately.

## Ordinary searches on the empirical 502-tip Kew subset

The 502 species were selected by a fixed hash from the 10,000-species Kew locus 4471. The sequence-only runs began from the same induced published tree and shared eight physical cores within each reversed-order allocation. Their limits were 7,200 seconds per search. The DNA alignment had 1,416 nucleotide sites and the protein alignment had 472 amino acids. Each tree was refitted by IQ-TREE 3.1.4 from the returned lengths and from uniform 0.1, with 1,200 seconds per fit. The common sequence score uses the higher of the two completed fits. RF was zero between each submitted and rescored topology.

| Model | Program | Verified runs | Natural stops | Median search wall (range), s | Median native sequence log L | Median common sequence log L |
| --- | --- | --- | --- | --- | --- | --- |
| GTR+R4 | IQ-TREE 3.1.4 | 3/3 | 3/3 | 342.5 (326.8–451.5) | -154,122.9856 | -154,145.8523 |
| GTR+R4 | Aioi protein SPR build | 3/3 | 3/3 | 3,465.7 (3,446.8–3,494.5) | -154,361.6008 | -154,388.4675 |
| GTR+R4 | Aioi experimental matrix build | 3/3 | 3/3 | 3,461.1 (3,447.4–3,487.7) | -154,361.6008 | -154,388.7508 |

| Model | Aioi build | Pairs | Median Aioi / IQ-TREE wall ratio (range) | Median IQ-TREE minus Aioi common log L (range) |
| --- | --- | --- | --- | --- |
| GTR+R4 | Aioi protein SPR build | 3/3 | 10.065 (7.740–10.604) | 242.615 (137.702–272.787) |
| GTR+R4 | Aioi experimental matrix build | 3/3 | 10.107 (7.725–10.548) | 242.909 (137.993–272.578) |

All six Aioi DNA searches returned the same tree and branch lengths and a native sequence log likelihood of −154361.600755. Each had 67 primary rounds and 66 rounds from a distinct additional start. The additional start used 5,436,021 of 11,576,792 evaluations (46.96%) and did not improve the primary result. The three IQ-TREE DNA searches all used seed 7. Their common sequence scores spanned −154250.7582 to −154115.8814 and their unrooted distances to the shared Aioi tree were 120, 152 and 172. The Kew source tree is a published estimate and provides no known generating topology.

The table covers 3 of the six registered allocations. Open allocations are recorded in the evidence. The first protein IQ-TREE arm had already stopped naturally in 2,746.9 seconds with common sequence log likelihood −58288.5455.
