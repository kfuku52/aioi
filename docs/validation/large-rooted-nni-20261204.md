# Rooted NNI reconciliation scoring and other candidate-search experiments

The NNI scorer reuses the inside rows and transposed outside calculation already used in the large SPR scorer. Each worker holds a private solver for its part of the original rooted tree. It evaluates both exchanges at each internal edge in the original proposal order. Candidate scores within 10⁻⁶ of the incumbent or higher are verified with ordinary reconciliation before acceptance. The active path has positive undated transfer, eta zero, 4,096–10,000 FreeRate tips, at least 256 species and at least four requested workers. A full NNI neighborhood must fit in the evaluation budget.

## Fixed candidate scores

The actual reused scorer was linked to the released core library and replayed all 19,996 rooted NNI candidates from each saved 10,000-copy endpoint. Sequence and candidate order matched exactly. The largest DTL discrepancy was 2.19 × 10⁻¹¹ on GTR+R4 and 1.82 × 10⁻¹¹ on LG+R4. The largest joint discrepancy across both alphabets was 4.66 × 10⁻¹⁰. Twelve selected candidates were checked from fresh scorers. The direct replay held the fitted model, root and branches fixed.

## Shirokane NNI pilot

The simulation includes 10,000 gene copies from 1,000 species, with 768 DNA or 256 amino-acid columns. Each pair runs both builds on the same eight physical cores and uses the same evaluation ceiling and a 900-second wall limit. The first two calibration pairs reached their evaluation limit before the NNI pass. The revised ceilings allowed all 19,996 NNI scores in four matched comparisons. All four returned identical accepted histories, tree and branch lengths, model, evaluation counts and likelihood components.

| Model | Host | Evaluations | Wall s, before / prototype | CPU s, before / prototype |
| --- | --- | ---: | ---: | ---: |
| GTR+R4 | node-b4530 | 654,000 | 210.52 / 154.89 | 446.49 / 414.96 |
| GTR+R4 | node-0e153 | 654,000 | 186.53 / 153.40 | 450.04 / 417.17 |
| LG+R4 | node-e1ac5 | 660,000 | 293.46 / 254.17 | 697.68 / 663.93 |
| LG+R4 | node-0e153 | 660,000 | 302.60 / 264.87 | 724.84 / 687.31 |

## Shared production scorer

The final transposed implementation uses the existing SPR workspace for subtree rows, recipient means and native transpose factors. Both builds use the compact DNA sequence scorer and the preceding protein sequence scorer. Each pair consumed its complete evaluation budget and scored all 19,996 NNIs, with exactly matching accepted traces, fitted trees, branch lengths, parameters and scores. Each endpoint passed the independent dense DTL check.

| Model | Host | Evaluations | Wall s, before / after | CPU s, before / after | Peak MiB, before / after | New NNI DTL scorer wall s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | node-bc30b | 654,000 | 187.94 / 166.03 | 451.63 / 412.97 | 1782.93 / 1797.00 | 1.34 |
| GTR+R4 | node-e1ac5 | 654,000 | 191.14 / 180.08 | 443.12 / 417.70 | 1783.05 / 1797.03 | 1.33 |
| LG+R4 | node-0e153 | 660,000 | 302.38 / 266.08 | 726.00 / 689.06 | 2566.72 / 2568.68 | 1.32 |
| LG+R4 | node-e1ac5 | 660,000 | 295.88 / 278.53 | 693.79 / 666.05 | 2560.20 / 2560.40 | 1.31 |

## Directional cache across shortlisted trees

Each radius-four DNA pair evaluates 1,050,000 trials on eight physical cores. Both runs in each pair score 158,443 candidate roots and return identical fitted trees and scores. The prototype retains the direction cache across consecutive rooted candidates and checks mapped subtree identity before reusing an entry. The directional hit count increased by six while evictions increased. The full process has mixed wall differences and its root-scoring phase takes longer in both pairs. Scoped caching therefore remains the better-performing policy in this comparison.

| Host | Wall s, before / prototype | Root-scoring s, before / prototype | Directional hits, before / prototype |
| --- | ---: | ---: | ---: |
| node-bc30b | 735.85 / 730.29 | 90.55 / 91.77 | 149,795 / 149,801 |
| node-e1ac5 | 717.56 / 735.79 | 89.93 / 91.24 | 149,795 / 149,801 |

## Conditional FreeRate weights

At fixed topology and branches, the weight profile adds 32.772766 sequence log-likelihood units on the simulated GTR+R4 alignment in two additional pruning evaluations. LG+R4, with the same topology and its protein alignment, returns the same coefficients and score at 610 evaluations. The previously registered 10,000-tip Kew GTR+R4 gain of 120.115690 was reproduced. Independent whole-tree scoring agreed to 4.66 × 10⁻¹⁰ on the two simulated inputs. The first CLI attempt exited before fitting because an SPR stopping option requires adaptive staging. The corrected CLI attempt retains ordinary branch and model fitting and permits one topology round.


The corrected CLI pairs completed their registered first topology round. GTR+R4 returned joint log likelihood −2,741,912.426708642 after 1,158,968 evaluations in both builds. LG+R4 returned −1,311,163.8708864218 at 1,053,562 evaluations in both builds. Both pairs matched in accepted moves, fitted tree and model. They provide little evidence for a gain from adding the conditional update to ordinary inference.

## Checks and receipts

The combined Release build passed 111 reference-enabled checks. The focused transpose test passed under Release ASan/UBSan and GCC on Shirokane. All 560 standing five-method fits completed, with matching scientific fields and 1,120 independent RF checks. [Run receipts and scorer differences](large-rooted-nni-20261204.json.gz) [Standing comparison](../five_method_comparison.md)
