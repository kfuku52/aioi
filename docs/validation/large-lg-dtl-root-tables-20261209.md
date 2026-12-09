# All-edge root tables for large LG+R4 trees

For eligible undated LG+R4 searches at eta zero, aioi can calculate
the reconciliation scores of the incumbent's or a candidate's root
placements from shared directional partials. A regular score resolves
roots whose table scores can affect the decision. Positive-transfer
runs use the existing structured directional recurrence. At transfer
zero, a directional row stores only the ancestor path of its species
support. This path uses the same recurrence and final summation order
as the ordinary compact evaluator.

## Fixed-work native search

The source baseline is aioi 0.1.53-dev at `abb94096`. Each reciprocal
pair used the same Apple arm64 Mac, requested eight workers, and used
LG+R4 on one signed 10,000-copy, 1,000-species, 256-column simulation.
The frozen-parameter C++ replay invokes the ordinary search entry
point with branch fitting off and transfer .01. Each of the 12 arms
charged 19,998 evaluations, consisting of the incumbent and 19,997
root candidates, then reached the evaluation limit. Full science
output, rooted trees with lengths and search accounting matched byte
for byte in each pair.

| Signed family | Median wall s baseline → table | Median peak RSS MiB baseline → table | Native joint log likelihood | True-tree RF |
| --- | ---: | ---: | ---: | ---: |
| A, LG+R4 | 5.267 → 3.541 | 2,119.03 → 2,300.56 | −1,348,288.0830246678 | 106 |
| C, LG+R4 | 4.601 → 3.149 | 2,123.94 → 2,301.91 | −1,307,679.0380289671 | 114 |

All six elapsed pairs shortened. In both families, the new path
recorded one table construction and two ordinary root rechecks,
covering the same 19,997 root candidates as the baseline. The
maximum discrepancy for any unconfirmed table score in the paired
positive-transfer replays was 3.64e-12 log units. The selected roots
matched exactly.

## Candidate roots and transfer zero

Three additional C replays evaluated all 19,997 roots after
independently materializing NNI candidates at offsets 0, 5,000 and
15,000. Ordered scanning plus ordinary cutoff rechecks took
3.981 → 2.635, 3.864 → 1.491 and 3.894 → 1.570 seconds. The selected
roots and their exact joint scores matched. At transfer zero, the
full ordered scans of fitted B and C trees agreed at every root.
Their median wall fell from 0.0732 to 0.0355 seconds and from 0.0683
to 0.0360 seconds. The regression tests cover full scans and capped
prefixes with copies in the entire species tree or a strict species
subtree.

A branch-enabled native search replay on simulation C also exercised
the complete candidate-refinement path. Both arms stopped after one
round and charged 1,566,298 evaluations, 19,996 topology candidates
and 139,979 root candidates. Sequence, reconciliation and total
scores, the branch-labelled rooted tree and the trace byte-matched.
Joint log likelihood was −1,280,096.1781129474 and true-tree RF was
46. In this single same-Mac pair, search wall fell from 211.50 to
176.87 seconds, the root-scoring phase fell from 39.65 to 8.96
seconds, and peak RSS rose from 2,801.20 to 2,984.92 MiB.

The underlying commands, product hashes and replays are in
`/opt/benchmark/user/local-benchmarks/aioi-lg-root-table-20261209.fjpboAs3`.
The integrated Mac Release/reference build passed all 101 CTests.

## Adaptive searches

SHIROKANE array 135008513 compares candidate-only, incumbent-only
and combined root table admission on A/C. Its matched caps are
4.6 million evaluations and 1,200 search seconds per arm. The D/E
holdout is 135010029. The first holdout submission 135009005 was
withdrawn while queued to support the cluster Python 3.6 runner. Each holdout pair uses the original signed
start A with the same 4.6-million-evaluation ceiling and a
1,800-second search ceiling. These longer runs were pending at
adoption. Earlier attempts whose build could not configure the
optional benchmark sources have separate receipts and no inference
measurements.
