# Four concurrent serial FreeRate fitting trials

GTR+R4 and LG+R4 fixed-tree fits with individually serial pruning can
use four trial workspaces when the caller requests at least four
cores. The same one-million node-pattern-state work threshold applies.
The optimizer consumes finite-difference scores in its original order
and charges them against the same evaluation budget. The odd-budget
regression compares score, evaluation count and fitted parameters
bit for bit against the single-worker fit for both models.

## Eight-core Shirokane measurements

Both 253-copy simulated alignments start with the same tree and
substitution and reconciliation parameters in each pair. DTLX fits η
and uses all-root search, branch updates and radius-four adaptive SPR.
Each pair had eight pinned physical cores on the same node. The
seven-round comparisons show the means of two repetitions per build
in ABBA or BAAB order. They reached the same evaluation counts within
each pair. The trees with branch lengths, likelihood components,
fitted parameters and ordered search traces matched exactly.

| Seven-round comparison | Job | Wall s | Sequence parameter fit s | Gradient s | Peak RSS MiB | Evaluations | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4, EPYC 9654 | 135252550 | 133.23 → 124.48 | 26.18 → 18.97 | 15.42 → 8.48 | 394.22 → 417.15 | 863,784 | 24 |
| LG+R4, Xeon 6966P-C | 135252551 | 123.83 → 117.66 | 26.50 → 20.99 | 10.76 → 5.51 | 479.55 → 490.38 | 792,577 | 38 |

The same prototype then reached the ordinary stop on both inputs in
reverse build order across the two models. Both ends of each pair
had byte-identical trees and traces, the same fitted model, and RF 18
to truth. The additional workspaces trade higher peak RSS for shorter
elapsed time. Total process CPU time rose from 890.37 to 914.76 seconds
for DNA and from 918.01 to 928.53 seconds for protein.

| Ordinary stop comparison | Job | Wall s | Sequence parameter fit s | Peak RSS MiB | Evaluations | Joint log-likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4, EPYC 9654 | 135251851 | 469.14 → 455.59 | 121.04 → 98.55 | 428.55 → 457.22 | 3,999,221 | −118486.93821461417 |
| LG+R4, Xeon 6966P-C | 135251854 | 519.93 → 495.13 | 131.09 → 107.87 | 533.67 → 597.41 | 4,164,375 | −77830.2756472904 |
| Integrated GTR+R4, EPYC 9654 | 135253965 | 522.61 → 492.56 | 139.82 → 108.01 | 430.42 → 460.41 | 3,999,221 | −118486.93821461417 |
| Integrated LG+R4, Xeon 6966P-C | 135253967 | 525.71 → 500.59 | 128.58 → 107.25 | 535.52 → 605.68 | 4,164,375 | −77830.2756472904 |

Both integrated runs reproduced the same ordinary stops, exact
search traces and RF 18. Process CPU time was 948.29 → 938.79
seconds for DNA and 916.60 → 917.89 seconds for protein.
Other activity on the pinned cores was 2.45 → 2.37 and
3.62 → 3.37 equivalent cores, respectively. The 502-copy empirical
GTR+R4 control used four existing BEAGLE model workers in both
builds. Its seven-round endpoints and search work matched exactly
and wall time varied from 438.47 to 460.35 seconds (135253970.1).

In the three-arm GTR+R4 pilot (135250622), the existing two-lane
fit and four- and eight-lane trials all produced identical results.
Whole wall was 103.63, 95.80 and 96.62 seconds, respectively. Peak
RSS was 367.67, 395.48 and 468.27 MiB. Four lanes preserve most
of the available parallelism while using less memory than eight.

The Mac Release/reference build passed all 111 CTests and its
focused sanitizer test. The installed GNU build passed 78 CTests.
Both standing five-method audits matched all 560 scientific rows
and 336 fitted aioi states.
[Standing comparison](../five_method_comparison.md)

The signed commands, input and binary digests, per-process CPU
activity, individual measurements and output archives are recorded in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
