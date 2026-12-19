# Grouping compatible NNIs with fixed branches and parameters

## Scope

The new opt-in accepts `--nni-batching on` during fixed FreeRate
inference with branch optimization disabled and ordinary NNI-only
search. The default for this case remains single moves. The
positive-start policy and local prefit keep their ML requirements.

A fixed scan keeps improving NNIs for the same disjoint five-node
selection already used in ML. The best single move, any better root
and near ties are still checked in ordinary order. When choosing
moves for a group the scorer also rechecks improvements close to
the acceptance threshold. It can order other members using the
cached scores. Each trial group receives a fresh score. It must
beat the best individual result or the group is halved and retried.
A failed group leaves the best individual proposal available.

A group changes the search trajectory. These examples do not imply
the same optimum on every input. The comparison holds caps fixed,
with actual rounds and evaluations shown separately.

## Shirokane on December 19–20, 2026

Each pair ran serially on eight Neoverse-N1 cores with GCC 13.2
Release and aioi 0.1.57-dev. AB or BA gives execution order.
Arrows go from A to B. Ratios divide A wall time by B wall time.
Other cores estimates concurrent use of the allocated cores. Peak
RSS is in MiB. Each simulation has 10,000 tips across 1,000 species,
with GTR+R4 for DNA and LG+R4 for protein. All comparisons allowed
100,000 rounds and 10¹² evaluations. The root, branches, substitution
parameters and DTLX rates were fixed.

Both arms of each NNI-only pair stopped for lack of an improving
tested move. Sequence, reconciliation and joint scores, fitted states
and trees with lengths matched exactly. Distinct endpoints were
replayed independently to within 10⁻⁸. Only byte-identical scoring
inputs, options and verifier binaries can share a replay score. No
inference timing was reused.

## NNI only with positive transfer and loss

We used [positive-spr16-nni-only](../../benchmarks/streamed_spr/large_freerate_20261219.json)
with a 5,400 s ceiling per arm. D = T = 0.1, L = 0.2, η = 0.35 on DNA
and 0.45 on protein. B has 768 nt or 256 amino acids. X1 B has
1,536 nt and X1 A has 768 amino acids. Both stages below completed
4/4 pairs. The measured prototypes also supported an experimental
SPR setting. The production change here enables only the NNI-only
case with explicit grouping.

### Single moves (A) versus grouping directly rechecked NNIs (B)

Build 136533982, 4/4 pairs verified. Binaries `7d44e827c173a873` → `545e4696de439e9b`.

| Job | Input | Order | Rounds | Evaluations | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136533983.1 | B DNA | AB | 62 → 12 | 1,239,753 → 239,955 | 220.98 → 78.44 | 1,200.92 → 300.49 | 3,825.38 → 4,023.00 | 0.05 → 0.02 | 2.817× |
| 136533984.2 | B AA | BA | 141 → 12 | 2,819,437 → 239,957 | 809.17 → 144.25 | 4,535.17 → 492.62 | 5,201.75 → 5,201.88 | 0.35 → 0.56 | 5.609× |
| 136533985.3 | X1 B DNA | BA | 77 → 2 | 1,539,693 → 39,994 | 352.74 → 81.84 | 1,726.07 → 140.88 | 4,062.75 → 4,076.81 | 0.36 → 1.07 | 4.310× |
| 136533986.4 | X1 A AA | AB | 70 → 2 | 1,399,721 → 39,994 | 672.63 → 94.05 | 4,525.78 → 233.72 | 6,916.75 → 6,911.62 | 0.07 → 0.89 | 7.152× |

| Input | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Pair RF | Same trace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| B DNA | -2,988,937.784809 | -36,535.116871 | -3,025,472.901680 | 122 | 182 | 0 | no |
| B AA | -1,320,918.106089 | -36,636.924541 | -1,357,555.030629 | 280 | 340 | 0 | no |
| X1 B DNA | -7,049,173.085439 | -37,035.807049 | -7,086,208.892488 | 150 | 22 | 0 | no |
| X1 A AA | -4,343,688.541112 | -37,027.196199 | -4,380,715.737311 | 138 | 16 | 0 | no |

### Grouping in both arms, with B limiting direct rechecks

Build 136534925, 4/4 pairs verified. Binaries `545e4696de439e9b` → `e6324c25b6933078`.

| Job | Input | Order | Rounds | Evaluations | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136534926.1 | B DNA | AB | 12 → 12 | 239,955 → 239,955 | 155.50 → 154.36 | 304.83 → 303.81 | 3,823.69 → 3,825.06 | 3.82 → 3.85 | 1.007× |
| 136534927.2 | B AA | BA | 12 → 12 | 239,957 → 239,957 | 138.49 → 123.29 | 495.97 → 476.39 | 5,200.94 → 5,202.31 | 1.06 → 1.20 | 1.123× |
| 136534928.3 | X1 B DNA | BA | 2 → 2 | 39,994 → 39,994 | 76.54 → 54.46 | 142.08 → 123.49 | 4,066.00 → 4,061.44 | 1.43 → 0.43 | 1.405× |
| 136534930.4 | X1 A AA | AB | 2 → 2 | 39,994 → 39,994 | 94.55 → 92.83 | 233.37 → 223.14 | 6,912.19 → 6,917.50 | 0.64 → 0.36 | 1.019× |

| Input | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Pair RF | Same trace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| B DNA | -2,988,937.784809 | -36,535.116871 | -3,025,472.901680 | 122 | 182 | 0 | yes |
| B AA | -1,320,918.106089 | -36,636.924541 | -1,357,555.030629 | 280 | 340 | 0 | yes |
| X1 B DNA | -7,049,173.085439 | -37,035.807049 | -7,086,208.892488 | 150 | 22 | 0 | yes |
| X1 A AA | -4,343,688.541112 | -37,027.196199 | -4,380,715.737311 | 138 | 16 | 0 | yes |

## Why the early group was excluded from fixed SPR

An additional trial put group acceptance before the unrestricted
SPR scan on [the two B endpoints](../../benchmarks/model_transfer/lossless_spr_20261219.json).
These runs fix the transferred parameters with positive η, zero
transfer and loss. Each arm had 10,800 s, 100,000 rounds and 10¹²
evaluations. Build 136528635 compared single moves with early
grouping. All 2/2 pairs stopped normally. This trial informed the
scope of the change and is separate from the NNI-only evidence.

| Job | Input | Order | Wall s | CPU s | Peak MiB | Rounds | Δ objective | Pair RF | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136528636.1 | B DNA | AB | 135.83 → 41.70 | 327.77 → 92.57 | 4,464.12 → 4,462.75 | 4 → 2 | +0.000000 | 0 | 48 |
| 136528637.2 | B AA | AB | 5,213.56 → 842.28 | 17,881.51 → 2,840.86 | 7,791.94 → 7,790.62 | 51 → 9 | -0.159141 | 0 | 174 |

On DNA the final tree and scores were identical. On protein the
two rooted trees had the same splits. Two clades had different
branch lengths. The early group cost 0.159141 sequence log units,
with unchanged reconciliation likelihood. The order of fixed-length
moves therefore mattered even with RF zero.

The command contract checks that single-move behavior stays the
default, that explicit off has the same trace and tree, and that
explicit grouping accepts a group with zero branch updates.
