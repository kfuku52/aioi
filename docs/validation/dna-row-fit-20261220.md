# Four DNA class rows per Arm projection

## Kernel

The compact fixed-branch model fit reuses a four-state transition
matrix for four internal class rows. It advances the four input
states in order, with separate accumulators for each output row.
The original per-row reduction handles the remaining rows and
tips. Sharing projections is allowed even for a low child-class
reuse rate when this kernel is available. Zero rates and oversized
buffers retain their existing paths.

Eligibility requires the ordered GCC 13 Linux AArch64 Release
configuration with a default FP control register, four states and
at least 8,191 tree nodes (4,096 tips in a rooted binary tree).
The compact fit must already be enabled.

## Evidence

The [manifest](../../benchmarks/streamed_spr/dna_fit_20261220.json)
identifies input and patch hashes, commands and the complete job
list. The GTR+R4 simulations have 10,000 tips and 1,000 species.
B DNA has 768 nucleotides and X1 B DNA has 1,536. Both use the
original starting tree, a fixed root, DTLX with automatic η and
ML branch and model fitting. Each arm has limits of 4,300 seconds,
100,000 rounds and 450,000 evaluations. The active evaluation cap
stops in the initial η = 0 search. These results cover the partial
fit, initialization and finalization.

A is the original kernel and B the four-row kernel. Every pair
ran sequentially on the same eight bound Shirokane Neoverse-N1
cores, December 20 JST, GCC 13.2 Release, aioi 0.1.57-dev.
Each input has two pairs per execution order. Other cores estimates
competing load on those cores. Peak MiB measures process RSS.
RF is the unrooted split distance.

### Paired runs

Build 136554378, 8/8 pairs verified. Binary prefixes `0a270e6c2ed26ecf` → `3499bfd624497377`.

| Job | Input | Order | Wall s | CPU s | Model fit s | Peak MiB | Other cores | Joint log L | RF truth | RF pair |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136554380.1 | B DNA | AB | 196.59 → 190.70 | 503.10 → 483.87 | 91.70 → 90.49 | 1,436.81 → 1,437.12 | 0.62 → 0.31 | -2,833,055.92109406 | 66 | 0 |
| 136554381.2 | B DNA | BA | 189.77 → 220.69 | 495.91 → 480.32 | 87.28 → 118.85 | 1,436.88 → 1,437.25 | 0.90 → 0.52 | -2,833,055.92109406 | 66 | 0 |
| 136554382.3 | X1 B DNA | AB | 422.55 → 411.94 | 915.74 → 878.81 | 195.48 → 186.05 | 2,758.38 → 2,758.31 | 3.31 → 3.32 | -6,697,881.88893541 | 128 | 0 |
| 136554383.4 | X1 B DNA | BA | 333.88 → 309.77 | 909.49 → 878.66 | 183.02 → 165.08 | 2,758.31 → 2,758.44 | 1.02 → 0.78 | -6,697,881.88893541 | 128 | 0 |
| 136557660.5 | B DNA | BA | 139.29 → 136.58 | 488.30 → 472.62 | 44.00 → 41.41 | 1,436.88 → 1,437.25 | 0.17 → 0.12 | -2,833,055.92109406 | 66 | 0 |
| 136557662.6 | B DNA | AB | 135.56 → 132.35 | 485.01 → 469.45 | 42.02 → 39.80 | 1,436.81 → 1,437.31 | 0.04 → 0.00 | -2,833,055.92109406 | 66 | 0 |
| 136557663.7 | X1 B DNA | BA | 272.37 → 270.27 | 921.73 → 879.01 | 132.43 → 131.47 | 2,758.38 → 2,758.38 | 0.54 → 0.45 | -6,697,881.88893541 | 128 | 0 |
| 136557664.8 | X1 B DNA | AB | 241.61 → 240.89 | 921.85 → 875.41 | 110.07 → 104.49 | 2,758.38 → 2,758.31 | 0.51 → 0.89 | -6,697,881.88893541 | 128 | 0 |


CPU time fell in 8/8 pairs. The median
control-to-candidate ratio was 1.037× for CPU time
and 1.022× for elapsed time. Elapsed time fell in
7/8. The second B pair slowed from 189.77 s
to 220.69 s despite lower CPU time. The repeats used the same
executables with fresh searches. The model-fit timer had a median
ratio of 1.052×. The wall benefit is small and
depends on the execution environment.

Fitted models, likelihoods, trees with branch lengths and ordered
search traces agreed within every pair. Independent rescoring of
the distinct endpoints differed by at most 4.66e-09 log units.
All 79 Shirokane native tests passed. The Apple Release suite
passed 113/113 tests with references enabled, including balanced
4,096- and 8,192-tip FreeRate fixtures. The [five-method comparison](../five_method_comparison.md)
verified all 560 scientific records and 336 fitted model and trace
pairs on the Apple host.
