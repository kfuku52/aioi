# Factored reconciliation for positive η and transfer

## Scope

An unrestricted DTLX SPR scan on a large species tree previously
fell back to ordinary candidate reconciliation when η was positive.
For an eligible scan we can instead solve for all targets of a cut
with the factored species operator. The inside pass uses the direct
join and the four possible X1 rotations. Reverse propagation includes
the terms that bypass the attachment when the parent or grandparent
rotates. A candidate near the incumbent is checked with the ordinary
objective before committing a move.

The search requires at least 8,192 tips, four-category FreeRate site
patterns, eight requested scoring workers, a supported positive-transfer
model with over 511 species-tree nodes and a budget of two node counts.
The search keeps the earlier route for bounded scans, explicit memory
or CPU limits, customized inside caches and unsuitable models.
The 4 GiB workspace check includes up to eight lanes and the estimated
depth of their pending messages. This limit applies to the scorer alone.
A final partial cut with under 1/64 of the node count in remaining
evaluations can still use ordinary scoring.

The second change reuses unrotated joins, child–uncle joins, adjoints
and bypass messages along a cut. It releases them after the last
reader. Identically mapped sister leaves give equivalent cuts and
equivalent targets after suppressing the cut parent. Sequence scores
are always computed for the original labelled placements.

## Experiment

Use [large FreeRate inputs](../../benchmarks/streamed_spr/large_freerate_20261219.json)
and profiles `positive-spr16`, `positive-spr16-3900s` and
`positive-spr16-820000`. Each simulation has 10,000 gene tips from
1,000 species. B has 768 nt or 256 amino acids, X1 B has 1,536 nt
and X1 A has 768 amino acids. DTLX used GTR+R4 and η = 0.35 on DNA,
LG+R4 and η = 0.45 on protein, with fixed rates D = 0.1, T = 0.1 and
L = 0.2. Parameters, branch lengths and the root stayed fixed.
The search included NNI and the start of the first unrestricted
SPR pass. All times are partial, with no normal stops.

Runs used aioi 0.1.57-dev, GCC 13.2.0 Release and eight physical
Neoverse-N1 cores on Shirokane, December 19, 2026. A pair ran
serially on the same assigned cores. Other cores estimates competing
work on those cores. Speed ratios are A wall time divided by B wall
time. Each candidate build passed 79/79 native tests.

### Factored scoring, 80,000 evaluations

Build 136509903 compared `87c54b33` (A, binary SHA-256 prefix
`fb39626a05779553`) with the factored scorer (B, `dc786db919509db3`). Five pairs
completed at 80,000 evaluations with a 2,500 s ceiling. A sixth
pair completed with a 3,900 s ceiling using the same binaries.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B grafts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136509905.1 | B DNA | Fixed | AB | 2240.92 → 204.64 | 2730.14 → 798.34 | 3290.25 → 3290.31 | 2.37 → 1.41 | 10.951× | 59981 |
| 136509905.2 | B DNA | Fixed | BA | 2239.21 → 201.66 | 2723.91 → 793.41 | 3290.19 → 3290.50 | 2.10 → 0.97 | 11.104× | 59981 |
| 136509906.1 | B AA | Fixed | BA | 2303.69 → 224.21 | 2986.82 → 853.31 | 4666.81 → 5021.12 | 0.90 → 0.43 | 10.275× | 59981 |
| 136509906.2 | B AA | Fixed | AB | 2325.26 → 230.13 | 2967.81 → 855.26 | 4666.88 → 5020.88 | 3.61 → 1.89 | 10.104× | 59981 |
| 136509907.3 | X1 B DNA | Fixed | BA | 2529.02 → 217.22 | 3085.64 → 884.14 | 3558.94 → 3558.94 | 2.22 → 0.92 | 11.643× | 59981 |
| 136513629.4 | X1 A AA | Fixed | BA | 2904.41 → 273.66 | 3485.56 → 991.56 | 6407.62 → 6732.44 | 1.48 → 0.71 | 10.613× | 59981 |

The original X1 A protein pair 136509908.4 reached its wall limit
in A at 70,335 evaluations (2,534.31 s wall, 3,117.03 s CPU,
6,407.62 MiB peak). B reached 80,000 (279.42 s wall, 1,011.11 s CPU,
6,732.44 MiB peak). Their scores and trees agreed and their traces
differed. This pair has no speed ratio. The table uses 136513629.4
for the matched X1 A measurement. The six equal-work ratios ranged
from 10.10–11.64×.

### Message reuse, 820,000 evaluations

Build 136511291 compared the preceding B as A (`dc786db919509db3`) with the
reuse changes as B (`d1f8ba6c488a6ace`). All 12 runs reached 820,000 evaluations
within the 3,200 s ceiling. Wall time fell by 15.6–26.3%.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B grafts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136511292.1 | B DNA | Fixed | AB | 516.50 → 388.34 | 2980.90 → 2108.97 | 3290.25 → 4070.31 | 0.59 → 1.01 | 1.330× | 800003 |
| 136511292.2 | B DNA | Fixed | BA | 506.87 → 373.63 | 2966.90 → 2097.67 | 3290.31 → 4070.00 | 0.63 → 0.72 | 1.357× | 800003 |
| 136511293.1 | B AA | Fixed | BA | 559.43 → 423.54 | 3115.48 → 2246.03 | 5287.75 → 6221.88 | 0.94 → 0.85 | 1.321× | 800003 |
| 136511293.2 | B AA | Fixed | AB | 558.87 → 427.34 | 3124.28 → 2256.60 | 5287.88 → 6222.06 | 0.74 → 0.86 | 1.308× | 800003 |
| 136511294.3 | X1 B DNA | Fixed | BA | 538.00 → 454.20 | 3125.06 → 2309.27 | 3558.94 → 4307.00 | 0.11 → 0.07 | 1.185× | 800003 |
| 136511295.4 | X1 A AA | Fixed | BA | 611.91 → 481.13 | 3502.76 → 2641.20 | 6998.50 → 7931.00 | 0.21 → 0.12 | 1.272× | 800003 |

### Results and additional checks

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,989,619.229547 | -36,536.768534 | -3,026,155.998080 | 2 | 118 |
| B AA | Fixed | -1,321,508.981077 | -36,627.397219 | -1,358,136.378296 | 2 | 118 |
| X1 B DNA | Fixed | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | Fixed | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

All 12 matched pairs had identical scores, branch lengths, trees,
fitted states and ordered traces, with RF 0 within pairs. Across all
26 arms, including the unequal-work pair, independent full-site
replays agreed within 3 × 10⁻⁹. No runs were missing or failed.

On Apple M2 Max, a separate check compared all 949,000 X1 A protein
proposal scores across 48 cuts with and without message reuse.
The values agreed exactly. Against 49 direct inferences the largest
absolute difference in reconciliation log likelihood was 1.46 × 10⁻¹¹.
Unit tests also cover repeated sister targets, backward requests,
species counts on either side of the dense threshold and η = 1.
