# A 300-CPU-second native fit and three GeneRax DNA checkpoints

On the registered balanced 10,000-tip, 1,000-species GTR+R4 simulation, the 300-search-CPU-second experimental aioi fit recovered the generating unrooted topology (Robinson–Foulds distance 0). The GeneRax 2.1.3 checkpoints from its radius-1, radius-2 and radius-3 stages shared a topology at RF 44. At capture the radius-3 search was still running. The generating tree, 768-site alignment, species tree, tip mapping and displaced starting tree come from the repository benchmark generator. Regeneration matched all four input file hashes, and an independent construction of the generating topology reproduced all four RF distances.

| Checkpoint and its model | Sequence log L | Fixed-DTL reconciliation log L | Joint log L using common DTL and root | RF to supplied start | RF to generating tree |
|---|---:|---:|---:|---:|---:|
| GeneRax radius 1 | −5,203,400.88 | −43,332.75 | −5,246,733.63 | 8 | 44 |
| GeneRax radius 2 | −5,203,400.72 | −43,332.75 | −5,246,733.47 | 8 | 44 |
| GeneRax radius 3 | −5,203,400.65 | −43,332.75 | −5,246,733.40 | 8 | 44 |
| aioi, 300 CPU s | −5,202,059.19 | −43,317.47 | −5,245,376.66 | 44 | 0 |

Across the three GeneRax stages, the checkpoint sequence score rose 0.23. Using each program's own branch lengths and sequence model gave aioi a 1,341.46-unit sequence advantage over the latest checkpoint. Exchanging the sequence models changed the ranking. With the GeneRax model fixed on both branch vectors, the GeneRax tree scored 2,579.93 units higher. With the aioi model fixed on both, the aioi tree scored 4,977.46 units higher. The swap changes the model while each topology retains its own fitted lengths. Isolating topology quality requires reoptimizing the continuous parameters on each tree.

| Tree with its emitted branch vector | GeneRax radius-3 sequence model | aioi sequence model |
|---|---:|---:|
| GeneRax radius 3 | −5,203,400.65 | −5,207,036.65 |
| aioi, 300 CPU s | −5,205,980.58 | −5,202,059.19 |

For each of six tree/model combinations, both aioi and IQ-TREE 3.1.4 independently evaluated the same sequence likelihood on fixed branches. Their maximum absolute difference was 0.000036 after rounding up. The six additional aioi fixed-DTL evaluations shared duplication, transfer and loss propensities of 0.1, 0.1 and 0.2 respectively. Every tree retained the starting tree's 5,000-tip root split. We used its midpoint and verified lengths for all 19,997 unrooted edges before and after rerooting. The common-DTL scores in the table use this convention. GeneRax's native search and the original aioi inference use their respective reconciliation objectives and fitted parameters. The aioi fit spent 300.07 CPU seconds searching and 321.90 through report generation. The longer-running external job used its ordinary stopping rule, so this is a checkpoint comparison with unmatched time budgets. All 18 replay processes succeeded, with zero failed, timed-out or missing results. [Frozen checkpoints, returned trees and models, all replays, input hashes, resource records and audit](generax-checkpoints.json.gz)

## Refitting both topologies with IQ-TREE

IQ-TREE 3.1.4 favored the aioi topology over the GeneRax radius-3 checkpoint in all three fixed-topology comparisons on the same 10,000-tip DNA alignment. Aioi's tree came from its 300-search-CPU-second experimental search and matches the generating unrooted topology. The checkpoint differs from the generating tree by 44 RF splits. Both sources used the same displaced starting tree.

| IQ-TREE GTR+FO+R4 optimization | GeneRax topology, sequence log L | aioi topology, sequence log L | aioi minus GeneRax | Whole CPU seconds, GeneRax tree / aioi tree |
|---|---:|---:|---:|---:|
| Fixed input lengths, fit model with 1-BFGS | −5,203,390.73 | −5,202,064.73 | +1,326.01 | 715.62 / 76.38 |
| Fit model and individual lengths, submitted branch vector | −5,204,391.91 | −5,203,098.85 | +1,293.06 | 108.65 / 96.66 |
| Fit model and individual lengths, all initial edges 0.1 | −5,204,391.90 | −5,203,098.86 | +1,293.04 | 207.33 / 92.91 |

Each comparison used one worker, the same seed and a 2,700-second wall ceiling. All six optimizations succeeded. The model-only fits estimated 14 parameters and the simultaneous fits estimated 20,011. All 19,997 unrooted edges retained their splits. The largest difference between independent native and IQ-TREE scores on the returned model and branch lengths was below 0.00005. The simultaneous fits, initialized with a fresh model, finished below the model-only fits by about 1,001 units on the checkpoint tree and 1,034 on the aioi tree. Giving the simultaneous fits identical starting edge lengths changed each endpoint by less than 0.01. These runs establish a conditional sequence ranking under three fitting protocols. The external topology searches have different stopping criteria and the GeneRax tree here is an intermediate checkpoint. [All six runs, returned trees, unrounded parameters, resource measurements and independent scores](generax-iq-topology-refits.json.gz)

## Alternating model and branch refits on the two fixed topologies

Each topology was also subjected to two pre-specified IQ-TREE continuations on the original 10,000-tip balanced GTR+R4 alignment. One started from the tree producer's fitted model and lengths. The other started with the preceding IQ-TREE model-only fit. For each start, IQ-TREE optimized branch lengths with the entire starting model fixed and then refitted the 14 GTR+FO+R4 parameters with those lengths fixed. All eight stages preserved their 19,997 unrooted splits and were independently rescored by native and IQ-TREE. A negative increment is the likelihood returned by that optimization stage. The best verified state along each path was retained for comparison.

| Topology and starting model | Branch-only gain | Subsequent model-only gain | Best sequence log L along path | Process CPU s, branch / model |
|---|---:|---:|---:|---:|
| GeneRax radius-three checkpoint, original model | +0.0651 | +9.7293 | −5,203,390.8546 | 36.07 / 245.53 |
| GeneRax radius-three checkpoint, IQ-TREE model-only start | +0.3377 | +0.3225 | −5,203,390.0735 | 41.45 / 260.24 |
| aioi 300-second tree, original model | +25.0232 | −3.0329 | −5,202,034.1662 | 27.53 / 58.83 |
| aioi 300-second tree, IQ-TREE model-only start | +28.2522 | −0.0179 | −5,202,036.4734 | 25.09 / 56.81 |

The best verified sequence score across these two paths on the aioi topology exceeded the corresponding GeneRax checkpoint score by 1,355.91 units. Matching the initialization protocol gave differences of 1,356.69 from the original models and 1,353.92 from the IQ-TREE model-only starts. Both measurements include additional IQ-TREE optimization on a specified topology. The ordinary IQ-TREE and GeneRax topology searches had separate stopping rules and were still in progress. [Eight optimization receipts, original and returned models, edge and score checks](iq-warm-continuations.json.gz)

## Current production versus the ordinary GeneRax DNA and protein checkpoints

The adopted aioi release (`34ff7fd`) started from the original gene tree on each 10,000-tip, 1,000-species alignment. Its four-thread joint DTL fits ran for 255.04 elapsed seconds on DNA and 211.65 seconds on protein under a 300-second search CPU ceiling. GeneRax 2.1.3 had saved a DNA checkpoint at SPR radius 3 and a protein checkpoint at radius 1. Both default searches were still running. We rescored each program's tree, branch lengths and model on the same original alignment, species tree and mapping. For the joint comparison we used the supplied 5,000-tip root split at its original fractional position and the same duplication, transfer and loss propensities of 0.1, 0.1 and 0.2.

| Model | Tree and model source | Sequence log L | Common reconciliation log L | Common joint score | RF to generating tree |
|---|---|---:|---:|---:|---:|
| GTR+R4, 768 sites | GeneRax radius 3 | −5,203,390.850 | −43,332.752 | −5,246,723.602 | 44 |
| GTR+R4, 768 sites | Aioi production | −5,202,034.167 | −43,317.469 | −5,245,351.636 | 0 |
| LG+R4, 256 sites | GeneRax radius 1 | −2,913,096.316 | −43,333.570 | −2,956,429.886 | 44 |
| LG+R4, 256 sites | Aioi production | −2,908,022.560 | −43,317.469 | −2,951,340.029 | 0 |

Aioi's full-data sequence scores were higher by 1,356.68 and 5,073.76. Its common joint scores were higher by 1,371.97 and 5,089.86. We also crossed the two parameter vectors with both sets of branches. On DNA the GeneRax parameters favored their own tree and lengths by 2,613.98 log units, while the aioi parameters favored their own tree and lengths by 4,992.81. This interaction limits any attribution of the DNA endpoint difference to tree topology alone.

All eight tree/model combinations passed independent native and IQ-TREE sequence scoring and a fixed common-root DTL evaluation. The largest cross-engine sequence difference was below 0.000040. Root conversion preserved all 19,997 unrooted edges on each tree. Both programs' mappings agreed on all 10,000 gene/species pairs after parsing their respective formats. These comparisons use a common reconciliation likelihood and its stated rates. GeneRax's internal scores, rates, wall time and stopping rules are recorded separately. [Frozen GeneRax checkpoints, ordinary aioi fits, root-preserving trees, eight state combinations and 24 successful scoring receipts](generax-current-full.json.gz)
