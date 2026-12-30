# Independent category maxima during protein rescaling

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

## Change

Rescaling 20 states across four rate classes used one long chain
of vector maxima. The AVX and NEON CPU plugins now compute four
shorter chains, combine the category maxima, then use the existing
horizontal reduction, normalization and log scaling. Keep zero as
the initial value in each chain and the previous running maximum
as the second AVX operand. Four-state rescaling is unchanged.

## Direct comparison

The driver built the old and new functions in separate translation
units and ran both on the same doubles. Seed 9274361, nonzero
range offset, stride seven patterns longer than the test range,
7, 80, 511 and 1,536 patterns. Varying maxima, unit maxima,
mixed zero, unit and varying sites, and a stress case with signed
zeros and subnormals. All 32 combinations including both cumulative
scale modes agreed byte for byte on partials, local scales and
cumulative arrays, including padding, on each host.

Timing included the input copy, alternating optional cumulative
writes and floor(2,048,000 / patterns) repetitions per measurement.
The three larger sizes and the first three inputs each used ABBAABBA.
Each host supplied 72 measurements. The driver reset cumulative
arrays before each arm. An earlier setup run without that reset
was excluded. Apple Clang 21 on M2 Max, GCC 13.2 on one pinned
Xeon 6966P-C core in Shirokane mjobs 137602020.

| Host | Input | Wall s | Change | CPU s | Change |
| --- | --- | ---: | ---: | ---: | ---: |
| M2 Max | Varying | 0.96467 → 0.79905 | -17.17% | 0.91679 → 0.73500 | -19.83% |
| M2 Max | Unit | 0.46547 → 0.40926 | -12.08% | 0.45210 → 0.40073 | -11.36% |
| M2 Max | Mixed | 0.69937 → 0.60758 | -13.12% | 0.67950 → 0.58689 | -13.63% |
| M2 Max | Combined | 2.12951 → 1.81589 | -14.73% | 2.04839 → 1.72263 | -15.90% |
| Xeon | Varying | 1.24446 → 0.98003 | -21.25% | 1.23779 → 0.97480 | -21.25% |
| Xeon | Unit | 0.53086 → 0.53081 | -0.01% | 0.52804 → 0.52799 | -0.01% |
| Xeon | Mixed | 0.94522 → 0.79676 | -15.71% | 0.94023 → 0.79260 | -15.70% |
| Xeon | Combined | 2.72055 → 2.30759 | -15.18% | 2.70607 → 2.29538 | -15.18% |

## Search-level checks

The three [Triphyophyllum inputs and search protocol](lg-identity-partials-20261230.md)
used LG+R4, DTLX, eight threads, one round, an evaluation limit of
10¹² and an external 1,800 s per Shirokane arm. All 12 pairs
(AB and BA per input per platform) stopped at the round cap.
No normal stops, failures, timeouts or missing results. Each
matched joint, sequence and reconciliation scores, tree and search
trace hashes and evaluation counts within platform. Mutual RF was
zero throughout. Seconds and instructions are sums, peak memory
is the maximum, and sequence time is exclusive. The input protocol
defines the remaining settings.

| CPU | OG | Pairs | Wall s | CPU s | Peak MiB | Sequence s | Instructions (10⁹) | Evaluations | Joint log likelihood |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Shirokane | 35 | 2/2 | 139.60 → 148.19 | 306.23 → 305.36 | 809 → 809 | 69.86 → 66.63 | — | 105510 | -15795.100497 |
| Shirokane | 65 | 2/2 | 57.60 → 58.18 | 156.66 → 155.04 | 1658 → 1659 | 79.18 → 79.04 | — | 65190 | -61135.821324 |
| Shirokane | 42 | 2/2 | 57.66 → 54.29 | 138.56 → 137.45 | 632 → 633 | 16.39 → 13.09 | — | 93251 | -81424.404382 |
| M2 Max | 35 | 2/2 | 192.26 → 140.78 | 160.16 → 155.73 | 1042 → 1049 | 117.79 → 86.59 | 1941 → 1944 | 105510 | -15795.100498 |
| M2 Max | 65 | 2/2 | 96.08 → 90.62 | 156.60 → 157.60 | 2172 → 2033 | 62.94 → 56.42 | 1631 → 1631 | 65109 | -61135.821330 |
| M2 Max | 42 | 2/2 | 94.87 → 111.02 | 131.98 → 138.11 | 961 → 882 | 44.17 → 46.96 | 1631 → 1631 | 93261 | -81424.404382 |

Shirokane job 137602023 used builds 137601840 and 137601992.
The Mac installed CLI was identical. The CPU plugin changed from
`345da255` to `42b64b75` (SHA-256 prefixes). Both runners verified
the loaded libraries. The source snapshots were `ee3f71f0` and
`cc41c4c9`. Shared load affected timing. The Shirokane total was
254.86 → 260.66 s (+2.28%) with CPU −0.60%. On the Mac it was
383.21 → 342.42 s (−10.64%) with CPU +0.60%. The direct speedup
is reproducible on both CPUs. The observed differences across
whole searches do not establish a general speedup.

Release CTest passed 121/121 on the Mac in 302.67 s and 92/92
on Shirokane in 320.09 s. Mac ASan and UBSan passed the exact
BEAGLE kernel (2.30 s), candidate (285.97 s) and branch (264.84 s)
regressions. The [registered control](../five_method_comparison.md)
completed 560/560 fresh fits with unchanged outcomes.
