# Single-state reconciliation in ranked SPR search

With complete detection and no loss or transfer, each clade either
has zero mass or maps to one species state. An
[unranked SPR scan](lossless-single-state-20261219.md) already exploits
this property. Ranking for branch refinement must preserve the
sequence shortlist, including proposals with zero reconciliation
likelihood. The candidates retained for exploration must also
survive the bounds.

First we reused the single-state scorer on survivors of sequence
screening. Next we used it earlier, after ruling out disjoint
species neighborhoods. The second variant retains finite scores
for the joint and reconciliation cutoffs as well as final readout.
A missing score keeps the bounds open. A proven zero still needs
the sequence cutoff and the exploratory-position check. The ordinary
scorer rechecks potential winners. Production stores the positions
and scores together and keeps disjoint support separate from
numerical scoring.

## Paired Shirokane runs on December 20, 2026

These are two successive experiments. Each used aioi 0.1.57-dev
compiled with GCC 13.2 in Release mode on eight Neoverse-N1 cores.
[Simulation B](../../benchmarks/model_transfer/lossless_spr_20261219.json)
has 10,000 tips from 1,000 species, with 768 nt under GTR+R4 or
256 amino acids under LG+R4. The DTLX and substitution parameters
and root were fixed. Branch optimization was on. Each arm had
10¹² evaluations and one round including NNI and unrestricted SPR.
All arms ended at the round cap. No time to convergence is inferred.

Arrows show the control A and candidate B. Order describes execution
within the job. The ratio divides A wall time by B wall time. Other
cores estimates concurrent work on allocated cores. Peak memory is
RSS. B removals count rejections before completing sequence scoring.
Hashes are SHA-256 prefixes. In all eight pairs the two arms agreed
on tree with lengths, score, fitted state, trace and evaluation count.
Paired RF was zero. Independent replay agreed within 10⁻⁸. Only
byte-identical scoring inputs, options and verifiers shared replay
scores. No inference time was reused.

### Compute the single-state score for sequence survivors

Build 136540495, 10,800 s per arm, 4/4 pairs verified. Binaries `76064adaee277412` → `e02f642068719d0b`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136540496.1 | B DNA | Fixed | AB | 212.73 → 173.74 | 471.48 → 435.41 | 5961.69 → 5959.88 | 0.40 → 0.32 | 1.224× | 398991835 |
| 136540496.2 | B DNA | Fixed | BA | 241.33 → 201.81 | 489.30 → 451.99 | 5962.12 → 5959.75 | 0.61 → 0.56 | 1.196× | 398991835 |
| 136540498.3 | B AA | Fixed | BA | 410.48 → 348.93 | 965.29 → 907.43 | 9658.62 → 9659.56 | 0.77 → 0.67 | 1.176× | 398991985 |
| 136540498.4 | B AA | Fixed | AB | 391.78 → 346.80 | 956.99 → 913.65 | 9658.25 → 9661.50 | 1.15 → 1.19 | 1.130× | 398991985 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

### Compute the score before sequence screening and reuse it

Build 136540553, 10,800 s per arm, 4/4 pairs verified. Binaries `e02f642068719d0b` → `ab65fc078a326bff`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136540555.1 | B DNA | Fixed | AB | 179.64 → 175.02 | 435.18 → 410.00 | 5962.31 → 5959.81 | 0.11 → 0.12 | 1.026× | 399378194 |
| 136540555.2 | B DNA | Fixed | BA | 183.33 → 181.70 | 433.92 → 407.84 | 5958.50 → 5961.00 | 0.81 → 0.74 | 1.009× | 399378194 |
| 136540557.3 | B AA | Fixed | BA | 586.55 → 566.11 | 920.11 → 818.62 | 9660.31 → 9658.81 | 3.42 → 3.49 | 1.036× | 399377874 |
| 136540557.4 | B AA | Fixed | AB | 328.68 → 312.44 | 902.97 → 799.74 | 9663.69 → 9660.12 | 0.14 → 0.08 | 1.052× | 399377874 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

## Diagnostic comparisons on Apple silicon

Each input used a forced ranking prefix of 1,600,003 placements
with branch optimization off. We compared the scorer with direct
reconciliation on each materialized test placement. Finite support
and ascertainment correction agreed. The two calculation orders
can differ slightly in log likelihood. Every run kept the same 48
rank entries and one exploratory position as the reference. The test
checked rejected placements with unfiltered site scores.

| Step | Input | Direct comparisons | Finite | Different bits | Largest absolute Δ log L | Screened | Largest absolute Δ retained score |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Survivors | DNA | 161,940 | 1,982 | 1,627 | 7.28e-12 | 1,438,063 | 7.28e-12 |
| Survivors | AA | 161,942 | 1,982 | 762 | 3.64e-12 | 1,438,061 | 3.64e-12 |
| Early scoring | DNA | 5,116 | 1,982 | 1,627 | 7.28e-12 | 1,439,787 | 7.28e-12 |
| Early scoring | AA | 5,116 | 1,982 | 762 | 3.64e-12 | 1,439,626 | 3.64e-12 |
| Integrated storage | DNA | 5,116 | 1,982 | 1,627 | 7.28e-12 | 1,439,787 | 7.28e-12 |
| Integrated storage | AA | 5,116 | 1,982 | 762 | 3.64e-12 | 1,439,626 | 3.64e-12 |


The unit suite also exercises repeated skipped runs followed by
direct and single-state evaluation at η = 0, 0.2 and 1.
