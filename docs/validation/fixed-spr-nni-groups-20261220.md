# Checking fixed-length SPRs before grouping NNIs

In FreeRate inference with fixed parameters and branch lengths,
`--nni-batching on` now covers ordinary SPR search. Single moves
remain the default. All NNIs and the requested SPR neighborhood
compete before aioi considers a group. Only an NNI winning the
individual comparison can trigger a group. Each group must improve
on that score. On failure the usual shrinking retries preserve the
best single move as an alternative. The SPR scan counts once.

This order addresses a small protein loss in the
[earlier trial](fixed-nni-batches-20261220.md). It can still change the
search trajectory or optimum. ML with branch optimization uses its
existing policy.

## Eight-core comparison on Shirokane, December 20, 2026

We ran aioi 0.1.57-dev, GCC 13.2 Release, serially within each pair
on eight Neoverse-N1 cores. These are matched prototype builds.
The production integration also records the completed neighborhood
if a later group trial hits the budget. The two
[transferred B inputs](../../benchmarks/model_transfer/lossless_spr_20261219.json)
have 10,000 tips across 1,000 species. DNA uses 768 nt with GTR+R4,
protein uses 256 amino acids with LG+R4. Both have positive η, zero
transfer and zero loss. Root, branches and all parameters stay fixed.
Each arm allowed 10,800 s, 100,000 rounds and 10¹² evaluations.

A is the single-move control and B enables the new policy. Arrows
run from A to B. AB gives execution order. The speed ratio divides
A wall time by B wall time. Other cores estimates concurrent work
on allocated cores. Peak memory is RSS. Hashes are SHA-256 prefixes.

Both arms of both pairs stopped for lack of an improving tested move.
Scores, tree files including lengths and fitted states matched exactly.
We verified each distinct endpoint by independent replay within 10⁻⁸,
sharing scores only for identical scoring inputs and verifier settings.
Timing was always measured anew. The traces and work counts differ.

### Grouping when the best single move is an NNI

Build 136536690, 2/2 pairs verified. Binaries `b8be4993275b8556` → `52b4988368209d98`.

| Job | Input | Order | Rounds | Evaluations | Wall s | CPU s | Peak MiB | Other cores | Speed ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136536691.1 | B DNA | AB | 4 → 2 | 1,598,235,911 → 799,117,954 | 99.64 → 53.33 | 334.44 → 171.74 | 4,463.25 → 4,462.44 | 0.07 → 0.23 | 1.868× |
| 136536694.2 | B AA | AB | 51 → 10 | 20,377,504,937 → 3,995,589,146 | 3,344.43 → 670.29 | 17,741.25 → 3,496.81 | 7,790.19 → 7,791.25 | 0.03 → 0.05 | 4.990× |

| Input | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Pair RF | Same trace |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| B DNA | -2,791,163.170169 | -23,356.990484 | -2,814,520.160653 | 6 | 48 | 0 | no |
| B AA | -1,281,057.215162 | -23,356.917889 | -1,304,414.133051 | 100 | 174 | 0 | no |

## Alternatives

We also repeated the earlier test of grouping before the scan. A
separate experiment allowed a group even when the best single
proposal after the scan was an SPR. Its control uses the new policy.
The protein result lost about 0.159 log units in each experiment.
The paired RF remained zero, but the final tree files differed.
Both alternatives were excluded. All eight arms stopped normally.

| Policy tested | Job | Input | Order | Wall s | CPU s | Peak MiB | Δ objective | Pair RF |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| Early group | 136536546.1 | large-b-dna | AB | 112.30 → 37.08 | 334.72 → 95.94 | 4,463.25 → 4,462.62 | 0.000000 | 0 |
| Early group | 136536547.2 | large-b-aa | AB | 3,847.65 → 633.02 | 18,094.00 → 2,885.53 | 7,790.06 → 7,790.25 | -0.159141 | 0 |
| Any winner | 136536744.1 | large-b-dna | AB | 59.50 → 59.97 | 170.21 → 171.22 | 4,463.00 → 4,462.38 | 0.000000 | 0 |
| Any winner | 136536745.2 | large-b-aa | AB | 691.60 → 622.47 | 3,525.11 → 3,164.60 | 7,790.88 → 7,791.00 | -0.159141 | 0 |


## Separate positive transfer and loss trials

The [positive-spr16 cases](../../benchmarks/streamed_spr/large_freerate_20261219.json)
use D = T = 0.1 and L = 0.2. We selected radius four and the same
per-arm limits as above, comparing grouping off with grouping on.
As of 02:12 JST, no pair had completed out of four. These cases do
not establish an end-to-end speedup for positive transfer and loss.

Awaiting a verified pair

- 136538388.1 (large-b-dna). A running.
- 136538389.2 (large-b-aa). B running.
- 136538390.3 (large-x1-b-dna). B running.
- 136538391.4 (large-x1-a-aa). A running.
