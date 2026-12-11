# Ordered protein SPR projections on Linux AArch64

The unrestricted SPR sequence scorer projects adjacent partials
along full and half attachment edges. Eligible GCC 13 AArch64
Release builds keep pairs of LG output states in vector registers.
On an internal edge the kernel computes the full and half projections
together. Each output retains the original order of its 20 input
states and fused multiply-add operations. The path requires a large
LG workspace, the default floating-point environment and the default
memory policy.

## Isolated placement scoring on Shirokane

Simulation B has 10,000 gene copies and 256 amino-acid columns.
Kew 4.0 locus 4471 has 10,000 tips and 472 amino-acid columns.
Each pair scored the same 400,000 placements with LG+R4 on eight
pinned physical cores. The entire ordered binary64 score array
matched across modes. The independent audit compared every eligible
projected row against the ordinary arithmetic.

| Job | Input | Wall s | Process CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: |
| 135266838 | Simulation B, prototype | 183.73 → 131.40 | 220.10 → 128.52 | 1147.06 → 1147.12 |
| 135267212 | Simulation B, installed kernel | 60.18 → 41.50 | 214.24 → 116.67 | 1147.19 → 1147.12 |
| 135267215 | Kew, installed kernel | 112.53 → 75.64 | 399.00 → 215.81 | 1184.50 → 1184.44 |
| 135267806 | Kew, installed kernel with parallel site preparation | 95.89 → 61.29 | 396.50 → 215.13 | 1184.38 → 1184.44 |

Times are means of two runs per arm. Peak RSS is the arm maximum.
Other work on the pinned cores used about 5.3 equivalent cores in
the prototype pair. The installed runs shared host and core placement
within each pair. Competing activity was at most 0.48 equivalent
cores on Simulation B and 0.89 on Kew. These tests measure the
sequence scoring operation within SPR.

The current installed build passed 78 native CTests. Job 135267217
measures the Kew CLI path. Job 135267807 completed all 560 standing
rows. The 336 paired fitted states, diagnostics and ordered search
traces matched exactly.

[Standing five-method comparison](../five_method_comparison.md)
