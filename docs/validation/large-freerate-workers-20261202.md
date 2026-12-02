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

## Convergence and matched-wall comparisons

This separate 10,000-tip comparison starts each method from the original simulation A tree and branch lengths. Aioi uses all-root DTL, adaptive SPR, a one-log-unit stopping tolerance and a five-hour search-wall ceiling. Two historical Aioi binaries run in reverse order across two allocations per alphabet. The eight-worker prototype isolates the model-fit change. Product commit `acbb8562` also has one separate five-hour allocation per alphabet under the same search arguments. The separate cache prototype uses the same starting data and ceilings. These product and cache experiments use separate allocations. GeneRax 2.1.3 uses eight MPI ranks with undated DTL and its ordinary SPR stopping rule. IQ-TREE 3.1.4 uses eight threads and its ordinary sequence-only stopping rule. Each original external search has a six-hour process ceiling. A six-hour timeout with validated native state is eligible to resume the same analysis on eight newly allocated cores. The predecessor archive remains independently scored. The original continuation preserves its 14:00 JST report horizon. After an extension, a separate continuation can reuse its latest native checkpoint with a 21:00 JST deadline. Each continuation reserves one hour before its own deadline for final scoring. All extensions honor the weekly usage cutoff. Searches with available earlier native checkpoints were also assessed at 400 and 18,000 seconds. An already converged tree qualifies for subsequent checkpoints. Captures record the last modification time of the source tree.

### From the fixed-work benchmark to five hours on simulation A

All searches began from the same supplied tree (unrooted RF 106 to the generating tree). Each fixed-work product run had a 500,000-evaluation ceiling. The short DNA and protein runs completed zero full topology rounds. They tested 13 and eight topology candidates. Three repeats produced identical trees with branch lengths for each alphabet, so the fixed-tree protocol rescored one representative per alphabet. The longer runs used the historical four- and eight-worker model-fit prototypes, with both orders on independently allocated groups of eight physical cores. Each had an 18,000-second search ceiling and a 1-trillion-evaluation cap. The recorded process wall includes startup and final checks. The common columns use IQ-TREE sequence refits on each fixed topology from returned and uniform lengths and a separately normalized DTL score over every possible root at fixed rates. Values span the verified outputs. A positive common joint change represents improvement under the common scoring protocol.

| Model | Limit and build | Terminal / registered | Wall, s | Likelihood evaluations | Topology candidates | RF to truth | Common fits / planned | Common seq. log L | Common DTL log L | Common joint gain vs 500k |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GTR+R4 | 500,000 evaluations / product | 3/3 | 122.4 to 125.4 | 500,000 | 13 | 66 | 1/1 | -2,716,059.332 | -36,368.177 | — |
| GTR+R4 | 18,000 s / prototypes | 4/4 | 18,016.9 to 18,018.8 | 1,233,833 to 1,234,398 | 46,255 to 46,820 | 98 | 4/4 | -2,715,980.865 | -36,368.162 | 78.482 |
| LG+R4 | 500,000 evaluations / product | 3/3 | 178.0 to 180.7 | 481,325 | 8 | 66 | 1/1 | -1,285,400.009 | -36,368.177 | — |
| LG+R4 | 18,000 s / prototypes | 4/4 | 18,017.4 to 18,019.0 | 1,141,530 to 1,142,269 | 45,993 to 46,732 | 194 | 4/4 | -1,285,343.283 | -36,368.172 | 56.730 |

The independently refitted generating topology also scored higher than all available five-hour trees under the common joint protocol by GTR+R4 958.989, LG+R4 573.155 log units.

As of 2026-12-03 05:02 JST, 10 of 36 registered search arms have verified result archives. The common scoring check has complete dual profiles and all roots for 16/64 registered method/checkpoint combinations. Search measures and independent scoring have separate ceilings. Two original GeneRax jobs exceeded their 32 GiB job memory limit before emitting a tree. Their scheduler-accounted walls were 439.1 s (DNA) and 441.7 s (protein), with aggregate peak virtual memory of 39.024 and 43.961 GiB and peak RSS of 36.384 and 41.316 GiB. Both had eight MPI ranks. A separate resource retry uses the same seed, start, settings, eight cores and six-hour ceiling, with 32 GiB per slot (256 GiB total). The original four 400-second external checkpoints contained no tree file. [Shirokane per-slot memory documentation](https://gc.hgc.jp/uge/uge-def-slot/)

The first two IQ-TREE processes stalled on one CPU during startup. No alignment was opened and the original 400-second captures contained zero trees. A four-tip fixed-tree diagnosis reproduced the stall with the official Linux binary. Only disabling the optional OpenMP tools interface, with `OMP_TOOL=disabled`, reached the alignment and finished, at log likelihood −41.4361. The two original processes received SIGTERM after their job, UID, executable, arguments, working directory and lack of checkpoint were verified. The corrected search and all pending IQ-TREE scoring use the same official executable. [IQ-TREE 3.1.4 startup issue](https://github.com/iqtree/iqtree3/issues/221)

| Model | Program | Replicate | Exit / stop | Evidence | Wall, s | CPU, s | Mean active cores | Ceiling, s | Evaluations | Topology candidates | RF to truth |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| GTR+R4 | Aioi baseline prototype | 1 | 6 / max-wall-seconds | archived | 18,017.0 | 18,106.4 | 1.00 | 18,000 | 1,234,234 | 46,656 | 98 |
| GTR+R4 | Aioi eight-worker prototype | 1 | 6 / max-wall-seconds | archived | 18,016.9 | 18,180.7 | 1.01 | 18,000 | 1,234,398 | 46,820 | 98 |
| GTR+R4 | Aioi eight-worker prototype | 2 | 6 / max-wall-seconds | archived | 18,017.0 | 18,166.4 | 1.01 | 18,000 | 1,234,094 | 46,516 | 98 |
| GTR+R4 | Aioi baseline prototype | 2 | 6 / max-wall-seconds | archived | 18,018.8 | 18,112.5 | 1.01 | 18,000 | 1,233,833 | 46,255 | 98 |
| LG+R4 | Aioi baseline prototype | 3 | 6 / max-wall-seconds | archived | 18,017.4 | 18,201.1 | 1.01 | 18,000 | 1,142,183 | 46,646 | 194 |
| LG+R4 | Aioi eight-worker prototype | 3 | 6 / max-wall-seconds | archived | 18,018.5 | 18,463.2 | 1.02 | 18,000 | 1,142,110 | 46,573 | 194 |
| LG+R4 | Aioi eight-worker prototype | 4 | 6 / max-wall-seconds | archived | 18,018.9 | 18,448.2 | 1.02 | 18,000 | 1,141,530 | 45,993 | 194 |
| LG+R4 | Aioi baseline prototype | 4 | 6 / max-wall-seconds | archived | 18,019.0 | 18,216.7 | 1.01 | 18,000 | 1,142,269 | 46,732 | 194 |
| GTR+R4 | Aioi eight-worker product | 1 | pending | pending | — | — | — | 18,000 | — | — | — |
| LG+R4 | Aioi eight-worker product | 2 | pending | pending | — | — | — | 18,000 | — | — | — |
| GTR+R4 | Aioi cache prototype | 1 | pending | pending | — | — | — | 18,000 | — | — | — |
| LG+R4 | Aioi cache prototype | 2 | pending | pending | — | — | — | 18,000 | — | — | — |
| GTR+R4 | GeneRax 2.1.3 | 1 | 152 / SGE memory limit before tree checkpoint | scheduler resource failure | 439.1 | 3,465.0 | 7.89 | 21,600 | — | — | — |
| LG+R4 | GeneRax 2.1.3 | 2 | 152 / SGE memory limit before tree checkpoint | scheduler resource failure | 441.7 | 3,483.8 | 7.89 | 21,600 | — | — | — |
| GTR+R4 | IQ-TREE 3.1.4 | 3 | 143 / confirmed OpenMP startup stall; terminated before alignment | archived | 1,954.7 | 1,944.5 | 0.99 | 21,600 | — | — | — |
| LG+R4 | IQ-TREE 3.1.4 | 4 | 143 / confirmed OpenMP startup stall; terminated before alignment | archived | 1,936.4 | 1,926.3 | 0.99 | 21,600 | — | — | — |
| GTR+R4 | GeneRax 2.1.3 continued | 1 | pending | pending | — | — | — | — | — | — | — |
| LG+R4 | GeneRax 2.1.3 continued | 2 | pending | pending | — | — | — | — | — | — | — |
| GTR+R4 | IQ-TREE 3.1.4 continued | 3 | pending | pending | — | — | — | — | — | — | — |
| LG+R4 | IQ-TREE 3.1.4 continued | 4 | pending | pending | — | — | — | — | — | — | — |
| GTR+R4 | GeneRax 2.1.3 continued, 21:00 | 1 | pending | pending | — | — | — | — | — | — | — |
| LG+R4 | GeneRax 2.1.3 continued, 21:00 | 2 | pending | pending | — | — | — | — | — | — | — |
| GTR+R4 | IQ-TREE 3.1.4 continued, 21:00 | 3 | pending | pending | — | — | — | — | — | — | — |
| LG+R4 | IQ-TREE 3.1.4 continued, 21:00 | 4 | pending | pending | — | — | — | — | — | — | — |
| GTR+R4 | GeneRax 2.1.3 256 GiB retry | 1 | pending | pending | — | — | — | 21,600 | — | — | — |
| LG+R4 | GeneRax 2.1.3 256 GiB retry | 2 | pending | pending | — | — | — | 21,600 | — | — | — |
| GTR+R4 | GeneRax 2.1.3 256 GiB continued | 1 | pending | pending | — | — | — | — | — | — | — |
| LG+R4 | GeneRax 2.1.3 256 GiB continued | 2 | pending | pending | — | — | — | — | — | — | — |
| GTR+R4 | GeneRax 2.1.3 256 GiB continued, 21:00 | 1 | pending | pending | — | — | — | — | — | — | — |
| LG+R4 | GeneRax 2.1.3 256 GiB continued, 21:00 | 2 | pending | pending | — | — | — | — | — | — | — |
| GTR+R4 | IQ-TREE 3.1.4 OpenMP tools disabled | 1 | pending | pending | — | — | — | 21,600 | — | — | — |
| LG+R4 | IQ-TREE 3.1.4 OpenMP tools disabled | 2 | pending | pending | — | — | — | 21,600 | — | — | — |
| GTR+R4 | IQ-TREE 3.1.4 corrected continuation | 1 | pending | pending | — | — | — | — | — | — | — |
| LG+R4 | IQ-TREE 3.1.4 corrected continuation | 2 | pending | pending | — | — | — | — | — | — | — |
| GTR+R4 | IQ-TREE 3.1.4 corrected continuation, 21:00 | 1 | pending | pending | — | — | — | — | — | — | — |
| LG+R4 | IQ-TREE 3.1.4 corrected continuation, 21:00 | 2 | pending | pending | — | — | — | — | — | — | — |

In the initial common starting-tree run for each alphabet, Shirokane's DendroPy quoted the tip names while writing the equal-length tree. Both native-length profiles passed and both equal-length profiles failed the IQ-TREE taxon check. The original outputs are preserved. The corrected profiles independently check all 19,997 input branch lengths, retain raw Newick and remove quotes only around verified labels. A fresh run of both starting-tree profiles is included. The common sequence score is the best of two independent fixed-topology IQ-TREE 3.1.4 fits from native initial branch lengths and uniform 0.1 lengths. DNA uses GTR+FO+R4 and protein uses LG+R4 with seed 7, eight threads, retained identical sequences and a branch-length minimum of 10⁻¹². The common DTL score maximizes over all 19,997 root edges with D = 0.1, T = 0.1, L = 0.2, eta zero, uniform origin, complete detection and at-least-one ascertainment correction. Each scoring component has a one-hour ceiling. The common joint is their sum. We verify output taxa and unrooted RF and check the IQ-TREE profile reports against archived topologies. The generating tree provides a reference under the assumed models.

| Model | Endpoint | Program | Replicate | Common sequence | Common DTL | Common joint Δ vs start | RF to truth | Profile status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| LG+R4 | Start with unnormalized equal-length labels | Starting tree | 2 | -1,285,638.475 | -36,376.301 | — | 106 | complete, failed |
| LG+R4 | Start with verified labels in both profiles | Starting tree | 2 | — | — | — | — | pending |
| LG+R4 | Known truth | Generating tree | 2 | -1,284,793.686 | -36,344.615 | — | 0 | two profiles and all roots |
| LG+R4 | Fixed evaluations | Aioi eight-worker product | 2 | -1,285,400.009 | -36,368.177 | — | 66 | two profiles and all roots |
| LG+R4 | 400 s, historical 4 cores | Aioi adaptive | 2 | -1,285,400.009 | -36,368.177 | — | 66 | two profiles and all roots |
| LG+R4 | 400 s, historical 4 cores | Aioi radius 4 then full | 2 | -1,285,400.009 | -36,368.177 | — | 66 | two profiles and all roots |
| LG+R4 | Five-hour Aioi prototype search | Aioi eight-worker prototype | 3 | -1,285,343.283 | -36,368.172 | — | 194 | two profiles and all roots |
| LG+R4 | Five-hour Aioi prototype search | Aioi eight-worker prototype | 4 | -1,285,343.283 | -36,368.172 | — | 194 | two profiles and all roots |
| LG+R4 | Five-hour Aioi prototype search | Aioi baseline prototype | 3 | -1,285,343.283 | -36,368.172 | — | 194 | two profiles and all roots |
| LG+R4 | Five-hour Aioi prototype search | Aioi baseline prototype | 4 | -1,285,343.283 | -36,368.172 | — | 194 | two profiles and all roots |
| LG+R4 | Five-hour Aioi product search | Aioi eight-worker product | 2 | — | — | — | — | pending |
| LG+R4 | Five-hour Aioi cache prototype | Aioi cache prototype | 2 | — | — | — | — | pending |
| LG+R4 | External six-hour endpoint | GeneRax 2.1.3 | 2 | — | — | — | — | Original GeneRax allocation ended at scheduler memory limit before a usable native checkpoint; follow the separately registered 256 GiB attempt. |
| LG+R4 | External six-hour endpoint | IQ-TREE 3.1.4 | 4 | — | — | — | — | No verified final tree or usable checkpoint |
| LG+R4 | External continued, 14:00 cohort | GeneRax 2.1.3 | 2 | — | — | — | — | pending |
| LG+R4 | External continued, 14:00 cohort | IQ-TREE 3.1.4 | 4 | — | — | — | — | pending |
| LG+R4 | External continued, 21:00 cohort | GeneRax 2.1.3 | 2 | — | — | — | — | pending |
| LG+R4 | External continued, 21:00 cohort | IQ-TREE 3.1.4 | 4 | — | — | — | — | pending |
| LG+R4 | 400 s, external | GeneRax 2.1.3 | 2 | — | — | — | — | Original GeneRax allocation ended at scheduler memory limit before a usable native checkpoint; follow the separately registered 256 GiB attempt. |
| LG+R4 | 400 s, external | IQ-TREE 3.1.4 | 4 | — | — | — | — | No validated tree at milestone |
| LG+R4 | Five-hour external | GeneRax 2.1.3 | 2 | — | — | — | — | Original GeneRax allocation ended at scheduler memory limit before a usable native checkpoint; follow the separately registered 256 GiB attempt. |
| LG+R4 | Five-hour external | IQ-TREE 3.1.4 | 4 | — | — | — | — | No validated tree at milestone |
| LG+R4 | External six-hour, 256 GiB retry | GeneRax 2.1.3 | 2 | — | — | — | — | pending |
| LG+R4 | 400 s, 256 GiB retry | GeneRax 2.1.3 | 2 | — | — | — | — | pending |
| LG+R4 | Five-hour external, 256 GiB retry | GeneRax 2.1.3 | 2 | — | — | — | — | pending |
| LG+R4 | 256 GiB continuation, 14:00 cohort | GeneRax 2.1.3 | 2 | — | — | — | — | pending |
| LG+R4 | 256 GiB continuation, 21:00 cohort | GeneRax 2.1.3 | 2 | — | — | — | — | pending |
| LG+R4 | External six-hour, corrected startup | IQ-TREE 3.1.4 | 2 | — | — | — | — | pending |
| LG+R4 | 400 s, corrected startup | IQ-TREE 3.1.4 | 2 | — | — | — | — | pending |
| LG+R4 | Five-hour, corrected startup | IQ-TREE 3.1.4 | 2 | — | — | — | — | pending |
| LG+R4 | Corrected continuation, 14:00 cohort | IQ-TREE 3.1.4 | 2 | — | — | — | — | pending |
| LG+R4 | Corrected continuation, 21:00 cohort | IQ-TREE 3.1.4 | 2 | — | — | — | — | pending |
| GTR+R4 | Start with unnormalized equal-length labels | Starting tree | 1 | -2,716,541.443 | -36,376.301 | — | 106 | complete, failed |
| GTR+R4 | Start with verified labels in both profiles | Starting tree | 1 | — | — | — | — | pending |
| GTR+R4 | Known truth | Generating tree | 1 | -2,715,045.424 | -36,344.615 | — | 0 | two profiles and all roots |
| GTR+R4 | Fixed evaluations | Aioi eight-worker product | 1 | -2,716,059.332 | -36,368.177 | — | 66 | two profiles and all roots |
| GTR+R4 | 400 s, historical 4 cores | Aioi adaptive | 1 | -2,716,056.930 | -36,368.177 | — | 68 | two profiles and all roots |
| GTR+R4 | 400 s, historical 4 cores | Aioi radius 4 then full | 1 | -2,716,056.700 | -36,368.177 | — | 68 | two profiles and all roots |
| GTR+R4 | Five-hour Aioi prototype search | Aioi eight-worker prototype | 1 | -2,715,980.865 | -36,368.162 | — | 98 | two profiles and all roots |
| GTR+R4 | Five-hour Aioi prototype search | Aioi eight-worker prototype | 2 | -2,715,980.865 | -36,368.162 | — | 98 | two profiles and all roots |
| GTR+R4 | Five-hour Aioi prototype search | Aioi baseline prototype | 1 | -2,715,980.865 | -36,368.162 | — | 98 | two profiles and all roots |
| GTR+R4 | Five-hour Aioi prototype search | Aioi baseline prototype | 2 | -2,715,980.865 | -36,368.162 | — | 98 | two profiles and all roots |
| GTR+R4 | Five-hour Aioi product search | Aioi eight-worker product | 1 | — | — | — | — | pending |
| GTR+R4 | Five-hour Aioi cache prototype | Aioi cache prototype | 1 | — | — | — | — | pending |
| GTR+R4 | External six-hour endpoint | GeneRax 2.1.3 | 1 | — | — | — | — | Original GeneRax allocation ended at scheduler memory limit before a usable native checkpoint; follow the separately registered 256 GiB attempt. |
| GTR+R4 | External six-hour endpoint | IQ-TREE 3.1.4 | 3 | — | — | — | — | No verified final tree or usable checkpoint |
| GTR+R4 | External continued, 14:00 cohort | GeneRax 2.1.3 | 1 | — | — | — | — | pending |
| GTR+R4 | External continued, 14:00 cohort | IQ-TREE 3.1.4 | 3 | — | — | — | — | pending |
| GTR+R4 | External continued, 21:00 cohort | GeneRax 2.1.3 | 1 | — | — | — | — | pending |
| GTR+R4 | External continued, 21:00 cohort | IQ-TREE 3.1.4 | 3 | — | — | — | — | pending |
| GTR+R4 | 400 s, external | GeneRax 2.1.3 | 1 | — | — | — | — | Original GeneRax allocation ended at scheduler memory limit before a usable native checkpoint; follow the separately registered 256 GiB attempt. |
| GTR+R4 | 400 s, external | IQ-TREE 3.1.4 | 3 | — | — | — | — | No validated tree at milestone |
| GTR+R4 | Five-hour external | GeneRax 2.1.3 | 1 | — | — | — | — | Original GeneRax allocation ended at scheduler memory limit before a usable native checkpoint; follow the separately registered 256 GiB attempt. |
| GTR+R4 | Five-hour external | IQ-TREE 3.1.4 | 3 | — | — | — | — | No validated tree at milestone |
| GTR+R4 | External six-hour, 256 GiB retry | GeneRax 2.1.3 | 1 | — | — | — | — | pending |
| GTR+R4 | 400 s, 256 GiB retry | GeneRax 2.1.3 | 1 | — | — | — | — | pending |
| GTR+R4 | Five-hour external, 256 GiB retry | GeneRax 2.1.3 | 1 | — | — | — | — | pending |
| GTR+R4 | 256 GiB continuation, 14:00 cohort | GeneRax 2.1.3 | 1 | — | — | — | — | pending |
| GTR+R4 | 256 GiB continuation, 21:00 cohort | GeneRax 2.1.3 | 1 | — | — | — | — | pending |
| GTR+R4 | External six-hour, corrected startup | IQ-TREE 3.1.4 | 1 | — | — | — | — | pending |
| GTR+R4 | 400 s, corrected startup | IQ-TREE 3.1.4 | 1 | — | — | — | — | pending |
| GTR+R4 | Five-hour, corrected startup | IQ-TREE 3.1.4 | 1 | — | — | — | — | pending |
| GTR+R4 | Corrected continuation, 14:00 cohort | IQ-TREE 3.1.4 | 1 | — | — | — | — | pending |
| GTR+R4 | Corrected continuation, 21:00 cohort | IQ-TREE 3.1.4 | 1 | — | — | — | — | pending |

The Linux fixed-root fit is checked at the winning root with a fresh rate model. A separate Apple arm64 run repeats root selection, then scores the chosen root with uncached batched dense LU and positive-subtree recipient sums. Raw per-root comparisons and provenance are in the supplementary run evidence.

Each first arm entered three rounds. Two ended before the five-hour cutoff, and both DNA runs accepted one NNI from their third, incomplete scan. These four arms used 1.005–1.024 active cores on average, with an estimated 97.8–98.3% of process wall time in the NNI scanning phase. Phase estimates assign the time between progress samples to the preceding sampled phase.

### Reversed-order five-hour prototype pairs on the same eight cores

4/4 pairs have both arms archived. The full first-arm inventories were rechecked against the earlier closed-arm snapshots. Both arms of each pair used one allocation and identical search limits. At a fixed wall ceiling a higher proposal count measures more work within the time budget.

| Model | Pair | Order | Candidates, 4 / 8 | Active cores, 4 / 8 | Estimated NNI %, 4 / 8 | Native objective, 8 minus 4 | RF between trees |
| --- | --- | --- | --- | --- | --- | --- | --- |
| GTR+R4 | 1 | 4 → 8 | 46,656 / 46,820 | 1.005 / 1.009 | 98.3 / 98.0 | 0.0000 | 0 |
| GTR+R4 | 2 | 8 → 4 | 46,255 / 46,516 | 1.005 / 1.008 | 98.1 / 98.0 | 0.0000 | 0 |
| LG+R4 | 1 | 4 → 8 | 46,646 / 46,573 | 1.010 / 1.025 | 97.8 / 97.5 | 0.0000 | 0 |
| LG+R4 | 2 | 8 → 4 | 46,732 / 45,993 | 1.011 / 1.024 | 97.8 / 97.8 | 0.0000 | 0 |

Checkpoint relocation was tested on one 150-tip, 651-nucleotide excerpt of the 502-tip Triphyophyllum orthogroup. On Apple arm64, the GeneRax checkpoint restored its native model, rates and tree. The restored and uninterrupted final trees had RF 0 and the same reported joint score. IQ-TREE restored its candidate tree set and model independently. Its resumed fit naturally stopped at sequence log likelihood −27,127.7871, compared with −27,122.5482 on the uninterrupted fit (RF 38). A resumed IQ-TREE search can follow a different stochastic path.

## Independent 502-tip empirical sequence search

The Kew D2HGDH set uses 502 species selected by hashed label from the 10,000-species locus. The 1,416 nucleotide and 472 amino-acid alignments share the induced published tree and starting branch lengths. Each 8-core allocation rotates two Aioi builds and IQ-TREE 3.1.4. Both Aioi builds perform sequence-only ML. The ordinary stopping rule is subject to a 7,200-second search ceiling. Each independent fixed-topology profile has a 1,200-second ceiling. RF measures change from the published starting tree.

| Model | Program | Archived runs | Median process wall, s | Native sequence log L | Fixed-tree IQ log L | RF from starting tree |
| --- | --- | --- | --- | --- | --- | --- |
| GTR+R4 | Aioi protein SPR build | 3/3 | 3,465.7 | -154,361.601 | -154,388.467 | 246 |
| GTR+R4 | Aioi experimental matrix build | 3/3 | 3,461.1 | -154,361.601 | -154,388.751 | 246 |
| GTR+R4 | IQ-TREE 3.1.4 | 3/3 | 342.5 | -154,122.986 | -154,145.852 | 316 |
| LG+R4 | Aioi protein SPR build | 3/3 | 7,200.2 | -58,458.627 | -58,458.884 | 352 |
| LG+R4 | Aioi experimental matrix build | 3/3 | 7,200.2 | -58,458.627 | -58,458.916 | 352 |
| LG+R4 | IQ-TREE 3.1.4 | 3/3 | 1,592.4 | -58,288.370 | -58,288.546 | 460 |

## Timed phases on the 10,000-species Kew protein alignment

Each pair replays the 2,000,000-evaluation LG+R4 search on the same eight physical cores with the phase timers enabled. All checked trees, native scores and search traces match the corresponding uninstrumented result. Time for a named phase includes its child scopes and can overlap other rows. Each row is one allocation and reports its own order and variation in the run evidence.

| Pair | Phase | Calls | 4 workers, s | 8 workers, s | 8 minus 4, s |
| --- | --- | --- | --- | --- | --- |
| 1 | run | 1 | 1,137.14 | 1,117.16 | -19.98 |
| 1 | sequence_parameter_fit | 1 | 66.80 | 56.66 | -10.14 |
| 1 | branch_optimization | 7 | 790.68 | 785.18 | -5.49 |
| 1 | search | 1 | 1,132.58 | 1,112.71 | -19.87 |
| 1 | final_verification | 1 | 4.36 | 4.25 | -0.12 |
| 2 | run | 1 | 1,194.99 | 1,169.57 | -25.42 |
| 2 | sequence_parameter_fit | 1 | 68.84 | 55.11 | -13.73 |
| 2 | branch_optimization | 7 | 827.10 | 818.70 | -8.40 |
| 2 | search | 1 | 1,190.25 | 1,164.85 | -25.39 |
| 2 | final_verification | 1 | 4.54 | 4.52 | -0.03 |

The IQ-TREE checkpoint decoder was also tested on four full 10,000-tip native checkpoints, using both alphabets on Shirokane and macOS. For every file the highest scored candidate mapped all taxa bijectively back to FASTA sequence order, had RF zero to the independent final tree file and agreed on every one of 19,997 undirected edge lengths within 3.00e-10.

In the four first-arm archived runs, consecutive 45–75 second NNI progress intervals covered 97.2–97.9% of the entire process wall. Process CPU divided by elapsed wall within these intervals was 0.992–0.994 active cores. These early binaries used four or eight model-fit workers. Each CPU timestamp was paired with its safe publication time, obtained by subtracting snapshot age from elapsed wall.

### From the 500,000-evaluation tree to five hours

The accepted SPR and model-fit objective histories agreed exactly through evaluation 296,143 (DNA) and 275,369 (protein). After that point, the short run only refined branch lengths. The five-hour runs accepted additional NNI moves. In protein the median generating branch length of the 67 correct short-tree splits subsequently lost was 0.01852 substitutions per site, compared with 0.04459 for the 9,897 retained correct splits. Direct NNI gains below are the sum of objective changes at the accepted NNI entries. Subsequent branch fitting can add further gains at the changed topology.

| Model | Short / five-hour RF to truth | RF between the two trees | True splits recovered / lost | Joint improvement | Sequence improvement | Direct NNI improvement |
| --- | --- | --- | --- | --- | --- | --- |
| GTR+R4 | 66 / 98 | 48 | 4 / 20 | 4,914.841 | 4,914.804 | 28.681 |
| LG+R4 | 66 / 194 | 140 | 3 / 67 | 2,347.053 | 2,347.041 | 30.459 |

In an additional fixed-tree check of each five-hour fit, IQ-TREE 3.1.4 fixed every substitution and FreeRate parameter and branch length. Both reports showed zero free parameters, zero tree-search iterations and RF zero. The IQ-TREE checkpoint sequence log likelihood minus Aioi was GTR+R4 +0.00000414, LG+R4 +0.00001015. These checkpoints print five decimals.

Scheduler affinity masks were mapped to the socket and physical core identifiers from Linux on all 8 nodes represented in the initial 18 product pairs, four paired five-hour allocations and six Kew 502-tip allocations. Every one of these 28 allocations used eight distinct physical cores.

On the first three closed Kew 502-tip DNA Aioi runs, the primary search consumed 6,120,771 evaluations in 67 rounds. Starting-point screening and its subsequent probe used 10,000 evaluations each. A full search from the distinct additional start consumed 5,436,021 evaluations in 66 rounds, or 46.96% of total evaluations. It did not improve the primary tree. Each run stopped naturally at the small continuous-gain criterion.

On the Kew 502-tip LG+R4 alignment (472 amino-acid sites), all six Aioi runs reached the 7,200 s ceiling on the same tree, with native log likelihood −58,458.626919. The three IQ-TREE 3.1.4 searches stopped naturally after 1,040.65, 1,592.36 and 2,746.92 s. Reoptimizing the two starting length profiles on every fixed topology gave IQ-TREE an advantage of 164.123–170.388 log units, with RF distances 236 or 260 to the Aioi tree. Aioi used 1.042–1.045 active cores on average and IQ-TREE used 7.949–7.959. The paired Aioi/IQ-TREE wall ratios were 2.62–6.92 and the process CPU ratios were 0.343–0.909. The evidence contains all 18 native runs, 36 refits, allocation order, complete native-fit parameters, artifact SHA-256 and 45 pairwise RF distances per alphabet.

## Interim topology search on simulation A

2026-12-03T06:36:51.540179+09:00 observation.

Four Aioi runs had a registered five-hour search ceiling on the same two 10,000-copy simulated inputs. Verified endpoint archives 0/4, naturally stopped 0/4, unfinished 4/4, complete common IQ-TREE 3 / fixed-DTL scoring archives 0/4. The weekly stopping condition cut off the unfinished comparisons. Values give the final paired observation available at that cutoff.

Each matched point uses search elapsed time from the executable. CPU seconds include all threads. Terminal RF and independently optimized IQ-TREE/fixed-DTL scores require published output trees. The live progress record gives the incumbent at its most recent safe snapshot. Its age and UTC timestamp are included in the evidence.

| Alphabet | Binary | Host | Search wall s | CPU s | Evaluations | Round | Native sequence log L | Native DTL log L | Native objective |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|
| DNA | acbb8562 | node-e1ac5 | 6120.022 | 6296.41 | 644,493 | 1 | -2,716,296.756004 | -25,889.444451 | -2,742,186.200455 |
| DNA | orderedcache | node-e1ac5 | 6120.022 | 6849.57 | 5,273,163 | 12 | -2,715,290.920621 | -23,382.259530 | -2,738,673.180150 |
| protein | acbb8562 | node-09ae2 | 5640.019 | 6148.40 | 583,026 | 1 | -1,285,465.545411 | -25,889.444451 | -1,311,354.989862 |
| protein | orderedcache | node-b85d3 | 5640.019 | 6810.03 | 4,290,033 | 7 | -1,285,008.091848 | -23,380.790843 | -1,308,388.882691 |

Both DNA executables ran on node-e1ac5 with disjoint sets of eight physical cores. The protein executables ran on node-09ae2 and node-b85d3. Per-task kernel affinity, actual CPU-package/core identities, executable checksums, allocated node, scheduler state, raw progress digests, CPU time and exact capture times are included. The external six-hour IQ-TREE/GeneRax attempts have their own resource assignments and completion states.

### Official external searches

Both external methods used the registered alignments and initial gene trees with a six-hour wall ceiling. IQ-TREE was run sequence-only and GeneRax with undated DTL. CPU seconds sum the identified analysis processes on each eight-core allocation, omitting the driver, timing and MPI launcher processes. The final column quotes the latest native status available at the observation. The native log shows an iterative state. Independently decoded checkpoint trees appear in the following table.

| Method | Alphabet | Host | Wall s | Analysis CPU s | Analysis processes | Captured trees at 400 s | Current native status |
|---|---|---|---:|---:|---:|---:|---|
| GeneRax | DNA | node-18bd0 | 1795.6 | 14235.2 | 8 | 0 | [00:06:27] Optimizing gene trees with radius=1... |
| GeneRax | protein | node-a17f2 | 1795.8 | 14238.5 | 8 | 0 | [00:06:23] Optimizing gene trees with radius=1... |
| IQ-TREE 3 | DNA | node-b9efa | 1795.8 | 13607.7 | 1 | 0 | -------------------------------------------------------------------- |
| IQ-TREE 3 | protein | node-d614e | 1795.8 | 13949.6 | 1 | 0 | -------------------------------------------------------------------- |

Official final archives 0/4. The four 400-second milestone inventories have been checked against their immutable archives. The machine records distinguish eight GeneRax processes from one multithreaded IQ-TREE process.

The running official programs also wrote native recovery files after the 400-second milestone. The following table uses the latest checksum-verified file with a decoded tree for each program and alphabet. The recovery files were sampled at different wall times. Their pairwise order is unsuitable for a time-matched comparison. Reference and starting-tree RF are independent unrooted Robinson–Foulds split counts using all 10,000 aligned labels. The starting tree has RF 106 to the reference.

| Program | Alphabet | Recovery wall s | RF to reference | RF to initial tree | Native checkpoint sequence log L | Fixed-DTL log L |
|---|---|---:|---:|---:|---:|---:|
| GeneRax | DNA | 1605.3 | 138 | 64 | — | -36,376.28661 |
| GeneRax | protein | 881.5 | 106 | 0 | — | -36,376.30101 |
| IQ-TREE 3 | DNA | 1766.0 | 78 | 182 | -2,715,002.41888 | -36,394.48576 |
| IQ-TREE 3 | protein | 1766.0 | 312 | 414 | -1,284,698.98784 | -36,574.08618 |

The fixed-DTL check optimizes only the root over 19,997 edges, with fixed duplication, transfer and loss rates 0.1, 0.1 and 0.2, sampling fraction one and uniform origin. A separate solver recomputes the maximizing root. The registered two-start common sequence fits and paired terminal RF apply to published endpoints. The native checkpoint files and their source, checksums, wall times and per-tree RF are inventoried in the machine record.
