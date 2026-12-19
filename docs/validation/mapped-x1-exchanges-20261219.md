# Repeated species mappings in positive-η NNI and SPR

## Scope

The [parallel NNI table](parallel-x1-nni-20261219.md) and the
positive-η sparse SPR traversal label each rooted subtree with its
species at a leaf or its unordered pair of child labels elsewhere.
Equal labels give equal mathematical reconciliation terms. Neither
gene names nor sequence data enter that identity. Each move still
has its own sequence term and original place in the ranking.

For an NNI, exchanging identical mapped subtrees leaves the
reconciliation likelihood unchanged. If either child gives the same
exchange, the second entry uses the first. An existing join supplies
the lower row for two terminal children, and rotations can reuse
existing joins. The outside projection of a node with two terminal
children has no internal consumer.

In SPR, two original sister subtrees can share target scores only
while both remain unchanged by the cut. The traversal maps their
children by label, accounts for bypass contributions at the matching
child and copies the finished scores to the corresponding edges.
The memory estimate includes the new labels, maps and traversal
storage. The explicit ceiling still governs eligibility.

## Measurement on December 19, 2026

We ran aioi 0.1.57-dev, GCC 13.2 Release on eight Neoverse-N1 cores
on Shirokane. Each pair used the same host and core set in the order
shown. Other cores estimates concurrent work on those cores. Ratios
divide A wall time by B wall time. Each arrow goes from A to B.
The Shirokane timings use paired prototypes. The installed build
uses the same local calculations with the production shared traversal,
deadline handling and NNI score interface.

The [registered simulations](../../benchmarks/streamed_spr/large_freerate_20261219.json)
have 10,000 tips across 1,000 species. B has 768 nucleotides or 256
amino acids. X1 B has 1,536 nucleotides and X1 A has 768 amino acids.
We fixed GTR+R4 or LG+R4, branches, root, D = T = 0.1, L = 0.2 and
η = 0.35 on DNA or 0.45 on protein.

### NNI to normal stopping

Build 136524520 compared the parallel table (A `185a1229b23698c9`) with the new
exchange calculations (B `d7fc5a308fa98ae4`). All 4/4 pairs with
`positive-spr16-nni-only` stopped normally within 5,400 s, 100,000
rounds and 10¹² evaluations. This comparison covers fixed-parameter
NNI search only.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | Evaluations |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136524523.1 | B DNA | Fixed | AB | 344.18 → 296.51 | 1648.00 → 1285.66 | 4089.81 → 3824.56 | 0.21 → 0.18 | 1.161× | 1239753 |
| 136524526.2 | B AA | Fixed | AB | 2595.36 → 2466.72 | 7116.49 → 6296.96 | 5255.19 → 5200.25 | 1.76 → 1.81 | 1.052× | 2819437 |
| 136524527.3 | X1 B DNA | Fixed | BA | 1981.50 → 1862.00 | 2884.28 → 2446.09 | 4115.44 → 4061.31 | 3.78 → 3.79 | 1.064× | 1539693 |
| 136524528.4 | X1 A AA | Fixed | BA | 1818.63 → 1776.49 | 5841.18 → 5488.89 | 7154.50 → 6911.44 | 2.07 → 2.08 | 1.024× | 1399721 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,988,937.784809 | -36,535.116871 | -3,025,472.901680 | 122 | 182 |
| B AA | Fixed | -1,320,918.106089 | -36,636.924541 | -1,357,555.030629 | 280 | 340 |
| X1 B DNA | Fixed | -7,049,173.085439 | -37,035.807049 | -7,086,208.892488 | 150 | 22 |
| X1 A AA | Fixed | -4,343,688.541112 | -37,027.196199 | -4,380,715.737311 | 138 | 16 |

### Individual reconciliation scores

Build 136531706 checked every exchange at both X1 starting trees
for the new implementation against direct evaluation of the rearranged tree. Both builds
selected the same maximum in each case. Row reuse changes some
last bits by changing the arithmetic order. Times cover preparation
and scoring. These diagnostics are separate from the search timings.

| Job | Input | η | NNIs | Different values | Peak pair difference | Peak difference to direct | Best index | A (s) | B (s) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136531709.1 | X1 B DNA | 0.35 | 19,996 | 4,691 | 2.18e-11 | 3.64e-11 | 6,331 | 3.181 | 2.301 |
| 136531709.2 | X1 A AA | 0.45 | 19,996 | 4,314 | 2.91e-11 | 2.91e-11 | 17,021 | 3.165 | 2.298 |

### Unrestricted SPR prefix

Build 136524694 compared the NNI change alone (A `d7fc5a308fa98ae4`) with
the additional SPR reuse (B `eb70f65776bc00e7`). All 6/6 pairs with
`positive-spr16-2420000` stopped at 2,420,000 evaluations. Each
had a one-round limit and 3,100 s ceiling. The 1.840× result on
B AA has an unusually expensive baseline in both wall and CPU time.
The other five ratios were 1.042–1.065×.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B grafts |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136524695.1 | B DNA | Fixed | AB | 145.27 → 136.93 | 805.58 → 741.06 | 6301.56 → 6302.19 | 0.04 → 0.03 | 1.061× | 2400003 |
| 136524695.2 | B DNA | Fixed | BA | 153.61 → 144.71 | 803.68 → 743.20 | 6320.50 → 6302.75 | 0.27 → 0.22 | 1.062× | 2400003 |
| 136524696.1 | B AA | Fixed | BA | 246.22 → 236.37 | 1179.29 → 1120.85 | 6414.75 → 6424.44 | 0.66 → 0.72 | 1.042× | 2400003 |
| 136524696.2 | B AA | Fixed | AB | 451.79 → 245.58 | 2386.74 → 1129.59 | 6453.69 → 6419.50 | 0.65 → 1.08 | 1.840× | 2400003 |
| 136524700.3 | X1 B DNA | Fixed | BA | 229.59 → 215.57 | 1055.82 → 1005.46 | 6553.75 → 6528.62 | 0.68 → 0.33 | 1.065× | 2400003 |
| 136524702.4 | X1 A AA | Fixed | BA | 417.20 → 393.48 | 2112.20 → 2067.37 | 8135.19 → 8141.06 | 0.69 → 0.42 | 1.060× | 2400003 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,989,619.229547 | -36,536.768534 | -3,026,155.998080 | 2 | 118 |
| B AA | Fixed | -1,321,508.981077 | -36,627.397219 | -1,358,136.378296 | 2 | 118 |
| X1 B DNA | Fixed | -7,058,867.369680 | -37,076.298249 | -7,095,943.667929 | 2 | 126 |
| X1 A AA | Fixed | -4,349,937.662104 | -37,068.160380 | -4,387,005.822484 | 2 | 120 |

The ten pairs matched fitted states, scores, ordered move traces
and complete output trees (unrooted RF 0). The largest absolute
replay error was 5.59e-09. These comparisons do not establish
a speedup for joint model fitting or complete unrestricted SPR.
