# Compact protein tips next to an identity partial edge

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

A Mac sample of OG0000035 showed 3,858 top frames in the compact
tip/partial kernel. Its fitted tree had 884 zero lengths among 1,198
edges. When the partial matrix is exactly identity, the dot product
reduces to the corresponding partial plus zero. Multiply that term
by the tip column, preserving column 20 for a missing observation.
Ignore the padding in the identity check. Fall back for overlap,
near identity, signed negative inputs or nonfinite partials.
The disjoint input lets a late rejection replay the whole category.
The double-precision NEON and AVX20 paths share this code.

On the M2 Max the isolated 584-pattern kernel took 0.530 → 0.131
CPU seconds for identity partials and 0.515 → 0.515 for two dense
matrices. Each sum covers two orders with 13,000 calls per arm
per order and a separate bitwise even/odd reference check.

## Three Triphyophyllum protein alignments

OG0000035 has 600 tips and 584 sites, OG0000065 has 407 and 601,
and OG0000042 has 502 and 501. Each pair used the same files,
start and parameters. LG+R4, DTLX ML, eight threads, seed zero,
all roots, no root support, Viterbi derivation, automatic η, adaptive
radius-four SPR staging, SPR batching, no NNI batching, screened
sequence seed, no FreeRate scale step and SPR stop gain one.
One round with a ceiling of 10¹² evaluations. The round counter
includes startup. The external Shirokane limit was 1,800 s per arm.

Each row combines AB and BA. Elapsed seconds, CPU seconds,
exclusive sequence-evaluation seconds and retired instructions are
sums. RSS is the maximum. Nested worker times can exceed elapsed
time. All 24 runs were partial by design at the round cap, with zero
failures, timeouts, missing or normal results. Each pair agreed on
evaluations, joint, sequence and reconciliation scores, tree and
search trace hashes, with zero mutual RF. Counts and scores are per
fit within platform. The two platforms can take different paths.
Shared load affects wall times and high-water marks.

Both runners checked the loaded libraries and their hashes
(Linux loader diagnostics or DYLD_PRINT_LIBRARIES on Mac).
Checking the CLI alone would miss the CPU plugin change.

Shirokane mjobs 137601029, GCC 13.2 Release, snapshots 09eeb794
and 42706090. The M2 Max used Apple Clang 21, f1c34185 and 4448fc8f,
with an identical CLI and CPU plugin digests 20d8d9e0 → 60e8c6df.

| CPU | OG | Pairs | Wall s | CPU s | Peak MiB | Sequence s | Instructions (10⁹) | Evaluations | Joint log likelihood |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Shirokane | 35 | 2/2 | 125.97 → 101.35 | 291.55 → 228.04 | 806 → 808 | 73.50 → 49.04 | — | 105510 | -15795.100497 |
| Shirokane | 65 | 2/2 | 75.05 → 75.42 | 154.90 → 154.38 | 1659 → 1658 | 95.42 → 96.38 | — | 65190 | -61135.821324 |
| Shirokane | 42 | 2/2 | 58.78 → 59.73 | 138.69 → 138.10 | 634 → 633 | 17.23 → 18.34 | — | 93251 | -81424.404382 |
| M2 Max | 35 | 2/2 | 324.19 → 232.47 | 254.01 → 164.65 | 1132 → 965 | 254.33 → 147.36 | 3270 → 1945 | 105510 | -15795.100498 |
| M2 Max | 65 | 2/2 | 95.90 → 89.67 | 162.18 → 159.83 | 2181 → 1844 | 63.87 → 55.91 | 1631 → 1631 | 65109 | -61135.821330 |
| M2 Max | 42 | 2/2 | 160.37 → 142.73 | 142.58 → 142.33 | 738 → 966 | 73.67 → 64.71 | 1631 → 1631 | 93261 | -81424.404382 |

Shirokane wall fell 8.97% and CPU 11.04% in aggregate. On Mac the
respective reductions were 19.91% and 16.46%. Most CPU savings
came from OG0000035. The other two showed small increases in Linux
elapsed time and almost flat instruction counts on Mac. Mac RSS
rose in OG0000042. This is a first-round result only.

CTest passed 121/121 on Mac and 92/92 on Shirokane (137601025).
Tests include whole and partitioned calls, missing states,
irregular padding, overlap and a late negative value.
The [five-method comparison](../five_method_comparison.md)
completed 560/560 fresh DNA controls.
