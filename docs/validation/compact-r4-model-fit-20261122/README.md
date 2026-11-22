# Fixed-tree model fitting on 10,000-tip GTR+R4 and LG+R4 alignments

During a sequence model fit the tree and branch lengths are fixed. The native evaluator now groups sites with the same observed tip masks within each subtree. It computes one conditional likelihood for each group and recycles the child buffers once the parent has been evaluated. It accumulates the final mixture in global site order. The model optimizer retains its original proposals, acceptance rule and evaluation charges.

The optimization applies to cached, rooted shared-native fits with at least 1,000 tips and 64 distinct patterns, four FreeRate categories and ordinary unblocked memory. The validated release builds are Apple arm64 with Apple clang 21, and Linux arm64 or x86-64 with GCC 13. Other compiler configurations, models, explicit memory budgets and site-blocked analyses use the existing evaluator.

## Full inference at fixed work

The executable immediately before this change was built from 1c16f13a. The synthetic asymmetric family has 10,000 tips from 1,000 species, a fitted DTL reconciliation and all-edge root search. The empirical Kew locus 4471 subset has 10,000 species and uses sequence-only scoring and a fixed root. Kew macOS runs explicitly set unlimited SPR radius. Linux commands and resolved work are recorded separately. All fits used one worker. macOS ran on an M2 Max with Apple clang 21. The Linux AArch64 VM on the same host used GCC 13.3, two allocated CPUs and a 6,500 MiB cgroup. Other jobs shared the host.

| Input and model | Fits per arm, baseline / compact | Evaluations per fit | Mean CPU seconds | Mean wall seconds | Mean peak GiB | CPU change |
|---|---:|---:|---:|---:|---:|---:|
| macOS Kew GTR | 2 / 2 | 776,185 | 272.23 → 219.06 | 368.49 → 277.49 | 7.45 → 7.77 | -19.5% |
| macOS asymmetric LG | 1 / 1 | 481,325 | 143.59 → 139.17 | 185.60 → 154.66 | 8.03 → 5.72 | -3.1% |
| Linux asymmetric GTR | 2 / 2 | 554,103 | 263.68 → 245.14 | 263.76 → 245.24 | 5.28 → 5.28 | -7.0% |
| Linux asymmetric LG | 1 / 1 | 481,325 | 289.03 → 287.19 | 300.74 → 296.88 | 6.32 → 6.32 | -0.6% |

Means use completed pairs within the same input, host and evaluation cap. Within each pair the input hashes, final Newick bytes, all score components, complete fitted model including Q, evaluation counts, topology candidates, accepted moves, rounds and branch updates agreed exactly. Each reported fit returned a verified budget-limited tree (CLI exit 6). CPU and wall cover the entire process, including input and final verification. The Kew macOS run shows why whole-process peak memory should be measured separately from the cost of each model trial. The LG whole-analysis results require more replication.

## Search quality under a matched CPU allowance

| Matched search CPU allowance | Baseline objective | Compact objective | Δ objective | First accepted SPR, CPU s | First recorded baseline score, CPU s |
|---|---:|---:|---:|---:|---:|
| kew-dna 300 s | -1,535,367.071 | -1,526,639.818 | +8,727.253 | — → — | 300.2 → 300.1 |
| asym-aa 120 s | -1,314,962.386 | -1,313,040.479 | +1,921.906 | 101.6 → 97.8 | 120.6 → 120.3 |

The Kew objective is the sequence log likelihood. The asymmetric-family objective includes DTL reconciliation. Unrooted RF on the asymmetric LG pair was 66/66 against the generating tree. Kew DNA split differences were 0/0 against the deposited starting tree. The order in both cases is baseline/compact. Search CPU excludes final verification. Times in the last two columns are first observations in the primary-search progress log. A dash means there was no accepted SPR in the recorded interval. A single pair per cell cannot establish typical search accuracy, convergence or equality to a final IQ-TREE or GeneRax search.

## Fixed-tree optimizer

| Fixed tree, 60 model evaluations | GTR model CPU seconds | LG model CPU seconds |
|---|---:|---:|
| Linux asym | 14.49 → 5.61 | 81.00 → 40.86 |
| Linux kew | 20.64 → 5.87 | 96.33 → 42.59 |
| macOS asym | 12.73 → 6.35 | 56.34 → 47.67 |
| macOS kew | 16.26 → 6.71 | pending |

Each value averages two observations per binary at the 60-evaluation cutoff. Each input also has a planned 12-evaluation pair. Linux used the older 6d9720bd model-fit implementation as comparator for this table only. The macOS comparator was 1c16f13a. Reported times cover the model optimizer itself. The snapshot contains 24/24 Linux and 20/24 macOS processes. For inputs and budgets observed with both binaries, the within-host optimizer state matched exactly, including Q, FreeRate weights and rates and independent BEAGLE score. There were 4 pending macOS processes at this snapshot. Independent and retained log likelihoods agreed to absolute tolerance 10⁻⁷. Only cells with the full four-run counterbalanced sequence appear as times.

## Denominators and checks

Snapshot recorded 2026-11-22T13:25:50.066024+00:00. Pending includes running and queued runs. The macOS outer wall limit is 2,400 seconds and the Linux limit is 1,800 seconds.

| Platform and panel | Scheduled | Verified budget-limited | Failed | Timed out | Skipped | Pending |
|---|---:|---:|---:|---:|---:|---:|
| macOS kew-dna-fixed | 4 | 4 | 0 | 0 | 0 | 0 |
| macOS asym-aa-fixed | 4 | 2 | 0 | 0 | 0 | 2 |
| macOS kew-dna-cpu | 2 | 2 | 0 | 0 | 0 | 0 |
| macOS asym-aa-cpu | 2 | 2 | 0 | 0 | 0 | 0 |
| macOS asym-dna-fixed | 2 | 0 | 0 | 0 | 0 | 2 |
| macOS asym-dna-cpu | 2 | 0 | 0 | 0 | 0 | 2 |
| macOS registered-dna-cpu | 2 | 0 | 0 | 0 | 0 | 2 |
| macOS registered-aa-cpu | 2 | 0 | 0 | 0 | 0 | 2 |
| macOS kew-aa-cpu | 2 | 0 | 0 | 0 | 0 | 2 |
| Linux asym/dna | 4 | 4 | 0 | 0 | 0 | 0 |
| Linux asym/aa | 4 | 2 | 0 | 0 | 0 | 2 |
| Linux kew/dna | 2 | 0 | 0 | 0 | 0 | 2 |

The macOS Release suite passed 78/78. The affected Linux AArch64 test passed 1/1. On macOS, the Release AddressSanitizer/UndefinedBehaviorSanitizer build passed the affected test with leak detection disabled. An additional sanitized test compared 30 model/tree states bit for bit against the full native scorer and exercised 14 excluded modes. The maximum difference from independent BEAGLE was 5.83 × 10⁻¹¹ or less. The x86-64 arithmetic used here was also tested under GCC 13 emulation on a precursor with the same selected kernel. It passed 30 score comparisons, 14 excluded modes and all eight 1,000-tip optimizer runs. Physical x86-64 speed is unmeasured.

The standing JC comparison covered 112 datasets from 20 families with a common 60-second wall ceiling and nominal radius five. It completed all 560 runs. All 336 aioi results came from the candidate executable. The 224 GeneRax results reused verified same-host November 22 execution keys and output inventories. Scientific fields matched the immediate baseline on all 560 rows.

- [Per-run measurements, inputs, fitted states, hashes, timing and standing audit](measurements.json)
- [Bounded model-fit executable and workflow](../../../benchmarks/cpu_budget_r4/README.md#fast-fixed-tree-model-fit)
- [Registered asymmetric input generator](../../../benchmarks/cpu_budget_r4/asymmetric_control.py)
- [Empirical Kew input manifest](../../../benchmarks/cpu_budget_r4/kew_4471_suite.json)
- [Standing comparison protocol](../../../benchmarks/generax/README.md)
