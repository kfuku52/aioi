# Reusing a single species state for NNI

With complete detection and zero transfer and loss, any possible
gene clade is supported at its species LCA. The existing SPR scorer
can therefore evaluate both alternatives of an NNI with its own
five X1 terms, retaining their order. The cache belongs to a
candidate cursor. A new cursor or a gap in revisions rebuilds the
postorder. Adjacent revisions only update affected ancestors.

The new NNI path requires a cached scan, positive η held constant
during the scan, at least 4,096 tips and four scoring workers,
standard cache settings, and no MAD, memory or CPU limit. Wall
limits remain available. General DTLX retains its existing paths.
Direct tests also cover η = 0 and 1, repeated views, a switch from
SPR to NNI and skipped proposals against a full evaluation.

## Measurements on December 20, 2026

The two [simulation B inputs](../../benchmarks/model_transfer/lossless_spr_20261219.json)
have 10,000 tips in 1,000 species and 768 DNA or 256 amino acid
sites. Each pair ran serially on eight Shirokane Neoverse-N1 cores
with GCC 13.2 Release, aioi 0.1.57-dev, GTR+R4 or LG+R4 and DTLX.
The root, branch lengths and model parameters were fixed. We kept
the suite inputs and model arguments and allowed 10¹² evaluations
and 100,000 rounds. A and B refer to the original and changed
binaries. AB and BA give the execution order. Arrows show A → B.
Speed ratio is A wall time divided by B wall time. Other cores
estimates concurrent use of the assigned CPUs.

All six pairs reached absence of an improving tested move.
Within each pair, the score components, fitted state, tree with
lengths, trace and evaluation count matched exactly. The distinct
endpoints passed BEAGLE replay within 10⁻⁸. Identical endpoint
and evaluation inputs can share a replay result. All search times
are fresh. Each table reports RF between the two trees and RF to
the starting and simulation trees.

NNI alone used a wall ceiling of 3,300 seconds per run with NNI
batching off. Unrestricted SPR used 10,800 seconds per run with
NNI batching on. Each comparison keeps the search policy fixed.
The NNI-only protein result is a different local optimum from the
SPR run. Reducing the cost of NNI has a much smaller impact on
overall time when the search also scans billions of SPR placements.

### NNI only

Build 136545017, 4/4 pairs verified. Binaries `52b4988368209d98` → `4c4ff83dc36e3744`.

| Job | Input | Order | Rounds | Evaluations | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136545019.1 | B DNA | AB | 4 → 4 | 79,985 → 79,985 | 21.02 → 7.54 | 32.56 → 18.76 | 2,333.75 → 2,316.06 | 0.96 → 0.77 | 2.788× |
| 136545019.2 | B DNA | BA | 4 → 4 | 79,985 → 79,985 | 21.01 → 7.71 | 32.60 → 18.25 | 2,333.88 → 2,318.25 | 1.05 → 0.91 | 2.725× |
| 136545021.3 | B AA | BA | 45 → 45 | 899,821 → 899,821 | 278.81 → 121.84 | 912.97 → 761.31 | 3,963.19 → 3,959.94 | 0.63 → 0.25 | 2.288× |
| 136545021.4 | B AA | AB | 45 → 45 | 899,821 → 899,821 | 280.00 → 115.43 | 934.33 → 754.63 | 3,962.75 → 3,961.19 | 0.43 → 0.09 | 2.426× |

| Input | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Pair RF | Same trace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| B DNA | -2,791,163.170169 | -23,356.990484 | -2,814,520.160653 | 6 | 48 | 0 | yes |
| B DNA | -2,791,163.170169 | -23,356.990484 | -2,814,520.160653 | 6 | 48 | 0 | yes |
| B AA | -1,281,064.739164 | -23,356.898762 | -1,304,421.637926 | 88 | 162 | 0 | yes |
| B AA | -1,281,064.739164 | -23,356.898762 | -1,304,421.637926 | 88 | 162 | 0 | yes |

| Job | Reconciliation evaluation s | Peak RSS change MiB |
| --- | ---: | ---: |
| 136545019.1 | 15.837 → 2.513 | -17.69 |
| 136545019.2 | 15.923 → 2.343 | -15.63 |
| 136545021.3 | 150.841 → 6.266 | -3.25 |
| 136545021.4 | 159.309 → 5.818 | -1.56 |

### NNI with unrestricted SPR

Build 136540745, 2/2 pairs verified. Binaries `52b4988368209d98` → `4c4ff83dc36e3744`.

| Job | Input | Order | Rounds | Evaluations | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136540746.1 | B DNA | AB | 2 → 2 | 799,117,954 → 799,117,954 | 54.09 → 48.07 | 170.18 → 164.70 | 4,461.56 → 4,451.12 | 0.37 → 0.26 | 1.125× |
| 136540747.2 | B AA | AB | 10 → 10 | 3,995,589,146 → 3,995,589,146 | 715.00 → 707.44 | 3,520.19 → 3,486.26 | 7,790.38 → 7,790.38 | 0.18 → 0.30 | 1.011× |

| Input | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Pair RF | Same trace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| B DNA | -2,791,163.170169 | -23,356.990484 | -2,814,520.160653 | 6 | 48 | 0 | yes |
| B AA | -1,281,057.215162 | -23,356.917889 | -1,304,414.133051 | 100 | 174 | 0 | yes |

| Job | Reconciliation evaluation s | Peak RSS change MiB |
| --- | ---: | ---: |
| 136540746.1 | 11.003 → 4.296 | -10.44 |
| 136540747.2 | 44.905 → 14.248 | +0.00 |
