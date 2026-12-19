# Advancing the two SPR cursors in runs

The unrestricted search can get ahead of the scoring pass while
preparing a panel. The replay cursor consumes candidates in order.
A run of rejected candidates needs neither a tree view nor a new
timer for each step. The replay cursor advances over up to 1,024
rejected moves together, debiting the full run to the evaluation,
candidate and progress counters. It cannot cross a surviving move
or the panel boundary.

During panel preparation the positive-η, zero-transfer, zero-loss
path also recognizes runs of disjoint species supports. It appends
only the cut and target identifiers. The bound on the sequence
shortlist and the original unfiltered exploratory ordinals still
apply. An overlapping pair returns to the ordinary path. Both
operations use the same iterator as the existing deferred skip,
including its adjacency exclusions and duplicate handling.

The cursor unit test interleaves single moves, appends and skips.
It compares the ordered endpoints, borrowed views and exhaustion
with ordinary iteration, with and without the support filter.
Each append must preserve the caller's existing prefix.

## Shirokane on December 20, 2026

Both [Simulation B inputs](../../benchmarks/model_transfer/lossless_spr_20261219.json)
have 10,000 tips in 1,000 species, with 768 nt under GTR+R4 or 256
amino acids under LG+R4. DTLX rates, root and substitution parameters
are fixed and branch fitting is on. The aioi 0.1.57-dev prototypes
use GCC 13.2 Release. Each pair ran serially on the same eight
Neoverse-N1 cores. AB and BA indicate execution order. Arrows point
from A to B, the speed ratio is A wall time divided by B wall time,
and Other cores estimates simultaneous work on those cores. B
removals count placements rejected by the bound.

All comparisons below are partial searches. Both arms matched on
tree including lengths (RF 0), model, sequence and reconciliation
scores, objective, ordered trace and evaluation count. Independent
evaluation reproduced the scores to within 10⁻⁸. Only identical
inputs, options and verifier binaries can share a replay. Every
inference timing was measured directly.

## Both changes on full SPR scans

The wall ceiling was 10,800 s with a 10¹² evaluation ceiling and
one round. Each arm included NNI, a complete unrestricted SPR
neighborhood and branch optimization. This comparison used the
first neighboring clade from the
[target-state bound](conditional-spr-bounds-20261220.md).
The production cursor also reserves output capacity before
advancing and runs with the two-clade bound.

### Single steps versus both bulk operations

Build 136535285, 10,800 s per arm, 4/4 pairs verified. Binaries `bb4728c051b6b1e5` → `539a0cbb9eb2b2d8`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136535286.1 | B DNA | Fixed | AB | 508.76 → 377.31 | 985.29 → 812.28 | 5803.88 → 5806.81 | 0.36 → 0.62 | 1.348× | 398991835 |
| 136535286.2 | B DNA | Fixed | BA | 553.84 → 377.74 | 990.58 → 809.84 | 5806.75 → 5805.56 | 0.66 → 0.48 | 1.466× | 398991835 |
| 136535287.3 | B AA | Fixed | BA | 823.14 → 647.97 | 1837.75 → 1669.50 | 9542.69 → 9540.12 | 0.46 → 0.50 | 1.270× | 398991996 |
| 136535287.4 | B AA | Fixed | AB | 844.26 → 686.75 | 1830.64 → 1653.26 | 9542.50 → 9540.88 | 0.92 → 1.12 | 1.229× | 398991996 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

## Isolating the steps on a prefix

Both arms of each pair forced the ranked path through 32,020,000
evaluations. This diagnostic switch was confined to the benchmark
builds. The wall ceiling was 2,400 s and the round limit was one.
A prefix can be noisier than a complete scan. One DNA trial was
slightly slower when only the replay change was enabled.

### Replay rejected moves in runs

Build 136533783, 4/4 pairs verified. Binaries `658780177ad59c4f` → `cc4aa62437f6086c`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136533785.1 | B DNA | Fixed | AB | 66.40 → 67.47 | 130.90 → 126.16 | 5803.62 → 5803.56 | 0.29 → 0.50 | 0.984× | 31503585 |
| 136533786.2 | B DNA | Fixed | BA | 129.41 → 113.50 | 128.48 → 119.78 | 5803.69 → 5803.62 | 3.86 → 3.87 | 1.140× | 31503585 |
| 136533787.3 | B AA | Fixed | BA | 131.17 → 120.96 | 266.13 → 258.20 | 9538.44 → 9538.50 | 1.70 → 1.61 | 1.084× | 31582298 |
| 136533788.4 | B AA | Fixed | AB | 124.98 → 120.18 | 275.39 → 271.94 | 9538.62 → 9538.75 | 0.69 → 1.27 | 1.040× | 31582298 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.160993 | -23,357.001169 | -2,814,520.162161 | 2 | 44 |
| B AA | Fixed | -1,281,064.744666 | -23,357.087538 | -1,304,421.832204 | 2 | 76 |

### Also append disjoint endpoints in runs

Build 136534408, 4/4 pairs verified. Binaries `cc4aa62437f6086c` → `4f43f9b552656e7a`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136534409.1 | B DNA | Fixed | AB | 72.39 → 66.68 | 123.58 → 118.48 | 5803.88 → 5802.69 | 0.62 → 1.09 | 1.086× | 31503585 |
| 136534411.2 | B DNA | Fixed | BA | 116.55 → 107.26 | 124.92 → 120.50 | 5803.50 → 5802.31 | 3.94 → 3.98 | 1.087× | 31503585 |
| 136534412.3 | B AA | Fixed | BA | 112.25 → 106.45 | 265.87 → 258.08 | 9538.31 → 9537.81 | 0.42 → 0.19 | 1.054× | 31582298 |
| 136534413.4 | B AA | Fixed | AB | 111.36 → 104.22 | 256.01 → 250.06 | 9538.38 → 9537.31 | 0.81 → 0.75 | 1.069× | 31582298 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.160993 | -23,357.001169 | -2,814,520.162161 | 2 | 44 |
| B AA | Fixed | -1,281,064.744666 | -23,357.087538 | -1,304,421.832204 | 2 | 76 |
