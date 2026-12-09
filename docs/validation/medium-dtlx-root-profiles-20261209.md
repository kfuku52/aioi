# Parallel root and eta profiles for medium DTLX searches

The ordered root scan can run independent eta profiles on up to eight
workers for eligible constant undated DTLX +R4 runs with 253–999
gene copies and 32–256 species. Each worker has its own root cursor,
DTL back end and default caches. The main cursor admits results in
its original edge order. The serial scorer handles short evaluation
tails. The consumer checks the wall deadline before admitting each
profile. Explicit CPU-time, memory and cache options retain the
ordinary scorer.

## Fixed active-profile work

The baseline was `abb94096` (aioi 0.1.53-dev). Each macOS arm requested
eight workers and used the same signed 541-copy, 250-species simulation
and initial tree. The replay ran the native search with fixed sequence
parameters and branches, D=.15, L=.30, initial eta=.13 and transfer
.06758 for DNA or .06817 for protein. The output contained scores,
chosen eta, search counters, trace and the rooted Newick with lengths.
Every pair matched this output byte for byte and reached the same
evaluation limit. Fresh independent reconciliation scoring of the
1,600-evaluation endpoints agreed within 2.28e-13 log units.

| Substitution | Evaluations | Root candidates | Wall s baseline → parallel | Peak RSS MiB baseline → parallel |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 1,590 | 89 | 32.77 → 8.44 | 131.05 → 704.88 |
| GTR+R4 | 1,600 | 89 | 34.09 → 9.27 | 131.05 → 700.97 |
| LG+R4 | 1,590 | 104 | 20.84 → 7.24 | 168.75 → 695.92 |
| LG+R4 | 1,600 | 105 | 21.30 → 7.51 | 168.97 → 679.50 |

The two signed panels are `dtl-500-dna` and `dtl-500-aa`, with 768 DNA
columns and 256 protein columns. The local prototype, build and replay
receipts are under
`/opt/benchmark/user/local-benchmarks/aioi-medium-root-20261209.ld4do0F8`.
The 253-copy synthetic regression checks a four-worker batch and the
serial tail at 181 total evaluations.

An isolated prototype retained only recurring fixed eta probes in the
directional cache during root scans. Its first GTR+R4 comparison at
T=.01 and 1,600 evaluations took 27.67 → 26.02 s and
130.81 → 110.70 MiB with exact output agreement. It is evaluated
separately from parallelization.

## Additional SHIROKANE runs

The matched fixed-work crossover is 135008365 and the warm-start
adaptive ML array is 135008367. Build 135008129 failed to link the
development replay. The corrected build 135008363 published the
baseline and variant executables with checked hashes. The focused
ThreadSanitizer run passed on macOS, including the serial-tail
regression.

All eight Xeon 6966P-C triples reached 3,200 evaluations. The two
orders per input produced byte-identical scientific outputs across
all 24 arms. The paired trials requested eight physical workers
on the same allocation, one process per arm. RF to the signed
generating tree agreed across each triple.

| Input | Baseline median wall s | Cache-only median wall s | Parallel median wall s | Peak RSS MiB baseline → parallel |
| --- | ---: | ---: | ---: | ---: |
| 541 tips GTR+R4 | 125.87 | 99.86 | 24.04 | 127.50 → 598.24 |
| 541 tips LG+R4 | 83.34 | 92.06 | 25.67 | 168.00 → 696.75 |
| 253 tips GTR+R4 | 17.10 | 22.19 | 6.05 | 63.00 → 315.00 |
| 562 tips LG+R4, ILS simulation | 78.93 | 93.63 | 23.01 | 171.00 → 697.70 |

The selective fixed-eta cache remains experimental. The warm-start ML controls use their own wall ceilings and fitted starts.

The 12-input normal-stop comparison is 135008631. It uses fresh
paired baseline and parallel DTLX, parallel-build DTL and GeneRax DTL.
Each family shares one physical eight-core allocation, starting tree
and sets of input hashes. Its safeguards set a 12-hour process ceiling
per DTLX arm and six hours per DTL or GeneRax DTL arm. The common
DTL score and true-tree RF (where available) are evaluated on the
published endpoints. At adoption the native replay establishes speed
at matched work. The longer comparison is still pending.
