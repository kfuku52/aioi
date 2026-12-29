# SPR path reuse and ordered branch refinement, 29 December 2026 JST

The reference is `999aba04` (0.1.71-dev). Mac builds used AppleClang 21
Release on a shared M2 Max. The earlier `79d2c88c` reference executable
has the same source, since only documentation changed. Linux builds used
GCC 13.2 Release on Shirokane. All builds use the pinned CPU BEAGLE source.
These M4/M6 tests concern RQ-04–06, 08–12, 14, 16–18 and 20 in
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md).

## Reuse within a transfer-positive SPR panel

`a24fedc2` retains the full projections on the changed path between
measurement and exact scoring of the same cut. It keeps the ordinary
outside calculation and scale checks, including for gaps and zero edges.
The existing 160 MiB bank has a fixed capacity. Uncovered cuts and
allocation failures use ordinary scratch. The bank carries no scores
between trees, model fits or panels. The direct 120,000-placement tests
restored 12,052 and 12,512 full projections at 131 and 136 patterns.
Forced allocation failure reproduced the rejection mask and every
surviving score. The tests also interrupted a differently ordered panel.

The primary comparison repeats the [earlier ML protocol](lg-ml-panels-20261229.md#paired-protein-searches)
with A = `999aba04`, B = `a24fedc2`, Shirokane job `137575005`.
Each simulation has 1,000 species, 10,000 tips and 768 amino acid sites.
The starting tree comes from a late fit. Both arms use the same fitted
LG+R4 initialization, positive transfer, fixed η = 0, DTLX, fixed root,
branch optimization, one unrestricted SPR round and eight pinned physical
cores on a shared host. AB and BA are separate tasks. The two arms of each
task run consecutively on the same cores.

| Input | Order | Wall A / B (s) | CPU A / B (s) | RSS A / B (GiB) | Shared J | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic | AB | 659.74 / 698.33 | 1846.35 / 1895.02 | 7.188 / 7.259 | −4247386.035549 | 190 |
| Mosaic | BA | 736.64 / 684.54 | 1899.64 / 1809.37 | 7.190 / 7.261 | −4247386.035549 | 190 |
| Skew | BA | 648.53 / 616.03 | 1521.19 / 1478.70 | 7.122 / 7.239 | −4184091.311764 | 446 |
| Skew | AB | 653.93 / 658.64 | 1682.30 / 1651.72 | 7.122 / 7.236 | −4184091.311764 | 446 |

**8/8 partial** at 32,021,000 evaluations (exit 6). Zero failures, timeouts
or missing results. J is the sequence plus summed reconciliation log
likelihood. The components, unrooted RF, tree including lengths, trace,
evaluation count and number of dominated placements matched in 4/4 pairs.
Mutual RF was zero. Wall fell 1.53% in total (2,698.84 to 2,657.54 s),
CPU fell 1.65% and inclusive midpoint time fell 1.59%. B won both BA
comparisons and lost both AB comparisons. These are small changes relative
to host variation. They do not estimate time to normal termination.

Separate fixed-branch Mac checks used the same deep inputs, a 6,421,000
evaluation cap, eight threads and opposite orders on each input. The four
A/B wall times were 53.26/51.94 and 64.48/56.31 s for Mosaic and
44.93/52.28 and 69.83/51.62 s for Skew. Across these four pairs wall
fell 8.75% and CPU fell 1.63%. All eight searches were partial. Earlier
2,581,000-evaluation pilots (four partial runs) were excluded from this
timing. All six pairs matched on tree, trace, scores, model and RF.

## Ordered final candidate refinement

`4c66de80` adds private workspaces to the final broader candidate check
after a stall. The incumbent, each proposal's reconciliation and η, and
the ordered tie rule stay on the search thread. Each batch splits the
remaining allowance. An incomplete proposal and its suffix are retried
serially with the true balance. Wall, CPU and explicit memory budgets
retain the serial path. The planner limits extra estimated storage to
16 GiB and half the available headroom, including a finite Linux address
limit. It admits at most two teams on eight threads and four on sixteen
or more. Availability is a snapshot. Actual peak memory remains a metric.

The Mac control uses a balanced binary tree on 1,024 tips numbered 0–1023,
split by halves over two species. Terminal edges start at zero and internal
edges at 0.015. Each alignment has 55 constant A columns, then C for
tips satisfying `(tip >> j) % 4 == k` and A elsewhere for j = 1…9 and
each represented k. There are 35 patterns. Both models use input rates
0.04/0.25/1/2 and equal weights. DNA uses equal frequencies and
exchangeabilities 1/2/1/1/2/1. Fixed D/T/L are 0.1/0.05/0.2, η is
0.5456547078172163. The root is fixed, branch optimization on, seed zero,
eight threads, 10¹² evaluations and six rounds allowed. SPR uses radius
four. The unrestricted panel optimization cannot fire here.

| Model | Moves | Proposals | Evaluations | Mean wall A / B (s) | Peak RSS A / B (MiB) |
| --- | --- | ---: | ---: | ---: | ---: |
| LG+R4 | NNI | 32 | 507,932 | 14.84 / 10.15 | 205.0 / 421.6 |
| LG+R4 | SPR | 40 | 468,659 | 41.22 / 33.20 | 212.1 / 426.3 |
| GTR+R4 | NNI | 32 | 418,485 | 6.36 / 8.43 | 90.6 / 120.2 |
| GTR+R4 | SPR | 40 | 450,075 | 14.29 / 14.07 | 92.5 / 122.0 |

All 16 ABBA runs stopped normally with `no-improving-tested-move`.
Each comparison reproduced the scores, tree, trace, model, reconciliation
state digest, search and charges. No truth tree was used in this check.
For DNA NNI another eight runs in BAABABBA order also finished normally
and matched on scores, tree and trace. Including these, median wall went
from 5.85 to 5.59 s and mean wall from 5.86 to 6.19 s. Short DNA timing
is inconclusive. The small LG control saved 31.6% on NNI and 19.5% on
SPR at roughly double the memory. The two-species tests do not establish
those gains on real orthogroups or 10,000 tips.

## Independent verification

Mac Release with `AIOI_BUILD_BENCHMARKS=ON` passed 93/93 tests on
`4c66de80`. Shirokane Release with benchmarks off passed 84/84 on
each of the reference, path-only and combined builds (jobs `137574907`,
`137575003`, `137575123`). Python reference tests were off. Tests include
resource failure, deterministic prefix replay, score and charge equality,
deadline fallback and 400-, 500- and 1,000-tip branch controls.

The installed Mac executable SHA-256 is
`073e2e2091739e77a2dd75c50358a74f942aabf797fba598c17899d4a5d9475a`.
The [standing comparison](../five_method_comparison.md) ran from an
empty cache. All 560 outputs matched the earlier reference on tree
hashes, accuracy metrics, objective and η. This suite uses one worker
and JC DNA. It cannot measure either optimization's performance.
