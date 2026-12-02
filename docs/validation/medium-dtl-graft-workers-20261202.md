# DTL graft scoring with one, two and four workers

Sharing the reconciliation calculation across placements of the same pruned subtree reduced wall time in all 12 paired searches on the 502-copy Triphyophyllum family OG0000042. Each pair produced identical fitted trees with branch lengths, model parameters, native likelihoods and independent endpoint scores. The effect was largest for four-worker DNA, where both paired runs were 2.63× faster. [Input and output hashes, paired clocks and numerical checks](medium-dtl-graft-workers-20261202.json.gz)

| Model | Workers | Process wall, s | Paired speedup range | Process CPU, s | Peak RSS, MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 1 | 865.28 → 527.46 | 1.64–1.64× | 859 → 524 | 533.2 → 534.2 |
| GTR+R4 | 2 | 683.68 → 325.22 | 2.09–2.11× | 896 → 542 | 537.8 → 538.6 |
| GTR+R4 | 4 | 570.55 → 217.30 | 2.625–2.626× | 860 → 528 | 548.6 → 550.3 |
| LG+R4 | 1 | 1492.56 → 1136.42 | 1.25–1.37× | 1482 → 1128 | 755.9 → 755.7 |
| LG+R4 | 2 | 1040.79 → 662.56 | 1.56–1.58× | 1423 → 1027 | 760.5 → 762.3 |
| LG+R4 | 4 | 969.50 → 602.36 | 1.47–1.81× | 1391 → 1114 | 772.9 → 774.4 |

The wall, CPU and memory columns give separate medians of two runs per arm. Each Shirokane allocation bound one logical CPU per physical core. The second repetition reversed execution order. DNA had 1,503 sites and protein had 501. Each search started from its alphabet-specific IQ-TREE topology, used staged radius-four to unrestricted SPR and a practical gain threshold of one. Protein used SPR batching. All 24 runs reached the two-small-unrestricted-rounds stopping rule within the four-hour ceiling. All 24 endpoint profiles finished. No run was missing, partial, failed or timed out.

The accepted action and objective sequences, completed rounds and numbers of topology candidates agreed. DNA used 5,010,086 and 5,010,096 total evaluations. Protein used 4,515,352 and 4,515,403 and recorded 23,482 and 23,484 branch updates. The final model and branch lengths agreed to their complete stored precision. The native joint log likelihood was −154,190.573703 for DNA and −80,196.514476 for protein. The independent profile fits and fixed-rate DTL scores agreed within each pair.

The timing experiment used the prior and candidate sources before two fixes to recovery after allocation failure. Commit `276852fb` contains both repairs and the same search implementation as the timed candidate. On that build, an exhaustive calculation covered both IQ-TREE starting trees and both fitted endpoints, at starting and fitted DTL rates, for SPR radii two, four and unrestricted. Each of five requested worker counts scored the same 7,916,608 placements in the same order with bit-identical results. The scorer uses up to four reconciliation workers here. Maximum absolute log-likelihood differences were 3.64 × 10⁻¹² against ordinary scoring on every placement and 2.28 × 10⁻¹² against independent dense scoring on 1,150 sampled placements.

## Confirmation on the production executable

A second Shirokane experiment repeated the four-core DNA and two-core protein conditions after both allocation-retry repairs. Both orders ran to their original stopping rule. All eight search outputs passed independent endpoint profiling. The four matched pairs reproduced the full tree and model, accepted actions and objectives, topology candidate counts, and profiled likelihoods. Four-core DNA took 208.45 and 227.38 s with shared graft scoring, versus 576.16 and 550.37 s on the preceding baseline in the same allocations. Two-core protein took 654.11 and 651.83 s, versus 993.36 and 1049.80 s. The machine-readable record retains all four paired resource measurements.

The reference-enabled macOS build passed all 108 tests, the Debug sanitizer build passed all 84 and the native x86-64 Linux build passed all 75. The five-method default suite verified 560 successful results, including 336 fresh Aioi fits, 224 inventory-verified GeneRax fits and 1,120 independent RF checks. [Standing five-method comparison](../five_method_comparison.md)
