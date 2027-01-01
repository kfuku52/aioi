# Four-rate outside messages on small Apple arm64 trees

1 January 2027 JST · M4/M6 · parts of RQ-08–12 and RQ-20

Use the existing four-state sibling, propagation and edge-profile
kernels on the [compact branch workspace](flat-branch-memory-20270101.md).
For LG use the existing ordered propagation and project repeated
sibling patterns once where at most half the rows are distinct.
The model, root verification, branch proposals and acceptance test
are unchanged. This extension needs 32–499 tips, at least 64 patterns,
four FreeRate categories, a matching private branch scope, no site
blocking or explicit memory budget, the ordered Apple Clang 21 arm64
build and the default floating-point environment. Other builds retain
their previous paths.

## Search measurements against `d676a9be`

Same M2 Max, Apple Clang 21 Release, one thread, macOS 27.3, shared
host and [branch search recipe](flat-branch-memory-20270101.md#reproduction).
The workload lists the base model, tip count, site count, evaluation
limit and optional comb shape. Six measured pairs in alternating
BA, AB order after one excluded AB pair. Medians in milliseconds,
with peak process RSS in MiB. Wins compare elapsed time.

| Workload | Wall ms | CPU ms | Peak RSS | Wins | Evaluations / updates |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR, 32, 65, 900 | 1.87 → 1.55 | 1.87 → 1.55 | 13.12 → 13.09 | 6 | 899 / 34 |
| GTR, 64, 255, 1600, comb | 37.01 → 31.72 | 36.95 → 31.69 | 24.73 → 24.75 | 6 | 1600 / 148 |
| GTR, 128, 63, 1900 | 4.02 → 4.01 | 4.02 → 4.01 | 16.50 → 16.43 | 2 | 1899 / 63 |
| GTR, 128, 768, 3000 | 59.94 → 51.72 | 59.89 → 51.65 | 46.21 → 46.20 | 6 | 3000 / 92 |
| GTR, 250, 385, 3000 | 39.75 → 34.92 | 39.65 → 34.87 | 48.97 → 48.96 | 6 | 3000 / 109 |
| GTR, 499, 513, 4800 | 93.06 → 81.85 | 92.96 → 81.78 | 105.36 → 105.34 | 6 | 4799 / 165 |
| LG, 32, 65, 900 | 10.74 → 10.36 | 10.72 → 10.34 | 17.99 → 17.96 | 6 | 899 / 40 |
| LG, 64, 127, 1600, comb | 158.11 → 154.04 | 157.97 → 153.73 | 43.28 → 43.22 | 5 | 1600 / 137 |
| LG, 128, 256, 3000 | 139.25 → 134.73 | 139.06 → 134.29 | 66.92 → 66.84 | 6 | 2999 / 133 |
| LG, 250, 256, 4000 | 205.95 → 199.72 | 205.92 → 199.51 | 114.34 → 114.27 | 6 | 4000 / 167 |
| LG, 500, 131, 2100 | 114.24 → 114.01 | 114.09 → 113.58 | 135.67 → 135.60 | 3 | 2099 / 102 |

The eligible cases improved by 12–17% for GTR and 2.6–3.6% for
LG. The 63-site GTR and 500-tip LG controls showed little change.
Requested allocation bytes, evaluations, updates, sequence scores,
trees and traces agreed in every case. In a randomized six-repeat
ablation on the 128-tip DNA case, median elapsed time fell by 6.2%
with just the edge assembly, 4.3% with just the sibling message,
3.0% with just propagation and 13.4% with all three.

## Numeric comparisons

In separate builds of the old and new likelihood translation unit
with `-O3` and with `-O2`, dump each profile's inside and outside
rows, log scales, coefficients, mixture centers and category scales
on return. Compare the binary streams within each optimization
level. Keep all other objects at Release settings. The 928 DNA
profiles and 751 LG profiles agreed byte for byte, including
54,181,416 double values per comparison. Use the nine eligible rows
above plus the following four cases.

| Model | Tips | Sites | Limit | Shape |
| --- | ---: | ---: | ---: | --- |
| GTR | 64 | 128 | 1,400 | comb |
| GTR | 127 | 130 | 5,500 | balanced |
| LG | 128 | 253 | 2,400 | balanced |
| LG | 65 | 140 | 3,500 | comb |

In this check only, on odd site counts set the initial rates to
0, 0.5, 0.5 and 2.5, weights to 0.125, 0.375, 0.25 and 0.25, and
set bit zero every seventh site on all tips. The regression tests
also exercise 73 tips with a highly repetitive subtree and compare
the full search trace, accepted tree and sequence score with a
separate owner.

## Two-round searches

Four alternating pairs per [128-tip workload](short-protein-branches-20270101.md#reproduction),
one thread and a discarded warmup pair. Both arms stopped at the
round cap with exit 6. All tree bytes, ordered traces, scores, Q,
models, budgets and reconciliation states agreed. CPU and wall
times improved in every pair.

| Model | Wall s | CPU s | Peak RSS MiB | Evaluations |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 6.566 → 6.089 | 6.534 → 6.053 | 56.41 → 61.49 | 112,219 |
| LG+R4 | 12.452 → 12.021 | 12.418 → 11.995 | 73.82 → 75.26 | 114,501 |

Wall time fell by 7.27% and 3.46% respectively. Peak RSS medians
rose by 9.0% and 1.95%. The GTR ranges overlapped (51.2–61.7
and 58.8–61.6 MiB) with two higher peaks for each version. LG
ranges were 73.1–88.5 and 72.7–89.8 MiB.

Four more GTR pairs starting with the new version gave wall times
of 6.734 → 6.222 s and CPU of 6.681 → 6.120 s in baseline → new
order. The new version won all four pairs on both clocks. Peak
RSS medians again rose, from 51.98 to 56.43 MiB. Individual runs
of both builds across the two panels ranged from about 51 to 62
MiB. The isolated branch probe showed the same allocation requests
but does not explain this variation in whole-process peaks.
