# Combine the local DTLX sources before solving

## Changes

The parents of valid radius-four targets can extend one edge beyond
the last eligible attachment. The local scorer now distinguishes
valid attachment points from nodes required to reach them. It
retains the sibling terms needed for rotations. At the outer boundary
a valid internal edge can be scored directly because no descendant
needs a new outside row. Only leaves share the species cache.

The speciation, duplication and transfer contributions to each
possible rotation share a linear system. The factored scorer forms
a weighted sum of the right-hand sides at a common scale and applies
the solve once. Inner joins inside each rotation still need their
own solve. The direct join stays separate where it is reused.
Potential winners still receive ordinary joint scores.

## One complete local round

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

### Outer boundary

Build 136548857, binaries `891eedd51485c5e4` → `c8328e3107d72a18`. Both arms use the earlier local scorer with the same missing-target diagnostics. All four pairs recorded zero misses.

| Job | Input | Order | Wall s | CPU s | Graft s | Peak MiB | Other cores | Ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136548859.1 | B DNA | AB | 232.93 → 231.37 | 428.50 → 411.50 | 115.69 → 113.34 | 4050.44 → 4043.19 | 3.92 → 3.94 | 1.007× |
| 136548860.2 | B AA | BA | 156.37 → 153.55 | 528.68 → 512.73 | 63.50 → 60.42 | 6353.06 → 6345.81 | 0.53 → 0.34 | 1.018× |
| 136548861.3 | X1 B DNA | BA | 219.47 → 218.75 | 540.00 → 525.54 | 87.73 → 86.52 | 4293.94 → 4288.06 | 1.30 → 1.26 | 1.003× |
| 136548863.4 | X1 A AA | AB | 254.23 → 244.37 | 800.45 → 781.25 | 103.70 → 90.62 | 8061.44 → 8061.81 | 0.61 → 0.70 | 1.040× |

### One solve after weighting

Build 136552162, binaries `edbee4e4f49a2bb9` → `7f8e18dfd907de5f`. Both arms include the boundary change and omit the diagnostic counters. This comparison uses the more recent scorer with the local subtree index removed.

| Job | Input | Order | Wall s | CPU s | Graft s | Peak MiB | Other cores | Ratio |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136552163.1 | B DNA | AB | 208.93 → 138.04 | 413.26 → 382.87 | 113.63 → 63.30 | 4046.81 → 4052.00 | 1.09 → 0.52 | 1.514× |
| 136552166.2 | B AA | BA | 153.05 → 144.64 | 519.01 → 482.97 | 60.68 → 52.85 | 6344.88 → 6344.88 | 0.19 → 0.23 | 1.058× |
| 136552167.3 | X1 B DNA | BA | 185.90 → 185.57 | 508.99 → 474.57 | 67.26 → 63.40 | 4284.38 → 4285.00 | 0.66 → 0.30 | 1.002× |
| 136552168.4 | X1 A AA | AB | 208.63 → 200.00 | 792.87 → 759.43 | 62.99 → 55.21 | 8055.00 → 8059.19 | 0.36 → 0.47 | 1.043× |

The boundary step reduced CPU time by 2.4–4.0% and the combined
solve by 4.2–7.4%. The B DNA pair for the second step saw appreciably
less competing load for B, so its 1.51× wall ratio overstates the
evidence for a general speedup. X1 B DNA saved just 0.33 s in wall
time. Timing ratios from different allocations should be kept separate.

## Endpoint checks

All eight pairs preserved the rooted Newick with lengths, ordered
trace, parameters, likelihood components, evaluation count and
unrooted splits within each pair. RF between arms was zero throughout.
An independent CPU BEAGLE replay of each distinct endpoint agreed
within 3.1e-9. The following values apply to both comparisons.

| Input | Evaluations | Sequence log L | Reconciliation log L | Joint log L | RF to start | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B DNA | 278,985 | -2,989,399.545144 | -36,536.711501 | -3,025,936.256644 | 8 | 112 |
| B AA | 278,985 | -1,321,379.802928 | -36,626.920398 | -1,358,006.723326 | 8 | 112 |
| X1 B DNA | 273,897 | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | 273,209 | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

Both candidate builds passed 79/79 native tests. The Apple Release
build with the extended boundary tests passed 113/113 tests including
the Python references. These include radius-four
comparisons with the ordinary scorer on ladders, repeated mappings
and zero or near-zero direct weights. See the
[five-method comparison](../five_method_comparison.md) for the
separate common suite.
