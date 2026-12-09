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

The first three verified Xeon 6966P-C pairs used 3,200 evaluations.
The 541-copy GTR+R4 repeats took 124.81 → 25.05 and 126.92 →
23.02 seconds for ordered parallel scores. Their peak RSS was
127.50 → 605.24 and 127.50 → 591.23 MiB. The LG+R4 pair took
82.91 → 23.76 seconds at 168.00 → 697.50 MiB. All scientific
outputs matched byte for byte. The cache-only LG+R4 arm took
91.53 seconds. The cache-only GTR+R4 arms took 99.01 and 100.70
seconds. On the 253-copy GTR+R4 control, the ordered parallel
path took 17.37 → 6.11 and 16.82 → 5.98 seconds with matching
outputs. Peaks were 63 → 315 MiB. The cache-only runs on that
input took 22.48 and 21.90 seconds. Cache admission remains
experimental.

The 12-input normal-stop comparison is 135008631. It uses fresh
paired baseline and parallel DTLX, parallel-build DTL and GeneRax DTL.
Each family shares one physical eight-core allocation, starting tree
and sets of input hashes. Its safeguards set a 12-hour process ceiling
per DTLX arm and six hours per DTL or GeneRax DTL arm. The common
DTL score and true-tree RF (where available) are evaluated on the
published endpoints. At adoption the native replay establishes speed
at matched work. The longer comparison is still pending.
