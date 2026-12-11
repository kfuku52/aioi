# Parallel changed-rate diagnostics for positive-eta DTLX

The changed duplication, transfer and loss points in post-search diagnostics
now use up to four workers when constant undated DTLX estimates land above
eta zero, with at least 8,192 gene copies, 1,999 species-tree nodes and the
default memory policy. The same path applies when eta was held fixed at a
positive value. Each changed-rate point has a private reconciliation backend.
The report consumes results in parameter and coordinate order, retaining
the existing counts, null feasibility markers and error order. The search
and independent final verification are unaffected.

## Paired Shirokane CLI tests

The GNU 13.2 AArch64 Release jobs pinned eight physical cores per pair and
used the registered X1 holdouts, each with 10,000 copies and 1,000 species.
The runs fit the rates with fixed positive eta, a fixed root, SPR and a
common evaluation ceiling from the same initial tree. Each comparison
returned a separately verified endpoint after hitting its evaluation limit.

| Job and input | Workers in diagnostics | Diagnostic wall s | Total wall s | Process CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| 135267127, X1 B, GTR+R4, 1,536 nt | 1 | 398.17 | 703.02 | 341.81 | 2730.56 |
| Same | 2 | 207.01 | 511.57 | 342.78 | 2730.62 |
| Same | 4 | 103.66 | 411.41 | 343.19 | 2730.62 |
| 135267129, X1 A, LG+R4, 768 aa | 1 | 134.08 | 318.84 | 646.14 | 5531.31 |
| Same | 2 | 76.93 | 266.67 | 640.62 | 5531.31 |
| Same | 4 | 39.03 | 225.50 | 644.90 | 5531.25 |

All 19 diagnostic values and markers, the fitted model, component and joint
likelihoods, output trees and search traces matched. GTR+R4 used 240,000
evaluations, with RF 128 and joint log-likelihood −6,908,240.667817233.
LG+R4 used 239,999, with RF 122 and joint log-likelihood −4,269,888.597625514.
Mean competing core activity within each pair was approximately 5.2–5.3
cores for GTR+R4 and 0.0–0.2 for LG+R4. The comparable wall reductions
describe these capped analyses. GNU peak RSS measures the complete process.
The job receipts and independently matched archive member digests are under
`aioi-20261211-cycle.5AsO8jEE/results` on Shirokane. Native job 135268214
passed all 78 CTests with the installed header-only change. The installed
GTR+R4 repeat (135268215) reproduced all 19 points, RF 128 and the
240,000-evaluation endpoint. Diagnostic time was 432.01 → 112.39 seconds
and whole wall was 758.77 → 437.40 seconds with identical 2730.62 MiB
peak RSS in both arms. The candidate-first LG+R4 repeat (135268216)
reproduced all 19 points, RF 122 and the 239,999-evaluation endpoint.
Diagnostic time was 135.10 → 38.96 seconds and whole wall was 308.50 →
211.73 seconds with 5531.31 → 5531.25 MiB peak RSS.

## Regression verification

The integrated macOS Release/reference build passed 111 CTests. A focused
ASan/UBSan build passed both rate-reuse and SPR compatibility tests. The
standing comparison independently verified 560 commands and inventories,
336 search contracts and 1,120 RF values. All 336 paired fitted results and
search traces matched the preceding standing run.
[Standing regression](../five_method_comparison.md)

## Overlap the positive fitted-eta slice

At a positive estimated eta, the eligible conditional eta slice uses a
private backend while three other lanes score the changed DTL rates.
The path applies to 10,000-copy constant undated GTR+R4 or LG+R4 DTLX
with 1,999 species-tree nodes, four available diagnostic workers, the
default memory policy and default rounding. Parameter trial order and
the first reported diagnostic error follow the existing report order.

The Shirokane CLI comparisons use automatic eta, eight pinned cores
and a 120-evaluation limit. Both arms return a verified endpoint with
eta 0.05 and identical model, likelihood, tree, trace and RF. All 24
reported diagnostic values and feasibility markers match. These short
runs exercise the positive diagnostic branch at a controlled endpoint.

| Job | Input | Diagnostic wall s | Total wall s | CPU s | Peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135270302 | X1 B GTR+R4, 1,536 nt | 117.53 → 80.41 | 203.05 → 165.75 | 387.68 → 390.38 | 8810.19 → 8808.00 | 128 |
| 135270304 | X1 A LG+R4, 768 aa | 118.16 → 79.60 | 365.88 → 320.52 | 662.86 → 658.16 | 6458.81 → 6458.75 | 122 |

The LG pair ran candidate-first. Frozen-tree checks 135267568 and
135267569 agreed at all 25 diagnostics with eta 0.57. Native automatic
eta checks 135268725, 135268727 and 135269252 returned eta zero and
reproduced the corresponding diagnostics. The native executable
passed 78 CTests and all 560 standing runs.

## Transfer slices from a zero-transfer fit

In jobs 135281612 and 135281613, the 10,000-copy X1 B GTR+R4 and
X1 A LG+R4 runs kept fitted transfer at zero and eta fixed at 0.35
and 0.45. Both matched the preceding 120-evaluation endpoints,
including 19 reported rate slices. Evaluating transfer 0.01 and 0.1
on the fitted trees took 17.6–17.7 seconds each and overlapped in
the current schedule. Constructing either private backend took about
0.01 seconds. Each of the other changed-rate evaluations took less
than 0.09 seconds. The experiments verified their archive and member
digests and retained RF 128 and 122.

Widening the changed-rate worker ceiling from four to eight in
jobs 135281232 and 135281233 reproduced all fitted outputs but
left diagnostic wall at 17.64 → 17.79 seconds for GTR+R4 and
17.62 → 17.49 for LG+R4. This schedule remains experimental.

## Reuse joins of two observations from the same species

The fixed-tree evaluator can reuse an ordered raw join whose two
operands are the same mapped tip observation. The per-evaluation
table holds at most one row per observed species. X1 mixture weights,
species-copy corrections and rate-dependent solves use the existing
arithmetic. The independent final verifier remains unchanged.

Each comparison pinned eight physical cores on Shirokane pca20,
kept fitted transfer at zero and ended at 120 evaluations. All
19 rate diagnostics, fitted models, likelihoods, trees and ordered
traces matched. The transfer slices still evaluated their nonzero
rates. The DNA candidate ran second and the protein candidate first.

| Job | Input | Diagnostic wall s | Whole wall s | CPU s | GNU peak RSS MiB | RF |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135282065 | X1 B GTR+R4 | 31.19 → 26.14 | 104.21 → 95.76 | 136.78 → 129.91 | 8668.19 → 8687.25 | 128 |
| 135282067 | X1 A LG+R4 | 31.52 → 28.53 | 256.75 → 253.01 | 396.65 → 388.91 | 5319.12 → 5345.31 | 122 |

Competing activity was 3.50 → 3.47 and 3.43 → 3.46 equivalent
cores. The GTR+R4 run reused 13,930 raw joins and spent 37.34 →
31.62 seconds in timed linear solves across all diagnostic and
inference activity. A matched M2 Max GTR+R4 pair took 2.17 → 1.93
seconds for diagnostics and 16.82 → 16.38 seconds overall.
The matched M2 Max LG+R4 pair took 2.28 → 1.99 seconds for
diagnostics and 141.08 → 138.90 seconds overall. Fitted models,
rate slices, trees and traces matched for both Mac pairs.

All listed Shirokane output digests passed independent checks. The
native build passed 78 CTests (135282064). The macOS build passed
111 CTests and the five-method comparison verified all 560 rows.
[Standing comparison](../five_method_comparison.md)

## Two workers for each nonzero transfer diagnostic

On eligible GNU 13 AArch64 Release runs, each nonzero transfer
point of a zero-transfer fit can split its rooted X1 recurrence
between two workers. The two points overlap with the other changed
rates. The recurrence combines terms in their original order and
releases intermediate rows after their last consumer. This applies to
ordinary CLI diagnostics for 10,000-copy, 1,000-species GTR+R4 or
LG+R4 analyses at positive eta, with the default memory and rounding
policies and at least eight requested threads. The fitted result and
independent verifier use the same evaluation paths as before.

These fixed-root, fixed-branch pairs used eight pinned Shirokane cores
and 120 search evaluations. Every rate slice, the fitted model, the
tree with branch lengths, likelihoods, RF and the ordered trace matched.
The GTR+R4 baseline ran first on pca32 and the LG+R4 candidate ran first
on pca27. Other CPU activity averaged 1.05 → 0.91 and 1.63 → 2.17
equivalent pinned cores, respectively.

| Job | Input | Diagnostic wall s | Whole wall s | CPU s | Peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135283546 | X1 B GTR+R4, 1,536 nt, eta 0.35 | 15.74 → 8.22 | 43.01 → 35.75 | 123.85 → 123.49 | 3962.06 → 4027.00 | 128 |
| 135283548 | X1 A LG+R4, 768 aa, eta 0.45 | 15.58 → 8.26 | 130.63 → 124.87 | 375.24 → 378.20 | 5338.19 → 5488.25 | 122 |

Both pairs returned the same 19 diagnostic points and verified partial
trees after reaching the evaluation limit. The candidate native build
135283545 passed 78 CTests. The integrated macOS Release/reference build
passed 111 CTests and verified the [560 standing fits](../five_method_comparison.md).

### GNU AArch64 standing comparison

Shirokane job 135283820 verified the one-worker, 60-second JC suite
on Neoverse-N1 core 65 at pca12. The baseline completed 560 fresh
runs from December 11 at 23:22:08 JST to December 12 at 00:05:39.
The candidate completed 336 fresh aioi runs from 00:07:26 to 00:43:08
and reused the 224 exact GeneRax keys and inventories from its paired
baseline. Each arm completed 560 of 560 planned runs. Missing,
unavailable, failed, partial and timed-out counts were zero. The
independent audit verified all 1,120 RF values per arm. All 560
scientific rows and 336 paired aioi fits, diagnostics and ordered
traces matched between builds. The wall ceiling permits different
elapsed times and evaluation counts.

| Method | Version | Candidate success / planned | Reused | Normalized unrooted RF | Candidate family-mean wall s | Candidate family-mean peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 2.1.3 | 112 / 112 | 112 | 0.1300 | 2.1158 | 11.92 |
| GeneRax DTL | 2.1.3 | 112 / 112 | 112 | 0.0939 | 2.1482 | 12.43 |
| aioi DL | 0.1.56-dev | 112 / 112 | 0 | 0.1336 | 3.0928 | 10.15 |
| aioi DTL | 0.1.56-dev | 112 / 112 | 0 | 0.1046 | 3.4211 | 10.22 |
| aioi DTLX | 0.1.56-dev | 112 / 112 | 0 | 0.0866 | 11.7840 | 11.38 |

## Smaller positive-rate diagnostic workloads

A separate admission experiment enabled up to four changed-rate
workers from 500 gene tips and 999 species-tree nodes. On macOS,
two order-reversed runs per arm preserved the full 3,431-evaluation
GTR+R4 and 2,562-evaluation LG+R4 outputs. At 500 tips, mean diagnostic
wall was 0.88 → 0.36 seconds for DNA and 0.40 → 0.15 for protein.
Whole elapsed was 40.02 → 39.25 seconds and 28.25 → 28.67,
respectively. Arm-maximum RSS was 857.88 → 918.73 MiB for DNA and
1412.28 → 1456.20 MiB for protein.

On Shirokane, the GTR+R4 pair 135270375 preserved 3,397 evaluations
and all 19 diagnostics. The diagnostic phase took 7.07 → 2.62
seconds and whole elapsed 166.24 → 162.09. Peak RSS rose from
499.94 to 684.50 MiB. The LG+R4 pair 135270376 matched 2,572
evaluations and all 19 diagnostics. Diagnostics took
48.79 → 16.33 seconds, while competing load increased from 4.25
to 5.43 core equivalents and whole wall increased.

At 2,048 LG+R4 tips, the four macOS runs hit the 720-second search
ceiling and returned the same incumbent likelihood at different
evaluation counts. Their diagnostic means were 1.22 → 0.37 seconds.
The smaller-workload dispatch remains experimental because its
whole-run savings were inconsistent and peak memory could rise.
