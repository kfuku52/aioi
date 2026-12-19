# SPR placement scores with zero transfer and loss, December 19, 2026

## Scope

Under complete detection with zero transfer and loss, a possible clade
maps to the lowest common ancestor of its mapped tips. Two subclades
can join by duplication in the same species or by speciation at their
immediate common parent. Each X1 rotation preserves the descendant set.
The compatibility test keeps a placement if any allowed grouping can
contribute. A child that cannot contribute on its own can still be
bypassed in a rotation, so the test also checks the two grandchildren
against the other child. At η = 1 only a pair of tips retains the
direct join. A change in η invalidates stored compatibility states.

This extends the [η = 0 test](zero-transfer-spr-20261207.md) to
positive η. At least 511 species-tree nodes and 8,191 gene-tree nodes
are required. When eligible, the search also shares four-category
FreeRate sequence computations across targets of each unrestricted
cut. It still scores sequences for the component shortlists and
rechecks close competitors using the ordinary objective.

## Paired fixed-work measurements

We used Simulation B from the [starting-value study](../../benchmarks/model_transfer/README.md),
with 10,000 tips from 1,000 species and either 768 DNA sites or 256
amino acid sites. The starting trees and fitted parameters are the
ordinary 24-hour endpoints of jobs 135938606.25 and 135938606.26.
Both fits had zero transfer and loss. Their η estimates were 0.01470
and 0.01271. The [replay settings](../../benchmarks/model_transfer/lossless_spr_20261219.json)
record input hashes, CLI arguments, build hashes and job order. Run
each argument set in a separate directory with its inputs under
`data/<dataset>`. The study workspace retains the alignments.

Build 136424427 used GCC 13.2.0 Release on Shirokane. A was
`87c54b33` and B added the compatibility test and sequence batching.
Both were aioi 0.1.57-dev. Each pair ran serially on the same eight
physical cores on December 19 JST. We fixed the root, branch lengths
and all parameters, and allowed one round of SPR with no radius limit,
180,000 evaluations and a 2,500 s search ceiling. **All 8 runs reached
the evaluation cap** with no missing, failed or timed-out runs.
None reached ordinary stopping.

| Job | Model | CPU | Order | Wall s A → B | CPU s A → B | Peak RSS MiB A → B | Other busy cores A → B |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| 136424428.23 | GTR+R4 | Xeon 6966P-C | BA | 219.47 → 10.59 | 218.31 → 20.14 | 2308.75 → 2443.45 | 4.17 → 2.62 |
| 136424429.23 | GTR+R4 | Xeon 6966P-C | AB | 224.72 → 11.33 | 223.75 → 20.66 | 2309.83 → 2446.45 | 3.70 → 2.60 |
| 136424431.24 | LG+R4 | EPYC 9654 | AB | 213.88 → 27.90 | 432.44 → 55.46 | 3939.36 → 4599.72 | 2.23 → 3.32 |
| 136424432.24 | LG+R4 | EPYC 9654 | BA | 267.47 → 23.32 | 481.12 → 50.62 | 3940.27 → 4599.56 | 3.30 → 1.78 |

Other busy cores estimate CPU activity on the assigned cores outside
the measured process, averaged over its wall time. Load differed across
arms. Wall and CPU time fell in all four pairs. Peak RSS grew by up to
660.36 MiB. These measurements combine the two changes and do not
estimate full ML search speed or time to convergence.

## Endpoint checks

Each B run proved a zero reconciliation likelihood in 159,961 of
160,003 SPR checks. Models, component scores, branch-labelled trees
and search traces matched in all four pairs. We checked the input,
executable and output hashes and independently evaluated all eight
trees on all sites at their fitted parameters and fixed root. The
largest absolute difference across the three scores was 1.87 × 10⁻⁹
or less.

| Model | Sequence log L | DTLX log L | Joint log L | A–B RF | RF to truth, start → end |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | −2,791,163.183049 | −23,357.001169 | −2,814,520.184217 | 0 | 42 → 44 |
| LG+R4 | −1,281,064.761406 | −23,357.087538 | −1,304,421.848944 | 0 | 74 → 76 |

Both arms made the same NNI move. RF to the simulated truth increased
by two splits in both arms. The check measures agreement with the
previous search at the selected cap.

The native reconciliation reuse test compares possible and impossible
placements against full scoring at successive η values. It covers
skipped cursor positions, forced rotations and rotations that rescue
a zero direct join. The Linux build passed 79/79 native tests.
