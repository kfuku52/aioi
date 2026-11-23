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
