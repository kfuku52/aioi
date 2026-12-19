# Sparse block sums and routing through inactive SPR targets

An SPR target can be rejected while a descendant still needs its
outside message. We now propagate that message without evaluating
the rejected midpoint. The change preserves the projection order.
For a reordered scan the per-block partial sums use one column per
active target after the first pass. A target rejected later never
re-enters. The original order of summation stays intact.

The existing 384 MiB bound on the dense score estimate limits the
number of columns. Each cut also needs one 32-bit column index per
node. A cut without surviving targets needs no block-score storage.
Explicit memory limits still disable reordering.

## Shirokane, December 20, 2026

The two experiments are consecutive comparisons. Both used
[simulation B](../../benchmarks/model_transfer/lossless_spr_20261219.json)
with 10,000 tips in 1,000 species, 768 nt under GTR+R4 and 256
residues under LG+R4. DTLX rates, substitution parameters and
root were fixed. Branch optimization was on. Each arm used eight
Neoverse-N1 cores and aioi 0.1.57-dev built in GCC 13.2 Release
mode. Each run had one round of NNI and unrestricted SPR and a
10¹² evaluation ceiling. All arms reached the round limit.

Arrows compare control A and candidate B. Order denotes serial
execution on the same allocation. Hashes are SHA-256 prefixes.
Peak memory is RSS. Other cores estimates simultaneous work on the
allocated cores. Speed divides A wall time by B wall time. B removals
are rejections by the sequence bound. Each pair agreed exactly on
scores, model, tree including lengths, trace and evaluation count.
Paired RF was zero. Replay agreed within 10⁻⁸. Only identical inputs,
options and verifier binaries shared replay scores. All inference
timings were measured anew.

### Skip inactive midpoints on retained paths

Build 136541272, 10,800 s per arm, 4/4 pairs verified. Binaries `76064adaee277412` → `97e73dd177acdb0f`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136541274.1 | B DNA | Fixed | AB | 222.52 → 219.09 | 479.64 → 469.30 | 5961.56 → 5961.44 | 0.29 → 0.23 | 1.016× | 398991835 |
| 136541274.2 | B DNA | Fixed | BA | 228.04 → 228.39 | 480.86 → 474.92 | 5962.00 → 5961.44 | 0.45 → 0.49 | 0.998× | 398991835 |
| 136541275.3 | B AA | Fixed | BA | 662.83 → 655.43 | 957.10 → 923.10 | 9658.50 → 9655.56 | 3.71 → 3.74 | 1.011× | 398991985 |
| 136541275.4 | B AA | Fixed | AB | 428.18 → 410.99 | 958.60 → 906.59 | 9659.94 → 9657.94 | 1.29 → 1.20 | 1.042× | 398991985 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

Wall time decreased in 3/4 pairs. The median wall ratio was 1.013×
and the median CPU ratio was 1.029×. The slowest relative wall
result took 0.2% longer than its control.

### Store partial sums in active columns

Build 136541312, 10,800 s per arm, 4/4 pairs verified. Binaries `97e73dd177acdb0f` → `3275f918d1d7754b`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136541313.1 | B DNA | Fixed | AB | 217.62 → 204.42 | 463.70 → 445.60 | 5961.69 → 5782.88 | 0.56 → 0.70 | 1.065× | 398991835 |
| 136541313.2 | B DNA | Fixed | BA | 396.93 → 368.54 | 476.55 → 461.88 | 5961.44 → 5782.12 | 3.58 → 3.39 | 1.077× | 398991835 |
| 136541314.3 | B AA | Fixed | BA | 398.59 → 416.04 | 918.26 → 908.57 | 9660.06 → 9551.31 | 2.22 → 3.19 | 0.958× | 398991985 |
| 136541314.4 | B AA | Fixed | AB | 412.69 → 380.83 | 951.23 → 924.80 | 9659.44 → 9547.31 | 1.45 → 0.94 | 1.084× | 398991985 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

Wall time decreased in 3/4 pairs. The median wall ratio was 1.071×
and the median CPU ratio was 1.030×. The slowest relative wall
result took 4.4% longer than its control. Peak RSS fell by
109–179 MiB.

## Local checks

A diagnostic run compared all-site scores and cutoffs over
1,600,003 ranked placements in each alphabet. Both retained the
reference's 48 ranked records and one exploratory position,
including exact scores and ordinals. The new unit example reuses
a mixed-rate DNA panel with one empty cut and scattered protected
descendants on the other cuts. It checks every survivor against
unfiltered scoring and every rejection against its cutoff.
