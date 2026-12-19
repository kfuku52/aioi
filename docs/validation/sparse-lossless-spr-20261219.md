# Deferred SPR trees under complete detection

## Eligibility and preservation of order

For the [lossless support check](lossless-x1-spr-20261219.md), a
possible clade maps to the LCA of its species. A join can move each
child at most one species edge toward the root. An X1 rotation can
bypass either the new join or one of its children. Even then, the
two LCAs must share a node on their paths of length at most two
toward the species root. When the target is ancestral to the cut, its
old LCA is the LCA of the rejoined set. A disjoint pair of paths
therefore certifies zero probability in that case too. Intersecting
paths still require the ordinary support test.

The sparse pass is for a scan that cannot produce refinement rankings.
It retains the original order and charges one evaluation per placement.
A cursor can advance using only the cut and target before editing a
tree. Accessing its tree or traversal view materializes the move.
Advancing again invalidates the view, including when the next move
does not need a tree. The eager iterator remains available. Trees
that require shape comparisons still construct every candidate.

Inputs with explicit memory budgets, incomplete detection or positive
transfer or loss do not use the sparse proof. Passes requiring component
rankings retain candidates that may be useful for their sequence score.

## Shirokane paired checks, December 19, 2026

Use the [24-hour Simulation B endpoints](../../benchmarks/model_transfer/lossless_spr_20261219.json)
and arguments with `--max-evaluations 1620000 --max-wall-seconds 2700`.
The two alignments have 10,000 tips from 1,000 species, 768 DNA sites
or 256 amino acid sites. Each run fixed the transferred GTR+R4 or
LG+R4 model, root, branch lengths and DTLX parameters including η.
An unrestricted SPR scan followed NNI within one round.

Build 136510460 used GCC 13.2.0 Release on Shirokane and passed
79/79 native tests. Both arms were aioi 0.1.57-dev. A was `21dcd107`,
B added the sparse pass. Their binary SHA-256 prefixes were
`654d5147b976577f` and `355433b88fa01af2`. The sister reuse added
separately in `0af7e1ff` is inactive at zero transfer.

Each pair ran serially on the same eight Neoverse-N1 cores. Other
cores estimates average activity on those cores beyond the tested
process. The second DNA pair ran under substantial competing load.
Ratios divide the wall time of A by that of B. All eight runs stopped
at the evaluation cap. There were no failures, timeouts or missing
runs. These measurements do not give a time to convergence.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | Sequence scores skipped |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136510461.1 | B DNA | Fixed | AB | 34.08 → 16.24 | 155.02 → 37.53 | 4442.62 → 2455.25 | 0.28 → 1.00 | 2.099× | 1598021 |
| 136510461.2 | B DNA | Fixed | BA | 65.16 → 29.90 | 155.22 → 40.26 | 4443.06 → 2455.00 | 3.88 → 4.21 | 2.179× | 1598021 |
| 136510463.3 | B AA | Fixed | BA | 86.22 → 36.75 | 392.25 → 93.86 | 4603.00 → 4605.44 | 0.71 → 1.87 | 2.346× | 1598021 |
| 136510463.4 | B AA | Fixed | AB | 82.24 → 35.10 | 366.01 → 88.70 | 4602.88 → 4605.56 | 0.39 → 0.56 | 2.343× | 1598021 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.183049 | -23,357.001169 | -2,814,520.184217 | 2 | 44 |
| B AA | Fixed | -1,281,064.761406 | -23,357.087538 | -1,304,421.848944 | 2 | 76 |

All four pairs had RF zero between arms. Branch-labelled trees,
component scores, fitted parameters and search traces matched.
Independent all-site scores on the eight endpoints differed from the
reported values by at most 1.17 × 10⁻⁹. As in the shorter paired trial,
both arms made the same NNI move. RF to truth increased by two splits.
The search charged 1,600,003 SPR placements per run. It avoided
1,598,021 sequence evaluations in B. This count includes both
ancestor exclusions and the subsequent full support test. Peak RSS
fell by about 1.94 GiB on DNA and rose by less than 3 MiB on protein.

The iterator tests compare move order and branch lengths with eager
generation, including repeated labels, copied iterators, radius limits
and view invalidation. A 4,096-tip integration test also compares
the scalar and sparse paths at an evaluation limit inside a cut. The
integration test was added after the Shirokane builds.
