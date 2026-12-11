# Directional search for fixed positive η

For large, constant-undated DTLX searches with fixed positive η,
aioi can reuse the inside likelihood for each directed edge as it
scores all root placements. The directional computation preserves
the native order of the child joins and of the X1 mixture terms.
The native cursor still scores any root whose directional score
could improve the incumbent. It visits roots in the same order,
charges one evaluation per root, and uses the ordinary tie rule.

Each direction remains live through the last consumer of its
inside vector. That includes a parent join, X1 rotations that
read a grandchild, and the final score at an edge. The table can
use up to four independent reconciliation workers. The selected
tree still undergoes fresh independent reconciliation verification.

The CLI enables the table for GTR+R4 and LG+R4 with at least
8,192 copies and enough evaluations to admit the full scan. The
directional kernel also checks the supported species-tree size
(511–2,047 nodes), hidden contraction bound and workspace size.
Explicit cache, CPU or memory settings, or a short remaining
wall budget, keep the usual cursor.

The Shirokane comparisons use 10,000-copy, 1,000-species
simulations and the same pinned physical cores, inputs, rates,
branch lengths and executable dependencies within each pair.
The all-edge protocol scores the initial rooted tree and all
19,997 candidate positions, then verifies the best scored state.
All arms reached the 19,998-evaluation cap and returned verified
partial outputs. Within each comparison, the fitted model, scores,
rooted tree with lengths, trace and RF matched exactly.

| Dataset and model | Job | η | Physical cores | Whole wall s | Root scoring s | Process CPU s | Peak RSS MiB | RF to truth |
| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| Simulation B, GTR+R4, 768 columns | 135239636 | 0.2 | 8, Xeon 6966P-C | 42.72 → 26.34 | 23.15 → 6.93 | 54.39 → 55.68 | 2317.33 → 2379.20 | 120 |
| Simulation B, LG+R4, 256 columns | 135239639 | 0.2 | 8, EPYC 9654 | 143.73 → 45.75 | 108.12 → 11.21 | 153.39 → 82.76 | 3626.93 → 3765.89 | 120 |
| Simulation A, LG+R4, 256 columns | 135239643 | 0.8 | 4, Xeon 6966P-C | 253.43 → 33.20 | 226.97 → 7.09 | 259.10 → 58.06 | 3622.81 → 3762.45 | 106 |

The Simulation B rows average two processes per arm. DNA ran
candidate–baseline–baseline–candidate, with wall times 26.49,
42.46, 42.97 and 26.19 seconds. Other activity averaged 1.13
baseline and 0.59 candidate equivalent pinned cores. Protein ran
baseline–candidate–candidate–baseline, with wall times 141.70,
47.15, 44.35 and 145.76 seconds. Other activity averaged 1.66
baseline and 2.53 candidate equivalent pinned cores. In Simulation A,
other activity was 1.25 → 0.64 cores. The Simulation B candidate
used the ordinary cursor for one competitive placement in each run,
while Simulation A used it for two.

An explicit 128 MiB root cache on Simulation B DNA selected the
usual cursor in both builds. Job 135239646 reached the same
19,998-evaluation cap, with exact scores, trees and RF. Both arms
performed 19,997 ordinary root scores and their RSS was 2248.33 MiB.
Job 135239648 used the 1,200-evaluation ceiling and performed
1,200 ordinary root-score calls in both arms, with matching scientific
outputs and peak RSS of 2199.72 → 2199.92 MiB.

## Matched search wall ceiling

Job 135239645 exercised the next part of the first SPR round on
Simulation B GTR+R4, with 768 DNA columns, fixed η = 0.2, fixed
substitution and reconciliation parameters, and branch optimization
off. The comparison used eight pinned physical Xeon 6966P-C cores.
Both arms hit the 1,900-second search wall ceiling before completing
the round or reaching the 400,000-evaluation ceiling.

| Arm | Verified status | Evaluations | Whole wall s | Process CPU s | Peak RSS MiB | Joint log-likelihood | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | Partial | 216,088 | 1913.58 | 1910.89 | 2321.76 | −3043953.7680752287 | 112 |
| Directional table | Partial | 219,322 | 1916.71 | 1926.93 | 2380.98 | −3043953.7680752287 | 112 |

The candidate completed 3,234 additional evaluations. Both arms
returned the same rooted tree with lengths, likelihood components
and ordered trace apart from evaluation indices. Other pinned
activity was 3.57 → 3.38 equivalent cores. The fixed-budget root
scan and the matched-wall first-round comparison measure different
amounts of search work.

## Checks

The Mac Release/reference build passed 111 tests. The targeted Mac
ASan/UBSan run passed all ordered eta-positive root checks. The
installed GNU build passed all 78 tests. The regression compares all
637 root scores against the ordinary cursor at η = 0.2 and η = 1
and checks interruption before a table can be published. Both
platforms matched all 560 scientific rows and 336 native fitted
states in their standing comparisons.
[Standing comparison](../five_method_comparison.md)

The signed commands, input and binary digests, CPU placement,
phase measurements and output archives are recorded in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
