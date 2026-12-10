# A tree-transfer witness for near-critical DTL rates

The 10,000-copy Simulation B time-ceiling runs spent 2,804–3,114
seconds in 2,202–2,404 dense LU factorizations. These calls came from
certification of the mean-progeny matrix. The repeated hidden likelihood
solves used tree elimination.

When the structured unit-RHS solve reaches a numerical residual error,
the search can test a second certificate. It computes a positive vector
and uses upward-rounded sums over disjoint sibling subtrees to prove
`M h < (1 - 1e-12) h`. The test encloses the stored diagonal subtraction
and the donor-specific recipient coefficient. An inconclusive proof uses
the same dense check. Hidden likelihood systems still use their ordinary
per-RHS residual checks, and final verification still uses an independent
dense solver.

## Shirokane rate replay

The GCC 13.2 Release builds used source base `843706b8` and matched binary
inputs. The replay constructs 90 parameter generations for each of
three species trees. One tree is the signed 1,000-species Simulation B
input. Two independently generated binary trees have 1,000 and 250
species. Each accepted generation scores the same eight-gene topology
at eta 0 and 0.2. The two arms used the same physical core per host and
ran in both orders. All 270 rate admissions per host and both likelihoods
for each accepted rate matched.

| Host | Species tree | Elapsed s, median | Dense factorizations | Peak RSS MiB, median | Accepted / planned |
| --- | --- | ---: | ---: | ---: | ---: |
| EPYC 9654 | Simulation B, 1,000 | 13.33 → 1.70 | 15 → 2 | 69.47 → 68.03 | 40 / 90 |
| EPYC 9654 | Random, 1,000 | 6.41 → 1.66 | 8 → 2 | 69.16 → 68.03 | 33 / 90 |
| EPYC 9654 | Random, 250 | 0.40 → 0.07 | 21 → 0 | 11.57 → 8.13 | 48 / 90 |
| Xeon 6966P-C | Simulation B, 1,000 | 13.47 → 1.85 | 15 → 2 | 68.01 → 67.70 | 40 / 90 |
| Xeon 6966P-C | Random, 1,000 | 7.19 → 1.82 | 8 → 2 | 68.32 → 67.65 | 33 / 90 |
| Xeon 6966P-C | Random, 250 | 0.33 → 0.05 | 21 → 0 | 10.51 → 6.00 | 48 / 90 |

Receipts for jobs `135166442` and `135166446` record the rate results,
phase timings, core assignment and CPU activity. The receipts, replay
program and input inventory are archived under
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
The rate replay isolates certificate work. The 10,000-copy joint CLI pairs
are separate jobs `135166557` and `135166562`.

The Mac replay also varied tip detection from 0.02 to 0.44. Both
versions accepted 39/90 rate proposals and returned identical
likelihoods at both eta values. Dense factorizations fell from 15 to 4.
The Release/reference build passed 111 tests. The focused GCC build
passed the dense and subcritical certificate checks, and the focused
ASan/UBSan build passed the dense, certificate and tree-transfer checks.
The five-method comparison reproduced all 560 scientific outcomes and
passed 1,120 independent RF checks.
[Five-method comparison](../five_method_comparison.md)
