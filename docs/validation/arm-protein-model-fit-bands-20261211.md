# Two BEAGLE site bands for large LG+R4 model fits on AArch64

Eligible GCC 13 Linux AArch64 builds split a fixed-tree LG+R4
fit across two contiguous site ranges. Each range has a private
BEAGLE backend and returns its per-site log-likelihoods. Aioi sums
the site values in the original order. The path requires the
ordinary unshared likelihood workspace, at least 8,192 gene copies,
256 site patterns, four requested threads and the default memory
and floating-point modes.

## Shirokane fixed-work comparisons

The eight-core runs stopped at 350 evaluations with branch lengths
held fixed. All model parameters, likelihood components, trees and
ordered traces matched within each pair. Simulation B has 10,000
copies and 256 amino-acid columns. X1 A has 10,000 copies and 768
amino-acid columns. Kew 4.0 locus 4471 has 10,000 tips and 472
amino-acid columns.

| Job | Input | Wall s | Sequence parameter fitting s | Process CPU s | Peak RSS MiB | RF to truth |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135266202 | Simulation B, prototype | 770.42 → 452.91 | 733.88 → 416.55 | 796.18 → 892.18 | 3801.62 → 3801.25 | 120 |
| 135266203 | Kew, prototype | 1168.09 → 692.45 | 1154.35 → 678.71 | 1167.53 → 1279.66 | 6162.31 → 6169.62 | — |
| 135266204 | Simulation X1 A, prototype | 1001.42 → 547.79 | 963.94 → 510.47 | 1027.84 → 1078.59 | 5478.62 → 5705.25 | 122 |
| 135267053 | Simulation B, installed kernel | 757.25 → 446.89 | 721.84 → 411.74 | 779.81 → 878.09 | 3805.12 → 3784.50 | 120 |
| 135267054 | Kew, installed kernel | 1173.14 → 701.27 | 1159.44 → 687.46 | 1172.46 → 1294.64 | 6162.31 → 6169.25 | — |

The candidate reported two active model-fit workers. The extra
matrix work increased process CPU time while reducing elapsed time.
The empirical Kew pair has paired RF zero. In the prototype, the
four-band option fell back to the single-band workspace and had
similar elapsed time to its reference.

The native standing comparison (135267055) reproduced 560 scientific
rows and 336 paired fitted aioi states and ordered traces. The latest
installed variant passed 78 native CTests in job 135267988. The
paired Simulation B run and standing refresh are jobs 135267989
and 135267990.

[Standing five-method comparison](../five_method_comparison.md)
