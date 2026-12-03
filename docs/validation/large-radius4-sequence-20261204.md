# Batch sequence scoring in large radius-four SPR searches

The batched scorer applies the standard reversible likelihood to the same ordered SPR proposals. Each site block prepares inside rows once for several cuts. It computes half-edge projections only for attachment targets and outside rows only along the paths to cut anchors. Workers allocate downward rows for their bounded neighborhoods. The scorer verifies candidates close to the incumbent with ordinary pruning before acceptance.

The large sequence path applies to binary, four-category FreeRate families of 4,096–10,000 tips with at least four requested workers and enough remaining budget to use a batch. It uses 16 patterns per block for DNA. The protein path uses eight patterns per block and requires compiled and runtime AVX support. Explicit memory limits and screened radius-four passes use ordinary scoring.

## Fixed work on Shirokane

The simulation starts with 10,000 gene copies in 1,000 species, 768 DNA sites and a tree with unrooted RF 106 to its generating tree. The adaptive SPR command fits branches, FreeRate coefficients and DTL rates and examines all root edges. Each pair ran serially on the same eight distinct physical cores. The order alternates between replicates. The search ceiling was 900 wall seconds per command. A separate 30-minute experiment measures the amount of search completed with a common wall allowance.

| Build | Host | Evaluation limit | Wall seconds, before / after | CPU seconds, before / after | Peak MiB, before / after | Same verified output |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Initial sequence prototype | node-09ae2 | 760,000 | 370.01 / 197.83 | 638.83 / 474.90 | 1810.59 / 2748.37 | Yes |
| Initial sequence prototype | node-0e153 | 760,000 | 377.15 / 206.11 | 654.50 / 487.20 | 1811.03 / 2748.43 | Yes |
| Compact sequence prototype | node-e1ac5 | 720,000 | 321.46 / 217.61 | 554.78 / 461.18 | 1802.44 / 1971.58 | Yes |
| Compact sequence prototype | node-0e153 | 720,000 | 295.89 / 200.97 | 568.50 / 473.42 | 1800.20 / 1970.32 | Yes |
| DNA production build | node-b85d3 | 760,000 | 366.28 / 199.63 | 637.51 / 477.07 | 1809.74 / 1980.34 | Yes |
| DNA production build | node-b4530 | 760,000 | 375.89 / 211.91 | 639.97 / 479.83 | 1810.19 / 1979.56 | Yes |

The endpoint joint log likelihood was −2,742,140.328729118 in all twelve DNA runs. Each pair matched in tree, branch lengths, complete model, native reconciliation state, accepted-move trace and counted work. Each returned a budget-limited tree and passed independent final verification. At 760,000 evaluations the runs compared 128,811 topology proposals, examined 19,997 root placements and retained two accepted moves. Inclusive phase timings overlap across workers. In both initial prototype pairs the ordinary sequence evaluator's call count fell from 150,221 to 41,420, while the counted DTL joins stayed at 492,050.

## LG+R4 on eight AVX cores

The protein alignment shares the simulated species tree, reconciliation settings, starting topology and branch lengths. It contains 256 amino-acid sites. At 705,000 evaluations, both arms scored 134,604 topology candidates and found the same branch lengths, model, trace and joint log likelihood of −1,311,319.3918527097. Extra peak RSS in the two pilot pairs was about 702 MiB.

| Host | Status | Wall seconds, before / after | CPU seconds, before / after | Peak MiB, before / after |
| --- | --- | ---: | ---: | ---: |
| node-0e153 | Pilot, both verified at the evaluation limit | 370.92 / 277.20 | 792.02 / 706.87 | 2558.70 / 3260.45 |
| node-08c0c | Pilot, both verified at the evaluation limit | 364.31 / 283.01 | 779.33 / 707.71 | 2559.83 / 3261.12 |
| node-e1ac5 | Production, both verified at the evaluation limit | 361.19 / 281.77 | 771.02 / 702.36 | 2558.98 / 3260.48 |
| node-b4530 | Production, both verified at the evaluation limit | 362.43 / 262.21 | 781.27 / 691.34 | 2567.37 / 3262.11 |

## Fixed candidates on Apple arm64

The matched timing command scored the first 12,000 candidates on the close-to-truth large tree, with the start and FreeRate model fixed. The compact prototype's DNA kernel took 7.20 s versus 8.79 s with ordinary scoring. The maximum absolute difference over ordered DNA candidate scores was 9.32 × 10⁻⁹. LG+R4 took 28.00 s versus 13.53 s in the same kernel comparison. Hardware and workload differ from the adaptive Linux runs.

## Thirty-minute search ceiling

Four prospective runs use eight physical cores each and the same GTR+R4/DTL start and search settings as the fixed-evaluation simulation. The compact prototype and baseline ran in independent allocations with a 1,800-second search ceiling and a nonbinding evaluation cap. The end-to-end runtime includes output and independent final verification. DendroPy calculated unrooted RF against the generating tree on all 10,000 labels.

| Build | Host | End-to-end s | Evaluations | Topology candidates | Accepted moves | Joint log likelihood | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | node-0e153 | 1810.01 | 2,434,028 | 722,450 | 4 | -2,741,771.223835 | 48 |
| Compact prototype | node-09ae2 | 1810.00 | 4,443,870 | 1,397,389 | 6 | -2,738,898.777620 | 34 |
| Compact prototype | node-09ae2 | 1811.72 | 4,443,868 | 1,397,389 | 6 | -2,738,898.777620 | 34 |
| Baseline | node-b4530 | 1809.42 | 2,434,598 | 723,020 | 4 | -2,741,771.223835 | 48 |

The compact runs returned the same rooted Newick and fitted parameters on distinct CPU sets in node-09ae2. Their advantage across the baseline allocations was 2,872.45 joint log-likelihood units, including at least 387.49 sequence units. All four produced verified budget-limited outputs. IQ-TREE 3.1.4 reproduced their sequence scores on the reported fitted trees, branch lengths and coefficients within 2.73e-05, at its print precision.

## Empirical Kew control

Kew release 4 locus 4471 (D2HGDH) has 10,000 single-copy species, 1,416 DNA sites and 1,414 patterns. The paired Shirokane run starts at the published pruned gene tree and runs sequence-only GTR+R4 with fixed root, one topology round, a 2,000,000-evaluation ceiling and a 900-second search-wall ceiling per command.

The previous build reached the 900-second search ceiling after 832,553 evaluations and 120,993 topology proposals. Its end-to-end time was 901.73 seconds. The updated build completed the first topology round in 385.33 seconds, with 1,318,709 evaluations and 259,094 proposals. Peak RSS was 2,858.32 and 2,893.64 MiB. The sequence log likelihood improved from −1,523,548.021808 to −1,523,428.971969, a gain of 119.049838 units. Both commands returned independently verified budget-limited trees. Their work counts and stopping conditions differ.

The unrooted RF distance between the endpoints was 14. Their distances to the published starting topology were 60 and 58. Fixed-topology IQ-TREE reproduced the two sequence likelihoods within 3.05e-05. The published tree provides the starting topology for this single paired allocation.

## Verification

The Release/reference suite completed 111 tests. The sequence and streaming allocation checks also passed together under Release ASan/UBSan. The independent candidate unit test covers multiple site blocks and cut batches, with verification against ordinary whole-tree scoring and a separate allocation retry test.

The combined candidate and allocation regressions passed under GCC on Shirokane, including the large AVX protein case. The sequence Release completed all 560 standing five-method runs, with equivalent scientific records, complete inventories and 1,120 independent RF checks. [Run receipts, commands and data hashes](large-radius4-sequence-20261204.json.gz) [Standing comparison](../five_method_comparison.md)
