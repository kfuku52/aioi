# Medium FreeRate search memory and wall time

On Triphyophyllum OG0000042, the combined medium-tree memory and worker changes reduced peak process RSS from 1,000 to 569 MiB and elapsed time from 216.65 to 188.18 s. These are medians from four rotated eight-core Shirokane allocations. The median within-allocation speedup was 1.147×. Two further order-reversed comparisons reproduced the gain at 1.145×. The reference is the preceding deferred-branch and AVX implementation, commit `b4ad83fe`. The selected implementation is `e0010194`. [Orders, measurements, output digests and independent checks](medium-freerate-memory-20261202.json)

The GTR+R4 alignment contains 502 gene copies, 24 represented species and 1,503 nucleotides. Both arms started from the same IQ-TREE tree and branch lengths and used all-root DTL with adaptive SPR, a gain threshold of one and eight physical cores. All completed DNA searches retained the same final tree, branch lengths, substitution and DTL parameters, joint log likelihood (−154190.5737033185), search trace and stopping condition. Each evaluated 4,117,253 topology candidates in 5,010,096 evaluations over 26 rounds. [Full search and GeneRax comparison protocol](dna-edge-scoring-og502-20261202.md)

| Isolated change or selected combination | Matched runs | Reference MiB | Trial MiB | Median paired speedup |
| --- | ---: | ---: | ---: | ---: |
| Branch outside profiles indexed by depth | 3 | 995 | 678 | 1.006× |
| SPR outside rows stored for internal nodes | 3 | 1,000 | 979 | 1.001× |
| Compact tip observations in the native workspace | 3 | 1,000 | 883 | 0.998× |
| Up to eight DNA scoring workers on unrestricted SPR scans | 3 | 1,000 | 1,033 | 1.077× |
| All three memory changes with the pre-existing four-worker cap | 4 | 1,000 | 550 | 1.005× |
| All three memory changes and eight unrestricted workers | 4 | 1,000 | 569 | 1.147× |
| Same combination, second pair of allocations | 2 | 1,000 | 570 | 1.145× |
| LG+R4 protein, same combination at 250,000 evaluations | 3 | 1,289 | 658 | 0.998× |

The protein search returned a verified partial tree at the evaluation ceiling. Its median elapsed time was 90.39 s for the reference and 90.63 s for the selected path. The isolated bounded-only DNA worker expansion had a 0.998× median paired ratio. The selected dispatch retains up to four workers for bounded neighborhoods.

The eight registered studies above contain 68 runs, of which 59 completed and nine protein fits reached their fixed-work ceiling. There were zero failed, timed-out or missing runs. All paired scientific outputs matched. Across two empirical trees and three radii the Linux production source reproduced all 1,981,452 reference SPR scores bit for bit. Ordinary whole-tree pruning checked 378 sampled placements, including impossible placements, with a maximum finite discrepancy of 5.53 × 10⁻¹⁰. The macOS reference and sanitizer configurations passed 108 and 84 tests, and the native Linux build passed 75. The default one-worker suite reproduced all 560 trees, objectives and accuracy results. [Five-method comparison](../five_method_comparison.md)
