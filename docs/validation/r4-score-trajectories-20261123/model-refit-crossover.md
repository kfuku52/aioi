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

## Reserving part of the ordinary inference budget

On multicopy family B (10,000 protein sequences, 1,000 species, LG+R4 and DTL), setting aside the last ten seconds of a 120-search-CPU-second allowance for a rate update improved the returned joint log likelihood by **1,559.57**. This is the first of eleven registered four-arm comparisons. All four processes used one worker and the same experimental three-early-SPR search. All accepted three SPR moves, returned RF 8 to the generating tree and had the same reconciliation score. Native and IQ-TREE fixed-state evaluations independently checked the returned sequence scores. The native final verification also checked each joint score.

| Use of the final allowance | Returned joint log L | Search CPU s | Whole-process CPU s | Wall s | Peak GiB |
|---|---:|---:|---:|---:|---:|
| Continue ordinary search | −1,309,358.14 | 120.75 | 151.33 | 519.45 | 3.66 |
| Stop after the shortened search | −1,310,052.47 | 110.52 | 141.04 | 479.76 | 2.10 |
| Up to five coordinate evaluations | −1,310,052.47 | 114.30 | 146.10 | 566.57 | 2.10 |
| Up to five category-rate evaluations | −1,307,798.58 | 115.80 | 147.20 | 487.91 | 3.68 |

Stopping early alone cost 694.32 joint log units. The rate step improved its own incumbent by 2,253.89 units in 5.34 search CPU seconds and five charged evaluations. The ordinary arm first changed topology at 4.69 CPU seconds and the rate arm at 5.28. Both passed the historical 120-second baseline score before the final update. A CPU ceiling permits different evaluation totals and model states at the cutoff. Wall times reflect shared-machine load.

These four fits all emitted verified budget-exhausted results. The other 40 registered executions are outside this first-group snapshot. The frozen CLI passed 107/107 CTests and returned verified scientific output in 18/18 small budget and option controls. An earlier build omitted the reserve when sequence seeding was enabled; its ten original records are included. The first standing-suite attempt for the corrected experimental CLI encountered a busy cache writer before any rows ran. Its five-method results are pending. The production DNA-cache validation has its own completed five-method comparison.

## Choosing when to refine FreeRate weights

At fixed effective rates, adjusting four category weights while preserving their sum and weighted mean lets the optimizer reuse the category likelihoods. We tested profiling the weights at the starting model and at candidate rates, retaining one charged full-tree evaluation to verify the best profiled proposal. The six starting states include two protein estimates from the same simulated family B. These tests use additional evaluations on saved branches.

| Starting state | Rates only, gain at cap 5 | Rates with weight profiling, gain at cap 5 | Extra log L | Kernel CPU s, rates → profiled |
|---|---:|---:|---:|---:|
| B LG, three early moves | +2,261.85 | +2,263.33 | +1.49 | 5.51 → 5.37 |
| B LG, two early moves | +557.70 | +559.18 | +1.47 | 5.69 → 5.90 |
| Kew 4757 GTR | +2,336.86 | +2,351.74 | +14.88 | 0.58 → 0.56 |
| Kew TL17 LG | +493.06 | +499.98 | +6.93 | 2.86 → 2.84 |
| B GTR, 600-second incumbent | 0.00 | 0.00 | 0.00 | 0.84 → 0.72 |
| A GTR, 120-second incumbent | 0.00 | +10.09 | +10.09 | 0.90 → 0.86 |

Profiling improved five of six states at cap 5. It lost to ordinary rate steps on three of six at cap 2 and four of six at cap 10. At cap 2 on Kew 4757 it gained 71.67 versus 2,291.75 for rates only. At cap 10 on the two-move B tree it gained 704.89 versus 1,873.95. Reserving one traversal to confirm weights can displace a productive rate proposal. A final full five-slot batch and a fallback after rates stall are under separate evaluation.

All 54 fixed-branch fits (three arms × three ceilings × six states) finished and passed independent native and IQ-TREE scoring, comprising 25 fresh score pairs and 29 exact verified reuses. The maximum absolute IQ-TREE difference from the native fit was 0.000046 after rounding up. Of 18 boundary controls, 15 matched on the first invocation. The three exact-zero controls matched the independent native scores when the same invariant class was expressed explicitly to IQ-TREE. [Registered methods, original discrepancies, source patches, whole-process resources, search traces and replay inventories](reserved-graft-r4.json.gz)

## Optimizing branches and the model on each returned topology

IQ-TREE rescored six ordinary 10,000-tip endpoints using the same substitution family and four FreeRate categories. The gains below are sequence log likelihood over the starting native state. All three refits held the unrooted topology fixed. Branches alone retained the native model, model alone retained the native branch vector, and the combined fit allowed both to vary.

| Starting state | Individual branches alone | Model alone | Branches and model together |
|---|---:|---:|---:|
| B LG, three early moves | +2.41 | +2,823.82 | +2,984.58 |
| B LG, two early moves | +33.77 | +2,129.00 | +2,289.78 |
| Kew 4757 GTR | +58.40 | +4,094.73 | Wall timeout |
| Kew TL17 LG | +87.42 | +590.36 | Wall timeout |
| B GTR, 600-second incumbent | +0.44 | +6.81 | +70.31 |
| A GTR, 120-second incumbent | +763.37 | +1,254.42 | +1,957.10 |

On B GTR, the combined refit gained 70.31 despite separate gains of only 0.44 and 6.81. On A GTR, branches alone gained 763.37, while on both B protein trees the model accounted for most of the recovered sequence likelihood. These gains come from extra computation on previously returned states.

The original 18 runs produced ten verified fits, six model-only option errors and two 1,800-second wall timeouts. All six model-only reruns using fixed branches and the 1-BFGS optimizer succeeded, for 16 verified states across 24 executed processes. All 16 preserved every input split and passed fixed-state replay with both engines. The two combined timeouts spent 515.96 CPU seconds on Kew 4757 and 634.28 on TL17. Neither wrote a resumable model checkpoint. Separate fresh runs were enrolled with a 7,200-second wall ceiling. [Terminal results, original failures, commands, input and output inventories, resource use and full replays](iq-terminal-continuous-refits.json.gz)

## Two versus three early moves with a reserved update

Both early-SPR settings on multicopy family B benefited from spending up to five evaluations of the original 120-search-CPU-second allowance on FreeRate rates. Across the eight ordinary LG+R4/DTL fits, the two-move topology had RF 28 and the three-move topology RF 8. Each group used one worker. The final model update kept the incumbent topology and branch lengths.

| Early SPR moves | Joint log L, continue ordinary search | Joint log L, reserved rate step | Gain over continuation | Search CPU s, continue → refit | Whole CPU s, continue → refit | Peak GiB, continue → refit |
|---|---:|---:|---:|---:|---:|---:|
| Two | −1,309,572.52 | −1,308,006.97 | +1,565.56 | 120.35 → 115.45 | 150.53 → 145.66 | 2.14 → 4.15 |
| Three | −1,309,358.14 | −1,307,798.58 | +1,559.57 | 120.75 → 115.80 | 151.33 → 147.20 | 3.66 → 3.68 |

In the two-move group, the unspent reservation cost 700.55 joint units relative to continuation. Spending it on coordinate fitting still cost 687.32. The rate step improved its own incumbent by 2,264.67. The two- and three-move rate arms reached the score of their respective continuation controls by 115.45 and 115.80 CPU seconds. The first accepted topology change occurred at 4.91 and 5.28 seconds, respectively. Both groups passed independent sequence replays and native final DTL verification. These are eight budget-limited fits among 44 registered, on the same family. Three moves finished 214.38 units ahead with ordinary continuation and 208.39 ahead with the reserved rate update. The original independent 120-second runs earlier in this report had a different ordering before refitting. Their terminal branch vectors and model fits depend on how much work the timer admits.

## Choosing the second five-evaluation step

After five rate-only evaluations on a saved state, we tested either trying rates again or moving rates and weights together. A third rule repeated a productive rate step and switched to a joint direction when the first step was flat. A fourth used that rule and also profiled conditional weights in the final batch. The table gives sequence log-likelihood gains over each native starting state at a common ceiling of ten evaluations.

| Starting state | Repeat rates until flat | Always switch to joint | Switch to joint only on flat rates | Also profile weights in last batch |
|---|---:|---:|---:|---:|
| Kew 4757 GTR | 2,649.23 | 2,384.73 | 2,649.23 | 2,673.36 |
| Kew LG | 297.34 | 259.33 | 297.34 | 302.25 |
| B LG, three early moves | 2,520.92 | 2,488.41 | 2,520.92 | 2,522.41 |
| B LG, two early moves | 1,873.95 | 883.73 | 1,873.95 | 1,875.41 |
| A LG | 1,330.33 | 1,126.27 | 1,330.33 | 1,331.53 |
| Kew TL17 LG | 529.18 | 503.80 | 529.18 | 536.64 |
| A GTR, 120-second incumbent | 0.00 | 516.22 | 516.22 | 303.50 |
| B GTR | 0.00 | 584.44 | 584.44 | 321.46 |
| B GTR, 600-second incumbent | 0.00 | 4.77 | 4.77 | 4.77 |
| Kew TL17 GTR | 0.00 | 0.00 | 0.00 | 0.00 |

On all six states with an improving first rate step, continuing in the rate direction beat an immediate switch to the joint direction. For the four flat first steps, the joint direction recovered likelihood on three. Profiling weights in the second batch yielded another 1.20–24.12 units on the six productive starts, but displaced better joint proposals on two flat starts. The rates-only arm stopped after five actual evaluations if flat. This is a common cap, with realized per-step and whole-process times in the inventory. All 40 fits passed independent native and IQ-TREE checks, including 30 fresh score pairs and ten verified exact reuses; the largest absolute IQ-TREE difference was below 0.000048. Four starting states extend the preceding six-state panel. Multiple states share a family or locus. The separate 15-evaluation groups remain outside this snapshot. [All eight ordinary fits, per-step work, model-only controls, time to historical and within-group targets, and replay outputs](terminal-rates-two-topologies.json.gz)

## When the next FreeRate direction changes

The 15-evaluation extension completed all 40 fits, bringing the original fixed-tree panel to 80/80. On the A GTR 120-second and B GTR states, the first five rate trials were flat. Continuing in the joint rate-and-weight direction in both following batches gained 703.77 and 1,000.95 sequence log units. Switching back to rates after the first joint improvement gained 516.22 and 584.44. On the B LG three-move state, the joint policy trailed repeated rates at ten evaluations but led at fifteen, 2,638.15 versus 2,520.92. The B LG two-move state still favored repeated rates at fifteen, 1,873.95 versus 1,193.79. The empirical TL17 GTR state gained less than 0.01 under every policy.

Six prospectively selected additional starting states supplied a separate 24-fit comparison at ten evaluations. Two had an improving first rate step yet benefited more from switching to a joint direction. On the production B LG endpoint the first five evaluations gained 538.09. The second five gained 47.06 from rates alone, 50.98 with conditional weight refinement, and 244.29 from the joint direction. On empirical Kew 4471 LG the corresponding second-batch gains were 0.00, 4.86 and 7.82. Kew 4757 GTR at an earlier branch-sweep endpoint favored a further rate step, 403.34 versus 61.55 for a joint step. On the displaced-clade GTR state, rates stalled. The unprofiled joint step recovered 157.20 and the profiled joint step recovered 134.59. The skew LG and balanced GTR controls are included in the archive. An earlier gain in rates alone was insufficient to select the better direction on the next batch across all states.

Each method used its own measured number of evaluations under the common cap. The 40 extended fits used 17 fresh native/IQ-TREE replay pairs and 23 verified exact reuses. The 24 additional fits used 16 fresh pairs and eight reuses. All 64 passed both likelihood checks with absolute IQ-TREE differences below 0.000050. Several starting states share a family. The new panel's remaining 40 registered cells are outside this snapshot. [Gains, directions, actual CPU and evaluation counts, model parameters and independent replays](terminal-direction-confirmation.json.gz)

## Reserving time with the adopted topology schedule

On multicopy B LG+R4/DTL, a terminal FreeRate update improved the state at the moment of handoff but finished below ordinary continuation when the prototype used the topology and branch schedule of 831dae40. The four arms used one experimental executable, the same 10,000 tips and 1,000 species, one worker and a 120-second search CPU ceiling. They each accepted the same unrooted topology at RF 66 to truth and had the same DTL log likelihood of −25,937.75. Independent aioi and IQ-TREE fixed-state evaluations verified the sequence term in every arm.

| Allocation of the 120-second ceiling | Joint log L | Actual search CPU s | Whole CPU s | Peak GiB |
|---|---:|---:|---:|---:|
| Ordinary continuation | −1,309,269.81 | 120.27 | 144.54 | 2.10 |
| Withhold 15 s, skip refit | −1,311,500.87 | 105.26 | 128.01 | 1.93 |
| Withhold 15 s, five rate evaluations | −1,310,558.57 | 110.81 | 133.51 | 2.39 |
| Withhold 15 s, up to ten adaptive evaluations | −1,309,818.70 | 115.80 | 138.53 | 2.10 |

Each of the three reserved arms began its terminal phase at −1,311,500.87. The two-step fit recovered 1,682.17 units, used ten evaluations, and stopped 4.20 CPU seconds short of the ceiling. Ordinary continuation gained 2,231.06 over the same handoff score and finished 548.89 higher. Its late progress records were in sequence-model optimization after the accepted SPR move. The two- and three-early-SPR schedules above responded differently to a ten-second reservation. The default-topology experiment uses a fifteen-second reservation and a different handoff point. This is the first complete group of four in a 40-run protocol, with one observation per arm. [Full scores, paired RF distances, timing, late phases, controls and replays](default-topology-tail-b.json.gz)

## Choosing the length of a FreeRate update on a fixed tree

At a ceiling of ten likelihood evaluations, interpolating the second step matched or exceeded the best of three preset step schedules on all 12 registered 10,000-tip states. Ten improved and two tied within 0.000001 log units. Each interpolation fit used all ten evaluations. Its first batch adjusted rates. In the second, full likelihoods at the midpoint and the directional derivative at the current model selected trial lengths for a rates-only and a joint rates-and-weights update. Only a measured full likelihood could replace the incumbent. The three controls repeated rates or switched to one of two preset schedules after the initial batch.

| Starting state | Best preset gain, cap 10 | Interpolated second step | Interpolation from first step |
|---|---:|---:|---:|
| Production B, LG | 782.38 | 782.38 | 825.92 |
| B after three early SPR groups, LG | 2,520.92 | 2,649.47 | 2,913.89 |
| B after two early SPR groups, LG | 1,873.95 | 1,876.24 | 1,267.53 |
| B, GTR | 584.44 | 885.27 | 1,763.82 |
| Kew 4757, GTR | 2,649.23 | 2,741.01 | 2,672.41 |
| Kew TL17, GTR | 0.00 | 0.00 | 0.00 |

At a ceiling of 15, interpolation after the initial rate batch beat the best preset on eight states, tied on two and lost on two. On A protein its gain was 1,797.12 compared with 2,264.90 for repeated rates. Across the 12 states the second-step interpolation consumed 120 evaluations and 63.96 fitting CPU seconds at the ten-trial cap. The repeated-rates control used 95 and 59.29, and the joint control used 120 and 63.94. These measurements apply to fixed trees and branch lengths. Several states come from the same family. All 135 fits, including 15 boundary and cap controls, passed native and IQ-TREE checks. Of the 135 score pairs, 84 were fresh and 51 reused verified identical inputs and outputs. [All twelve states, both caps, actual work, sources and independent replays](terminal-step-interpolation.json.gz)

## Terminal interpolation in full 120-second searches

At the same 120-search-CPU-second ceiling, all three schedules reserving time for ten FreeRate trials finished below uninterrupted search on multicopy B protein and empirical Kew 4757 DNA. The best fixed-tree ten-evaluation result above used interpolation after five rate-only trials. In ordinary search that method gained 1,683.20 on its handoff state on B and 2,739.25 on Kew, but finished 562.97 and 663.02 below uninterrupted search. B used LG+R4/DTL and all-edge rooting. Kew used sequence-only GTR+R4 and fixed rooting. Each arm ran once on one worker.

| Method | B joint | B RF to truth | B search CPU s | Kew sequence | Kew search CPU s |
|---|---:|---:|---:|---:|---:|
| Uninterrupted search | −1,309,261.15 | 66 | 120.75 | −753,858.78 | 120.06 |
| Two adaptive rate steps | −1,309,818.70 | 66 | 115.48 | −754,590.69 | 106.19 |
| Interpolate second step | −1,309,824.12 | 66 | 116.81 | −754,521.80 | 106.08 |
| Interpolate both steps | −1,320,198.48 | 120 | 116.86 | −754,592.08 | 106.17 |

On B, the first three arms reached the historical 899a80c8 endpoint at 101.49, 99.46 and 103.09 search CPU seconds. The fourth arm handed off before accepting an SPR and remained 185.69 below that target. Topology selection preceded its terminal interpolation, so this one timed observation cannot attribute its lost SPR to the interpolation rule. The imposed reservation was 15 seconds. On Kew every arm held the same topology, and all three short fits returned with about 14 seconds of the original allowance unused. All eight final states passed independent sequence rescoring and native final verification. These are the first eight of 36 registered full inferences. [Measured crossings, all pairwise RF distances, RAM, wall time and terminal states](terminal-interpolation-ordinary.json.gz)

## FreeRate updates during the ordinary model fit

Eight complete 10,000-tip searches on simulated multicopy B (LG+R4/DTL) and empirical Kew 4757 (GTR+R4, sequence only) tried a rate update after the two initial rate-spread evaluations. Each run used one worker and a 120-search-CPU-second limit. The remaining budget continued the usual model fit. All eight fixed states reproduced their sequence scores in aioi and IQ-TREE.

| Rate update | B joint gain vs off | B gain inside update | Kew sequence gain vs off | Kew gain inside update |
|---|---:|---:|---:|---:|
| Fixed grid, 5 evaluations | +11,431.05 | +941.95 | +559.14 | +2,328.50 |
| Interpolated, 5 evaluations | +11,452.55 | +963.75 | +73.20 | +2,475.26 |
| Interpolated, 10 evaluations | +12,551.48 | +2,067.63 | +529.86 | +2,664.47 |

All B trees had RF 66 to truth. B's first accepted SPR arrived at 119.57 CPU seconds with the update disabled and at 103.53–105.11 seconds with it enabled. This divergence occurred **before the model update ran**. The two “gain inside update” columns measure the change from entry to exit of the update itself. Kew retained the supplied topology in every arm. The original suite schedules 44 runs. A separate panel fixes the evaluation count around the actual model entry point to control for work accomplished before the CPU cutoff. [Eight fit inventories, original targets, model-step traces and independent checks](postgrid-first-groups.json.gz)

## Transferring a fitted FreeRate mixture between gene families

Each of five recipients was evaluated in DNA and protein on both its submitted tree and its fitted endpoint tree, covering 120 fixed states. A donor was another family of the same alphabet. The same-source assignment paired simulations with simulations or plant loci with plant loci. The other-source assignment crossed those groups. The donor choice and complete or midpoint mixture were fixed before evaluation. Frequencies, exchangeabilities, tree and lengths came from the recipient. Both evaluators agreed on every cell.

| Proposal | Improved on submitted branches, /10 | Median change | Improved on fitted branches, /10 | Median change |
|---|---:|---:|---:|---:|
| Entire same-source mixture | 7 | +1,333.9 | 6 | +278.2 |
| Midpoint with same-source mixture | 7 | +1,441.3 | 5 | +59.5 |
| Entire other-source mixture | 2 | −2,760.9 | 1 | −3,489.0 |
| Midpoint with other-source mixture | 3 | −1,825.5 | 3 | −1,630.9 |
| Recipient's own short fit on its endpoint branches | 7 | +257.7 | 9 | +581.5 |

On fitted branches the entire same-source donor could gain 29,345.7 sequence units or lose 21,710.6. Both extremes are included in the table's denominator. The short recipient fit tied once on the fitted branches. The submissions use the same fitted recipient Q, and a previously trained donor has its own fitting cost. Whole-search warm-start trials and sampled candidate screening have separate resource measurements. [All 120 cells, donor and recipient identities, full models and native/IQ-TREE score inventories](freerate-donor-transfer.json.gz)

## Fitting FreeRate weights in the final five evaluations of ordinary search

The single-worker prototype proposed a rate change, profiled the four weights at fixed mean rate, and verified its selected model with the full likelihood. The cost limit for the terminal update was five evaluations in both arms. The six searches capped at 120 search CPU seconds all returned higher objectives with profiling than with rates alone. The three fixed-evaluation pairs isolate the effect of the model update at identical total work. Each row below is one pair. For empirical data RF is relative to the supplied tree.

| Input | Early SPR groups | Budget | Objective change vs rates only | Change vs continuing search | RF, both reserved arms |
|---|---:|---|---:|---:|---:|
| B LG+R4/DTL | 3 | 120 CPU s | +0.62 | +1,560.19 | 8 |
| B LG+R4/DTL | 2 | 120 CPU s | +2.34 | +1,557.63 | 28 |
| Kew 4757 GTR+R4 | 2 | 120 CPU s | +12.91 | −423.79 | 8 |
| TL17 LG+R4 | 2 | 120 CPU s | +29.57 | +460.80 | 0 |
| A GTR+R4/DTL | 2 | 120 CPU s | +7.04 | +1,993.33 | 48 |
| B GTR+R4/DTL | 3 | 120 CPU s | +17.90 | +2,145.85 | 8 |
| B LG+R4/DTL | 3 | 160,000 evaluations | +1.46 | +2,503.45 | 8 |
| Kew 4757 GTR+R4 | 2 | 100,000 evaluations | +6.82 | +697.20 | 8 |
| A GTR+R4/DTL | 2 | 180,000 evaluations | +6.38 | +6,277.69 | 48 |
| Kew 4757 GTR+R4 | 2 | 15 CPU s | −5.80 | +687.33 | 8 |

All 33 budget-limited endpoints passed native and IQ-TREE fixed-state checks. The other three of 36 registered processes requested four threads on a single-worker prototype and returned unsupported. All 18 separate boundary controls returned verified native outputs. The size and direction of the 120-second differences also depend on work the primary search completed before its timer fired. [Per-process scores, models, time to baseline, resource use, controls, source changes and replay evidence](reserved-profiled-ordinary.json.gz)

The two longer IQ-TREE fixed-topology refits on the saved Kew 4757 GTR+R4 and TL17 LG+R4 trees both reached their 7,200-second wall ceilings on the shared host. They used 1,849.54 and 1,450.33 process CPU seconds respectively. Neither produced a final tree/model pair or a resumable checkpoint. The recorded durations are censored observations of joint model and individual branch fitting. The separately measured model-only and branch-only scores remain available above. [Both extended fit receipts and output inventories](iq-fixed-long-timeouts.json.gz)

## Retaining a productive FreeRate search direction

On eight held-out 10,000-tip states we compared four rules for a second or third batch of five likelihood evaluations. At a ceiling of 15, continuing a productive direction and profiling weights only on a final rate batch improved the displaced-clade GTR fit by 164.79, versus 157.76 under the earlier adaptive rule. On independent C protein the gains were 697.69 versus 674.47. On C DNA they were 1,419.60 versus 1,665.43. Always switching to a joint rate/weight direction reached 914.46 on B protein, compared with 589.07 under either adaptive rule. Each score is relative to its own fixed native state. Two independent engines verified all 64 fits (eight states, two ceilings and four rules). The archive includes the 56 fits first available and the eight completed when the historical C DNA input became available. [Models, direction histories, timing, initial states and likelihood checks](retained-r4-complete.json.gz)

## FreeRate update after the spread screen at exactly 478,946 evaluations

On 10,000-tip B LG+R4/DTL, each arm returned the same branch lengths and topology (identical Newick hash, RF 66). Each active arm entered the model step at evaluation 478,932 and joint score −1,311,512.64. Taking two five-evaluation interpolated steps lifted the final joint score by 2,060.98 over ordinary fitting at the same total evaluation count.

| First model update | Final joint log L | First accepted SPR, CPU s | Whole CPU s | Wall s | Peak GiB |
|---|---:|---:|---:|---:|---:|
| Ordinary model fitting | −1,311,500.87 | 116.16 | 156.23 | 761.68 | 2.10 |
| Five evaluations, rates only | −1,310,560.32 | 106.29 | 146.98 | 795.57 | 1.73 |
| Five evaluations, interpolation | −1,310,538.82 | 106.22 | 147.53 | 830.35 | 2.00 |
| Ten evaluations, interpolation | −1,309,439.89 | 104.21 | 146.50 | 757.66 | 1.94 |

Each arm has one timing observation on shared hardware. First-SPR time varied before the model update. Every arm stopped at the common evaluation ceiling, passed native joint verification and passed separate native and IQ-TREE sequence scoring. These are the first four of 20 registered matched-work fits. [Exact budgets, tree hashes, model-step trajectories and output inventories](postgrid-first-matched.json.gz)

## Ranking external FreeRate mixtures after branch fitting

On each recipient's fitted branches, we compared seven or nine whole mixtures, including its incumbent. Candidates were fitted on other families and their geometric midpoints with the recipient. A stratified quarter of the alignment selected the same maximum full-data likelihood as exhaustive scoring in **12 of 12** family/model combinations, including both held-out Kew 4471 alignments. We verified the proposed winner on the full alignment before acceptance. Two independent eighth-site samples each matched the full optimum on 5/6 GTR and 3/6 LG cases.

| Model, six 10,000-tip states | Strategy | Recovered full optimum | Fit CPU s | Whole-process CPU s |
|---|---|---:|---:|---:|
| GTR+R4 | Full bank | 6/6 | 6.10 | 6.93 |
| GTR+R4 | Quarter, seed 0 | 6/6 | 5.44 | 6.29 |
| GTR+R4 | Eighth, seeds 0 / 1 | 5/6 / 5/6 | 4.93 / 4.76 | 5.66 / 5.62 |
| LG+R4 | Full bank | 6/6 | 36.15 | 36.57 |
| LG+R4 | Quarter, seed 0 | 6/6 | 34.80 | 35.17 |
| LG+R4 | Eighth, seeds 0 / 1 | 3/6 / 3/6 | 31.39 / 32.59 | 31.78 / 32.94 |

Times sum one mean per input, with reverse-order repetitions on C and Kew 4471. The quarter screen was slower than exhaustive scoring on Kew 4757 and TL17 protein. Relative to the starting mixture, the best candidate gained 31,030.70 (GTR) and 17,272.81 (LG) on C, and 2,481.75 and 70.67 on Kew 4471. A DNA and B protein retained their incumbent. Native and IQ-TREE full scores cover all 92 recipient–model combinations, with 56 separately timed screening runs. Banks were available in advance. Their training cost and any subsequent topology search are outside the timings. [All mixtures, winning indices, rejected proposals, process receipts and independent scores](donor-site-ranking.json.gz)

## Initializing four rates from the recipient's own tree and alignment

Four proposals generated from each recipient alignment improved full-data fixed-tree sequence log likelihood on three of six GTR+R4 and all six LG+R4 inputs. They required no model fit from another gene family. Each recipient had 10,000 tips. The fitted branches and substitution matrix stayed fixed throughout. The starting models and trees matched those used in the previous external-mixture panel.

For each site, we counted the minimum substitutions under Fitch parsimony and summed the lengths of the branches connecting tips with unambiguous observations. Sites with fewer than two such tips or zero connecting length did not enter the proposal. We estimated relative rate from (changes + 0.5) / (connecting length + 0.5), normalized over sites, and grouped rates into four empirical quartiles or by one-dimensional least-squares clustering. Each grouping supplied category means and weights. We evaluated its full proposal and its geometric midpoint with the incumbent, along with the incumbent itself. All five likelihoods used the complete alignment. The table shows differences from that recipient's starting likelihood. The external column uses the best exact score from its previously registered donor bank.

| Input | Model | Best recipient-only proposal | Gain, recipient only | Gain, external bank | Generate proposals (CPU s) | Whole process with five full scores (CPU s) |
|---|---|---|---:|---:|---:|---:|
| A | GTR+R4 | incumbent | +0.00 | +0.00 | 0.042 | 0.99 |
| B | GTR+R4 | incumbent | +0.00 | +1,480.00 | 0.037 | 0.92 |
| C | GTR+R4 | quartiles | +16,451.86 | +31,030.70 | 0.024 | 0.89 |
| K | GTR+R4 | quartile midpoint | +2,441.93 | +2,495.04 | 0.030 | 0.66 |
| TL | GTR+R4 | incumbent | +0.00 | +0.00 | 0.027 | 0.65 |
| 4471 | GTR+R4 | quartiles | +2,879.67 | +2,481.75 | 0.061 | 1.43 |
| A | LG+R4 | quartile midpoint | +655.57 | +1,956.19 | 0.010 | 4.24 |
| B | LG+R4 | cluster midpoint | +1,368.32 | +0.00 | 0.011 | 4.33 |
| C | LG+R4 | cluster midpoint | +14,164.96 | +17,272.81 | 0.009 | 4.25 |
| K | LG+R4 | quartile midpoint | +100.15 | +228.41 | 0.014 | 3.15 |
| TL | LG+R4 | quartile midpoint | +476.89 | +419.18 | 0.008 | 2.19 |
| 4471 | LG+R4 | quartile midpoint | +71.37 | +70.67 | 0.023 | 4.68 |

The recipient-only method exceeded the external bank on one DNA and three protein inputs. External models still gave the larger gains on family C and on DNA family B. The six forward runs together consumed 5.53 whole CPU seconds on GTR and 22.85 on LG. Computing the site summary and partitions took 0.008–0.061 seconds per input. All 16 direct runs completed. Reversing proposal order on C and 4471 reproduced their site summaries, model coefficients and scores. Separate ordinary aioi and IQ-TREE fixed-state evaluations verified all 60 recipient/model combinations. An exhaustive five-tip ancestral-assignment and branch-split check verified 135 site summaries for each alphabet, including missing and ambiguous observations. The effect on an ordinary tree search at a shared CPU ceiling is being measured separately. [All models, costs, data identities and independent score checks](recipient-fitch-mixture.json.gz)

## Choosing the step length of a recipient-derived FreeRate proposal

We held the recipient's topology, branches and substitution parameters fixed. The original four-trial method evaluated the endpoint and midpoint of each of the two recipient-derived FreeRate directions. The adaptive four-trial method scored both endpoints, chose the better direction, scored its midpoint, and used its fourth trial to score a bounded quadratic step. Every accepted score used the full alignment. Trying both midpoints first selected the same final score on all 12 inputs. With equal numbers of trials the adaptive method improved eight inputs and tied four. A six-trial control evaluated a fitted step in both directions.

| Recipient | Model | Original four, gain | Adaptive four, gain | Additional gain | Six trials, gain |
|---|---|---:|---:|---:|---:|
| A | GTR+R4 | 0.00 | 323.41 | +323.41 | 467.67 |
| B | GTR+R4 | 0.00 | 614.30 | +614.30 | 759.94 |
| C | GTR+R4 | 16,451.86 | 16,451.86 | +0.00 | 16,451.86 |
| K | GTR+R4 | 2,441.93 | 2,603.93 | +162.00 | 2,603.93 |
| TL | GTR+R4 | 0.00 | 0.00 | +0.00 | 0.00 |
| 4471 | GTR+R4 | 2,879.67 | 3,039.07 | +159.41 | 3,039.07 |
| A | LG+R4 | 655.57 | 656.81 | +1.25 | 656.81 |
| B | LG+R4 | 1,368.32 | 1,371.86 | +3.54 | 1,371.86 |
| C | LG+R4 | 14,164.96 | 15,466.20 | +1,301.24 | 15,466.20 |
| K | LG+R4 | 100.15 | 100.15 | +0.00 | 100.15 |
| TL | LG+R4 | 476.89 | 476.89 | +0.00 | 476.89 |
| 4471 | LG+R4 | 71.37 | 72.21 | +0.84 | 72.21 |

Each gain is a within-recipient difference in sequence log likelihood relative to its fitted starting model. All 64 direct fits completed. Separate aioi and IQ-TREE scoring verified 352 model states using 84 distinct alignment/tree/model combinations. The initial protein replay stopped after 28 of 32 fits when a process returned no score. We preserved its outputs and verified the four remaining fits separately. The ordinary inference trial that inserts the proposals after early branch optimization has separate timing and search budgets. These fixed-tree measurements establish an improvement in the proposed continuous parameters. [All direct fits, trial models, independent checks, original incomplete replay and recovery](recipient-rate-line.json.gz)

## Four recipient-derived proposals in the ordinary production search

A private build on the adopted parallel parent evaluated four recipient-derived FreeRate proposals after the first substantial branch fit, either following the two stock narrow-rate probes or replacing those two probes. On short TL17 protein, both schedules improved the terminal sequence log likelihood by 54.48 at the same 710,000-evaluation ceiling. Actual work was 709,999–710,000 evaluations. The stock run first reached its terminal score at 142.83 elapsed seconds. The two new schedules reached that target at 45.42 and 48.54 seconds and completed in 93.54 and 99.32 seconds, versus 144.39 for the stock run.

On the short Kew 4757 DNA alignment, the new screening step gained 371.53 log units immediately, but both final fits scored 0.00694 lower than stock after downstream optimization. All three fits returned the same unrooted topology. At a separate one-worker 120-second search CPU ceiling on full Kew DNA, the endpoint-first arm also finished slightly below stock. These measurements keep the adaptive method experimental. This snapshot includes 10/24 verified normal-search processes in three complete three-arm groups and one further completed fit. Fourteen were outstanding. The test suite passed 107/107, and each of the five standard methods succeeded on all 112 datasets. [Scored FreeRate proposals, recovered search states, matched CPU and work ceilings, resource and external replay receipts](parallel-recipient-pilot.json.gz)

### End-to-end effect of adapting FreeRate steps after the first branch sweep

All 24 ordinary searches of the four-worker fixed-work and one-worker CPU-limited panels completed and passed independent sequence scoring. On full multicopy C protein, replacing two narrow rate probes with the adaptive proposals improved the terminal joint objective by 14,628.36 under a 120 s aggregate search CPU ceiling. The returned tree and branch lengths were byte-identical and the reconciliation score matched. The gain was in sequence likelihood. The control took 144.10 s and the replacement 141.44 s. They completed 539,253 and 539,259 evaluations, respectively.

On the full empirical TL17 protein input, the replacement improved the objective by 57.03 and reached the control score in 169.17 s versus 236.05 s for the control. At fixed work on short TL17 it gained 54.48. Other inputs did not consistently benefit. At fixed work on full multicopy B protein the replacement lost 0.00591 log units and on short empirical Kew DNA it lost 0.00694. On full empirical Kew at 120 search CPU seconds it lost 0.13990. The ordinary search default remains the production rate schedule. [Commands, all 24 returns, trial scores, trees, wall checkpoints and standing suite](adaptive-rates-whole-inference.json.gz)

The full multicopy C protein follow-up held both runs to **539,253 actual evaluations** on one worker, using the previous CPU-limited control's work as the cap. The stock schedule returned −1,287,967.617 and the replacement returned −1,273,341.384, a **+14,626.234** joint log-likelihood gain. Returned tree bytes, including every branch length, were identical. Both independently replayed terminal sequence scores agreed with their respective fits, and the reconciliation score was identical. These two processes ran concurrently to verify accuracy at equal work. [Fixed-work control, candidate, original enrollment and independent scoring](adaptive-equal-work-protein.json.gz)
