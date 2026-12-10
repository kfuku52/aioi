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

The installed product also ran the registered Kew Tree of Life
release 4.0 locus 4471 DNA alignment with 10,000 tips, 1,416
columns and 1,414 patterns. The eight-core EPYC 9654 pair
(135226161) used sequence-only GTR+R4 and reached 1,100,000
evaluations in both arms. Wall time was 260.31 → 236.01 seconds,
branch optimization was 183.05 → 162.96 seconds, CPU was
726.73 → 646.05 seconds and peak RSS was 2490.55 → 2491.67 MiB.
The scientific outputs matched exactly and RF to the input
topology was zero for both arms. Other pinned-core activity
was 2.23 → 1.87 equivalent cores.

Job 135232341 compared the two builds at a 340-second search
ceiling on the 1,536-column Simulation B alignment. Both arms
returned verified partial GTR+R4/DTL outputs. The candidate
completed 1,912,233 evaluations against 1,722,042 for the baseline.
Joint log-likelihood increased by 0.40619119 and RF to truth was
112 for both arms. Whole time was 349.54 → 349.09 seconds, peak
RSS was 3199.21 → 3199.09 MiB, and other pinned-core activity
was 1.99 → 2.19 equivalent cores. This pair compares quality
under a common wall ceiling.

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
