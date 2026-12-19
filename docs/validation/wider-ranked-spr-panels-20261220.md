# Wider ranked SPR panels and early DNA bounds

These changes target the ranked, unrestricted search at 8,192 tips
or more. Once the shortlists are populated, a panel can contain up
to 480,000 candidates with at least eight workers. Fewer panels
reduce synchronization and repeat less per-cut work. The ceiling
for block-order scratch is 384 MiB, up from 128 MiB. Neither path
is selected with a memory budget. The bound still uses the previous
shortlist threshold. Delaying an update can let more candidates
through for scoring.

For DNA the nonnegative, downward-rounded reductions in the
[target bound](conditional-spr-bounds-20261220.md) are tested in
groups of 64. A partial sum can reject a target because the
unseen terms cannot raise the upper bound. For survivors the
whole sum is available for the subsequent block test. The protein
kernel keeps its original single reduction.

The timing variant enabled the wider panel when all three lists
were full. Production also checks that each cutoff is finite.
An infinite cutoff keeps the narrower panel.

## One unrestricted round on Shirokane

These paired 0.1.57-dev GNU 13.2 Release builds ran in series on
the same eight Neoverse-N1 cores per job. [Simulation B](../../benchmarks/model_transfer/lossless_spr_20261219.json)
has 10,000 tips, 1,000 species and 768 nt (GTR+R4) or 256 residues
(LG+R4). Substitution and DTLX parameters and root are fixed.
Branch optimization is enabled. Each round starts with NNI and
covers the whole SPR neighborhood. The evaluation ceiling is 10¹²
and the round limit is one. These are partial searches.

AB and BA give execution order. Arrows go from A to B, speed is
A wall time divided by B wall time, and Other cores estimates
simultaneous work. B removals count candidates rejected by the
bound. Verified arms in each pair matched on tree with lengths,
RF (0), fitted model, scores, trace and evaluation count.
Re-evaluation agreed within 10⁻⁸. Only byte-identical endpoints
with matching inputs, options and verifier could share a score
replay. No inference timing was reused.

### Combined changes over the bulk cursor

Build 136537233, 10,800 s per arm, 4/4 pairs verified. Binaries `4a0a64ac67b126fe` → `76064adaee277412`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136537234.1 | B DNA | Fixed | AB | 525.64 → 404.42 | 652.05 → 476.63 | 5807.31 → 5961.69 | 3.82 → 3.82 | 1.300× | 398991835 |
| 136537234.2 | B DNA | Fixed | BA | 342.87 → 243.25 | 641.53 → 473.74 | 5804.88 → 5962.69 | 0.61 → 1.08 | 1.410× | 398991835 |
| 136537235.3 | B AA | Fixed | BA | 455.92 → 379.25 | 956.05 → 935.59 | 9538.50 → 9655.56 | 0.85 → 0.92 | 1.202× | 398991985 |
| 136537235.4 | B AA | Fixed | AB | 478.93 → 404.46 | 951.40 → 928.03 | 9539.62 → 9659.75 | 0.11 → 0.08 | 1.184× | 398991985 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

Peak RSS rose by up to 158 MiB on DNA and 121 MiB on protein.
Elapsed time fell in both orders. Protein process CPU time changed
much less than wall time.

## Larger panels without the early DNA test

The earlier prototype increased the panel and scratch ceilings
without adding the early partial-sum test. These four pairs ran
the full round under the same protocol. Wall time fell in both
orders for both alphabets. Process CPU use rose by 4–6% on DNA
and 11–12% on protein. Use the integrated measurements above
for the two changes together.

### Isolated panel change

Build 136531544, 10,800 s per arm, 4/4 pairs verified. Binaries `f1ac1aa8e23aa7e1` → `73d40873ff944d3f`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136531545.1 | B DNA | Fixed | AB | 1298.43 → 1041.69 | 4000.83 → 4230.92 | 5789.94 → 5942.06 | 0.22 → 0.27 | 1.246× | 398991793 |
| 136531545.2 | B DNA | Fixed | BA | 1477.28 → 1229.63 | 4074.18 → 4225.88 | 5790.12 → 5943.12 | 1.08 → 1.03 | 1.201× | 398991793 |
| 136531546.3 | B AA | Fixed | BA | 2445.09 → 2113.35 | 8719.22 → 9676.18 | 9534.50 → 9646.06 | 0.33 → 0.37 | 1.157× | 398984334 |
| 136531546.4 | B AA | Fixed | AB | 3964.93 → 3602.62 | 8888.90 → 9889.74 | 9534.56 → 9647.06 | 3.51 → 3.63 | 1.101× | 398984334 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

## Isolated changes on a prefix

Both arms used a diagnostic build forcing the ranked path through
32,020,000 evaluations, one round, 2,400 s per arm. The earlier
prefix prototypes share a baseline before the bulk cursor change.
Testing partial sums for both alphabets did not improve protein
wall time, so that part is limited to DNA.

### Test partial sums every 64 patterns for both alphabets

Build 136535078, 4/4 pairs verified. Binaries `3c2f428f5fed0ebf` → `878cbb7747746b5f`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136535079.1 | B DNA | Fixed | AB | 85.45 → 72.13 | 113.65 → 105.05 | 5804.19 → 5804.25 | 0.88 → 1.02 | 1.185× | 31503585 |
| 136535081.2 | B DNA | Fixed | BA | 74.90 → 68.59 | 113.44 → 100.61 | 5804.12 → 5804.19 | 2.95 → 2.00 | 1.092× | 31503585 |
| 136535082.3 | B AA | Fixed | BA | 103.75 → 104.04 | 216.38 → 213.31 | 9539.31 → 9539.12 | 0.47 → 0.64 | 0.997× | 31582298 |
| 136535084.4 | B AA | Fixed | AB | 104.25 → 105.57 | 214.88 → 211.16 | 9539.12 → 9539.12 | 0.92 → 1.38 | 0.988× | 31582298 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.160993 | -23,357.001169 | -2,814,520.162161 | 2 | 44 |
| B AA | Fixed | -1,281,064.744666 | -23,357.087538 | -1,304,421.832204 | 2 | 76 |

### Triple panel width and block-order scratch ceiling

Build 136535979, 4/4 pairs verified. Binaries `3c2f428f5fed0ebf` → `86eed8952993922c`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136535980.1 | B DNA | Fixed | AB | 65.72 → 61.91 | 118.85 → 116.81 | 5803.81 → 5957.44 | 0.11 → 0.26 | 1.062× | 31503585 |
| 136535981.2 | B DNA | Fixed | BA | 64.97 → 61.17 | 117.43 → 114.56 | 5804.12 → 5957.56 | 0.41 → 0.40 | 1.062× | 31503585 |
| 136535983.3 | B AA | Fixed | BA | 107.78 → 99.93 | 215.67 → 214.61 | 9538.56 → 9656.06 | 2.04 → 0.63 | 1.079× | 31582296 |
| 136535985.4 | B AA | Fixed | AB | 102.62 → 101.35 | 213.39 → 214.81 | 9538.62 → 9655.50 | 1.20 → 1.66 | 1.013× | 31582296 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.160993 | -23,357.001169 | -2,814,520.162161 | 2 | 44 |
| B AA | Fixed | -1,281,064.744666 | -23,357.087538 | -1,304,421.832204 | 2 | 76 |

## Candidate-level audits

The local diagnostic forced ranked search and checked rejected
placements against direct scores. For the fixed zero-transfer,
zero-loss case we compared 1,600,003 placements per input with
the unfiltered ranking. The second check used the
[positive-rate profile](../../benchmarks/streamed_spr/large_freerate_20261219.json)
and 800,003 placements per input. Both compare all 49 retained
entries with their scores and exploratory positions, in order.
These audits do not supply performance timings.

| Input | Zero transfer and loss, rejected | Positive rates, rejected | Retained matches per profile |
| --- | ---: | ---: | ---: |
| DNA | 1,438,063 | 639,938 | 49/49 |
| AA | 1,438,061 | 639,897 | 49/49 |

## Preceding improvements in combination

These jobs compare the build before the two-clade target bound and
bulk cursor work with the control used for the full panels above.

### Two-clade bound and both cursor operations

Build 136537066, 10,800 s per arm, 4/4 pairs verified. Binaries `59061fe843d00ec1` → `4a0a64ac67b126fe`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136537067.1 | B DNA | Fixed | AB | 1511.33 → 335.61 | 3984.60 → 630.92 | 5790.88 → 5805.38 | 0.81 → 1.25 | 4.503× | 398991835 |
| 136537067.2 | B DNA | Fixed | BA | 1373.33 → 304.23 | 4015.56 → 635.47 | 5790.62 → 5805.38 | 0.34 → 0.48 | 4.514× | 398991835 |
| 136537068.3 | B AA | Fixed | BA | 2304.34 → 466.93 | 8672.09 → 970.87 | 9534.31 → 9538.44 | 0.36 → 1.32 | 4.935× | 398991996 |
| 136537068.4 | B AA | Fixed | AB | 2250.39 → 450.97 | 8579.08 → 955.28 | 9534.38 → 9539.75 | 0.16 → 0.88 | 4.990× | 398991996 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |
