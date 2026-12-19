# Equivalent cuts in the zero-η DTL scorer

A DTL reconciliation depends on the species labels and the rooted
topology. The sequence likelihood also depends on the particular
genes and their branch lengths. The two calculations use separate
keys. At zero η the cut scorer can now share reconciliation scores
across the [same mapped contexts](mapped-spr-cuts-20261219.md) as
the positive-η scorer. It keeps the existing target lookup for
sister tips from the same species.

The equivalence map uses disjoint subtrees of up to 31 nodes. For
each candidate cut, both the removed clade and the remaining local
tree must match, allowing child reversals. The map pairs remaining
target edges explicitly. Only a tree with repeated sister tips
enables this path. A refill indexes each request by the reduced
cut's postorder slot and the mapped target. It checks the full
cut ID before every hit. Two cuts that use the same slot can evict
one another. Cache writes follow successful scoring of the entire
block. The existing limit on explicit memory plans applies.

A new test uses a mirrored family with different leaf identifiers
and the same species assignments. It checks a hit across refills
and every unrestricted placement in both orders at two block sizes
against fresh dense likelihoods.

## Measurements

On Shirokane we used aioi 0.1.57-dev with GCC 13.2 Release and
eight Neoverse-N1 cores per sequential pair. A used the original
sister-tip shortcut (`fa8348481199309c`). B used the expanded mapping
(`4bc8d07e8d37615f`). Builds 136517753 and 136525467 independently produced
the same executable hashes for both arms. Both passed all 79 native
tests. Other cores estimates concurrent CPU use. The speed ratio is
A wall time divided by B wall time. B reused counts placements
served from the mapping, including duplicates within a block.

The [recorded profiles](../../benchmarks/streamed_spr/large_freerate_20261219.json)
use 10,000 tips from 1,000 species, GTR+R4 for DNA and LG+R4 for
proteins. B contains 768 nt or 256 aa, X1 B has 1,536 nt and X1 A
has 768 aa. All runs fixed the root and η at zero and turned off SPR
staging. All 24 arms stopped at their evaluation cap. None failed or
timed out. These measurements cover the beginning of a search.

### Fixed substitution parameters, rates and branches

The `big-fixed` runs allowed one round, 1,620,000 evaluations and
2,400 s. The six pairs were faster by 1.03–1.17×.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B reused |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136517754.1 | B DNA | Fixed | AB | 71.37 → 60.88 | 205.07 → 162.93 | 6760.62 → 6777.69 | 0.56 → 0.57 | 1.172× | 876482 |
| 136517754.2 | B DNA | Fixed | BA | 68.06 → 60.37 | 212.46 → 170.37 | 6761.75 → 6776.50 | 0.76 → 0.81 | 1.127× | 876482 |
| 136517755.1 | B AA | Fixed | BA | 92.57 → 81.16 | 275.85 → 230.22 | 11245.56 → 11258.12 | 1.72 → 1.58 | 1.141× | 876482 |
| 136517755.2 | B AA | Fixed | AB | 93.13 → 83.12 | 266.95 → 227.90 | 11247.81 → 11259.12 | 0.40 → 0.91 | 1.120× | 876482 |
| 136517756.3 | X1 B DNA | Fixed | BA | 88.30 → 77.25 | 242.35 → 207.66 | 10980.38 → 10993.38 | 1.10 → 0.43 | 1.143× | 854784 |
| 136517757.4 | X1 A AA | Fixed | BA | 303.18 → 293.54 | 614.55 → 562.26 | 14742.69 → 14754.38 | 3.20 → 3.23 | 1.033× | 922169 |

### Model and branch fitting

The `large-filter` runs allowed three rounds and 4,400 s. At
1,500,000 evaluations DNA was 1.2% faster and protein took 6.3%
longer. The CPU time decreased in both pairs.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B reused |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136517758.5 | B DNA | ML | AB | 379.88 → 375.40 | 657.95 → 650.16 | 2013.75 → 2025.12 | 3.47 → 3.49 | 1.012× | 231982 |
| 136517759.6 | B AA | ML | BA | 559.23 → 594.35 | 2262.45 → 2240.27 | 3426.81 → 3438.06 | 0.27 → 0.78 | 0.941× | 262500 |

To measure a larger portion of SPR under both arm orders, we ran
four more pairs with `large-filter-5020000`. The same executables
were 1.04–1.09× faster with 5,020,000 evaluations.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B reused |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136525468.1 | B DNA | ML | AB | 268.39 → 252.47 | 978.67 → 880.15 | 6023.44 → 6038.25 | 0.05 → 0.03 | 1.063× | 2076091 |
| 136525470.2 | B DNA | ML | BA | 374.67 → 359.60 | 987.27 → 885.91 | 6024.94 → 6034.94 | 1.77 → 1.67 | 1.042× | 2076091 |
| 136525472.3 | B AA | ML | BA | 756.00 → 727.88 | 2539.40 → 2434.02 | 9779.31 → 9791.75 | 1.59 → 1.19 | 1.039× | 2133111 |
| 136525473.4 | B AA | ML | AB | 686.29 → 627.49 | 2572.78 → 2458.74 | 9778.44 → 9792.56 | 1.13 → 0.82 | 1.094× | 2133111 |

## Reproducibility

Each pair matched in scores, trace, model and tree with lengths
(pair RF 0). Independent full-site replay differed by at most
5.59 × 10⁻⁹, with the maximum on X1 A AA for both arms. The two
ML budgets returned the same states on B.

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,826,536.055668 | -36,424.599648 | -2,862,960.655315 | 2 | 118 |
| B AA | Fixed | -1,306,779.313889 | -36,424.599545 | -1,343,203.913433 | 2 | 118 |
| X1 B DNA | Fixed | -6,952,927.278987 | -37,993.804422 | -6,990,921.083410 | 2 | 126 |
| X1 A AA | Fixed | -4,343,776.212014 | -38,120.547321 | -4,381,896.759336 | 2 | 120 |
| B DNA | ML | -2,792,101.087130 | -36,416.474044 | -2,828,517.561174 | 56 | 68 |
| B AA | ML | -1,281,608.703766 | -36,416.474083 | -1,318,025.177849 | 56 | 68 |
