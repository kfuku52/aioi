# Zero-length evaluations in packed branch trials

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

At exactly zero, the transition is identity. For a prepared four-rate
GTR or LG edge, accumulate the four side products in state order,
then sum categories and sites in their previous order. This avoids
temporary vectors and decay setup. A missing side row, an unusable
center or a mixture at or below 1e−200 falls through to the original
evaluator. Positive lengths, derivatives, candidate selection and
evaluation charges are unchanged. Production still requires the
existing packed-trial gates including at least 4,096 taxa, eight
requested workers and 512–2,048 patterns in multiples of eight.

## Cost of one kind of trial

Apple M2 Max, Apple Clang 21 Release. In the same binary compare
unpacked and packed evaluations on both root children of the eight-tip
edge fixture. Use six alternating orders per edge, with 2,048 calls at
zero per arm. Scores agreed bitwise at 0, 1e−15, 0.01 and 10. The table
sums the 12 pairs per cell. The new path was faster in all 48 pairs.

| Model | Patterns | Wall s before → after | CPU s before → after |
| --- | ---: | ---: | ---: |
| GTR+R4 | 512 | 0.366 → 0.098 | 0.354 → 0.098 |
| GTR+R4 | 1,536 | 1.062 → 0.369 | 1.013 → 0.347 |
| LG+R4 | 512 | 0.584 → 0.328 | 0.572 → 0.323 |
| LG+R4 | 1,536 | 1.699 → 0.973 | 1.680 → 0.957 |

## Limited search

Shirokane mjobs 137600691, GCC 13.2 Release, eight pinned workers.
Trees 09eeb794 → 3f56c301. DTLX ML from common starts, seed 0,
all roots, automatic η, Viterbi derivation, no root support,
adaptive radius-four SPR staging, SPR batching, positive-start NNI
batching, no sequence seed or FreeRate scale step. Both orders, one
million evaluations and 2,000 s per arm. All eight fits stopped at
the evaluation limit. No failed, missing, timed-out or normal fits.

| 10,000 tips | Sites | Pairs | Total wall s | Total CPU s | Peak GiB | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| X1-B GTR+R4 | 1,536 | 2/2 | 488.06 → 465.57 | 1,160.19 → 1,139.27 | 3.13 → 3.14 | −6,693,270.204575 |
| X1-A LG+R4 | 768 | 2/2 | 505.63 → 515.14 | 2,467.03 → 2,466.95 | 6.35 → 6.35 | −4,226,923.922665 |

Both DNA pairs improved. Protein elapsed time moved in opposite
directions (+8.3%, −5.0%) with flat aggregate CPU. There is no
demonstrated whole-fit protein speedup. In each pair the sequence,
reconciliation and joint scores, η, tree and trace hashes agreed,
with zero mutual RF. Shared load varied between orders.

Release CTest passed 121/121 on Mac including late tiny and impossible
mixtures. The Linux production build passed 92/92 before adding those
two test cases. The [five-method control](../five_method_comparison.md)
completed 560/560 fresh fits on the fallback path.
