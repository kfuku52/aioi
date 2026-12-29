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

## Restart after slow progress on X1-A

The [December 27 study](continued-improvements-20261227.md) had two
19,600 s timeouts after an optional split, with gains under 0.065 over
the last hour. The new [weight step](r4-restart-20261227.md#after-an-accepted-split-29-december-2026)
in `9fc6e302` is part of **opt-in** `--freerate-restart`.

The [previous Mac restart protocol](parallel-nni-rescue-20261228.md)
starts from a fitted X1-A tree on 10,000 tips and 768 amino acid sites.
Both installed 0.1.71-dev builds used eight threads and the same
six-round maximum, fixed root, fixed η, NNI and initial LG+R4 model.
B is the integrated trial (source tree `c41039a5`), A is `4c66de80`.
The wider SPR path is inactive here. Execution order was BA. This was
one pair, with one normal stop, one partial, no failures or timeouts
and no missing runs.

| Build | Stop | Rounds | Evaluations | Wall s | CPU s | Peak GiB | J | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A | Round limit | 6 | 5,450,789 | 575.83 | 2039.75 | 5.997 | −4198558.308958 | 14 |
| B | Small continuous gain | 5 | 9,382,241 | 1590.48 | 4932.85 | 6.795 | −4198557.555708 | 14 |

At evaluation 4,301,067 both incumbents had J = −4198558.317456319.
Two additional evaluations in 2.86 s verified the incumbent and raised
J by 0.760936802. By 521.75 s B had exceeded the **capped** endpoint
of A. B then completed the remaining search, including 40 final branch
sweeps. A did not reach these sweeps. Mutual RF was zero. The endpoint
of B reproduced the previous trial's tree including lengths, scores,
search record, model and reconciliation digest. The differing stop
conditions preclude estimating a speed ratio to normal termination.

## Wider unrestricted panels

For 16, 32 and 64 requested workers `b4ed5c34` retains eligible wide
LG+R4 transfer and high-rate GTR+R4 screens. For independent panels
with at least 120,000 placements on 8,192–10,000 tips, extra workers
can share a cut. The main walk computes shared ancestors first. Each
remaining range owns at most 256 target steps. The per-target sum stays
in pattern order. Allocation or thread limits can reduce the width.
Shared DTL workers, explicit memory or CPU limits and incompatible
caches retain ordinary scheduling.

The direct 160,000-placement test checks candidate results at 8, 16,
32 and 64 requests, resource failures and interruption. The integrated
Mac build passed 93/93 tests and the Shirokane build (job `137575188`)
passed 84/84. Both use Release with reference tests off. See the
[JC comparison](../five_method_comparison.md) for the binary digest and
all five methods.

Mac timings compare A = `4c66de80` and B = `c41039a5` on the same
M2 Max. Each run requested 16 threads on 12 physical cores. These
measure an algorithm change under oversubscription. Physical scaling
needs the pinned cluster comparisons. Use the deep LG inputs above,
fixed parameters and branches, positive transfer, η = 0, fixed root,
an unrestricted SPR pass and a 1,301,000 evaluation limit. The initial
split and the terminal rescue are inactive.

| Case | Order | Wall s A / B | CPU s A / B | Peak GiB A / B | Midpoint s A / B | J | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic | BA | 51.50 / 23.48 | 166.43 / 87.50 | 19.812 / 11.860 | 32.66 / 4.78 | −4247386.085969 | 190 |
| Skew | AB | 55.33 / 24.03 | 169.44 / 91.30 | 19.749 / 11.779 | 33.93 / 5.86 | −4184098.128546 | 450 |

All four searches returned exit 6 at the evaluation limit, with no
failures, timeouts or missing results. Wall fell 54.4% and 56.6%.
Each pair matched on scores, component likelihoods, tree including
lengths, RF, trace, model, search and reconciliation state. Internal
work changed. B screened 1,122,110 and 1,089,153 targets early. Skew
recorded 1,280,298 versus 1,280,910 dominated bounds. Structured solve
counts also differed. This comparison includes enabling the screen and
does not isolate the effect of splitting ranges.

One additional Mosaic AB pair enabled ML and branch fitting at a
2,581,000 evaluation cap, still on the Mac at 16 threads. Both arms
were partial at the cap. They matched on the same scientific fields
with J = −4247386.045949 and RF 190. Wall fell 10.4% (259.18 / 232.24 s),
CPU was 541.49 / 453.01 s, peak RSS was 15.090 / 7.368 GiB and
midpoint time was 34.89 / 8.60 s. This single order provides no estimate
of variation. At eight pinned cores, where the new wide path is inactive,
the first Shirokane control pair (`137575192.1`, Mosaic, 6,421,000
evaluations) also matched on tree, trace, J and RF. Both runs were
partial at 226.66 / 229.96 s with peak RSS 7.226 / 7.228 GiB.

The fixed-parameter X1-B control used the fitted GTR+R4 model, positive
fixed η, 1,536 sites and the same 16 threads. One setup request combined
fixed parameters with an ML-only sequence seed option. It stopped before
inference with exit 3. Removing the two inactive ML options gave ten
partial searches at their evaluation caps, with no timeouts or missing
outputs. Every pair reproduced the tree, scores, trace, search, model and
reconciliation digest. All returned RF 4 to truth. The 1,301,000-evaluation
pilot took 5.01 / 5.25 s (A / B). With fixed branches at 32,021,000
evaluations, AB and BA took 6.61 / 7.00 and 7.06 / 6.96 s. With branch
optimization at 6,421,000, AB and BA took 23.61 / 24.42 and
25.08 / 24.46 s. The latter two pairs used 7.88–7.89 GiB peak.
The zero-support shortcut skipped 6,146,896 sequence checks per run
in the latter control. These timings show no convincing DNA gain.

## Normal stops on Shirokane

Jobs `137575126` and `137575127` compare A = `999aba04` and
B = `4c66de80` on shared Xeon 6966P-C nodes. Each task pinned both
arms to the same eight physical cores in succession. Both requested
DTLX ML, seed zero, at most 10¹² evaluations and 100,000 rounds.
The tables report process wall and CPU seconds and process peak RSS.
The scheduler can place different tasks on different nodes.

### Fitted X1 starts

The 10,000-tip simulations have 1,000 species and 768 amino acid sites
(X1-A) or 1,536 DNA sites (X1-B). The runs used the fitted tree, DTL
rates and substitution parameters, fixed root and η, no sequence seed,
NNI and no restart. The external timeout was 8,000 s per arm.
All eight runs stopped normally. Zero partial, missing, failed or timed-out
runs. In all four pairs only runtime and invocation fields differed.
This includes equality of sequence and reconciliation scores, fitted
parameters, tree including lengths, trace and charged work. Mutual RF
was zero. The two orders reproduced the same endpoint for each input.

| Simulation | Order | Wall A / B | CPU A / B | Peak GiB A / B | J | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| X1-A LG+R4 | AB | 1832.91 / 1239.94 | 4056.75 / 3952.58 | 5.865 / 15.867 | −4208431.176458 | 16 |
| X1-A LG+R4 | BA | 1704.71 / 1481.81 | 3987.28 / 4252.72 | 5.866 / 15.869 | −4208431.176458 | 16 |
| X1-B GTR+R4 | BA | 918.47 / 665.40 | 1424.74 / 1402.45 | 2.915 / 7.493 | −6647158.920293 | 4 |
| X1-B GTR+R4 | AB | 845.65 / 582.61 | 1413.35 / 1411.05 | 2.914 / 7.491 | −6647158.920293 | 4 |

Each LG search used 40 final proposals and 7,466,719 evaluations.
Each DNA search used 80 and 10,654,949. Total wall fell 23.06% on
LG and 29.26% on DNA. Across all four pairs wall fell 25.12% and CPU
rose 1.26%. The speed gain uses spare cores and more RAM. These fits
exclude initial tree construction, all-root SPR and automatic η.

### All-root real orthogroups

The Triphyophyllum panel covers ten orthogroups, each with DNA and
protein alignments. Both arms request screened sequence starts,
automatic η, all roots, adaptive radius-four staging followed by
unrestricted SPR, Viterbi output and a 30,000 s external timeout per arm.
At 10:55 JST on 29 December, 4/20 tasks had complete pairs (8/8 normal,
zero partial, failed or timed-out in these pairs). Six tasks were in
progress and ten waiting. Their 32 runs are excluded until both arms
in each task can be checked together.

| OG | Tips × sites | Model | Order | Wall A / B | Peak GiB A / B | J | D / T / X |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: |
| OG0000065 | 407 × 1803 | GTR+R4 | BA | 1292.19 / 1353.46 | 0.756 / 0.755 | −83026.126598 | 391 / 14 / 154 |
| OG0000067 | 401 × 1500 | GTR+R4 | AB | 1300.49 / 1169.29 | 0.814 / 0.822 | −272855.536227 | 399 / 0 / 150 |
| OG0000065 | 407 × 601 | LG+R4 | AB | 521.37 / 507.70 | 1.873 / 1.872 | −59964.394954 | 388 / 17 / 157 |
| OG0000067 | 401 × 500 | LG+R4 | BA | 570.05 / 566.28 | 1.914 / 1.903 | −192633.687401 | 399 / 0 / 154 |

Both arms matched on tree, component scores, model, search, trace and
event output after excluding elapsed time. Losses are marginalized.
Real OGs have no truth tree. Mutual RF was zero. None used a final
rescue candidate. The observed wall changes range from 4.74% slower
to 10.09% faster and give little evidence about the new code paths.

### Pending full searches and resource limit

The first 10,000-tip all-root attempt (`137575128.1`, X1-B, A) completed
the optimizer but failed in optional Viterbi reconstruction with exit 5
after 2,123.37 s (11.416 GiB). The paired B never started. The CLI uses
the default 8,000,000-cell ceiling in `include/aioi/history.hpp`.
Each observed leaf and join needs one row of species states. Even before
additional X histories, 19,999 × 1,999 = 39,978,001 cells are necessary
on all four large inputs. The remaining five tasks in `137575128` and
`137575200` were stopped. No duration or score from these six
incomplete pairs is used in a speed or accuracy comparison.

The six replacements have identical plans except for
`--traceback-mode off` in both arms. This removes event output from the
large simulations while retaining the summed reconciliation likelihood.
Job `137575671` uses the two X1 inputs in both orders, 30,000 s per arm,
comparing `999aba04` with `4c66de80`. Job `137575672` compares
`999aba04` with the integrated trial on Mosaic and Skew (one pair
each, 76,000 s per arm). At 11:02 JST three replacements were running
and three were queued. There were no complete all-root pairs at 10,000
tips. The 16-, 32- and 64-core cluster tests were also queued.
