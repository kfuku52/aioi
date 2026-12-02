# DTL clade-cache performance on 10,000-tip families

On one simulated family, reducing repeated DTL subtree calculations cut the time to the same partial-search result from 5,426 to 277 seconds for GTR+R4 and from 3,361 to 504 seconds for LG+R4. On a second family, DNA took nine seconds longer and protein took 31 seconds less. Three of the four comparisons used more peak process memory. [Input hashes, executable identities, search records and numerical checks](large-dtl-cache-20261203.json.gz)

## Equal-work searches

Each of the three simulated families had 10,000 gene copies across 1,000 species. Starting unrooted Robinson–Foulds (RF) distances to the generating trees were 106, 120 and 114 for A, B and C. DNA alignments had 768 sites and protein alignments had 256. Families A and C supplied the full-command comparisons. All three supplied independent NNI and SPR candidate streams. The runs used screened starting trees, sequence and DTL parameter fitting, all-edge root search, branch optimization, topology search and final uncached reconciliation verification.

| Family | Sequence model | Evaluations | Topology candidates | Elapsed s, before → after | Speedup | Peak RSS MiB, before → after | Joint log likelihood | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | GTR+R4 | 633,500 | 3,199 | 109.93 → 118.79 | 0.93× | 2,299 → 2,227 | −2,742,184.10915 | 68 |
| A | LG+R4 | 573,000 | 3,187 | 357.35 → 326.74 | 1.09× | 3,198 → 3,930 | −1,311,352.18795 | 68 |
| C | GTR+R4 | 626,641 | 12,252 | 5,425.79 → 276.58 | 19.62× | 1,969 → 2,448 | −2,911,647.57265 | 78 |
| C | LG+R4 | 573,000 | 5,942 | 3,361.30 → 504.39 | 6.66× | 3,690 → 3,930 | −1,272,780.47785 | 78 |

Each pair reached identical trees with branch lengths, fitted models, sequence and reconciliation scores, search traces, and counts of root candidates, topology candidates, branch updates and accepted moves. Each assessed 19,997 root positions. All eight original runs and the one replay wrote verified partial results and returned exit 6. All entered the first topology-search round and stopped during its NNI scan. Every progress log contained one round start and zero round ends. Zero complete topology neighborhoods and zero converged searches were observed.

Family C DNA originally used the same ceiling of 633,500 evaluations on both sides. The baseline hit its 5,400-second search wall guard after 626,641 evaluations. The candidate reached 633,500 in 140.88 elapsed seconds, scored 19,111 topology proposals, and achieved a joint score of −2,911,641.58683 and RF 74. The table uses the additional candidate replay at the baseline’s consumed 626,641 evaluations, following the recorded rule for unequal endpoints. The longer original candidate search took less elapsed time than its replay. All four pairs are single measurements on a shared 12-core Apple M2 Max with eight requested inference workers and concurrent work. The timings include final verification and reporting. They measure this implementation change at the stated endpoints. Comparative performance at convergence with IQ-TREE or GeneRax remains unmeasured here.

## Cache behavior and numerical checks

With tree elimination, zero virtual-NNI rate (η), at least 511 species-tree nodes and at least 8,191 gene-tree nodes, each parent releases its temporary ownership of both child inside vectors after consuming them. If one NNI or SPR proposal evicts more entries than the clade cache still holds, subsequent proposals from that producer retain clades at heights 2, 4, 6 and 8 or greater. Changing producer resets this admission rule. The default clade cache remains bounded at 4,096 entries and 64 MiB. Whole-process RSS includes the sequence engine, search, other caches and final verifier.

On the integrated source, across three families and three neighborhoods (rooted NNI, radius-four SPR and unrestricted SPR), all 1,728 three-component score records matched the baseline bit for bit. Six positions per stream were also freshly recomputed and all 54 matched exactly. Family B’s 192 NNI proposals went from 621,195 to 22,467 joins and 111.25 to 3.62 seconds. In a less expensive example, both implementations needed 9,328 joins for family A’s 192 unrestricted SPR proposals, taking 1.18 and 1.42 seconds respectively.

Five size-boundary fixtures reproduced all 27 proposal scores per fixture. The four fixtures below the activation threshold also reproduced all nine cache statistics. Six independent dense DL/DTL checks varied the origin prior, sampling and η, with maximum absolute component difference 1.46 × 10⁻¹¹. After each of 12 injected allocation failures, retrying the interrupted proposal and scoring the next one reproduced the uninterrupted scores. Sixteen cache-budget checks covered disabled, default and custom limits and an active process memory budget. The reference-enabled release build passed 108 of 108 tests.

The table compares the frozen parent and candidate executables before integration. After applying the cache change to the updated parent, the resulting production executable reproduced both family C endpoints in the table, including the fitted models and search traces. The nine candidate streams above compare that integration directly against its immediate parent. At 00:29 JST on 3 December, all 24 registered Shirokane fixed-ceiling arms and all four five-hour candidate/control arms were awaiting allocation. The attached records preserve the two distinct execution budgets and pending denominators.

The integrated build also passed all 84 Release ASan/UBSan tests on macOS and all 75 native Linux tests. Its standing five-method comparison verified 560 outputs, including 336 fresh Aioi fits. [Five-method readout](../five_method_comparison.md)

## Earlier Shirokane cache experiments

These order-rotated comparisons used earlier frozen implementations of the clade cache on eight physical cores. Each family and sequence model had three paired runs. The baseline binary was identical across the four registered experiments. These timings apply to the historical candidates and predate the production cache change in ece044e5.

The depth filters retained different subsets of clades. The stride filter retained heights from 2 except multiples of 3 below 10. The band filter retained heights 2, 4, 6 and every height from 8 upward. One alternative discarded leaves and another discarded both leaves and cherries. The later release-only candidate dropped each child’s temporary inside vector after its parent consumed it. Its companion enabled the band filter after a proposal evicted more entries than the cache still held. That precursor permanently stored clade heights. The production version computes a height capped at eight on demand.

| Family | Model | Historical candidate | Output and work matched / registered | Median elapsed s, parent → candidate | Median paired speedup | Median peak RSS MiB, parent → candidate |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| B | GTR+R4 | Stride filter | 3/3 | 2,647 → 212 | 12.66× | 1,783 → 1,784 |
| B | GTR+R4 | Band filter | 3/3 | 2,647 → 208 | 12.60× | 1,783 → 1,784 |
| B | LG+R4 | Stride filter | 3/3 | 2,509 → 247 | 10.15× | 2,600 → 2,600 |
| B | LG+R4 | Band filter | 3/3 | 2,509 → 246 | 10.19× | 2,600 → 2,600 |
| B | GTR+R4 | Discard leaves | 0/3 | 2,659 → 3,016 | — | 1,784 → 1,784 |
| B | GTR+R4 | Discard leaves and cherries | 3/3 | 2,659 → 206 | 13.10× | 1,784 → 1,784 |
| B | LG+R4 | Discard leaves | 0/3 | 2,519 → 3,019 | — | 2,601 → 2,601 |
| B | LG+R4 | Discard leaves and cherries | 3/3 | 2,519 → 256 | 9.79× | 2,601 → 2,601 |

36 of 36 registered arms in the displayed experiments returned a verified native result. Every returned result used the original generating tree for RF and a final uncached dense-LU DTL verification. Time and RSS medians use returned pairs. A speedup requires identical output and consumed work within a pair. The machine-readable records include each run’s allocated CPU set, executable identity, caps, consumed evaluations and partial-neighborhood counts.
On family B, the leaves-only exclusion exhausted the 3,000-second search allowance in 6 runs. Its endpoints are retained separately. The DNA baseline at 710,000 evaluations examined 20,006 candidate topologies and returned RF 106. The protein baseline at 640,000 evaluations examined 20,009 candidate topologies and returned RF 226.
