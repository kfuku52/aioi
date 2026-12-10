# Positive-eta radius-four SPR scoring

Commit `b8b0e708` extends the small FreeRate batch
admission to unfiltered radius-four scans at positive eta. The existing
parallel DTLX cursor supplies reconciliation scores in ordinary move order.
The candidate keeps the existing shortlist recheck with the ordinary
arithmetic. The sequence-only arm uses the serial reconciliation scorer for local scans.

## Registered comparisons

The paired crossover on Shirokane uses eight physical EPYC 9654 cores per
allocation and runs the two aioi arms on the same core set, in opposite
orders. It uses the 253-copy, 125-species DTL simulation with either 768
nucleotide columns (GTR+R4) or 256 amino-acid columns (LG+R4). Both models also
have a sequence-only diagnostic arm. The two controls are the 247-copy DNA
simulation and the 502-copy empirical protein family Triphyophyllum OG0000042.
The registered commands, input hashes, Linux Release patches and compiled
binary hashes are archived under
`/opt/benchmark/user/local-benchmarks/aioi-positive-radius4.sN5lzNBl`. The 7,080-second
aioi search ceiling and 7,200-second process ceiling are safety ceilings.
GeneRax 2.1.3 runs under the existing MPI DTL protocol.

Job 135094296.1 stopped before inference because the scheduler binding gave
64 distinct physical cores to an eight-slot allocation. That attempt is
retained. Array 135095084 uses the previously validated Shirokane binding.
All 16 scheduled fits in that array stopped normally. All method arms use
aioi 0.1.53-dev or GeneRax 2.1.3. The Linux build uses GCC 13.2 Release.

| 253 tips | Task / host | Base wall s | Both wall s | Wall reduction | GeneRax DTL wall s | aioi base / both peak RSS MiB | GeneRax sampled process-tree peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 1 / node-09ae2 | 881.39 | 777.98 | 11.7% | 34.88 | 499.69 / 500.89 | 823.17 |
| GTR+R4 | 2 / node-e1ac5 | 877.79 | 768.09 | 12.5% | 35.45 | 500.30 / 499.89 | 821.24 |
| LG+R4 | 3 / node-08c0c | 1,211.46 | 1,029.67 | 15.0% | 193.23 | 603.45 / 604.23 | 996.28 |
| LG+R4 | 4 / node-08c0c | 1,213.89 | 1,049.78 | 13.5% | 180.23 | 606.55 / 604.18 | 996.83 |

The rooted trees and branch lengths, fitted parameters, ordered traces, and
all recorded search counts match in the four crossovers. Both GTR+R4 pairs
return joint log-likelihood −118486.93821461417 in 4,115,932 evaluations.
Both LG+R4 pairs return joint log-likelihood −77830.2756472904 in 4,317,117
evaluations. The independent fixed-tree rescoring matches within 4.37e-11 log
units. The unrooted RF to truth is 18 in every aioi arm, and 30 and 26 in the
GeneRax DNA and protein arms, respectively.

Most of the savings occur in the separate search initialized at positive eta.
That stage takes 617.79–619.60 seconds in the DNA baseline and 509.09–515.66
seconds in the candidate. The protein stage takes 847.55–860.03 and
683.86–696.69 seconds, respectively. The sequence-only diagnostic arms take
851.53 seconds for DNA and 1,103.11 seconds for protein, with exact endpoints.
These diagnostic arms use timing instrumentation and their own allocations.

Both positive-eta controls stopped normally and reproduced the previous
native scores, fitted parameters, rooted trees including lengths, ordered
trace, and evaluation counts. Their independent fixed-tree score differences
were at most 1.31e-10 log units.

| Control | Wall s | Joint log-likelihood | Eta | RF to truth |
| --- | ---: | ---: | ---: | ---: |
| 247 tips, GTR+R4 ILS simulation | 1,821.17 | −80068.17492782176 | 0.03558846 | 38 |
| 502 tips, LG+R4 Triphyophyllum OG0000042 | 1,151.08 | −80195.31515666666 | 0.12801656 | — |

The instrumented Apple M2 Max pilot fixes eta at 0.2 and compares the same
330,000 charged evaluations in all arms. Both repeats reproduce the rooted
tree including lengths, fitted substitution and DTL rates, and full ordered
trace in each of the three arms.

| 253 tips | Order | Base wall s | Sequence only s | Both wall s | Joint log-likelihood | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | Base first | 64.72 | 61.14 | 50.60 | −118551.30855811475 | 38 |
| GTR+R4 | Both first | 63.41 | 58.83 | 48.06 | −118551.30855811475 | 38 |
| LG+R4 | Base first | 95.21 | 77.84 | 67.67 | −77934.29551411755 | 58 |
| LG+R4 | Both first | 94.65 | 76.36 | 67.61 | −77934.29551411755 | 58 |

The standing JC DNA suite
uses the actual Release candidate executable and independently verifies all
560 inventories and 1,120 RF calculations. It reproduced all 560 scientific
rows, including exact tree hashes. The JC suite uses one worker. The
FreeRate study uses eight workers.

On simulation A with 10,000 tips and 1,000 species, the matched fixed-root
prefixes used 2,000 GTR+R4 evaluations and 1,999 LG+R4 evaluations per arm.
They reproduced the tree, trace, fitted coefficients, and joint score.
The GTR+R4 pair took 10.43 and 10.49 seconds at peak RSS 2,048 and 2,037 MiB.
The LG+R4 pair took 12.34 and 12.09 seconds at peak RSS 3,028 and 3,026 MiB.
Both cases stopped at the evaluation limit during the eta-zero boundary.

## Shared root seed experiment

The isolated native prototype uses the optimized scalar join in the existing
all-edge recursion. It shares the positive seed values 0.2, 0.5 and 1 across
the roots and preserves the continuous optimization per root. On the start
and fitted 253-tip topologies, the fixed-seed scores matched exactly for all
6,036 roots and seed combinations, including the child-reversed inputs.
In the eight-lane optimization replay on the fitted topology, both initial
eta values preserved all 503 root profiles exactly, including the 8,750
and 9,239 ordered trials, respectively. On Apple M2 Max the mean wall time
changed from 4.337 to 3.850 seconds at initial eta 0.2, and from 4.603 to
4.216 seconds at initial eta 0.035. These means use both orders and include
precomputing the three tables. Times aggregated across lanes overlap.
The isolated fixed-eta table itself was slower than a warm single cursor
sharing one eta. The improvement here is for interleaved eta profiles.

The fixed-seed comparison also reproduced 2,946 scores on the 247-tip
ILS simulation, 6,726 on the 562-tip ILS simulation, and 6,006 on the
502-tip empirical amino-acid family, including child-reversed inputs.

Shirokane array 135096699 compares the prototype in integrated inference
with a seven-round limit. All eight runs returned verified partial trees.
Each pair matches the rooted tree, parameters, scores, RF, ordered trace,
and the full 873,238 DNA or 801,736 protein evaluations, respectively.
The pairs also match all 18,542 DNA and 18,246 protein root and eta trials.
The whole-run benefit varies with execution order, so the shared table
remains experimental.

| Model | Task | Current wall s | Shared seeds wall s | Current / shared root-scoring s | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 1 | 172.41 | 169.72 | 30.25 / 28.11 | 24 |
| GTR+R4 | 2 | 174.01 | 179.84 | 30.07 / 30.97 | 24 |
| LG+R4 | 3 | 192.76 | 187.87 | 28.15 / 25.94 | 38 |
| LG+R4 | 4 | 195.51 | 194.20 | 27.78 / 26.28 | 38 |

## SPR cache across rounds

The retained-worker pilot scores the first 6,144 moves of each of six
radius-four neighborhoods in six contiguous worker blocks at fixed rates
and eta 0.2. Each round starts from a nearby topology obtained by a fixed
SPR move. All 36,864 scores per arm matched exactly. Holding the six backend
caches across rounds changed 4,443,082 joins to 4,412,028 across both repeats
(0.70% fewer). The corresponding wall sums were 5.91 and 6.22 seconds on
Apple M2 Max. The cache variant stays experimental.
