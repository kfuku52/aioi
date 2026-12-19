# Reusing positive-η SPR scores across equivalent mapped cuts

For positive η and a factored species operator we group cuts inside
disjoint subtrees of at most 31 nodes. A match requires the same
unordered binary tree of species labels in **both** the removed clade
and the local tree after suppression of its parent. Each key is a full
encoding with distinct internal and boundary markers. Corresponding
residual edges are matched explicitly, including after reversing the
order of children. The same target outside this subtree keeps its ID.
The cache retains at most 31 score vectors. Gene identities, sequence
scores, move order and the number of evaluated candidates stay separate.

The unit test uses mirrored sister clades with a second level of
symmetry, checks the correspondence and compares every legal move
with a fresh full evaluation at η = 0.35 and 1. It also replays a
subset backwards with a single-cut budget.

## Paired Shirokane runs

All twelve pairs ran on December 19, 2026 with aioi 0.1.57-dev,
GCC 13.2 Release on Neoverse-N1. Each pair shared eight physical
cores, one arm at a time. Other cores estimates concurrent CPU
use on those cores. Speed ratio is A wall time divided by B wall
time. We used [positive-spr16-2420000](../../benchmarks/streamed_spr/large_freerate_20261219.json)
on 10,000 tips from 1,000 species with GTR+R4 (DNA) or LG+R4 (AA).
B has 768 nt or 256 aa. X1 B has 1,536 nt and X1 A has 768 aa.
Fixed D = 0.1, T = 0.1, L = 0.2 and η = 0.35 for DNA or 0.45 for AA.
Each run was limited to one round, 2,420,000 evaluations and 3,100 s.
These are partial searches covering NNI and the beginning of unrestricted SPR.

### Effect of cut reuse alone

Build 136517384 starts from the [factored baseline](factored-x1-spr-20261219.md)
(A `d1f8ba6c488a6ace`) and adds mapped cut reuse (B `16e667bea5d1db39`). All six pairs
were faster by 1.26–1.39×. Peak RSS increased by about 4 MiB.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B grafts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136517385.1 | B DNA | Fixed | AB | 801.02 → 575.10 | 5039.94 → 3939.09 | 6062.69 → 6066.75 | 0.37 → 0.23 | 1.393× | 2400003 |
| 136517385.2 | B DNA | Fixed | BA | 801.11 → 575.74 | 5056.61 → 3949.94 | 6062.88 → 6066.62 | 0.26 → 0.17 | 1.391× | 2400003 |
| 136517387.1 | B AA | Fixed | BA | 944.25 → 705.03 | 5475.01 → 4329.46 | 6222.88 → 6226.81 | 0.48 → 0.35 | 1.339× | 2400003 |
| 136517387.2 | B AA | Fixed | AB | 896.89 → 668.84 | 5397.93 → 4293.99 | 6222.56 → 6226.69 | 0.68 → 0.48 | 1.341× | 2400003 |
| 136517388.3 | X1 B DNA | Fixed | BA | 840.97 → 666.14 | 5295.18 → 4220.60 | 6300.19 → 6304.38 | 0.52 → 0.55 | 1.262× | 2400003 |
| 136517389.4 | X1 A AA | Fixed | BA | 1012.24 → 782.29 | 6374.78 → 4991.03 | 7931.69 → 7935.56 | 0.58 → 0.48 | 1.294× | 2400003 |

### Combined gains

Build 136520538 compares the same baseline to mapped cut reuse plus
[terminal target reuse](x1-terminal-targets-20261219.md) and
[residual-checked solves](arm-graft-solve-20261219.md)
(B `6ad18726a8a0d0e0`). The ratios here include the preceding changes.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B grafts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136520539.1 | B DNA | Fixed | AB | 839.82 → 282.23 | 5063.97 → 1357.28 | 6063.06 → 6301.81 | 0.26 → 0.40 | 2.976× | 2400003 |
| 136520539.2 | B DNA | Fixed | BA | 821.64 → 241.60 | 5088.62 → 1335.22 | 6063.00 → 6301.62 | 0.65 → 0.94 | 3.401× | 2400003 |
| 136520542.1 | B AA | Fixed | BA | 875.47 → 303.41 | 5383.26 → 1643.75 | 6222.81 → 6419.88 | 0.19 → 0.37 | 2.885× | 2400003 |
| 136520542.2 | B AA | Fixed | AB | 881.72 → 304.58 | 5382.66 → 1642.11 | 6222.50 → 6420.50 | 0.64 → 0.72 | 2.895× | 2400003 |
| 136520544.3 | X1 B DNA | Fixed | BA | 921.80 → 306.02 | 5295.69 → 1620.00 | 6300.06 → 6541.06 | 0.93 → 0.91 | 3.012× | 2400003 |
| 136520546.4 | X1 A AA | Fixed | BA | 987.15 → 448.21 | 6308.40 → 2602.08 | 7932.19 → 8134.56 | 0.11 → 0.04 | 2.202× | 2400003 |

Both studies produced these same final states.

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,989,619.229547 | -36,536.768534 | -3,026,155.998080 | 2 | 118 |
| B AA | Fixed | -1,321,508.981077 | -36,627.397219 | -1,358,136.378296 | 2 | 118 |
| X1 B DNA | Fixed | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | Fixed | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

All 24 arms stopped at the evaluation ceiling. No missing, failed or
timed-out runs. All twelve pairs agreed on branch lengths, trees
(RF 0), models, objectives and traces. Independent full-site replay
errors were below 4 × 10⁻⁹. Both candidate builds passed 79 native tests.

## Numerical audit

Build 136520698 also exercised the related η = 0 prototype, which is
separate from the positive-η change above. The driver measured setup
and proposal scoring time on the same two X1 inputs, compared every
entry in the archived vectors and sampled independent direct evaluations.
The last column gives the maximum absolute difference for these samples.
Indices start at zero. Timings exclude direct evaluations.

| Job | Input | η | Scores | Values changed | Largest difference | Best index | A s | B s | Speed ratio | B vs direct |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136520699.1 | X1 B DNA | 0.0 | 524,288 | 34 | 7.28e-12 | 299,907 | 102.858 | 13.184 | 7.80× | 7.28e-12 |
| 136520699.2 | X1 A AA | 0.0 | 524,288 | 2 | 7.28e-12 | 359,892 | 62.563 | 8.952 | 6.99× | 7.28e-12 |
| 136520699.3 | X1 B DNA | 0.35 | 949,000 | 92,625 | 1.46e-11 | 479,840 | 240.041 | 32.257 | 7.44× | 2.18e-11 |
| 136520699.4 | X1 A AA | 0.45 | 949,000 | 229,278 | 1.46e-11 | 359,892 | 245.018 | 36.004 | 6.81× | 2.18e-11 |

All four score maxima stayed at their original indices.
