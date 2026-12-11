# Ordered dense verification on Linux AArch64

The independent reconciliation verifier uses dense, pivoted LU.
On eligible GNU 13 AArch64 Release builds, the existing batch of
eight right-hand sides uses explicit vector registers for the
forward and backward substitutions. Four forward rows share
loads from their solved prefix. Every individual lane keeps its
coefficient order and fused multiply-add operation. The dense
factorization and the residual check retain their original
implementation. Explicit memory plans, other floating-point
environments and matrices smaller than 1,024 rows use the
ordinary substitution path.

## Fixed-work Shirokane comparisons

Simulation X1 B has 10,000 gene copies and 1,536 nucleotide
columns. X1 A has 10,000 copies and 768 amino-acid columns.
The eight-core pairs used positive fixed η in DTLX. In each row,
the scores, fitted parameters, tree bytes, ordered trace and
work counts matched. RF is the unrooted distance to the latent
gene tree.

| Job | Model and stage | Evaluations | Wall s | Process CPU s | Peak RSS MiB | RF |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135265276 | GTR+R4, fixed, two repeats | 1,200 | 127.83 → 120.24 | 169.07 → 149.29 | 2414.00 → 2414.66 | 126 |
| 135265278 | LG+R4, fixed, two repeats | 1,200 | 135.84 → 130.89 | 180.57 → 160.72 | 5265.44 → 5265.91 | 120 |
| 135265897 | GTR+R4, fitted branches and model | 240,000 | 281.89 → 273.02 | 324.32 → 303.06 | 2730.25 → 2730.25 | 128 |
| 135265898 | LG+R4, fitted branches and model | 239,999 | 656.22 → 649.21 | 701.21 → 679.39 | 5530.94 → 5530.88 | 122 |
| 135266077 | GTR+R4, installed kernel, fixed | 1,200 | 117.40 → 113.91 | 167.23 → 146.89 | 2410.50 → 2410.75 | 126 |

The fixed GTR+R4 prototype reduced forward substitution from
39.93 to 14.02 phase seconds. The installed pair ran with no
measurable competing CPU activity on its allocated cores.
In the fitted GTR+R4 and LG+R4 pairs, other activity was
1.76 → 1.92 and 3.03 → 2.17 equivalent cores. The fitted
comparisons stopped during initialization at their evaluation
ceilings, with identical joint likelihoods of −6908240.667817233
and −4269888.597625514, respectively.

The separate X1 audits compared every accelerated forward and
backward tile to the original arithmetic bit for bit (135265277
and 135265279). The installed binary passed 78 native CTests.
A targeted dual-replay CTest also covered a pivoted 1,027-row
system with signed right-hand sides, short tiles and multiple
verification workers. The corresponding Shirokane standing
comparison (135266076) matched all 560 scientific rows and all
336 paired fitted aioi results and traces.

[Standing five-method comparison](../five_method_comparison.md)
