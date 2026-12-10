# Initial FreeRate fits with two to four workers

Eligible shared native GTR+R4 and LG+R4 workspaces that previously
fit one model at a time with one worker can distribute the four rate
categories across up to four requested workers. The change applies
from 8,192 tips and keeps the existing floating-point and resource
guards. A CPU-time limit retains the previous fit policy. Concurrent
finite-difference trials require enough workers for both groups.

The GNU 13.2 Release executables ran each Simulation B
pair on the same pinned physical EPYC 9654 cores with the same inputs
and BEAGLE plugin. Simulation B has 10,000 gene copies and 1,000
species. Both arms reached the 1,100,000-evaluation ceiling. Fitted
models, rooted trees with branch lengths, traces, likelihoods and
RF matched exactly within each pair.

| Model | Columns | Workers | Job | Model fit wall s | Whole wall s | Process CPU s | Peak RSS MiB | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 768 | 4 | 135219186 | 246.49 → 81.24 | 387.32 → 222.69 | 453.47 → 491.83 | 1818.36 → 1818.76 | 112 |
| LG+R4 | 256 | 4 | 135219188 | 325.04 → 81.18 | 597.73 → 341.31 | 738.28 → 729.02 | 2506.57 → 2508.20 | 112 |
| GTR+R4 | 1,536 | 2 | 135219193 | 422.03 → 232.87 | 679.61 → 468.35 | 719.11 → 752.30 | 2794.38 → 2795.25 | 120 |

The 768-column DNA pair ran baseline first. The other pairs ran
candidate first. In the four-core pairs, model-fit workers increased
from one to four. Other
activity fell from 1.84 to 0.76 and from 1.95 to 1.05 equivalent
pinned cores, respectively. The model phase fell by 165 and 244
seconds. Branch optimization took 103.96 → 104.24 seconds for DNA
and 163.10 → 147.49 seconds for protein. In the two-core DNA pair,
the fitter used both workers and other activity fell from 0.81
to 0.12 equivalent cores. These are fixed-work checkpoints within
inference.

The four-core GTR+R4 CPU-limit control (135221267) retained one
model-fit worker and exact scientific outputs at 562,001 evaluations.
The eight-core LG+R4 control (135221268) retained eight model-fit
workers and exact scientific outputs at 479,001 evaluations. Both
controls stopped at their evaluation ceilings.

Kew locus 4471 is a 472-column empirical protein alignment with
10,000 tips. In the two-core sequence-only LG+R4 pair, the model fit
took 383.43 → 189.10 seconds and the whole 1,100,000-evaluation process
took 751.80 → 579.41 seconds (job 135219192). CPU was 956.71 →
911.03 seconds, peak RSS was 2719.18 → 2720.28 MiB and other
pinned-core activity was 0.46 → 0.27 cores. Fitted results matched
exactly and both trees had RF 0 to the input topology.

The three-core Simulation B controls also matched exactly, with
three fit workers and RF 120 to truth. Model fits took 51.64 →
28.62 seconds for GTR+R4 (job 135222866, 562,001 evaluations) and
222.34 → 109.70 seconds for LG+R4 (job 135222869, 479,001
evaluations). Whole wall time was 118.51 → 94.22 seconds and
308.99 → 194.35 seconds. Other activity was 0.65 → 0.83 and
0.54 → 0.12 pinned cores.

The Mac Release/reference build passed 111 CTests and the full
GNU build passed 78 CTests. The Mac suite verified 560 inventories
and 1,120 independent RF values. GNU job 135222270 verified 1,120
inventories and 2,240 independently computed RF values across the
two installed builds. Every scientific row and all 336 fitted
aioi states agreed within each platform.
[Standing comparison](../five_method_comparison.md)

Signed commands, input and executable hashes, pinned CPU lists, load
observations, phase timings and output archives are recorded in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
