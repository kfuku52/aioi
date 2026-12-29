# Sharing long LG+R4 SPR walks among eight workers

29 December 2026 JST · M4/M6 · RQ-08–12, RQ-14 and RQ-20

On two simulated 10,000-tip alignments, elapsed time fell in all four
paired tests. At **32,021,000 charged evaluations**, the total fell from
2,377.36 to 1,913.20 s (−19.52%). All eight fits returned partial trees.
This trial measures a fixed prefix of a search.

## What changed

For a screened LG panel with positive transfer, one cut can retain many
more placements than its neighbors. With eight workers and cached
projections, use the existing range traversal if the longest remaining
walk has at least 1,024 steps and at least twice the average load per
worker. In the first scoring block the estimate can exclude placements
already rejected by the measurement pass. Each lane completes any
assigned excess cuts before building a common prefix for a reserved cut.
After the barrier the team can share disjoint ranges of 256 positions.
The scratch slots and range descriptors are bounded by the lane count
and maximum eligible tree size. The existing whole-cut path remains
available if the optional plan cannot be allocated. No search thresholds,
branch fits, likelihood sums, candidate charges or acceptance rules changed.

## Paired cluster runs

A is `1e727af1`, B is the same runtime source with the changes in
`src/sequence/spr_likelihood.cpp` and `tests/unit/spr_boundary_tests.cpp`
(tree `067ddf13` on `f6b918d1`). Both are 0.1.74-dev. Shirokane GCC 13.2
Release builds 137586275 and 137589140 passed 86/86 native CTests each.
The two runtime library directories matched. Array 137589334 used one
shared Xeon 6966P-C host per pair, eight pinned physical cores and local
XFS scratch. A and B ran serially in the order shown. Different pairs
may share a host. Each arm had a 3,600 s safety timeout. Wall, CPU and
process peak RSS come from GNU time.

Repeat the [LG+R4 ML protocol](lg-ml-panels-20261229.md#paired-protein-searches)
with the [same late starting trees and parameters](spr-paths-rescue-20261229.md).
Mosaic and Skew each have 1,000 species, 10,000 gene tips and 768 amino
acid sites. The paired command uses `infer --model LG+R4 --datatype aa
--reconciliation DTLX --parameter-mode ml --threads 8 --seed 0
--root-search fixed --root-support off --traceback-mode off
--topology-moves spr --spr-radius 0 --spr-staging off --spr-batching off
--nni-batching off --sequence-seed off --x-rate fixed:0
--branch-optimization on --freerate-scale-step off
--max-rounds 1 --max-evaluations 32021000`, the input-specific fitted
FreeRate rates and weights, and the positive-transfer DTL starting
parameters. The input inventory SHA-256 is
`4fd683164b59dbf44032207148404d9a532bca1223fcc37607f776613955de21`.

| Task | Input | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | SPR midpoint A / B (s) |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 1 | Mosaic | AB | 598.24 / 476.26 | 1666.46 / 1657.30 | 7.260 / 7.259 | 358.98 / 231.02 |
| 2 | Mosaic | BA | 607.93 / 499.22 | 1674.98 / 1763.12 | 7.261 / 7.258 | 363.59 / 239.30 |
| 3 | Skew | BA | 628.37 / 491.53 | 1617.47 / 1590.65 | 7.237 / 7.236 | 368.31 / 252.96 |
| 4 | Skew | AB | 542.82 / 446.19 | 1383.29 / 1396.19 | 7.236 / 7.235 | 313.63 / 218.36 |

The midpoint timer fell by 462.87 s (32.96%). Total CPU rose 1.03%.
The maximum RSS across arms was about 7.26 GiB in each build. CPU activity
on the assigned cores from other work varied between arms, so the
elapsed-time ratio is specific to these runs. Internal recipient and
tree-solve timer counts also varied across repeats of the same binary.

| Input | Sequence log L | Reconciliation log L | Joint objective | Unrooted RF to truth | Ordinary sequence calls |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | −4222382.163570 | −25003.871979 | −4247386.035549 | 190 | 21,904 |
| Skew | −4152605.447195 | −31485.864569 | −4184091.311764 | 446 | 21,149 |

All 8/8 runs stopped at the evaluation cap (exit 6). No normal, missing,
failed or timed-out runs. Within each pair the component scores, objective,
model, reconciliation state digest, charged work, output tree including
branch lengths and ordered search log matched exactly. Mutual unrooted
RF was zero. Archive and member hashes, saved trees and stdout were
checked. Traceback was off. There is no event-history comparison here.

## Mac controls

On a shared Apple M2 Max with overlapping builds and tests, a shorter
6,001,000-evaluation prefix gave the following per-arm means. The
candidate was built separately from an identical source copy. All 8/8
runs reached the cap with no missing, failed or timed-out runs. The four
trees, models, scores and traces matched within each input. RF to truth
was 190 and 446. The midpoint timer declined, while overall wall time
showed no consistent gain on the Mac.

| Input | Order | Wall A / B (s) | CPU A / B (s) | Peak RSS A / B (GiB) | Midpoint A / B (s) |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | ABBA | 230.91 / 260.90 | 608.59 / 623.67 | 7.386 / 7.383 | 49.98 / 42.33 |
| Skew | BAAB | 259.11 / 259.22 | 652.63 / 659.04 | 7.352 / 7.351 | 58.65 / 56.47 |

The original worktree Release build (AppleClang 21, CMake 3.31.8, pinned
CPU BEAGLE, benchmark and Python reference tests enabled) passed 121/121
CTests. `spr_boundary` checks the rejection mask, retained scores, ties,
mandatory placements, allocation failure, worker interruption and reuse.
The [common five-method suite](../five_method_comparison.md) uses one
worker and does not invoke this parallel path.

## Complete first SPR round

29 December 2026 JST. A second Shirokane array used the same Release
binaries, inputs, eight-core placement and order, with a ceiling of
420,000,000 evaluations and a 19,000 s safety timeout per arm.
All eight fits completed the unrestricted sweep and stopped at the
one-round limit (exit 6). They are all partial. There were no missing,
failed or timed-out fits. Round time covers the primary search from
`round_start` through `search_end`. The objective and RF shown are
shared by both arms.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137589558.1 | Mosaic LG+R4 | AB | 6673.87 / 4952.82 | 17760.31 / 18449.63 | 7.336 / 7.331 | 6532.58 / 4815.68 | -4247339.342099 | 186 |
| 137589558.2 | Mosaic LG+R4 | BA | 6180.47 / 4565.74 | 16553.28 / 16607.28 | 7.332 / 7.331 | 6047.60 / 4433.37 | -4247339.342099 | 186 |
| 137589558.3 | Skew LG+R4 | BA | 6082.62 / 4921.59 | 15523.19 / 17100.23 | 7.274 / 7.271 | 5934.73 / 4768.51 | -4184068.766019 | 446 |
| 137589558.4 | Skew LG+R4 | AB | 5730.30 / 4204.83 | 14757.13 / 14996.56 | 7.272 / 7.272 | 5588.01 / 4069.06 | -4184068.766019 | 446 |

Mosaic consumed 401,222,857 charged evaluations with 399,528,134
topology candidates including the initial NNI scan. Skew consumed
401,272,532 evaluations with 399,491,512 candidates. The ordered search
traces, substitution matrices, component scores, model and reconciliation
state, complete search records and output files represented in the
results matched within pairs. Mutual unrooted RF was zero. The input,
output archive and member inventories passed digest verification.

Across four pairs elapsed time fell from 24,667.26 to 18,644.98 s
(24.41%). The midpoint timer fell from 18,491.30 to 12,705.38 s
(31.29%). All four pairs used more process CPU, 64,593.91 to
67,153.70 s in total (+3.96%). Maximum RSS across the four pairs fell from 7.336 to 7.331 GiB. These measurements cover
one fixed-root round. Further rounds, automatic η, alternative roots
and event tracing remain outside this comparison.
