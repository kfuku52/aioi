# Arm peak and validity checks in DTLX graft solves

## Computation

The positive-η graft proposal requires a finite, nonnegative
right-hand side and a large enough maximum. The forward solver
also checks the resulting values. Use two pairs of Arm vector
minima and maxima to detect negative and nonfinite entries and
to compute the maximum. A scalar loop handles up to three trailing
values. The eligibility tests, residual certificates and checked
recomputation are unchanged. The Arm path still requires the
normal floating-point environment on Linux AArch64 with GCC 13.

## Shirokane, December 20, 2026 JST

Use the [registered simulation suite](../../benchmarks/streamed_spr/large_freerate_20261219.json)
with profile `positive-spr16`, `--spr-radius 4`, `--max-evaluations 400000`
and `--max-wall-seconds 4400`. All families have 10,000 tips in
1,000 species. B has 768 nt or 256 aa, X1 B has 1,536 nt and
X1 A has 768 aa. The searches use GTR+R4 with η = 0.35 or LG+R4
with η = 0.45, D = 0.1, T = 0.1, L = 0.2, fixed parameters, fixed
branches and the given root. Every run reached the one-round cap.
These partial endpoints measure a complete local pass including
final verification. Full ML can take many such rounds.

Each Shirokane pair ran sequentially on the same eight Neoverse-N1 cores
on December 20, 2026 with GCC 13.2 Release, aioi 0.1.57-dev. A → B
is control to candidate. Order is execution order. The ratio divides
control wall time by candidate wall time. Other cores estimates
concurrent CPU load on the allocated cores. Graft seconds are included
in wall time. Binary IDs are SHA-256 prefixes.

### Peak reduction

Build 136559196, binaries `28df28db995e65c6` → `c349eacffeacf850`. The pilot changes the vector checks for both forward and transposed solves.

| Job | Input | Order | Wall s | CPU s | Graft s | Peak MiB | Other cores | Ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136559198.1 | B DNA | AB | 89.87 → 88.52 | 373.88 → 366.84 | 28.98 → 28.07 | 4052.69 → 4052.12 | 0.01 → 0.01 | 1.015× |
| 136559199.2 | B AA | BA | 228.03 → 223.82 | 480.14 → 471.18 | 55.08 → 52.80 | 6357.12 → 6356.31 | 3.69 → 3.73 | 1.019× |
| 136559201.3 | X1 B DNA | BA | 143.06 → 141.67 | 473.23 → 467.36 | 30.24 → 28.60 | 4294.19 → 4294.75 | 0.68 → 0.49 | 1.010× |
| 136559203.4 | X1 A AA | AB | 176.97 → 175.60 | 752.12 → 740.43 | 32.42 → 30.14 | 8064.81 → 8064.81 | 0.47 → 0.52 | 1.008× |

Elapsed and CPU time fell on all four inputs. The median ratios
were 1.013× for elapsed time, 1.017× for CPU time and 1.050× for
the graft phase. The effect on total time was small and each pair
ran once. These single-round measurements cannot establish a
speedup to normal stopping.

## Output checks

Within each pair the final tree with lengths, model, likelihood
components, evaluation count and ordered trace agreed, with RF
zero between the two outputs. A separate BEAGLE score of each
distinct endpoint agreed within 10⁻⁸.

| Input | Evaluations | Sequence log L | Reconciliation log L | Joint log L | RF to start | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B DNA | 278,985 | -2,989,399.545144 | -36,536.711501 | -3,025,936.256644 | 8 | 112 |
| B AA | 278,985 | -1,321,379.802928 | -36,626.920398 | -1,358,006.723326 | 8 | 112 |
| X1 B DNA | 273,897 | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | 273,209 | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

The candidate passed 79/79 Linux native tests. On Apple silicon,
523,341 comparisons of the isolated vector routine against the
scalar loop gave the same maximum or invalid-input result. The
check covered vectors up to 20,009 entries, signed zero, tiny
positive and negative values, NaN, infinities and the scalar tail.
The integrated Apple Release build passed 113/113 tests including
the Python references. The [five-method comparison](../five_method_comparison.md)
checked 560 new searches and 336 fitted states with ordered traces.
