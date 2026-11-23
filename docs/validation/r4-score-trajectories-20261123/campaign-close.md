# 10,000-tip R4 campaign, November 23, 2026

## Whole-inference elapsed time

The adopted arm64 Release parallelizes eligible fixed-tree FreeRate model fits over four independent rate categories. The large-tree search also uses earlier improvements to initial models, topology proposals, storage and verification. The results below are for one family at a time. Full simulated cases contain 10,000 gene tips in 1,000 species. Empirical Kew controls contain 10,000 sampled species. These measurements come from shared hosts with concurrent workloads.

| Fixed-work condition | System | Parent → current elapsed s | Parent → current seconds to the common terminal score |
|---|---|---:|---:|
| Full multicopy B, LG+R4 joint DTL, 256 sites | Apple arm64 | 863.38 → 421.78 | 839.10 → 398.97 |
| Short multicopy C, LG+R4 joint DTL, 63 patterns | GNU arm64 | 1,120.03 → 385.19 | 1,081.39 → 349.69 |
| Full empirical TL17, LG+R4 sequence, 184 sites | GNU arm64 | 780.87 → 988.16 | 777.18 → 984.43 |
| Full empirical Kew 4757, GTR+R4 sequence, 585 sites | GNU arm64 | 257.41 → 261.77 | 256.17 → 259.99 |
| Full empirical TL17, LG+R4 sequence, 184 sites | Apple arm64 | 299.91 → 242.35 | 297.71 → 239.74 |
| Full empirical Kew 4757, GTR+R4 sequence, 585 sites | Apple arm64 | 262.93 → 208.93 | 262.10 → 207.65 |

Each parent/current pair requested four threads, used identical inputs and work, and reproduced the same fitted tree, parameters and score on its platform. The whole Apple full-length B command used 465 → 498 CPU seconds and 2,148 → 2,771 MiB peak RSS. Both corresponding full B commands on the GNU VM ended with signal 9. These conditions support a speedup for multicopy protein without establishing one across all alignments. [Whole-inference timing and resources](terminal-site-sampling.md#full-length-multicopy-protein-and-empirical-whole-search-scaling)

At one, two and four workers in the same Apple executable, short empirical TL17 took 221.37, 136.06 and 82.88 s. Both GTR+R4 controls improved by about 11–12% in speed at four workers. The earlier one-versus-four protein panel measured 2.04× on Apple and 1.71× on GNU. The benchmark now accepts both thread counts and records incumbents at fixed elapsed times, time to a verified reference score, whole CPU time and peak RSS. [Three-count comparison](terminal-site-sampling.md#one-two-and-four-workers-in-the-same-apple-release) · [Benchmark command](../../../benchmarks/cpu_budget_r4/README.md)

## Search quality on the full displaced-start simulation

Against the ordinary IQ-TREE checkpoints, sequence-only GTR and LG gained 424.84 and 2,969.22 sequence log units. Both sequence-only topologies remained 44 RF splits from the generating tree. The joint DTL runs recovered the generating tree (RF 0) for both alphabets. Their sequence components gained 1,718.56 and 4,182.79 over the IQ checkpoints. Against the GeneRax checkpoints the corresponding independently rescored fixed-root, common-rate joint gains were 1,371.97 and 5,089.86. Default external searches and budget-limited aioi runs have different stopping rules. [IQ-TREE scores, budgets, RF and matched elapsed trajectories](iqtree-default-checkpoints.md) · [GeneRax common-root DTL scoring](generax-checkpoints.md)

The original one-worker aioi and the current four-worker aioi were also run from the same start at 300 aggregate search CPU seconds. Current minus original final objectives were +9.87 and +228.07 for sequence-only GTR and LG, and +8,577.55 and +8,718.11 for joint DTL. The original searches retained the starting tree. On DNA, after IQ-TREE fitted all 19,997 branches from a common length under the same GTR+R4 coefficients, the current joint topology scored 653.82 log units above the IQ checkpoint topology. Protein joint and IQ checkpoint topologies were identical. [Original/current comparison and common-start branch fits](iqtree-default-checkpoints.md#original-and-current-aioi-at-the-same-elapsed-times)

## Release regression coverage

Apple passed all 107 CTests and GNU/Linux all 103. On each platform GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX completed 112/112 standard-suite cases per method, 560 fresh runs per platform. All five methods used the registered one-worker default suite and 60 s per process. The 10,000-tip R4 panels have separate work limits and denominators. [Apple and GNU standard-suite readout](../../five_method_comparison.md)

## Direct full-length worker control

On the same Apple release and full displaced-start simulation each count had a separate 300-second aggregate search CPU ceiling. The following rows compare verified returns from one and four requested workers. The ceiling can change the number of completed evaluations.

| Objective | Elapsed s, one → four | CPU s, one → four | Four minus one terminal objective | Four minus one incumbent at 120 elapsed s |
|---|---:|---:|---:|---:|
| LG+R4 joint DTL | 450.64 → 211.65 | 317.70 → 319.56 | -0.000001 | +0.00 |
| GTR+R4 sequence | 316.81 → 281.44 | 300.69 → 300.64 | +0.000000 | +0.00 |
| GTR+R4 joint DTL | 323.13 → 255.04 | 313.82 → 318.23 | +0.000000 | +24.61 |

The Apple one-worker control returned independently verified fits for 3/4 conditions. Outstanding at the cutoff were LG+R4 sequence (started, no return). The GNU four-worker replication verified 4/4 full-length fits. The archive retains the initial GNU placement failure, commands, scores, topology comparisons and fixed-score receipts. [Worker controls and cross-platform replication](final-thread-controls.json.gz)

## Experimental rate steps

All 24 ordinary adaptive-step trial returns passed independent scoring. Replacing the narrow rate probes on the full multicopy C protein family at a 120 s search CPU ceiling gained 14,628.36 sequence and joint log units while preserving the entire tree and its branch lengths. At fixed work there were also small negative results on short Kew DNA and full multicopy B protein. [Complete eight-condition trial](model-refit-crossover.md#end-to-end-effect-of-adapting-freerate-steps-after-the-first-branch-sweep)

The subsequent one-worker check fixed both caps at the original control's 539,253 evaluations. The replacement minus control joint score was +14,626.234. Tree and branch bytes were identical. Both terminal scores were checked by aioi and IQ-TREE. The two processes ran concurrently for this accuracy check. [Fixed-work receipts and parameters](adaptive-equal-work-protein.json.gz)

## External runs at the 21:00 JST deadline

| Program and input | Last saved state | Verified final default-search result |
|---|---|---|
| IQ-TREE 3.1.4, DNA | Iteration 3, saved sequence log L -5,203,752.72211 | Incomplete |
| GeneRax 2.1.3, DNA | SPR radius 3, same checkpoint as independent replay | Incomplete |
| IQ-TREE 3.1.4, protein | Iteration 10, saved sequence log L -2,912,205.35041 | Incomplete |
| GeneRax 2.1.3, protein | SPR radius 1, same checkpoint as independent replay | Incomplete |

The DNA runs have timeout receipts. The GeneRax protein observer recorded the deadline with incomplete child resource accounting. The IQ-TREE protein checkpoint still marked its run unfinished and the whole-process exit and peak RSS receipt was unavailable. The archive preserves the available outcomes, exact checkpoint bytes, launch commands and termination audit. IQ-TREE can write an intermediate tree file while its default search is still active. [Final external checkpoint and process archive](external-deadline.json.gz)
