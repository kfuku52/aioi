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

Job 135267217 reached the same 1,000,000 evaluations on Kew with
identical sequence likelihood, fitted parameters, tree and trace.
The unrestricted SPR midpoint scorer took 463.66 → 301.97 seconds.
Whole wall time was 2493.31 → 2405.19 seconds, process CPU was
2399.69 → 1971.31 seconds and peak RSS was 7267.12 MiB in both
arms. The competing load on pca20 was 4.05 → 4.44 core equivalents
and the final result was evaluation-limited.

[Standing five-method comparison](../five_method_comparison.md)

## Direct projections of observed tips

The eligible AArch64 unrestricted LG scorer uses the relevant full and
half transition columns for a tip site with one observed state. The
one-hot dot product reduces to that column. The path writes the same
positive zero as the ordered dot product. Ambiguous and missing tip
states use the existing general projection. This workspace needs no
separate unprojected tip rows.

Both Shirokane comparisons pinned eight physical cores on pca30. Each
pair used the same LG+R4 input and scored the same 300,000 placements.
All ordered binary64 scores matched. An extra audit compared each
eligible projection against the original arithmetic, including zero
sign and scale exponent. Wall and CPU times are means of two matched
runs in opposite orders. Peak RSS is the maximum for each arm.

| Job | Input | Wall s | Process CPU s | Peak RSS MiB | Competing core equivalents |
| ---: | --- | ---: | ---: | ---: | ---: |
| 135268709 | 10,000-tip Simulation B, 256 aa | 51.67 → 41.74 | 95.35 → 84.75 | 1146.38 → 1146.31 | 2.91 → 3.10 |
| 135268710 | 10,000-tip Kew locus 4471, 472 aa | 48.66 → 41.80 | 157.57 → 146.74 | 1183.44 → 1183.50 | 0.82 → 1.22 |

The archive and output member digests were independently verified.
The macOS build passed 111 CTests and the standing suite verified all
560 execution keys and inventories. The installed AArch64 build
passed all 78 native CTests in job 135269052. Native job 135269059
verified all 560 standing rows, including the 336 matched fitted
states, diagnostics and ordered search traces.

The installed Kew CLI comparison, 135269056, reached the same
1,000,000 evaluations with identical sequence likelihood, model,
output tree and trace. On pca22, SPR midpoint scoring took
115.04 → 103.26 seconds, whole wall 1033.74 → 1028.97 seconds and
process CPU 2080.03 → 2085.46 seconds. Peak RSS was 7274.69 MiB
in both arms and competing activity was 0.58 → 0.40 core equivalents.
Initial model fitting took about 805 seconds in both arms. The
endpoint was evaluation-limited.

Simulation B job 135269054 likewise returned the same tree, fit,
trace, joint likelihood and RF 118 at 1,000,000 evaluations. On pca06
the midpoint scorer took 59.14 → 44.98 seconds and the whole run
1484.74 → 1443.80 seconds. Process CPU was 3604.07 → 3583.69 seconds
and peak RSS was 5354.56 → 5354.94 MiB. Competing activity was
0.45 → 0.09 core equivalents. Model fitting dominated both arms.

## Missing-tip projection reuse experiment

A separate prototype sampled the alignment's missing calls and reused
the all-state tip projection within each site block on gap-heavy inputs.
The signed 300,000-placement Kew replay, 135270366, matched every
binary64 score and took 42.84 → 40.11 seconds. Its low-gap Simulation
B control, 135270367, matched every score at 70.95 → 71.21 seconds.

In the installed Kew comparison 135270833, the same 1,000,000-work
endpoint reproduced the fitted model, scores, tree and trace.
Midpoint scoring took 178.72 → 178.17 seconds, whole wall was
1696.36 → 1720.38 seconds and peak RSS was 7274.75 → 7274.69 MiB.
Other activity was 2.46 → 2.63 core equivalents. The installed
midpoint result did not establish a useful speedup and the prototype
remains outside the default scorer.
