# Scheduling local DTLX cuts on eight workers

## What changed

For positive η and a factored radius-four workspace, a lane can take
a new cut as soon as it completes the previous cut. The order of
placements in the search stays fixed. Each worker uses its own
factorization scratch and writes to its assigned cut. The caller
checks the clock and waits for all workers. An interrupted window
never publishes a partial set of scores. Other modes retain one
cut per lane per group.

The window covers at most eight cuts per lane, with a smaller
window near the evaluation limit. The workspace estimate charges
the extra score arrays. At 19,999 nodes and eight lanes this is
at most 56 additional arrays of double scores, about 8.54 MiB,
plus the existing worker scratch and any allocator overhead.

## Controlled measurements

Use the [registered simulation suite](../../benchmarks/streamed_spr/large_freerate_20261219.json)
with profile `positive-spr16`, `--spr-radius 4`, `--max-evaluations 400000`
and `--max-wall-seconds 4400`. All families have 10,000 tips in
1,000 species. B has 768 nt or 256 aa, X1 B has 1,536 nt and
X1 A has 768 aa. The searches use GTR+R4 with η = 0.35 or LG+R4
with η = 0.45, D = 0.1, T = 0.1, L = 0.2, fixed parameters, fixed
branches and the given root. Every run reached the one-round cap.
These partial endpoints measure a complete local pass including
final verification. Full ML can take many such rounds.

Each Shirokane pair ran sequentially on the same eight Neoverse-N1 cores
on December 20, 2026 with GCC 13.2 Release, aioi 0.1.57-dev. A → B
is control to candidate. Order is execution order. The ratio divides
control wall time by candidate wall time. Other cores estimates
concurrent CPU load on the allocated cores. Graft seconds are included
in wall time. Binary IDs are SHA-256 prefixes.

### Shared work across cuts

Build 136553144, binaries `7f8e18dfd907de5f` → `03082cf768af1836`. The experimental path was active on all four large trees. The installed code also covers small local passes when the same factored workspace is available and charges the additional score arrays at admission.

| Job | Input | Order | Wall s | CPU s | Graft s | Peak MiB | Other cores | Ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136553145.1 | B DNA | AB | 211.01 → 174.74 | 386.10 → 388.42 | 92.82 → 56.04 | 4042.81 → 4053.44 | 3.62 → 3.56 | 1.208× |
| 136553146.2 | B AA | BA | 223.57 → 148.54 | 476.22 → 482.19 | 109.31 → 42.26 | 6349.25 → 6359.94 | 1.69 → 0.94 | 1.505× |
| 136553147.3 | X1 B DNA | BA | 175.02 → 158.62 | 479.87 → 479.08 | 57.24 → 37.62 | 4286.31 → 4298.62 | 0.46 → 0.76 | 1.103× |
| 136553148.4 | X1 A AA | AB | 223.67 → 187.19 | 782.31 → 786.43 | 70.64 → 35.14 | 8054.75 → 8068.94 | 0.87 → 0.77 | 1.195× |

The four complete passes saved 9.4–33.6% of elapsed time.
CPU consumption changed by −0.2% to +1.3%, and peak RSS increased by
10.6–14.2 MiB. The B protein pair had appreciably less competing work
during B. The two X1 inputs and B DNA also showed shorter graft times.
These runs address parallel wall time. The one-round limit cannot
establish a gain to convergence.

### Sparse temporary rows, excluded

Build 136552498, binaries `7f8e18dfd907de5f` → `c1c7333b79dd3519`. This independent experiment used a hash table for the outside and rotation rows required by each cut, with the original one-cut-per-worker schedule.

| Job | Input | Order | Wall s | CPU s | Graft s | Peak MiB | Other cores | Ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136552500.1 | B DNA | AB | 116.43 → 116.65 | 386.19 → 380.07 | 52.59 → 52.11 | 4045.31 → 4027.12 | 0.22 → 0.21 | 0.998× |
| 136552501.2 | B AA | BA | 145.04 → 144.70 | 479.93 → 475.93 | 52.98 → 51.53 | 6345.00 → 6329.81 | 0.29 → 0.30 | 1.002× |
| 136552502.3 | X1 B DNA | BA | 181.80 → 195.76 | 491.66 → 482.31 | 59.62 → 67.65 | 4285.94 → 4268.38 | 0.54 → 0.62 | 0.929× |
| 136552503.4 | X1 A AA | AB | 336.12 → 334.50 | 755.26 → 749.84 | 92.92 → 91.07 | 8053.50 → 8037.56 | 3.09 → 3.08 | 1.005× |

Peak memory fell slightly. Elapsed time varied from nearly unchanged
to a 7.7% regression on X1 B DNA. The installed code retains the
existing temporary rows.

## Output checks

All eight pairs had identical scores and parameters, trees with branch
lengths, evaluation counts and ordered traces. RF between the two
trees in each pair was zero. Separate CPU BEAGLE scoring differed by
at most 3.1e-9 for every distinct endpoint. Both experiments had these
same results.

| Input | Evaluations | Sequence log L | Reconciliation log L | Joint log L | RF to start | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B DNA | 278,985 | -2,989,399.545144 | -36,536.711501 | -3,025,936.256644 | 8 | 112 |
| B AA | 278,985 | -1,321,379.802928 | -36,626.920398 | -1,358,006.723326 | 8 | 112 |
| X1 B DNA | 273,897 | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | 273,209 | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

Each candidate passed the 79 native tests on Shirokane. The installed
change also exercises a two-lane refill in the direct small-tree
tests. The Apple Release build passed all 113 tests including the
Python references. See the [five-method comparison](../five_method_comparison.md)
for the separate standard cohort.

## Additional allocation trial

### Temporary storage for source rows

Build 136554170, binaries `03082cf768af1836` → `e7f890d1bae6127d`. The candidate reused the output buffer as the right-hand side and deferred allocating means in transient rows. The same one-round protocol applied.

| Job | Input | Order | Wall s | CPU s | Graft s | Peak MiB | Other cores | Ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136554171.1 | B DNA | AB | 98.89 → 98.15 | 388.61 → 373.63 | 32.33 → 31.92 | 4053.50 → 4059.19 | 0.33 → 0.35 | 1.008× |
| 136554172.2 | B AA | BA | 211.75 → 209.36 | 485.82 → 471.86 | 53.77 → 51.20 | 6355.38 → 6355.62 | 2.91 → 2.93 | 1.011× |
| 136554173.3 | X1 B DNA | BA | 187.78 → 191.57 | 504.73 → 490.69 | 50.09 → 50.61 | 4296.94 → 4302.00 | 1.94 → 2.41 | 0.980× |
| 136554174.4 | X1 A AA | AB | 194.97 → 196.78 | 756.65 → 744.83 | 41.64 → 40.96 | 8066.88 → 8067.00 | 0.35 → 0.54 | 0.991× |

The CPU improvement did not translate to consistently lower
elapsed time. This allocation experiment was left out.

## Longer fixed-parameter follow-up

Use the same four simulated families, eight Arm cores, fixed
branches and model parameters, fixed roots, radius four, up to
10¹² evaluations and 100,000 rounds. This is a test of local
tree search with positive η. For fully fitted runs, see the
[10,000-tip model-fitting panel](ordinary-ml-10000-20261219.md).
Each section below used different binaries or time ceilings.
Unrooted RF to truth and to start are absolute split counts.
RF pair compares two normally stopped results from one job.
Independent scoring validates distinct endpoints. Unchecked,
limited and pending arms do not establish a gain at convergence.

Records collected by 06:42 JST on December 20.

### Cut scheduling with NNI batching

A uses the earlier scheduler and B shares work across cuts. The wall ceiling was 7,200 s per arm.

Build 136553144, `7f8e18dfd907de5f` → `03082cf768af1836`. Of 8 planned searches, 2 have verified outputs and 2 have verified normal stops.

| Job | Input | Arm | State | Stop | Wall s | CPU s | Peak MiB | Other cores | Evaluations | Joint log L | RF truth | RF start | RF pair |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136554103.1 | B DNA | A | normal | no-improving-tested-move | 2,926.37 | 7,163.26 | 4,414.38 | 1.68 | 6,696,615 | -3,023,699.17979573 | 90 | 210 | 0 |
| 136554103.1 | B DNA | B | normal | no-improving-tested-move | 1,687.89 | 7,312.66 | 4,389.69 | 1.94 | 6,696,615 | -3,023,699.17979573 | 90 | 210 | 0 |
| 136554104.2 | B AA | B | normal (unchecked) | no-improving-tested-move | 6,681.02 | — | 6,536.19 | — | — | — | — | — | — |
| 136554104.2 | B AA | A | running | — | — | — | — | — | — | — | — | — | — |
| 136554106.3 | X1 B DNA | B | partial (unchecked) | max-wall-seconds | 7,232.30 | — | 4,765.81 | — | — | — | — | — | — |
| 136554106.3 | X1 B DNA | A | running | — | — | — | — | — | — | — | — | — | — |
| 136554107.4 | X1 A AA | A | running | — | — | — | — | — | — | — | — | — | — |
| 136554107.4 | X1 A AA | B | awaiting arm | — | — | — | — | — | — | — | — | — | — |

For B DNA the two outputs matched in tree, branches, likelihood,
model, trace and evaluation count. Elapsed time went from
2,926.37 to 1,687.89 s, a 1.73× ratio. CPU time increased by
2.1%. The pair measures the effect on elapsed time.

### Local cut workspace before the scheduling change

This independent single-arm panel uses NNI batching and a 17,500 s wall ceiling. B labels the local workspace implementation.

Build 136548635, `b669e174490e2852`. Of 4 planned searches, 2 have verified outputs and 2 have verified normal stops.

| Job | Input | Arm | State | Stop | Wall s | CPU s | Peak MiB | Other cores | Evaluations | Joint log L | RF truth | RF start | RF pair |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136548636.1 | B DNA | B | normal | no-improving-tested-move | 1,612.05 | 8,559.92 | 4,281.12 | 0.05 | 6,696,615 | -3,023,699.17979573 | 90 | 210 | — |
| 136548637.2 | B AA | B | normal | no-improving-tested-move | 7,601.60 | 34,274.07 | 6,651.81 | 0.01 | 22,292,247 | -1,356,493.85216546 | 252 | 368 | — |
| 136548638.3 | X1 B DNA | B | running | — | — | — | — | — | — | — | — | — | — |
| 136548639.4 | X1 A AA | B | running | — | — | — | — | — | — | — | — | — | — |

### Earlier NNI batching comparison

These two earlier builds predate the local cut workspace. A has NNI batching off and B has it on. The wall ceiling was 10,800 s per arm.

Build 136538387, `59061fe843d00ec1` → `52b4988368209d98`. Of 8 planned searches, 0 have verified outputs and 0 have verified normal stops.

| Job | Input | Arm | State | Stop | Wall s | CPU s | Peak MiB | Other cores | Evaluations | Joint log L | RF truth | RF start | RF pair |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136538388.1 | B DNA | A | partial (unchecked) | max-wall-seconds | 10,832.16 | — | 3,835.88 | — | — | — | — | — | — |
| 136538388.1 | B DNA | B | running | — | — | — | — | — | — | — | — | — | — |
| 136538389.2 | B AA | B | partial (unchecked) | max-wall-seconds | 10,839.25 | — | 5,201.94 | — | — | — | — | — | — |
| 136538389.2 | B AA | A | running | — | — | — | — | — | — | — | — | — | — |
| 136538390.3 | X1 B DNA | B | partial (unchecked) | max-wall-seconds | 10,840.42 | — | 4,063.94 | — | — | — | — | — | — |
| 136538390.3 | X1 B DNA | A | running | — | — | — | — | — | — | — | — | — | — |
| 136538391.4 | X1 A AA | A | partial (unchecked) | max-wall-seconds | 10,833.13 | — | 6,912.38 | — | — | — | — | — | — |
| 136538391.4 | X1 A AA | B | running | — | — | — | — | — | — | — | — | — | — |
