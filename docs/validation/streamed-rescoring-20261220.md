# Reusing the scan during parameter rescoring

On December 20, 2026, an ordinary 10,000-tip LG+R4 ML run on
Shirokane (job 136537401.2, build 136537398) was rescoring round 42
of the DTLX η = 0 boundary search. It had processed 2,402 candidates
at 7,440 s and 19,377 at 7,680 s. The 19,996 NNI candidates alone
were taking about 71 placements per second. From 8,040 to 8,400 s
progress rose from 10,852,910 to 22,375,763 candidates out of
399,558,964. At that point it was computing roughly 32,000 SPR scores
per second. These are progress observations from an ongoing run.

## Implementation

If a parameter update leaves the score flat, the ranking still needs
to reflect the new parameters. A compact unrestricted pass now uses
the scan's existing scoring and screening code for that second pass.
It obtains the current reconciliation model again and rebuilds the
sequence and reconciliation workspaces. It can batch the NNI prefix
on a compatible large tree if the remaining evaluation allowance
covers the prefix. The original placement order and topology count
stay fixed. Another pass still consumes evaluations and observes
the live time limits.

After branch refinement some candidates have different lengths.
Their inherited-length bounds cannot filter them. Keep these trees
by ordinal, break runs of filtered placements before reaching them,
and evaluate each saved tree in its original position. The branch
updates of the incumbent do not change the source tree of the scan.

## Controlled replay

Shirokane build 136550570 used GCC 13.2 Release, eight Neoverse-N1
cores and aioi 0.1.57-dev. A and B are diagnostic builds with binary
SHA-256 prefixes `0b268e09fa0931da` and `d2359fd7667b8607`. A uses the ordinary second
pass. B reuses the scan implementation. The integrated code also
checks the NNI and SPR counts on replay.

Both arms used the [fixed DTLX inputs and arguments](../../benchmarks/model_transfer/lossless_spr_20261219.json)
for B DNA (768 nt, GTR+R4) and B protein (256 aa, LG+R4). Each
simulation has 10,000 copies across 1,000 species. The overrides
were 5,000,000 evaluations and 3,300 wall seconds per arm. These
diagnostics force the first 1,600,007 SPR positions and one flat
parameter update after the complete NNI prefix. They leave the model
fixed, add 0.001 to the branch leading to the first root child on
NNI positions 0, 147, 513 and 19,995 and SPR positions 0, 512, 1,279,
159,999, 160,000, 160,001 and 1,600,006, and retain those placements
for the second pass. Positions are zero-based. The probe records
every NNI score and the ordered contents of the three SPR rank
heaps on both passes, plus the seven rescored SPR trees. It is absent
from the installed binary.

All four pairs reached the one-round limit at 3,240,007 evaluations.
Each time includes both passes and final verification. Other cores
estimate concurrent demand on the assigned CPUs. Speed is A wall
time divided by B wall time. These ratios apply to a forced replay,
not an end-to-end ML search.

| Job | Input | Order | Wall s | CPU s | Peak MiB | Other cores | Speed |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| 136550571.1 | DNA | AB | 419.33 → 29.65 | 384.48 → 69.11 | 6,505.75 → 6,531.38 | 3.80 → 4.05 | 14.14× |
| 136550571.2 | DNA | BA | 227.56 → 14.49 | 378.50 → 63.17 | 6,506.56 → 6,530.62 | 1.52 → 0.52 | 15.70× |
| 136550572.3 | AA | BA | 314.92 → 63.88 | 761.65 → 217.95 | 11,001.44 → 11,026.31 | 2.53 → 1.60 | 4.93× |
| 136550572.4 | AA | AB | 254.76 → 53.50 | 650.77 → 202.67 | 11,000.88 → 11,028.31 | 1.93 → 0.76 | 4.76× |

| Job | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Pair RF | Max NNI difference | Max SPR heap difference |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136550571.1 | -2,791,163.183049 | -23,357.001169 | -2,814,520.184217 | 2 | 44 | 0 | 2.79e-09 | 7.28e-12 |
| 136550571.2 | -2,791,163.183049 | -23,357.001169 | -2,814,520.184217 | 2 | 44 | 0 | 2.79e-09 | 7.28e-12 |
| 136550572.3 | -1,281,064.761406 | -23,357.087538 | -1,304,421.848944 | 2 | 76 | 0 | 9.31e-10 | 3.64e-12 |
| 136550572.4 | -1,281,064.761406 | -23,357.087538 | -1,304,421.848944 | 2 | 76 | 0 | 9.31e-10 | 3.64e-12 |

All 40,095 records per arm agreed in identity and order. The seven
individual SPR scores matched exactly. All four changed NNI lengths
affected their sequence scores as expected. The largest absolute
NNI score change between arms was below 2.8e-9. The endpoint
likelihoods, tree with lengths, parameters and search traces matched
exactly. Each distinct output passed independent BEAGLE evaluation
with absolute score error below 2e-9.

The diagnostic build passed 79 native tests. Apple Release passed
113 tests including the Python references. The small-tree regression
forces compact ranks on a conserved alignment and compares complete
and interrupted passes with the explicit neighborhood. The standard
five-method cohort is recorded [separately](../five_method_comparison.md).
