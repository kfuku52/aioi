# Refitting FreeRate changes the preferred 10,000-tip LG tree

On independent simulated multicopy family B, three early SPR moves recovered RF 8 and two recovered RF 28. The three-move fit initially scored 492.87 sequence log units below the two-move fit after the same 120 search CPU seconds. Giving each returned tree an IQ-TREE model-only refit, with its full branch vector fixed, **reversed the sequence ranking to +201.95**. Refitting model and branches together on each fixed topology gave +201.92. The two topologies and their respective branch vectors came from independent native fits. The native objective at the time limit understated the better-recovered tree's attainable likelihood here.

| LG+R4 on family B | Two SPR, RF 28 | Three SPR, RF 8 | Three minus two |
|---|---:|---:|---:|
| Native terminal sequence score | −1,283,646.87 | −1,284,139.74 | −492.87 |
| External rates, native weights, fixed branches | −1,281,391.57 | −1,281,189.58 | +202.00 |
| External rates and weights, fixed branches | −1,281,517.87 | −1,281,315.92 | +201.95 |
| IQ-TREE model and individual branch refit | −1,281,357.09 | −1,281,155.17 | +201.92 |

Both native fits used the same DTL duplication/transfer/loss propensities (0.4, 0.001, 0.2). The independently verified native reconciliation component favored the three-move tree by 14.35. Holding those terms fixed gives a conditional joint difference of −478.51 initially and +216.31 after refitting the sequence model on fixed branches. The IQ-TREE figures are sequence-only. Its additional optimization time falls outside the native 120-second budget. For the individual-branch plus model refits IQ-TREE used 188.49 CPU seconds on the two-move tree and 186.16 on the three-move tree. Each retained the supplied unrooted splits. This experiment compares returned states conditional on their topology. Full default searches have a different stopping rule.

## Which parameters account for the fixed-branch gain?

All six model-only IQ-TREE fits completed. We independently scored every recombination of native and refitted parameter blocks using both engines, while retaining the exact native branch vector. We sorted categories by rate, paired each set of four weights with the corresponding ranks, normalized weights, and normalized mean substitution rate to one. The table gives each block's average marginal gain over all orders of substitution. The columns add to the gain apart from rounding.

| Native fit | Model | Total sequence gain | Frequencies | Exchanges | Category rates | Category weights |
|---|---|---:|---:|---:|---:|---:|
| Kew 4757, 120 CPU s | GTR+R4 | +4,094.74 | +687.11 | +530.56 | +2,827.56 | +49.51 |
| Multicopy A, 120 CPU s | GTR+R4 | +1,254.43 | +61.02 | +445.83 | +677.00 | +70.58 |
| Multicopy B, 600 CPU s | GTR+R4 | +6.82 | −0.08 | +1.38 | +4.62 | +0.90 |
| Kew TL17, 120 CPU s | LG+R4 | +590.36 | — | — | +607.27 | −16.90 |
| Multicopy B, three SPR, 120 CPU s | LG+R4 | +2,823.82 | — | — | +3,081.65 | −257.83 |
| Multicopy B, two SPR, 120 CPU s | LG+R4 | +2,129.00 | — | — | +2,470.87 | −341.87 |

With the native LG weights retained, replacing rates gained 2,950.17 on the three-move tree and 2,255.30 on the two-move tree. Both mixed states exceeded the externally returned model on the same branches. On TL17 the complete external model instead exceeded the rates-only combination by 38.78. Consequently the two B endpoints support a rates-only proposal as a candidate, while TL17 supports retaining the ability to adjust weights. Testing a native rate update under a charged search budget is a separate comparison.

There were 60 model combinations (3 × 16 GTR and 3 × 4 LG), 120 successful fixed-state engine replays, and a maximum cross-engine absolute log-score difference below 0.000050. We also optimized a single common multiplier of all branch lengths on 24 selected combinations, with 96 successful additional replays. A 32-pattern start plus 6–8 full traversals ranked all four combinations in the same order as the 41–57-traversal reference in all six cases. The largest residual short-search score gap was 2.25 on TL17. Both scale searches ranked the native TL17 model below the weights-only replacement, reversing their fixed-scale order. The two B-graft rankings persisted under both searches. There were zero missing, failed or timed-out rows in this six-case crossover and its 24 scale profiles.

The separate original branch/model/both refit panel enrolled 18 cells. The archived snapshot includes five successful results, four input errors, two wall timeouts and seven outstanding cells. The six successful model-only executions above used the separately recorded corrected settings. [Scores, endpoint reconstructions, full/short scale profiles, process costs and source inventories](model-refit-crossover.json.gz) · [Original two- versus three-move experiment](independent-multicopy.md#two-or-three-early-spr-moves-on-independent-family-b)

## Five native evaluations after the topology search

A native rate-only update on the original two B trees also reversed their ranking, starting from each tree's own native rates and weights. It used one full-data derivative evaluation and four scored trials. On the three-move tree it gained 2,261.85 sequence log units in 5.14 kernel CPU seconds, compared with 557.70 in 5.06 seconds on the two-move tree. Independent fixed-DTL evaluations returned joint scores of −1,307,789.19 and −1,309,014.82 respectively, a **+1,225.63** advantage for the three-move tree. The ordinary five-evaluation coordinate fit gained 13.28 and 29.94 and retained the original ranking. Total CPU including probe setup and verification was 10.24 and 10.12 seconds for the rate-only fits. Peak RSS was 5.30 and 5.28 GiB.

| Returned tree | Rate-only Δ sequence log L | Stock coordinate Δ | Rate-only kernel CPU s |
|---|---:|---:|---:|
| Multicopy B LG, three moves | +2,261.85 | +13.28 | 5.14 |
| Multicopy B LG, two moves | +557.70 | +29.94 | 5.06 |
| Kew 4757 GTR | +2,336.86 | +0.28 | 0.52 |
| Kew TL17 LG | +493.06 | +3.01 | 2.81 |
| Multicopy B GTR, 600-second incumbent | 0.00 | +0.01 | 0.82 |
| Multicopy A GTR, 120-second incumbent | 0.00 | +0.22 | 0.83 |

The full five-evaluation group comprises 18/18 successful fits (six starting states, three policies). The third policy uses the same first rate step and can switch to a joint direction at higher budgets. Every returned sequence model was checked using native and IQ-TREE fixed-parameter evaluation. On the two B LG trees, ten native fixed-DTL evaluations directly verified the model/weight crossover and the rate-only result with zero topology candidates. The original reporting harness misread the mode string `none` as a move. The corrected audit retained every process's outputs and verified the actual move and candidate counts. The 10- and 20-evaluation groups are separate from this initial readout. These five evaluations were extra work after the original inference. A run that withholds part of the original CPU or evaluation ceiling is needed to measure the corresponding budget tradeoff. [Native optimizer, fixed joint replays, timing and audit](post-graft-rates.json.gz)

## Where a second rate update pays off

All 54 separately budgeted native refits completed on six 10,000-tip starting states. The table reports improvements in sequence log likelihood relative to each state's own input model and branch lengths. Each arm had the same evaluation ceiling within a column group. Evaluations can differ in cost and some policies stopped early.

| Starting state | Rates, cap 10 | Rates, cap 20 | Rates then joint, cap 20 | Stock, cap 20 | Rates-only evaluations used at cap 20 |
|---|---:|---:|---:|---:|---:|
| Multicopy B LG, three moves | +2,520.92 | +2,520.92 | +2,777.84 | +659.92 | 15 |
| Multicopy B LG, two moves | +1,873.95 | +1,873.95 | +1,472.31 | +1,165.52 | 15 |
| Kew 4757 GTR | +2,649.23 | +2,649.23 | +2,464.97 | +11.21 | 15 |
| Kew TL17 LG | +529.18 | +540.42 | +518.22 | +437.91 | 20 |
| Multicopy B GTR, 600 s | +0.00 | +0.00 | +5.07 | +0.57 | 5 |
| Multicopy A GTR, 120 s | +0.00 | +0.00 | +709.37 | +1.24 | 5 |

On B LG, the rates-only three-move tree remained ahead in directly verified joint log likelihood by 168.46 at cap 10 and by the same amount at cap 20. The margin at cap 5 was 1,225.63. Between caps 5 and 10 the two-move tree recovered more, and neither improved further at cap 20. The 10-evaluation rate-only kernels used 10.34 and 10.29 CPU seconds. On multicopy A GTR, rates alone stopped after five evaluations with zero gain. Following the first rate step with joint rate and weight proposals gained 709.37 at cap 20. The different endpoint responses support testing the choice within the ordinary inference budget.

All 54 fits had independent aioi and IQ-TREE fixed-state scores, including 39 fresh pairs and 15 exact-state replay reuses. Fourteen fixed-DTL evaluations validated the B crossover and the rates-only joint scores at all three caps. These measurements add model-fitting work to previously emitted trees. [Complete 54 fits, kernel and whole-process resources, joint scores and verified replays](post-graft-rates.json.gz)
