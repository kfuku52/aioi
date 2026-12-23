# Root and eta uncertainty in X counts

At a fixed unrooted tree we sum over every distinct edge rooting, treating
rooted reconciliations as disjoint outcomes. We assume a discrete prior
with half the mass at zero and 0.05 on each positive tenth up to one.
This is a sensitivity analysis. The mixing distribution is a modeling
choice and its posterior weights do not estimate population frequencies.

Each directed edge carries a mass F and its first count moment M.
At a raw bilinear join the marked term is B(M1,F2) + B(F1,M2).
Each inverse X rotation also contributes its unmarked term once to M,
retaining the eligible-child denominator of the latent resolution.
The two directions of each edge reuse subtrees. Each eta takes linear
many joins in the number of genes. The reported count divides the sum of
prior-weighted marked root terms by the corresponding mass.

## Validation

The [driver](../../benchmarks/generax/root_mixture.py) enumerates all
latent trees and histories of the [six-copy suite](conversion-tree-20261223.md).
For every one of 105 unrooted topologies in each of three mappings,
two different input roots reproduced the first moment, log evidence and
all eleven weights within 1e-8. The following results use the same
ordinary DTLX topology in each comparison, with no conversion, 200
families per row. Arrows go from joint maximum over roots and eta to
the mixture. Calls use the original 1,024-draw ML estimator and exact
enumerated mixture support respectively, at threshold 0.35. Mixture
calls are an experiment in the driver only.

| Copies | True eta | Mean true X | Mean X | Mean absolute error | Correct calls | False calls |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 6 | 0 | 0 | 1.972 → 0.633 | 1.972 → 0.633 | 0 → 0 | 93 → 0 |
| 6 | 0.4 | 1.07 | 1.960 → 0.641 | 0.900 → 0.638 | 2 → 0 | 115 → 0 |
| 3 + 3 | 0 | 0 | 0.130 → 0.295 | 0.130 → 0.295 | 0 → 0 | 26 → 8 |
| 3 + 3 | 0.4 | 0.79 | 0.455 → 0.661 | 0.495 → 0.495 | 30 → 55 | 61 → 67 |
| 2 + 2 + 2 | 0 | 0 | 0.070 → 0.199 | 0.070 → 0.199 | 0 → 0 | 14 → 7 |
| 2 + 2 + 2 | 0.4 | 1.10 | 1.119 → 1.004 | 0.490 → 0.478 | 145 → 128 | 79 → 5 |

Averaging reduces the single-species count bias in these controls but
also misses every individual single-species event. The prior introduces
a positive floor for some multi-species families. The option remains
off by default. On archived Triphyophyllum DNA fits OG0000035, OG0000042
and OG0000065, mean X was 247.30, 1.72 and 162.76. In particular the
600-copy single-species case still favored high eta (mean 0.960).

Recreate the original catalog and draws as described in the six-copy
study, then run the following command.

```sh
python3 benchmarks/generax/root_mixture.py --aioi build/aioi --catalog controls --directory root-check
```
