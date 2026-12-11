# Grouped dense verification for large positive-η DTLX searches

The independent final reconciliation scorer groups four existing
eight-node segments at the same tree level. Independent dense LU
tiles from those segments can use up to eight workers. Each tile
keeps its original operands, arithmetic and per-column residual
check. A one-column segment tail still uses the scalar solver.
The two stages of each X1 rotation remain ordered by their
dependencies and the returned tree receives independent scoring.

The CLI enables this at positive η and transfer for eligible
constant-undated DTLX inference with at least 8,192 gene copies,
1,999 species nodes, eight requested workers, AVX-512 support
and no explicit memory limit.

## Matched evaluation runs

The Simulation A and B inputs each have 10,000 gene copies and
1,000 species. DNA has 768 alignment columns and protein has
256. Each pair uses the same input tree, eight pinned physical
cores, fixed sequence and reconciliation parameters, η = 0.2,
fixed root and branch optimization disabled. Every run reached
the 1,200-evaluation ceiling with a verified partial result.
The fitted model, likelihood components, rooted tree with branch
lengths, ordered trace and RF were identical within each run set.
The table averages two runs per arm, ordered ABBA or BAAB.

| Build and model | Shirokane job | Whole wall s | Final verification wall s | Process CPU s | Peak RSS MiB | Other equivalent pinned cores | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Integrated B GTR+R4, Xeon | 135249657 | 37.50 → 35.00 | 15.28 → 12.23 | 50.84 → 50.40 | 2163.25 → 2168.51 | 2.27 → 2.44 | 118 |
| Integrated B LG+R4, EPYC | 135249656 | 52.25 → 49.99 | 26.09 → 22.08 | 61.45 → 62.05 | 3543.42 → 3554.61 | 2.48 → 1.51 | 118 |
| Integrated B GTR+R4, EPYC | 135249653 | 53.77 → 42.98 | 24.86 → 14.71 | 64.41 → 63.11 | 2166.52 → 2176.42 | 1.23 → 1.37 | 118 |
| Integrated A LG+R4, Xeon | 135249658 | 33.49 → 31.21 | 15.08 → 12.62 | 45.20 → 45.09 | 3544.62 → 3547.62 | 1.87 → 2.58 | 108 |
| Prototype B GTR+R4, EPYC | 135248734 | 52.12 → 45.45 | 23.05 → 16.72 | 61.74 → 61.64 | 2166.55 → 2178.48 | 3.87 → 3.96 | 118 |
| Prototype B LG+R4, EPYC | 135248735 | 52.09 → 50.10 | 25.33 → 22.13 | 62.12 → 67.93 | 3543.67 → 3552.94 | 1.97 → 2.56 | 118 |
| Prototype B GTR+R4, Xeon | 135248736 | 32.71 → 29.05 | 13.72 → 10.81 | 44.30 → 43.01 | 2163.20 → 2166.41 | 2.38 → 3.17 | 118 |
| Prototype A LG+R4, Xeon | 135248737 | 34.44 → 32.66 | 15.33 → 13.13 | 46.08 → 46.72 | 3543.12 → 3549.11 | 3.74 → 2.26 | 108 |

The improved interval excludes the search. The capped experiment
preserves the ordinary independent final score and charges one
verification outside the search evaluation ceiling.

The Mac Release/reference and GNU installed builds passed 111
and 78 CTests, respectively. The two focused Mac sanitizer tests
passed. The new grouped-tile test compares uneven groups against
separately solved segments and checks the singleton tails.
The standing audits reproduced 560 scientific rows and 336
fitted aioi states on both platforms.
[Standing comparison](../five_method_comparison.md)

The signed commands, input and binary digests, core placement,
individual observations and output archives are recorded in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
