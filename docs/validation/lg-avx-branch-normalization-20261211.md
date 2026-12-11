# AVX normalization in native protein branch updates

The native AVX protein pruning kernel keeps the 20 state products in
vector registers through maximum selection and division. The child
dot products retain their existing order, and the scale update still
uses the same scalar logarithm. The change covers the ordinary and
cached-projection variants of this kernel.

The branch-specific comparisons used fixed LG+R4 on 10,000 copies
with eight pinned EPYC 9654 cores. The Kew Tree of Life release 4.0
locus 4471 alignment has 472 protein columns. The Simulation B
control has 768 protein columns. Each comparison alternated two
baseline and two candidate processes. All four outputs at 200,000
evaluations matched in fitted state, tree with lengths, score, RF
and trace. Kew RF to the input was zero, and Simulation B RF to
truth was 120.

| Build and alignment | Job | Whole wall s | Branch wall s | Process CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prototype, Kew | 135243875 | 40.92 → 34.61 | 33.26 → 27.65 | 94.27 → 77.57 | 2345.77 → 2345.56 |
| Prototype, Simulation B | 135243878 | 58.97 → 56.68 | 52.46 → 50.19 | 110.99 → 98.42 | 5473.39 → 5474.15 |
| Integrated, Kew | 135245359 | 44.02 → 44.08 | 36.64 → 35.84 | 99.00 → 79.93 | 2345.58 → 2344.83 |
| Integrated, Simulation B | 135245364 | 54.45 → 50.42 | 48.46 → 44.55 | 104.85 → 92.89 | 5474.44 → 5474.37 |

Other activity in equivalent pinned cores was 1.84 → 1.28 and
1.93 → 2.37 in the two prototype comparisons. In the integrated
Kew repeat it was 1.06 → 2.22. The whole wall time in that repeat
was essentially unchanged despite less process CPU time. In the
integrated Simulation B repeat, other activity was 2.53 → 1.66 cores.

The earlier fitted 1,100,000-evaluation Kew comparison
(135239559) reproduced the full scientific endpoint and took
338.69 → 321.02 seconds. CPU time was 977.27 → 914.77 seconds
and peak RSS was 2353.44 → 2353.01 MiB. In the 768-column
LG+R4/DTL Simulation B comparison at the same cap (135239557),
wall time was 523.61 → 538.57 seconds, CPU was 1623.15 →
1602.65 seconds, and other activity was 1.29 → 2.20 equivalent
cores. Both arms returned identical outputs and RF 118 to truth.

Three integrated fixed positive-η empirical pairs also matched all
scientific outputs at the same counted work in each pair. The
502-copy LG+R4/DTLX OG0000042 pair took 91.08 → 93.32 seconds,
and the 524-copy OG0000038 pair took 115.62 → 109.89 seconds.
Both ran to 160,000 evaluations (135245438.2 and 135245438.4).
The 600-copy OG0000035 pair stopped at 159,999 evaluations in
386.07 → 377.19 seconds (135245438.6), with peak RSS 820.23 →
819.71 MiB. Other pinned activity across the three pairs was
2.17 → 2.50, 2.80 → 2.47 and 2.19 → 2.36 equivalent cores.

The Mac Release/reference build passed 111 tests and its executable
matched all 560 previous standing execution keys. The independent
audit checked 560 complete output inventories and 1,120 RF values.
The installed GNU candidate passed all 78 tests. Its paired
standing comparison matched all 560 scientific rows and 336 fitted
aioi states.
[Standing comparison](../five_method_comparison.md)

The signed commands, input and binary digests, CPU placement,
phase measurements and output archives are recorded in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
