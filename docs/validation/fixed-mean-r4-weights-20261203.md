# Evaluation of fixed-mean FreeRate weights during native model fitting

The existing general-search optimizer was retained. Two additional native pruning evaluations improved the final fixed-tree GTR+R4 log likelihood on the 10,000-tip Kew alignment by 120.115690. The first evaluation exposes the four site-pattern likelihoods at the accepted coefficients. The second verifies the proposed weights with the full likelihood engine. Independent IQ-TREE 3.1.4 scoring recovered the new log likelihood.

## Scope

In the prototype the compact fixed-tree GTR+R4 and LG+R4 model fitter profiles weights after its existing full-vector fit and scalar refinement. The conditional weight update runs when a scalar weight coordinate improved the objective by more than 1e−5. It preserves both the sum of weights and the mean rate, so the four absolute rates remain fixed. The log mixture likelihood is concave in the two remaining coordinates. The optimizer considers interior and boundary solutions under the original relative-weight bounds and accepts only an improvement under the complete native scorer. The 502-tip default fixed-radius search uses its existing likelihood backend. Supported larger trees and 502-tip adaptive fitting can use this compact path.

## Empirical fixed-tree results

All six registered inputs use the same starting tree, lengths, coefficients and 4,096-evaluation ceiling. The two 502-tip datasets enable compact fitting at one worker. The 10,000-tip dataset uses eight. The two listed evaluation counts are baseline / updated.

| Input | Model | Original log L | Updated log L | Gain | Evaluations |
| --- | --- | --- | --- | --- | --- |
| Kew10k | GTR+R4 | -1,522,035.054750 | -1,521,914.939060 | +120.115690 | 1,968 / 1,970 |
| Kew10k | LG+R4 | -578,769.140567 | -578,769.140567 | +0.000000 | 448 / 448 |
| Kew | GTR+R4 | -156,011.656337 | -156,011.656337 | +0.000000 | 1,749 / 1,749 |
| OG | GTR+R4 | -151,909.340008 | -151,909.340008 | +0.000000 | 1,227 / 1,227 |
| Kew | LG+R4 | -60,021.520750 | -60,021.520750 | +0.000000 | 321 / 321 |
| OG | LG+R4 | -77,950.554453 | -77,950.554453 | +0.000000 | 360 / 360 |

At the 96-evaluation ceiling each of the six fits returned the original result. For Kew10k DNA, a cap of 1,968 or 1,969 preserved the incumbent with an incomplete update. At 1,970, ordinary scoring accepted the improved parameters. All six IQ-TREE checks used fixed topology, branches and parameters, with zero optimization iterations and output RF zero. The final dated release executable linked its actual core library into the fitting probe. 6/6 released-library reproductions are captured.

Under the original optimizer the 60-step full-vector limit was reached after 1,787 evaluations. One scalar sweep then added 69.881 log units. Whole-model restarts from both fitted starts reached −1,521,912.268848. Appending a separate three-dimensional weight fit added 120.434682 but required 167 extra evaluations. Replacing the three scalar weight searches with a fixed-mean profile instead gave a gain of 98.026427 at 1,923 evaluations. The two-call prototype retains the existing scalar axes.

On four warm eight-worker verification runs the two full prunes and conditional optimizer consumed 0.068–0.138 wall seconds and 0.230–0.254 CPU seconds on the shared Mac. One-, four- and eight-worker runs preserved four different label/order arrangements of the rate categories. A separate ordinary evaluator checked the accepted likelihoods. On 180 deterministic numerical cases, 44 repeated-rate or impossible-site profiles suppressed proposals. The maximum absolute difference from an independent SLSQP solution on the remaining 136 was 2.72 × 10⁻⁹. The suite includes flat, rank-one and ratio-boundary solutions.

## Ordinary inference

Status at 2026-12-03T06:20:39.384651+09:00.

Rows below run the normal CLI. Mac regular cases use one topology round, except the warm restart which permits natural convergence. Fixed-length NNI controls disable branch optimization and use the ordinary evaluator. The Shirokane runs use eight separate physical cores per alphabet, hold topology moves, branch and model fitting available, and allow one round, two million evaluations or 900 wall seconds per executable. Inference output RF compares the returned trees across executables. Positive deltas favor the new fit.

| Host | Input | Alphabet | Search | Termination (original / updated) | Δ sequence log L | Δ objective | RF | Evaluations |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| macOS | Kew502 | dna | default | max-rounds / max-rounds | +0.000000 | +0.000000 | 0 | 117018 / 117018 |
| macOS | OG502 | aa | default | max-rounds / max-wall-seconds | -0.595457 | -7.246651 | 0 | 1087361 / 885046 |
| macOS | Kew502 | aa | default | max-rounds / max-rounds | +0.000000 | +0.000000 | 0 | 99853 / 99853 |
| macOS | OG502 | dna | adaptive | max-rounds / max-rounds | +0.000000 | +0.000000 | 0 | 84913 / 84913 |
| macOS | Kew10k | dna | fixed-length-NNI | max-wall-seconds / max-wall-seconds | +245.730086 | +245.730086 | 0 | 590 / 742 |
| macOS | Kew10k | aa | fixed-length-NNI | 0/2 terminal records, remaining starts or results pending | — | — | — | — |
| macOS | Kew10k | dna | adaptive | 0/2 terminal records, remaining starts or results pending | — | — | — | — |
| macOS | Kew10k | aa | adaptive | 0/2 terminal records, remaining starts or results pending | — | — | — | — |
| macOS | Kew502 | dna | adaptive-previous-endpoint | two-small-unrestricted-spr-rounds / two-small-unrestricted-spr-rounds | +0.000000 | +0.000000 | 0 | 2306137 / 2306137 |
| Shirokane | Kew10k | dna | adaptive | max-rounds / max-rounds | +0.000000 | +0.000000 | 0 | 1074729 / 1074729 |
| Shirokane | Kew10k | aa | adaptive | max-rounds / max-rounds | +0.000000 | +0.000000 | 0 | 955424 / 955424 |

16 endpoint trees have independent IQ-TREE scoring receipts. Earlier CLI launches with a misspelled progress flag exited before inference and were repeated using the documented option. The evidence lists those setup failures separately.

## Dedicated whole-search comparison

Both binaries completed the registered first topology round on each real 10,000-tip alignment. Neither reached its wall or evaluation limit. Each returned identical trees with branch lengths, parameter vectors, search traces, likelihoods and counts. Four independent IQ-TREE fixed evaluations verified the four emitted endpoints. Times below are original / prototype, using one serial pair per alphabet and opposite execution orders across alphabets. The limited replication permits a descriptive time comparison.

| Alphabet | Host | Sites | Patterns | Wall s | CPU s | Wall change | Sequence log L | Accepted moves |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| dna | node-0df84 | 1416 | 1414 | 318.13 / 325.11 | 464.16 / 465.12 | +2.19% | -1,522,516.067854 | 3 |
| aa | node-351b4 | 472 | 472 | 522.45 / 536.02 | 827.29 / 830.96 | +2.60% | -579,452.834249 | 4 |

The 502-tip Kew DNA restart from an independently obtained converged tree and complete coefficients naturally stopped in both binaries after 10 rounds and 2,306,137 evaluations. Both returned log L −154,066.100418 and the same topology. A shared-host wall ceiling interrupted some of the auxiliary Mac controls at different evaluation counts. Those rows measure matched ceilings. The separate dedicated Linux table has matched completed work.

## Would profiling the final tree itself help?

An independent diagnostic carries the actual reported terminal branch lengths, GTR/LG parameters and category weights into a fresh native scorer. It enters the conditional weight optimizer unconditionally and then verifies the recomputed likelihood with the ordinary engine. These gains measure one additional update after the search. The tested optimizer inside inference leaves these endpoints unchanged when their model fits have already finished.

| Alignment / search | Alphabet | Original sequence log L | Post-run gain | Warm wall s |
| --- | --- | --- | --- | --- |
| Kew10k, adaptive SPR | dna | -1,522,516.067854 | +0.0024463 | 0.0984 |
| Kew10k, adaptive SPR | aa | -579,452.834249 | +0.0010504 | 0.8004 |
| Kew502, default SPR | dna | -155,002.395704 | +0.0016694 | 0.0218 |
| Triphyophyllum OG502, default SPR with DTL | aa | -77,937.871943 | +0.0079963 | 0.1093 |
| Kew502, default SPR | aa | -59,165.249906 | +0.0258795 | 0.1659 |
| Triphyophyllum OG502, adaptive SPR with DTL | dna | -151,923.699022 | +0.0090908 | 0.0122 |
| Kew502, naturally converged restart | dna | -154,066.100418 | +0.0000488 | 0.0108 |

The dedicated DNA and protein endpoints and the naturally stopped Kew502 DNA restart have far smaller residual weight gains than the cold fit on a fixed 10,000-tip tree. The general inference method retains its existing fitting rule. The compressed evidence contains the complete experimental patch against commit 858d1beb in the JSON field named actual_tested_patch.patch, along with its validation suite.

## Validation

- release — 100% tests passed, 0 tests failed out of 110.
- sanitizer — 100% tests passed, 0 tests failed out of 86.
- Linux — 100% tests passed, 0 tests failed out of 77.

The standing comparison returned 560 verified rows across 112 alignments and 20 families. There were 0 differences in the recorded scientific fields from the preceding numerical-safeguard build. The verifier recomputed 1,120 RF distances. Its one-worker ceiling is 60 wall seconds and at most 500,000 Aioi evaluations. On the shared Mac the 336 Aioi timings are fresh, with 224 complete GeneRax results from December 2. All failed, missing, partial and timeout counts are zero.

| Method | Completed | Family-mean RF | Family-mean wall s |
| --- | --- | --- | --- |
| GeneRax_DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax_DTL | 112/112 | 0.0981 | 0.3050 |
| aioi_DL | 112/112 | 0.1336 | 0.8148 |
| aioi_DTL | 112/112 | 0.1046 | 0.6973 |
| aioi_DTLX | 112/112 | 0.0866 | 2.1171 |

[Registered protocols, input and source hashes, scorer receipts, numerical oracles and inclusion decisions](fixed-mean-r4-weights-20261203.json.gz)
