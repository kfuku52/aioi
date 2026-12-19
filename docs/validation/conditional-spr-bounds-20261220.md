# A tighter upper bound on the sequence score of an SPR placement

## Computation

The [existing bound](spr-bounds-20261216.md) gives the cut stem its
best possible conditional likelihood in each rate class. For some
targets we can guarantee that part of the posterior mass at the
attachment point belongs to a less favorable state. This tightens
the bound before visiting the target in the scoring pass.

For a site pattern, choose a state *s* with high likelihood on the
target side of its midpoint. Use the two adjacent sister clades and
pass two messages up to the next outside node. One message includes
all states at the midpoint and the other fixes state *s*. Take the
smallest ratio of the second to the first over every rate class and
every possible state of the outside node. Any outside message has
nonnegative entries, so it cannot drive this ratio lower. We round
down to one of eight positive levels, leaving a 10⁻⁷ margin. A zero
code contributes no improvement to the bound.

For class *k*, let *wₖ* include its mixture weight and the likelihood
of the remaining tree. Let *Mₖ* be the maximum stem conditional and
*Sₖ* its value at *s*. With midpoint mass at least *c*, the upper
bound changes from ∑ *wₖMₖ* to ∑ *wₖ* [*Mₖ* − *c* (*Mₖ* − *Sₖ*)].
The existing matrix reversal and splitting allowances still apply.
After taking logs and applying pattern multiplicities, store the
reduction rounded down in units of 1/4,096 with an additional 10⁻⁸
allowance. Saturating this reduction only loosens the bound.

The first pass subtracts the sum of these reductions from the
all-site ceiling. The block scorer removes the corresponding
reduction from the remaining sum as each block receives its actual
score. It keeps the previous arithmetic for every accepted placement.
Any cut that changes the local context, including a suppressed
parent or a sibling with a new branch length, disables the local
improvement for that target. Unusable ratios also retain the old
bound. Scores close to a cutoff still receive full checks.

The byte table requires cached full and half projections for every
block. It is limited to 128 MiB and 8,192 patterns. The sum of
16-bit reductions then fits in 32 bits. This path requires a parallel
unrestricted scan of at least 8,192 tips with finite cutoffs and no
explicit memory limit.

## Independent checks of removal decisions

Instrumented builds on Apple M2 Max forced the ranked prefix of the
[10,000-tip B inputs](../../benchmarks/model_transfer/lossless_spr_20261219.json)
with 1,620,000 evaluations. Every removal had a strictly lower
all-site score than its cutoff. Every surviving score and all 49
retained rows per input matched the unfiltered reference. Node-block
visits include ancestors needed to reach a different surviving target.

| Input | Decisions | Removed | Ordered blocks | Midpoint | One adjacent clade | Two | Four |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B DNA | 1,600,003 | 1,438,063 | 10,114,802 | 4,725,119 | 732,320 | 238,980 | 296,407 |
| B AA | 1,600,003 | 1,438,061 | 5,902,509 | 4,425,147 | 817,802 | 355,985 | 368,935 |

Two clades gave the fewest visits on both inputs. A separate test
compares two 120,000-placement panels against all-site scoring on
8,192 tips, with uneven branches, frequencies, pattern counts and
rate classes, exact ties, protected candidates and nearly tied floors.
The earlier 53-pattern test still exercises three overlapping panels.

## Shirokane measurements on December 19–20, 2026

Each [B endpoint](../../benchmarks/model_transfer/lossless_spr_20261219.json)
has 10,000 tips in 1,000 species, 768 nt with GTR+R4 or 256 amino
acids with LG+R4. The DTLX rates have positive η and zero transfer
and loss. We fixed these rates, the root and the substitution
parameters. Branch optimization was enabled. Each arm allowed 10¹²
evaluations and one round, including NNI, a full unrestricted SPR
scan and branch fitting. All reported pairs are partial searches.

Successive aioi 0.1.57-dev prototypes used GCC 13.2 Release. AB and
BA give execution order on the same eight Neoverse-N1 cores. Arrows
go from A to B and the speed ratio is A wall time divided by B wall
time. Other cores estimates simultaneous work on those cores.
The three comparisons below isolate each step. Binary hashes link
the stages. The production guards also require full projection caches
and finite, well-scaled conditional messages.

The two arms of each verified pair had identical scores, fitted
parameters, trees including lengths (RF 0), ordered traces and
evaluation counts. Independent evaluation of each distinct endpoint
agreed within 10⁻⁸. Only byte-identical scoring inputs, options and
verifier binaries can share a replay. Every timing is a fresh run.

Verification snapshot on December 20 at 01:37 JST.

### Use a target-state bound with ordered site blocks

Build 136532082, 10,800 s per arm, 4/4 pairs verified. Binaries `f1ac1aa8e23aa7e1` → `1db815f5d099a488`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136532083.1 | B DNA | Fixed | AB | 1365.79 → 988.36 | 4049.72 → 2441.54 | 5792.00 → 5806.75 | 0.68 → 0.87 | 1.382× | 398991793 |
| 136532083.2 | B DNA | Fixed | BA | 1263.64 → 924.45 | 4015.09 → 2458.53 | 5792.44 → 5804.44 | 0.70 → 0.70 | 1.367× | 398991793 |
| 136532084.3 | B AA | Fixed | BA | 2786.72 → 3056.45 | 8507.78 → 6532.06 | 9534.44 → 9542.50 | 2.02 → 3.96 | 0.912× | 398984345 |
| 136532084.4 | B AA | Fixed | AB | 2587.71 → 2205.72 | 8774.45 → 6679.77 | 9536.31 → 9542.94 | 0.65 → 0.59 | 1.173× | 398984345 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

In job 136532084.3 the first step took 9.7% more elapsed time
despite using 23% less CPU. Estimated concurrent work increased
from 2.02 to 3.96 of the eight cores. The other order ran faster.
The two subsequent steps improved elapsed time in both orders
for both alphabets.

### Condition on the first neighboring clade

Build 136533639, 10,800 s per arm, 4/4 pairs verified. Binaries `1db815f5d099a488` → `a16fe22ea46a95bc`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136533640.1 | B DNA | Fixed | AB | 955.76 → 552.72 | 2467.80 → 988.31 | 5806.69 → 5807.81 | 0.67 → 1.01 | 1.729× | 398991835 |
| 136533640.2 | B DNA | Fixed | BA | 1002.69 → 567.73 | 2611.61 → 1020.61 | 5808.06 → 5806.06 | 0.99 → 1.31 | 1.766× | 398991835 |
| 136533642.3 | B AA | Fixed | BA | 1939.96 → 796.04 | 6654.81 → 1791.76 | 9541.06 → 9541.50 | 0.20 → 0.38 | 2.437× | 398991996 |
| 136533642.4 | B AA | Fixed | AB | 2129.21 → 909.68 | 6793.50 → 1794.78 | 9542.38 → 9539.00 | 0.14 → 0.20 | 2.341× | 398991996 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

### Include a second neighboring clade

Build 136534992, 10,800 s per arm, 4/4 pairs verified. Binaries `a16fe22ea46a95bc` → `6b6cc3716581c024`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136534995.1 | B DNA | Fixed | AB | 503.83 → 452.99 | 983.58 → 816.38 | 5807.75 → 5807.31 | 0.22 → 0.66 | 1.112× | 398991835 |
| 136534995.2 | B DNA | Fixed | BA | 537.11 → 477.05 | 986.25 → 824.22 | 5806.75 → 5808.12 | 0.76 → 0.75 | 1.126× | 398991835 |
| 136534996.3 | B AA | Fixed | BA | 904.88 → 710.94 | 1772.64 → 1126.56 | 9541.56 → 9540.12 | 0.75 → 1.33 | 1.273× | 398991996 |
| 136534996.4 | B AA | Fixed | AB | 815.37 → 625.37 | 1817.28 → 1132.04 | 9540.75 → 9542.69 | 1.47 → 1.18 | 1.304× | 398991996 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

## Independent x86 check on December 20

The first target-state bound and ordered site blocks were also
tested on eight Shirokane mjobs.q EPYC 9654 cores. The diagnostic
build forced ranked scoring at a shorter prefix. Both arms used
the same transferred parameters, branch fitting and input trees,
one round and 2,400 s per run. Each reached 32,020,000 evaluations.
This includes setup and the earlier NNI pass. Wall time fell by
21–28% on DNA and 13–20% on protein. These are prefix measurements.
All four pairs matched on trees with lengths, parameters, scores,
trace and evaluation count. Pairwise RF was zero. Separate scoring
of distinct endpoints agreed within 10⁻⁸.

Build 136531375, 4/4 pairs verified. Binaries `7a11d72e984350b4` → `903f55e6b18f66d9`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136531376.1 | B DNA | Fixed | AB | 126.49 → 90.87 | 286.50 → 184.55 | 5786.00 → 5803.42 | 2.34 → 2.78 | 1.392× | 31504226 |
| 136531377.2 | B DNA | Fixed | BA | 196.59 → 155.85 | 569.57 → 401.50 | 5789.20 → 5805.66 | 1.85 → 1.12 | 1.261× | 31504226 |
| 136531378.3 | B AA | Fixed | BA | 173.26 → 150.18 | 533.90 → 411.80 | 9101.18 → 9110.10 | 1.31 → 1.89 | 1.154× | 31581376 |
| 136531379.4 | B AA | Fixed | AB | 229.42 → 184.75 | 669.66 → 489.46 | 9101.12 → 9109.60 | 1.67 → 1.72 | 1.242× | 31581376 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.160992 | -23,357.001169 | -2,814,520.162161 | 2 | 44 |
| B AA | Fixed | -1,281,064.744666 | -23,357.087538 | -1,304,421.832203 | 2 | 76 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.160992 | -23,357.001169 | -2,814,520.162161 | 2 | 44 |
| B AA | Fixed | -1,281,064.744666 | -23,357.087538 | -1,304,421.832203 | 2 | 76 |
