# Direct rechecks and deadline pilots in NNI scans

## Implementation

With a fixed model and branch lengths, a single-move NNI scan
retains just the highest objective. The old recheck threshold was
the score at the start of the round minus 10⁻⁶. If a better move
has already been found, we now also require the proposed value to
be within 10⁻⁵ of the best score so far, or higher. All such moves
are still rechecked in the ordinary order. SPR, ranked refinement
and nonfinite incumbents keep the earlier test. This tolerance is
a numerical safeguard, not a bound on every possible input.

A positive-η NNI pass with a wall deadline previously made 32
serial proposals each round before deciding whether to build the
[shared table](parallel-x1-nni-20261219.md). We time the completed
table, then go straight to the next table if at least twice the
measured duration remains. A missing or failed table, a first
attempt or a short remaining deadline still uses the pilot.
This choice affects scheduling, never the search budget.

A 4,096-tip unit test checks a fixed FreeRate search against direct
scoring of every NNI. It includes individually improving moves that
fall short of an earlier winner. The selected tree, exact sequence
score, total evaluations and topology counts agree.

## Shirokane on December 19–20, 2026

The [positive-spr16-nni-only profile](../../benchmarks/streamed_spr/large_freerate_20261219.json)
fixes GTR+R4 or LG+R4, branches, root, D = T = 0.1, L = 0.2 and
η = 0.35 for DNA or 0.45 for protein. Each simulation has 10,000
tips in 1,000 species. B has 768 nt or 256 amino acids. X1 B DNA
has 1,536 nt and X1 A protein has 768 amino acids. These are NNI
searches without grouping, with ceilings of 5,400 s, 10¹² evaluations
and 100,000 rounds. They do not measure full SPR searches.

Each pair used aioi 0.1.57-dev prototypes built in GCC 13.2 Release
on the same eight Neoverse-N1 cores in the order shown. A is the
control and B the individual change. Ratios divide A wall time by
B wall time. Other cores estimates concurrent use of the same
cores. The paired runs matched scores, fitted states, trees with
lengths (RF 0), traces and evaluation counts. Independent replay
checked each distinct endpoint within 10⁻⁸. An exact match of the
verification binary, all input bytes, tree and scoring options can
share a replay score. All inference timings are separate.

Verification snapshot on December 20 at 01:37 JST.

### Narrowing the direct recheck

Build 136532350, binaries `e95303ed5d6a91b2` → `efb6bc2da2ba0e46`. Both arms stopped normally in 4/4 verified pairs.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | Evaluations |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136532352.1 | B DNA | Fixed | AB | 364.41 → 320.81 | 1288.00 → 1253.48 | 3825.56 → 3825.00 | 1.07 → 0.68 | 1.136× | 1239753 |
| 136532353.2 | B AA | Fixed | BA | 2399.76 → 813.60 | 6215.31 → 4651.33 | 5201.00 → 5200.50 | 0.57 → 0.23 | 2.950× | 2819437 |
| 136532354.3 | X1 B DNA | Fixed | BA | 1056.67 → 421.44 | 2402.38 → 1782.03 | 4076.62 → 4063.44 | 1.40 → 0.37 | 2.507× | 1539693 |
| 136532356.4 | X1 A AA | Fixed | AB | 2517.85 → 1332.07 | 5262.87 → 4585.52 | 6910.12 → 6910.50 | 3.18 → 3.47 | 1.890× | 1399721 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,988,937.784809 | -36,535.116871 | -3,025,472.901680 | 122 | 182 |
| B AA | Fixed | -1,320,918.106089 | -36,636.924541 | -1,357,555.030629 | 280 | 340 |
| X1 B DNA | Fixed | -7,049,173.085439 | -37,035.807049 | -7,086,208.892488 | 150 | 22 |
| X1 A AA | Fixed | -4,343,688.541112 | -37,027.196199 | -4,380,715.737311 | 138 | 16 |

### Using the last completed table time after narrowing the recheck

Build 136532394, binaries `efb6bc2da2ba0e46` → `7d44e827c173a873`. Both arms stopped normally in 4/4 verified pairs.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | Evaluations |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136532395.1 | B DNA | Fixed | AB | 269.26 → 242.89 | 1228.62 → 1203.51 | 3824.31 → 3824.00 | 0.37 → 0.24 | 1.109× | 1239753 |
| 136532397.2 | B AA | Fixed | BA | 850.42 → 761.83 | 4592.86 → 4512.94 | 5199.94 → 5201.44 | 0.30 → 0.11 | 1.116× | 2819437 |
| 136532399.3 | X1 B DNA | Fixed | BA | 369.15 → 320.08 | 1789.33 → 1739.05 | 4064.56 → 4202.94 | 0.44 → 0.14 | 1.153× | 1539693 |
| 136532400.4 | X1 A AA | Fixed | AB | 747.45 → 680.80 | 4610.90 → 4548.15 | 6911.56 → 6912.69 | 0.31 → 0.18 | 1.098× | 1399721 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,988,937.784809 | -36,535.116871 | -3,025,472.901680 | 122 | 182 |
| B AA | Fixed | -1,320,918.106089 | -36,636.924541 | -1,357,555.030629 | 280 | 340 |
| X1 B DNA | Fixed | -7,049,173.085439 | -37,035.807049 | -7,086,208.892488 | 150 | 22 |
| X1 A AA | Fixed | -4,343,688.541112 | -37,027.196199 | -4,380,715.737311 | 138 | 16 |
