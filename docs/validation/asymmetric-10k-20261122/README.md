# Known-tree recovery on an asymmetric, 10,000-tip family

The starting tree differs from the generating tree by 106 unrooted RF splits. Three grafts move clades of 4, 20 and 41 tips. The same perturbed tree is supplied to both model fits. Each of the 1,000 species contributes between 4 and 16 copies. The sequence simulations use unequal site rates. The generator prescribes the copy counts and within-species copy subtrees. [Generation, inference commands and data checks](../../../benchmarks/cpu_budget_r4/README.md#asymmetric-multicopy-topology-recovery-control)

The baseline uses the Release inference code at `6d9720bd`, one worker, unlimited SPR radius, all-edge rooting, and 120 search CPU seconds per model on a shared Apple M2 Max. The runs independently estimate substitution and undated DTL parameters. Timings include final verification and output where labeled process or wall. Each observation comes from one fit.

| Model | RF | Sequence lnL | DTL lnL | Joint objective | Evaluations | Accepted SPR | First SPR CPU s | Process CPU s | Wall s | Peak GiB |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GTR+R4 | 66 | -2737638.074 | -25889.444 | -2763527.518 | 554,103 | 1 | 53.01 | 146.09 | 198.77 | 4.63 |
| LG+R4 | 66 | -1289072.941 | -25889.444 | -1314962.386 | 481,325 | 1 | 105.02 | 148.72 | 244.71 | 4.39 |

Both fits returned verified partials at their CPU limits, with no wall timeouts, failures or missing outputs. The joint objective is the sum of the sequence and reported reconciliation scores in these fits. RF compares unrooted topology with the known generating tree and ignores branch lengths. A second generation from the registered seeds reproduced all ten model-specific input hashes, including the two alignments. [Input registration](../../../benchmarks/cpu_budget_r4/asymmetric_suite.json) · [Scores, stop reasons, commands and resource measurements](baseline.json)
