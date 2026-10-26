# AA transition product-reuse trial (2026-10-26)

**Rejected: no runtime change from this trial is adopted.** On the tested main
`989f37b2968d18d1ba234b8561191229efc58194` (0.1.16-dev), the unpublished
0.1.17-dev candidate reduced AA full-inference wall time by at most 0.6%.
All four AA model/series medians missed the preregistered 5% threshold. The
candidate is identified by its source and binary hashes, separately from any
subsequent published version carrying the same version string.

The proposal shared the rounded product
`eigenvectors[i,k] * exp(eigenvalues[k] * length)` across output columns in a
20-state transition matrix, reducing this first product from 8000 to 400
multiplications per nonzero branch and replacing a temporary heap vector with
two stack arrays. Each entry kept the original second multiplication,
accumulation, frequency scaling and probability checks. The proposed regression
covered LG/WAG, Gamma/invariant variants, signed zero, subnormal/tiny and long
branches. Both code and regression remain a reviewable **unapplied**
[proposal patch](../benchmarks/aa_transition_20261026/proposal.patch).

## Matched full inference

Two series each used one warmup pair and seven alternating measured pairs per
condition: 160/160 commands succeeded; 80/80 output pairs matched exactly,
including 10 warmup pairs. Scientific JSON (excluding only invocation/version
identity and measured times), final trees, search traces and counted work match.
The control compiled the complete likelihood translation unit with only the
17-line proposal removed, using the exact release flags, other objects and
libraries. A link map excludes the candidate archive member; CPU-plugin hashes
and the collector's library-layout link are explicit.

DNA selected the largest standing 100-site fixture by metadata (20 genes), using
DL/DTL/DTLX. AA selected the smallest preserved AA fixture (8 genes, 1024 sites),
fitted explicitly as LG+G4+I and WAG under DL. No selection used accuracy or
observed timing. Each series required AA wall ratios <=.95, DNA ratios <=1.05,
and every peak-RSS ratio <=1.10. Warmups are excluded below; each cell has 14
measured pairs. Ratios are candidate/control; CPU and absolute resource values
are retained in the [complete trial readout](validation/aa-transition-delivery-20261026/trial.json).

| Condition | Wall ratio series1 | Wall ratio series2 | Peak-RSS ratio series1 / series2 |
|---|---:|---:|---:|
| standing-aioi_DL | 0.996831 | 1.006003 | 0.988391 / 0.991611 |
| standing-aioi_DTL | 0.999826 | 1.001035 | 0.998296 / 0.998299 |
| standing-aioi_DTLX | 1.002986 | 1.005450 | 0.998634 / 0.990489 |
| AA-LG+G4+I-aioi_DL | 0.996966 | 0.994460 | 1.001280 / 1.002137 |
| AA-WAG-aioi_DL | 0.994162 | 1.000369 | 1.055718 / 0.931727 |

All six DNA and all ten memory gates passed; all four AA speed gates failed.
These shared-host repeated-fixture observations do not establish a general
speed gain, new independent accuracy evidence, maximum-scale convergence or a
Linux/AVX result. Earlier local results from older source are not used to
justify adoption on this tested main.

## Candidate checks and retained attempts

macOS arm64 Release native 64/64, reference-enabled 79/79, scalar 64/64,
Debug-O1 ASan/UBSan 64/64 and both installed-version contracts passed.
LeakSanitizer was disabled on Apple ASan; no Linux/LSan check is claimed.
The candidate's complete standing five-method comparison succeeded 560/560
(112 inputs, 20 families), with 112/112 complete common inputs and zero reused or
imported executions. Every method has 112 success and zero partial, failed,
timeout, missing or other rows. Independent audit checked 560 complete cache
inventories/commands/RSS values, 1120 RF values and 336 native schema/budget/trace
records. Additional schema/independent SciPy sequence checks cover 496 native
records (160 paired and 336 standing), maximum absolute sequence error
`1.6370904631912708e-11`. These audits establish correctness within the tested
scope; they do not turn the failed performance gate into adoption.

The initial collector preflight could not resolve the external control's
`@rpath` library before any timing. An explicit link to the identical build
libraries repaired the fixture; validated source/binary hashes and original
compile/link commands were rechecked, without repeating passed tests. A prior
0.1.16-dev integration attempt was superseded when main advanced: 115 successful
CLI commands, 1 cancelled inflight and 44 not run remain separate; its 560 planned
five-method commands were not run. Original receipts, executed helper sources,
source snapshots and raw results are retained locally under the paths and hashes
in the evidence. Neither interrupted nor rejected runs are erased.

This publication adds no runtime or test change relative to its own recorded
main base; native source changes are software-version metadata only. That final
base can include subsequent independent main updates. The final publication
binary and its new standing comparison are recorded separately.
[Reproduction and exact controls](../benchmarks/aa_transition_20261026/README.md).

## Final publication evidence

Publication 0.1.18-dev uses main `21363d8a0d8a49a7aef728fe1dadfbe8c12fe782`
as its fixed base. Every native source/test/schema file matches that base after
normalizing software-version metadata. The rejected implementation and its
extra test remain unapplied. Release native 64/64, reference-enabled 79/79 and
the installed version contract pass. All 21 preserved specification files match
their manifest. The final actual binary's separate standing comparison succeeds
560/560, 112 complete common inputs/20 families, no reuse/import and zero
partial/failed/timeout/missing/other rows. 336 final native records pass independent
sequence checks, maximum absolute error `1.1823431123048067e-11`.
These final checks are separate from the rejected candidate's scalar/sanitizer
runs. [Final receipt](validation/aa-transition-delivery-20261026/final-publication.json)
and [all-five readout](five_method_comparison.md) retain the commands and limits.
