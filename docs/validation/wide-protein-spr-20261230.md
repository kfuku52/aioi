# Wider four-rate amino acid projections for SPR

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

## Arithmetic

Under the existing ordered Linux x86-64 GCC 13 protein build,
dispatch at runtime to AVX-512F when available. Compute 8, 8 and 4
parent states per vector group. Each state still sees all 20 child
states in order. Other AVX processors keep groups of four.
Split the AVX product maximum into two independent reductions and
reuse a representable power of two when rescaling a protein row.
Keep individual ldexp calls for extreme exponents. DNA uses the
existing path. No options or changes to the search policy.

## Fixed 10k scorer

Shirokane mjobs 137601272 used eight pinned Xeon 6966P-C cores,
GCC 13.2 Release and the [515-pattern fixture](arm-protein-products-20261230.md#fixed-10000-tip-scorer).
The same driver ran A, B, C, D then in reverse, with a new process
each time. Every process scored the same 160,000 moves without a
floor and checked 30 passes with varying floors and protected moves.
The SHA-256 digests of the binary64 scores and 4,800,000 keep
decisions agreed across all eight processes. Every retained value
matched exhaustive scoring bitwise. Every rejection was strictly
below its floor. Disassembly found no contracted multiply-adds in
any of the four scorer objects.

| Arm | Source | Change | Wall s | CPU s | Passes 1–2 s | Passes 3–30 s | Peak GiB | Other busy s |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | fc2e9da3 | Baseline | 37.23 | 201.11 | 10.536 | 8.449 | 13.953 | 15.68 |
| B | 1b42e70a | Width | 36.07 | 193.14 | 10.757 | 8.200 | 13.953 | 14.11 |
| C | 3ba54344 | Product and scaling | 35.46 | 194.28 | 10.267 | 7.663 | 13.954 | 10.27 |
| D | 7d426311 | Both | 33.15 | 187.79 | 9.289 | 6.574 | 13.952 | 5.92 |

Times sum two processes per arm. Other busy seconds estimate
co-resident CPU time on the same cores. Wall includes startup,
unfiltered scores and validation. Machine load is a confounder.

- Score SHA-256 `f32c675c6a1499c5d10cce11c80e57d94d81033ba32657662699e7837a76514c`
- Decision SHA-256 `8b4b8cb521bde7610d6ca7f30fad72b7ba4af8e1e64f519ebb6715ded21f16b1`

## Fitted 10k inputs

Use the [two-history protocol](dtl-weighted-targets-20261230.md#paired-10k-searches)
for LG+R4 DTLX, fixed root, η zero, positive transfer, traceback off,
84,021,000 evaluations and 6,500 s per arm. Each task ran A and B
on the same eight pinned Xeon 6966P-C cores. Build 137601149
(`fc2e9da3`) was A in both experiments. The first set used width
alone (137601245). The second used both changes and a test probe
(137601432, `dc98da29`). All 16 fits reached the cap. No missing,
failed, timed-out or normal stops. All eight pairs agreed in scores,
models, reconciliation state, trees and search traces. Mutual RF
was zero.

| Task | Data | Order | Wall A / B (s) | CPU A / B (s) | Max RSS A / B (GiB) | Round A / B (s) | Joint log L | RF to truth |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137601259.1 | Mosaic LG+R4 | AB | 351.78 / 317.65 | 1232.44 / 1201.07 | 26.502 / 26.502 | 207.55 / 181.91 | -4247381.512406 | 186 |
| 137601259.2 | Mosaic LG+R4 | BA | 360.55 / 332.93 | 1319.91 / 1248.56 | 26.503 / 26.503 | 225.65 / 200.61 | -4247381.512406 | 186 |
| 137601259.3 | Skew LG+R4 | BA | 318.27 / 301.76 | 1223.90 / 1167.66 | 26.401 / 26.402 | 179.74 / 169.29 | -4184075.509149 | 446 |
| 137601259.4 | Skew LG+R4 | AB | 390.98 / 349.78 | 1561.09 / 1389.76 | 26.400 / 26.397 | 240.50 / 208.38 | -4184075.509149 | 446 |
| 137601436.1 | Mosaic LG+R4 | AB | 341.14 / 305.01 | 1309.29 / 1189.69 | 26.501 / 26.502 | 201.83 / 178.19 | -4247381.512406 | 186 |
| 137601436.2 | Mosaic LG+R4 | BA | 349.77 / 316.26 | 1260.09 / 1198.49 | 26.506 / 26.503 | 216.28 / 186.87 | -4247381.512406 | 186 |
| 137601436.3 | Skew LG+R4 | BA | 351.38 / 339.84 | 1322.69 / 1238.64 | 26.403 / 26.404 | 207.40 / 202.51 | -4184075.509149 | 446 |
| 137601436.4 | Skew LG+R4 | AB | 331.89 / 333.79 | 1212.94 / 1161.66 | 26.400 / 26.401 | 196.47 / 193.81 | -4184075.509149 | 446 |

| Variant | Wall s | Wall change | Faster pairs | CPU s | CPU change | Midpoint s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Width | 1421.58 → 1302.12 | −8.40% | 4/4 | 5337.34 → 5007.05 | −6.19% | 699.09 → 613.75 |
| Both | 1374.18 → 1294.90 | −5.77% | 3/4 | 5105.01 → 4788.48 | −6.20% | 674.01 → 615.77 |

Both experiments reduced midpoint time in every pair. One Skew
order took 1.90 s longer overall with the combined code. The jobs
had different baselines under shared load. They do not isolate an
incremental whole-fit advantage for the maximum reduction.

## Real orthogroups

Use the [same Triphyophyllum protocol](lg-identity-partials-20261230.md),
including all roots, automatic η, Viterbi derivation and a first-round
limit with 1,800 s per arm. Compare the combined build to A.
Job 137601589 and repeat 137601746 each ran two orders per input.
All 24 fits reached the round cap, with no missing results, failures,
timeouts or normal stops. Every pair matched evaluations, scores,
models, trees and search traces. RF between arms was zero.
Repeat task 2 used EPYC 9654. Other tasks used Xeon 6966P-C.
Rows sum both orders and report maximum RSS. Sequence time excludes
nested phases.

| Study | OG | Pairs | Wall s | CPU s | Peak MiB | Sequence s | Instructions (10⁹) | Evaluations | Joint log likelihood |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| First | 35 | 2/2 | 103.77 → 96.50 | 229.35 → 225.62 | 805 → 807 | 49.90 → 44.26 | — | 105510 | -15795.100497 |
| First | 65 | 2/2 | 59.38 → 62.78 | 159.66 → 159.25 | 1661 → 1660 | 80.79 → 83.91 | — | 65190 | -61135.821324 |
| First | 42 | 2/2 | 57.85 → 66.33 | 138.24 → 139.88 | 636 → 635 | 16.24 → 19.35 | — | 93251 | -81424.404382 |
| Repeat | 35 | 2/2 | 134.82 → 126.05 | 260.83 → 259.76 | 812 → 812 | 67.06 → 63.21 | — | 105510 | -15795.100497 |
| Repeat | 65 | 2/2 | 75.04 → 75.44 | 154.75 → 156.07 | 1660 → 1661 | 97.10 → 96.45 | — | 65190 | -61135.821324 |
| Repeat | 42 | 2/2 | 67.83 → 63.65 | 136.23 → 137.80 | 634 → 632 | 22.88 → 21.05 | — | 93251 | -81424.404382 |

The first set took 221.00 → 225.61 s (+2.09%) with 0.47% lower
CPU. The repeat took 277.69 → 265.14 s (−4.52%) with 0.33% higher
CPU. There is no consistent improvement for these smaller inputs.

## Additional fixed-scorer trials

The following paired screens ran on the same processor model with
a separate baseline per job. Both hashes matched in all 24 processes.
Ancestor sharing produced small CPU changes amid differing load.
Pairing or grouping sites throughout scoring increased CPU. Computing
only ancestor rows in groups of four saved some CPU in one trial but
had higher elapsed time. These trials are excluded from this change.

| Job | Trial | Total wall s | Total CPU s |
| --- | --- | ---: | ---: |
| 137601416 | Shared paths, then skip unused midpoint rows | 44.82 → 44.11 / 40.39 | 200.04 → 199.69 / 197.71 |
| 137601674 | Shared paths plus skips on wide projections | 39.48 → 37.20 | 192.96 → 188.96 |
| 137601727 | Groups of two or four, generic join | 42.83 → 46.25 / 47.63 | 202.03 → 213.26 / 221.61 |
| 137601876 | Groups of two or four, AVX join | 39.83 → 41.45 / 40.92 | 181.27 → 186.27 / 189.78 |
| 137601876 | Four sites on unscored ancestors only | 39.83 → 45.54 | 181.27 → 173.92 |

## Verification

A regression checks the exponent and all 80 entries against an
ordered scalar projection in 36 cases. It includes every observed
state and mixtures spanning 60 binary exponents. The product test
also covers extreme scales. Mac Release CTest passed 121/121 on
the fallback. The width-only and combined Shirokane builds passed
92/92 each. The [registered five-method comparison](../five_method_comparison.md)
completed 560/560 fresh Mac fits with unchanged scientific results.
