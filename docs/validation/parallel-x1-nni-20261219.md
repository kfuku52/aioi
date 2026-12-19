# Positive-η NNI scores from shared inside and outside rows

## Scoring and parallelism

A rooted NNI changes a child and its parent. The positive-η
reconciliation also allows rotations which use a grandchild directly.
For each internal edge we recompute the two local event sources and
apply the parent's outside weights. Two terms from the grandparent
cover events which bypass the parent. Omitting either of these terms
would change the likelihood.

An inside traversal supplies the original messages. A reverse traversal
projects outside weights and scores both exchanges. In each direction
a worker owns a complete subtree and a private solver. The caller
processes the connecting nodes last for inside rows and first for
outside rows. A deadline interrupts the traversal before the table
becomes visible. The original candidate stream still controls the
evaluation count, order, tie breaking and rechecks.

The search uses this table for eligible full NNI passes starting at
8,192 tips with at least eight requested workers, positive η and more
than 511 species-tree nodes. The existing eligibility checks include
FreeRate, a fixed root for proposal scoring, the default inside cache
and no explicit CPU or memory limits. Up to eight workers share a
4 GiB workspace allowance. The existing pilot applies with a wall
deadline. Missing workspaces or numerical failures leave the previous
scoring path available. The table is separate from NNI move batching.

## Shirokane on December 19, 2026

We used aioi 0.1.57-dev, GCC 13.2 Release and eight Neoverse-N1
physical cores. Each pair ran serially on the same cores in the order
shown. Other cores estimates concurrent work on them. Speed ratio
divides A wall time by B wall time. See
[`positive-spr16`](../../benchmarks/streamed_spr/large_freerate_20261219.json).
Each input has 10,000 tips from 1,000 species. B has 768 nucleotides
or 256 amino acids, X1 B has 1,536 nucleotides and X1 A has 768 amino
acids. We fixed GTR+R4 or LG+R4, D = T = 0.1, L = 0.2 and η = 0.35
for DNA or 0.45 for protein. Each run had one round, 80,000
evaluations and a 2,500 s ceiling. The measured portion includes
NNI and the beginning of the unrestricted SPR scan.

### Reusing the table

Build 136522301 compared the [mapped-cut baseline](mapped-spr-cuts-20261219.md)
(A `6ad18726a8a0d0e0`) to a table with serial inside and outside preparation and
parallel exchange scoring (B `962e82bb18d204f9`). All six pairs were 1.39–1.91×
faster.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B SPR grafts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136522302.1 | B DNA | Fixed | AB | 142.94 → 74.76 | 650.21 → 135.80 | 4030.38 → 4029.75 | 0.54 → 1.03 | 1.912× | 59981 |
| 136522302.2 | B DNA | Fixed | BA | 146.24 → 78.91 | 653.25 → 135.68 | 4030.56 → 4029.75 | 1.06 → 1.84 | 1.853× | 59981 |
| 136522303.1 | B AA | Fixed | BA | 180.35 → 117.96 | 714.63 → 191.52 | 6019.56 → 6015.38 | 1.56 → 0.66 | 1.529× | 59981 |
| 136522303.2 | B AA | Fixed | AB | 177.06 → 127.77 | 716.99 → 218.54 | 6014.69 → 6018.19 | 1.34 → 1.82 | 1.386× | 59981 |
| 136522306.3 | X1 B DNA | Fixed | BA | 175.20 → 107.89 | 758.59 → 175.44 | 4267.12 → 4266.25 | 0.83 → 1.53 | 1.624× | 59981 |
| 136522309.4 | X1 A AA | Fixed | BA | 214.32 → 149.48 | 844.72 → 278.44 | 7729.94 → 7728.44 | 1.66 → 1.94 | 1.434× | 59981 |

### Parallel preparation

Build 136523122 compared that first table (A `962e82bb18d204f9`) with parallel
subtrees (B `185a1229b23698c9`). These six pairs measure the additional
1.05–1.11× speed ratio. The two comparisons use different allocations.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B SPR grafts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136523127.1 | B DNA | Fixed | AB | 84.02 → 76.96 | 138.04 → 137.85 | 4029.75 → 4025.69 | 2.78 → 2.83 | 1.092× | 59981 |
| 136523127.2 | B DNA | Fixed | BA | 80.28 → 73.58 | 138.87 → 143.38 | 4029.69 → 4028.56 | 1.92 → 1.56 | 1.091× | 59981 |
| 136523128.1 | B AA | Fixed | BA | 118.97 → 109.74 | 195.93 → 196.97 | 6015.06 → 6019.44 | 1.85 → 1.36 | 1.084× | 59981 |
| 136523128.2 | B AA | Fixed | AB | 247.23 → 226.22 | 476.68 → 479.83 | 6021.81 → 6016.38 | 2.92 → 2.28 | 1.093× | 59981 |
| 136523130.3 | X1 B DNA | Fixed | BA | 97.61 → 87.58 | 164.99 → 163.65 | 4266.44 → 4265.06 | 0.63 → 0.08 | 1.115× | 59981 |
| 136523132.4 | X1 A AA | Fixed | BA | 152.41 → 145.08 | 273.16 → 274.70 | 7728.56 → 7728.81 | 1.04 → 1.74 | 1.051× | 59981 |

All 24 arms stopped at the evaluation limit. No run failed or timed
out. Both experiments produced identical final models, objectives,
trees including branch lengths (pair RF 0) and traces. Independent
full-site replays agreed within 4 × 10⁻⁹. Each candidate build passed
79/79 native tests. Final states are shared by all four arms.

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,989,619.229547 | -36,536.768534 | -3,026,155.998080 | 2 | 118 |
| B AA | Fixed | -1,321,508.981077 | -36,627.397219 | -1,358,136.378296 | 2 | 118 |
| X1 B DNA | Fixed | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | Fixed | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

## Direct numerical check

Build 136522983 used the same species model and the two X1 trees.
Times include table setup and the complete NNI reconciliation pass.
The first version computes exchanges in parallel too. We verified
the archived score vectors and checked **every** NNI against a
separate full tree evaluation. All 39,992 scores were bit-identical
between the two table implementations. The last absolute error in
each row compares the parallel table to full evaluations. Best
positions are zero-based and agreed with the full evaluator.

| Job | Input | η | NNIs | Different values | Peak difference to direct | Best index | Serial preparation (s) | Parallel preparation (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136522986.1 | X1 B DNA | 0.35 | 19,996 | 0 | 3.64e-11 | 6,331 | 8.953 | 3.075 |
| 136522986.2 | X1 A AA | 0.45 | 19,996 | 0 | 2.91e-11 | 17,021 | 8.929 | 3.045 |

The unit tests cover both exchanges on each edge of small asymmetric,
mirrored and repeated-label examples at interior and boundary rates.
A 257-tip tree also exercises complete parallel subtree intervals,
compares every entry to one worker and samples full evaluations.
