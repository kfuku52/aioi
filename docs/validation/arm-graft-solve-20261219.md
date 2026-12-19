# Residual-checked species solves for placement scores on ARM

## Scope and safeguards

For the large-tree factored species solver, binary128 arithmetic on
the reference ARM hosts is expensive. A candidate calculation can
try a binary64 forward or transposed solution with stored rounded
gains. The original equations must pass a residual check at a tolerance
of 10⁻¹² times the maximum magnitude of the right-hand side. The
forward trial leaves that input unchanged until certification. An
ineligible or failed proposal uses the existing full solve. This is
restricted to placement scoring. The usual recheck of contenders
still applies before a move is accepted.

The trial needs at least 1,023 species-tree nodes, a finite nonnegative
right-hand side of norm at least 10⁻¹⁰⁰, the expected floating-point
environment and no explicit memory plan. Compilation requires optimized
little-endian Linux AArch64 with GCC 13, binary64 double, binary128
long double, no fast math and the release build guards. Tests cover
both directions, repeated right-hand sides and copied solvers.

## Eight-core measurements on Shirokane

All builds used GCC 13.2.0 Release on Neoverse-N1 with aioi 0.1.57-dev,
December 19, 2026. Each pair ran serially on the same eight physical
cores. Other cores estimates concurrent work on those cores. The speed
ratio divides A wall time by B wall time. See
[the explicit profiles](../../benchmarks/streamed_spr/large_freerate_20261219.json)
for inputs and options. Each input has 10,000 tips from 1,000 species.
B uses 768 nucleotides or 256 residues, X1 B uses 1,536 nucleotides
and X1 A uses 768 residues. The DNA model is GTR+R4 and the amino acid
model is LG+R4.

### Zero η

Build 136516358 compares the [large scan](spr-large-bounds-20261219.md)
(A `5973e23faf7589d1`) to the new transposed solve (B `fa8348481199309c`). Six fixed
runs per arm use `big-fixed`, one round, 1,620,000 evaluations and
2,400 s. The last two pairs fit parameters with `large-filter`,
three rounds, 1,500,000 evaluations and 4,400 s. Cursor counts include
lookahead and repeated traversal. They can exceed the number of
joint evaluations.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B cursor visits |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136516361.1 | B DNA | Fixed | AB | 241.18 → 74.26 | 1056.04 → 211.54 | 6761.00 → 6762.06 | 0.48 → 0.82 | 3.248× | 4800010 |
| 136516361.2 | B DNA | Fixed | BA | 230.23 → 76.41 | 1062.30 → 215.93 | 6761.31 → 6762.69 | 0.62 → 0.67 | 3.013× | 4800010 |
| 136516362.1 | B AA | Fixed | BA | 274.66 → 98.10 | 1112.78 → 268.17 | 11244.88 → 11247.50 | 0.24 → 0.15 | 2.800× | 4800010 |
| 136516362.2 | B AA | Fixed | AB | 253.68 → 92.19 | 1113.62 → 266.93 | 11243.44 → 11246.75 | 0.13 → 0.55 | 2.752× | 4800010 |
| 136516363.3 | X1 B DNA | Fixed | BA | 239.02 → 84.81 | 1117.20 → 254.21 | 10980.69 → 10979.81 | 0.98 → 0.85 | 2.818× | 4800010 |
| 136516365.4 | X1 A AA | Fixed | BA | 364.57 → 191.43 | 1483.65 → 606.08 | 14740.75 → 14742.88 | 0.57 → 0.90 | 1.904× | 4800010 |
| 136516366.5 | B DNA | ML | AB | 304.53 → 269.90 | 909.84 → 654.96 | 2012.75 → 2013.69 | 1.33 → 1.62 | 1.128× | 956815 |
| 136516367.6 | B AA | ML | BA | 588.67 → 540.44 | 2526.14 → 2233.10 | 3425.94 → 3426.81 | 0.76 → 0.73 | 1.089× | 1102297 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,826,536.055668 | -36,424.599648 | -2,862,960.655315 | 2 | 118 |
| B AA | Fixed | -1,306,779.313889 | -36,424.599545 | -1,343,203.913433 | 2 | 118 |
| X1 B DNA | Fixed | -6,952,927.278987 | -37,993.804422 | -6,990,921.083410 | 2 | 126 |
| X1 A AA | Fixed | -4,343,776.212014 | -38,120.547321 | -4,381,896.759336 | 2 | 120 |
| B DNA | ML | -2,792,101.087130 | -36,416.474044 | -2,828,517.561174 | 56 | 68 |
| B AA | ML | -1,281,608.703766 | -36,416.474083 | -1,318,025.177849 | 56 | 68 |

Speed ratios were 1.90–3.25× with fixed parameters and 1.09–1.13×
for the two ML runs.

### Positive η

The [factored baseline](factored-x1-spr-20261219.md) uses fixed
D = 0.1, T = 0.1, L = 0.2 and η of 0.35 on DNA and 0.45 on
protein. Use `positive-spr16-820000`, one round, 820,000 evaluations
and 3,200 s. Each run includes NNI and the start of unrestricted SPR.

Build 136516296 adds just the transposed trial
(`d1f8ba6c488a6ace` → `be7c1f5cac6ad2ba`). Speed ratios were 1.33–1.67×.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B graft scores |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136516298.1 | B DNA | Fixed | AB | 394.88 → 243.50 | 2145.11 → 1201.58 | 4069.94 → 4070.94 | 0.76 → 0.56 | 1.622× | 800003 |
| 136516298.2 | B DNA | Fixed | BA | 396.11 → 236.51 | 2114.69 → 1145.86 | 4070.31 → 4070.69 | 0.76 → 0.75 | 1.675× | 800003 |
| 136516299.1 | B AA | Fixed | BA | 411.84 → 268.65 | 2236.46 → 1286.43 | 6221.75 → 6222.50 | 0.68 → 0.51 | 1.533× | 800003 |
| 136516299.2 | B AA | Fixed | AB | 451.06 → 301.02 | 2263.82 → 1369.90 | 6222.12 → 6222.38 | 1.03 → 1.48 | 1.498× | 800003 |
| 136516300.3 | X1 B DNA | Fixed | BA | 861.23 → 527.65 | 2323.67 → 1344.79 | 4307.25 → 4307.44 | 3.80 → 3.76 | 1.632× | 800003 |
| 136516301.4 | X1 A AA | Fixed | BA | 533.95 → 401.69 | 2669.87 → 1723.28 | 7930.50 → 7930.69 | 0.90 → 1.62 | 1.329× | 800003 |

Build 136516643 adds just the forward trial
(`d1f8ba6c488a6ace` → `2edc86ea01fb9821`). Speed ratios were 1.08–1.15×.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B graft scores |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136516644.1 | B DNA | Fixed | AB | 379.65 → 340.09 | 2117.65 → 1909.33 | 4070.25 → 4070.62 | 0.73 → 1.00 | 1.116× | 800003 |
| 136516644.2 | B DNA | Fixed | BA | 386.41 → 339.88 | 2097.87 → 1891.98 | 4070.12 → 4070.75 | 0.66 → 0.52 | 1.137× | 800003 |
| 136516645.1 | B AA | Fixed | BA | 419.98 → 378.28 | 2240.11 → 2033.94 | 6221.94 → 6222.06 | 0.92 → 0.39 | 1.110× | 800003 |
| 136516645.2 | B AA | Fixed | AB | 754.49 → 674.18 | 2262.26 → 2053.78 | 6222.19 → 6222.62 | 3.58 → 3.59 | 1.119× | 800003 |
| 136516647.3 | X1 B DNA | Fixed | BA | 463.97 → 403.07 | 2329.69 → 2113.06 | 4307.12 → 4307.31 | 0.85 → 1.01 | 1.151× | 800003 |
| 136516649.4 | X1 A AA | Fixed | BA | 511.09 → 473.54 | 2733.40 → 2504.73 | 7930.19 → 7930.81 | 1.14 → 1.15 | 1.079× | 800003 |

Build 136517694 adds the forward trial to the transposed trial
(`be7c1f5cac6ad2ba` → `84449b0de69c235b`). This saved another factor of 1.13–1.27.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B graft scores |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136517695.1 | B DNA | Fixed | AB | 238.53 → 196.65 | 1187.41 → 980.12 | 4070.75 → 4070.62 | 0.72 → 0.65 | 1.213× | 800003 |
| 136517695.2 | B DNA | Fixed | BA | 396.64 → 319.95 | 1162.38 → 959.68 | 4070.81 → 4070.81 | 3.30 → 3.32 | 1.240× | 800003 |
| 136517696.1 | B AA | Fixed | BA | 268.42 → 224.60 | 1300.15 → 1098.12 | 6222.50 → 6222.38 | 0.71 → 0.67 | 1.195× | 800003 |
| 136517696.2 | B AA | Fixed | AB | 277.57 → 237.58 | 1320.55 → 1113.35 | 6222.56 → 6222.31 | 0.84 → 0.65 | 1.168× | 800003 |
| 136517697.3 | X1 B DNA | Fixed | BA | 491.15 → 387.71 | 1336.24 → 1129.07 | 4307.50 → 4307.56 | 3.39 → 3.31 | 1.267× | 800003 |
| 136517699.4 | X1 A AA | Fixed | BA | 352.96 → 312.96 | 1713.25 → 1525.08 | 7931.00 → 7930.88 | 1.11 → 0.98 | 1.128× | 800003 |

The same final states were reported in all three comparisons.

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,989,619.229547 | -36,536.768534 | -3,026,155.998080 | 2 | 118 |
| B AA | Fixed | -1,321,508.981077 | -36,627.397219 | -1,358,136.378296 | 2 | 118 |
| X1 B DNA | Fixed | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | Fixed | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

All 26 pairs agreed in fitted model, scores, trace, branch lengths
and tree (RF 0). Independent full-site replays agreed within
6 × 10⁻⁹. All 52 arms stopped at the evaluation limit. None were
missing, failed or timed out. All four candidate builds passed 79/79
native tests. The times cover partial searches.

## Numerical checks on individual placements

Build 136519446 passed 79/79 native tests and compared the reference
factored engine with both trials enabled. We read both vectors of
candidate scores, verified their digests, checked the maximum absolute
difference and compared the zero-based positions of the maxima.
The last column gives the largest absolute log-likelihood difference
against independent direct tree evaluations sampled within each run.
These times cover setup and proposal scoring alone.

| Job | Input | η | Scores | Values changed | Largest difference | Best index | A s | B s | Speed ratio | B vs direct |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136519448.1 | X1 B DNA | 0.0 | 524,288 | 34 | 7.28e-12 | 299,907 | 62.641 | 11.017 | 5.69× | 7.28e-12 |
| 136519448.2 | X1 A AA | 0.0 | 524,288 | 2 | 7.28e-12 | 359,892 | 64.417 | 12.759 | 5.05× | 7.28e-12 |
| 136519448.3 | X1 B DNA | 0.35 | 949,000 | 2,251 | 1.46e-11 | 479,840 | 242.683 | 48.753 | 4.98× | 2.91e-11 |
| 136519448.4 | X1 A AA | 0.45 | 949,000 | 176,013 | 1.46e-11 | 359,892 | 238.639 | 46.839 | 5.09× | 2.18e-11 |

All four maxima occurred at the same positions in A and B.
