# Zero-transfer reconciliation during SPR

The triangular solve overwrites each output row in species postorder. The
residual check uses the saved right-hand side and the same two child terms as
the solve. This removes the second traversal while retaining the residual
tolerance. The cached inside recurrence at transfer zero and eta zero now
uses the normalized join row directly. The unit-weight X1 mixture has
exactly that row. Positive eta retains the mixture traversal.

## Fixed work

The input is the registered synthetic Simulation B from the December
10,000-copy suite. It has 1,000 species. The signed starting tree and mapping
were used with the fitted rates from the frozen GTR+R4/DTL search
(D = 0.8372800868004222, T = 0, L = 0.022207158338049683).
The benchmark evaluates reconciliation alone over ordered SPR placements.
It includes startup, cursor advancement and writing the score stream. It
does not time substitution likelihood or a complete tree search.

Shirokane job 134648180 used GCC 13.2 Release on one allocation of eight
distinct physical EPYC 9654 cores on node-e0a17. Ordinary evaluation uses one
worker for this replay. Each arm scored 8,192 placements at each offset,
with three repetitions and alternating arm order. All nine ordered streams
matched byte for byte between builds. Both runs at radius four also matched.

| SPR radius | Cursor offset | Pairs | Baseline median s | New median s | Baseline median peak RSS MiB | New median peak RSS MiB |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 0 | 3 | 3.76 | 2.81 | 85.05 | 84.45 |
| 0 | 100,000 | 3 | 3.70 | 2.74 | 84.84 | 85.68 |
| 0 | 1,000,000 | 3 | 4.01 | 3.05 | 84.75 | 84.62 |
| 4 | 0 | 1 | 2.18 | 1.63 | 85.53 | 85.13 |

The median paired elapsed reduction across the nine radius-zero runs was
25.75%. The peak RSS change varied by run. The planned positive-transfer
control used a non-subcritical rate combination and was rejected before
scoring in all three arms.

On Apple M2 Max, the same comparison at cursor offset 10,000,000 returned
identical scores in three pairs. Median wall time was 7.27 s and 6.14 s,
respectively. The median peak RSS values were 87.73 and 83.02 MiB. The
machines and offsets differ between the two experiments.

## Parallel prototype

A separate zero-transfer prototype used shared inside rows and propagated
the transpose of the triangular solver to the regraft. On Shirokane, the
1/4/8-worker arms matched their ordered outputs at each offset. The raw
prototype missed 472, 474 and 642 finite placements in the three unrestricted
windows. Its dot-product guard identifies very small or unrepresentable
mass. On Mac, rescoring those placements with the ordinary evaluator
restored all finite values in the first window. The largest absolute error
among its 8,192 values was 1.10e-11 log units. Full search ranking and
endpoints still require validation for the prototype.

## Reproduction and regression scope

The signed input manifest, runner, executable hashes, score streams and
timings are in the local study `aioi-adaptive-10k-20261207.Wl8Wlo7D`.
`score-node.sh` builds the comparison from `7be4818f` and
`014477b1`'s reconciliation delta. `score-node.py` records the complete
commands. The independent Mac probe is `score.cpp`.

The combined 0.1.50-dev validation build includes the separate adaptive SPR
and wall-budget trials. Its macOS Release build passed 101 CTests with
reference tests enabled. The standing comparison recorded 560 fresh JC
fits, with identical trees, RF and quartet metrics, objectives and eta
relative to the published 0.1.50-dev runs.

## Separate zero-transfer join pass

The normalized zero-transfer join computes the duplication product at each
species node and adds speciation at the existing binary forks. It skips the
transfer term and retains the same residual check. On Shirokane job 134648930,
three new pairs at cursor offset 100,000 and radius zero matched all ordered
scores and reduced median wall from 2.82 s to 2.59 s on top of the earlier
change. Median peak RSS was 84.81 MiB and 84.61 MiB, respectively. The valid
positive-transfer control used D = 0.19, T = 0.01 and L = 0.23. Its three
pairs matched all scores, with median wall 18.77 s and 18.73 s.

In job 134648543 task 3 the experimental parallel scorer used ordinary
evaluation for 474 of 8,192 zero-transfer placements at offset 100,000.
Every likelihood was finite when the ordinary value was finite. The
largest absolute difference was 1.10e-11. Median wall was 3.84 s in the
ordinary comparison and 0.82 s with four workers, with median peak RSS
84.79 MiB and 219.09 MiB. A complete CLI search is a separate check.

## Exact zero-likelihood SPR placements with complete detection and no loss

When transfer, loss and eta are zero and detection is complete, the
observed extinction vector is zero. The inside row for any gene clade
can then have nonzero mass in at most one species. A duplication
requires both child rows in the same species. A speciation requires
the two child rows in sibling species branches. An incompatible root
or a root outside the origin prior has zero likelihood. The screen
uses these rules to identify zero likelihoods and sends potentially
compatible placements through the ordinary reconciliation score.

The screen uses the native SPR cursor's changed nodes. It initializes
all states when a cursor changes or an evaluation skips revisions.
Admission requires the default memory policy, at least 511 species-tree
nodes and at least 8,191 gene-tree nodes. The added regression compares
against the ordinary rooted-tree scorer, exercises both outcomes and
skipped cursor revisions, and checks the positive-eta and positive-loss
controls.

The paired Shirokane experiments used eight pinned physical cores and
the verified Simulation B endpoints from the 12-hour study. GTR+R4
had 768 nucleotide columns and LG+R4 had 256 amino-acid columns.
Both fitted models used 10,000 copies across 1,000 species. The
1.2-million-evaluation prototypes matched the final tree, fitted model,
component and joint likelihoods, RF and ordered trace. GTR+R4 took
138.69 → 57.06 seconds and LG+R4 took 122.41 → 79.76 seconds.

The separate GTR+R4 audit (135284361) recomputed every screened
zero with the ordinary scorer. All 254,889 zeros agreed across 255,003
checked placements. The positive-loss LG+R4 control (135284362)
reproduced its 350,000-evaluation result with the screen unused.

The installed GNU AArch64 build (135285190) passed 78 native CTests.
Its paired CLI runs used the same fixed-work protocol and reproduced
the scores, fitted models, trees, RF and ordered traces. Both models
screened 1,178,875 zeros among 1,180,003 checked placements. Whole
process CPU and GNU peak RSS are in the table. Other activity averaged
3.11 → 3.27 equivalent pinned cores for GTR+R4 and 1.02 → 0.96
for LG+R4.

| Job | Model | Whole wall s | Reconciliation evaluation s | CPU s | Peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135285191 | GTR+R4 | 138.59 → 55.84 | 87.16 → 4.35 | 192.79 → 142.00 | 2426.69 → 2427.50 | 24 |
| 135285192 | LG+R4 | 120.93 → 80.25 | 41.82 → 2.50 | 344.82 → 304.55 | 4577.94 → 4578.75 | 44 |

The macOS Release/reference build passed 111 CTests, including the
expanded reconciliation regression. It verified [560 standing fits](../five_method_comparison.md).

### Retain mapped tip states between placements

A native SPR cursor changes edges and keeps tip labels fixed. The
no-loss screen resolves each tip to its species state when it first
sees a cursor. Consecutive placements now reuse those tip states and
update the changed internal nodes in postorder. New cursors and
gaps in the cursor sequence initialize all states again.

On macOS, an isolated comparison evaluated 1.3 million placements
from each of the two frozen 10,000-copy Simulation B trees. All
1,298,760 zero scores and every finite or zero likelihood component
matched, including a separate sample with gaps in the cursor. The
raw reconciliation phase took 0.424–0.438 → 0.157–0.158 seconds
for the GTR+R4 tree and 0.425–0.435 → 0.163–0.164 seconds for the
LG+R4 tree. The raw comparison used two observations per arm.

The 1.2-million-evaluation CLI pairs fixed the branches, substitution
model and DTL rates. Eta, transfer and loss were zero. Fit records, likelihoods,
diagnostics, trees and traces were identical. Each pair evaluated
1,180,003 screened placements and identified 1,178,875 zeros.

| Model | Reconciliation evaluation s | Whole wall s | Peak RSS MiB | RF to truth |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 1.048 → 0.808 | 14.95 → 15.11 | 2993.83 → 2969.39 | 24 |
| LG+R4 | 1.067 → 0.823 | 34.20 → 34.26 | 5063.98 → 5063.91 | 44 |

## Score possible placements when the SPR pass uses only the joint objective

An unrestricted pass without component rankings can omit the sequence
calculation for placements whose reconciliation probability is exactly
zero. A second cursor checks bounded windows in proposal order. The
ordinary midpoint kernel scores the remaining placements using the
union of their ancestor paths. It preserves the original site
summation and verifies promising joint scores through the ordinary
placement path. Dense windows return to the full batch calculation.
Every visited placement consumes one evaluation, including a certified
zero. The screen retains its complete-detection, zero-transfer,
zero-loss and zero-eta eligibility.

The fixed-model and fixed-branch pairs reused the signed 10,000-copy
Simulation B endpoints. The GTR+R4 ML pair fit branch lengths and
FreeRate coefficients before the unrestricted scan. Its initial DTL
rates were taken from the same zero-loss boundary. The two ML runs
made 29,209 branch updates and tested 931,282 topology candidates.
The matched-work results reproduced the fitted model, likelihoods,
tree with branch lengths, diagnostics and ordered trace in each pair.

| Host and model | Evaluation cap | Sequence scores omitted | Wall s | SPR midpoint s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| macOS GTR+R4, fixed | 1,200,000 | 1,178,875 | 14.20 → 5.87 | 10.14 → 1.29 | 3053.42 → 3068.31 |
| macOS LG+R4, fixed | 1,200,000 | 1,178,875 | 33.30 → 14.03 | 24.43 → 4.49 | 5069.64 → 5066.91 |
| macOS GTR+R4, ML | 1,800,000 | 910,495 | 59.89 → 53.03 | 7.89 → 0.97 | 2430.42 → 2442.78 |
| Shirokane GTR+R4, ML | 1,800,000 | 908,615 | 259.58 → 230.19 | 30.81 → 4.58 | 1687.75 → 1692.19 |
| Shirokane LG+R4, fixed | 1,200,000 | 1,178,875 | 76.57 → 40.47 | 47.48 → 10.87 | 4578.94 → 4582.44 |

The Shirokane GTR+R4 pair also ran on eight pinned Neoverse-N1
cores (135288728). Both outputs were partial at the evaluation cap,
with RF 24 to truth and the same jointly fitted objective of
−2,814,524.706457925. Each arm made 29,209 branch updates and tested
931,282 topology candidates. Process CPU was 495.29 → 408.67 seconds.
Other activity used 3.69 → 3.66 equivalent pinned cores. The baseline
ran first. Branch optimization and model fitting still took 133.05
and 78.63 seconds in the candidate, respectively.

The Shirokane LG+R4 pair ran on eight pinned Neoverse-N1 cores
(135288729). Both arms retained RF 44 to the simulated truth and
returned partial outputs at the evaluation cap. Process CPU was
279.68 → 71.68 seconds, with 1.50 → 1.14 equivalent pinned cores
occupied by other work. The candidate ran first.

Separate macOS controls returned the same likelihood in both arms at
each ceiling. At a seven-second search wall ceiling GTR+R4 processed
659,739 → 1,200,000 evaluations. At 15 seconds LG+R4 processed
339,871 → 1,200,000. At a 12-second search CPU ceiling GTR+R4 processed
179,933 → 1,200,000. Each candidate reached the common evaluation
cap. Verification ran after search in all three comparisons.

The selected midpoint audit matched all score bits at 2,716 sampled
placements per alphabet. A separate 470,000-placement fixture moved
from sparse to dense within the same scan and reproduced the fitted
state and ordered trace. Regression tests cover cancelled selected
scoring and subsequent ordinary scoring. The native GNU build
135288726 passed all 78 CTests. macOS passed all 111 CTests and
verified [560 standing fits](../five_method_comparison.md).
