# AVX DNA branch-update rows

The native branch-update kernel processes the four conditional DNA
states in AVX lanes on eligible GNU/Linux x86-64 Release builds.
Each lane accumulates child states in the original order. Products,
normalization, repeated-pattern rows and log scales retain the
scalar operation order. The build requires binary64 SSE arithmetic
without FMA or fast math. Short site ranges use the scalar kernel.

Shirokane used the registered 10,000-copy, 1,000-species Simulation B
DNA alignment with 1,536 columns. All processes in each comparison
shared the same eight physical cores, inputs and BEAGLE plugin.
Within each group the trees with branch lengths, objective, model,
traces and work counts matched exactly. RF to the simulation truth
was 120.

| Workload | Job | Evaluations | Whole wall s | Branch phase wall s | Process CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Fitted GTR+R4 and DTL, EPYC 9654 | 135223466 | 1,100,000 | 247.21 → 228.21 | 162.20 → 142.92 | 689.72 → 644.13 | 2797.17 → 2796.64 |
| Fixed GTR+R4, sequence-only, EPYC 9654 | 135223469 | 200,000 | 32.22 → 30.04 | 29.47 → 27.19 | 54.41 → 43.84 | 2663.92 → 2663.79 |

The fixed-model row averages two baseline and two candidate
processes in candidate–baseline–baseline–candidate order. Individual
wall times were 29.56, 30.96, 33.48 and 30.51 seconds. Other activity
averaged 1.04 and 1.71 equivalent pinned cores on the baseline
and 1.12 and 2.55 on the candidate. In the fitted pair, other
activity fell from 1.79 to 1.42 cores. Both protocols used an
evaluation ceiling.

The preceding implementation of the same kernel used the opposite
order in a fixed-model pair of pairs on a Xeon 6966P-C
(135221332). Mean wall time fell from 25.49 to 23.65 seconds and
mean CPU from 39.26 to 36.94 seconds, with exact scientific results.

The Mac build passed 111 Release/reference CTests and the GNU build
passed 78 CTests. All 560 Mac standing rows reused exact execution
keys and passed output verification. Fresh GNU and exact-key runs
matched every scientific row and all 336 fitted states in the paired
standing comparison. The native performance binary passed the GNU
focused sequence branch and parallel SPR reconciliation tests.
[Standing comparison](../five_method_comparison.md)

The signed commands, binaries, CPU placement, process measurements
and output archives are recorded in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
