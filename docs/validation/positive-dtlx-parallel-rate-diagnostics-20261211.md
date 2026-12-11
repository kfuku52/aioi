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
