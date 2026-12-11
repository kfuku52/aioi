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
1,999 species nodes, eight requested workers, and no explicit
memory limit. The eight-worker path is available on AVX-512
systems and on Linux AArch64 with GCC 13.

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

## Longer alignments generated with X1

Two held-out 10,000-copy datasets reuse the latent gene and species
histories of simulations A and B. The X1 generator draws observed
genealogies at η = 0.35 and 0.45 for DNA and protein, respectively.
An independent FreeRate sequence simulation uses the observed
genealogies. A second X1 draw at η = 0.01 gives the start trees.
Starting RF distances to the observed truth are 128 and 122.
The design, generator versions, seeds and file digests were recorded
before inference in `positive-x1-large-{design,suite}.json` in the
archive below.

Both AMD EPYC 9654 comparisons use eight pinned physical cores and
the same 1,200-evaluation fixed-model, fixed-root protocol. They
use the generating η and alternate run order across two repetitions
per build. Every arm returned a verified partial result. The
tree, likelihood components, fitted state and trace match exactly
within both job sets. RF here refers to the observed X1 genealogy.

| Model and alignment columns | Job | Wall s | Reconciliation verification s | CPU s | Peak RSS MiB | Joint log-likelihood | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| B GTR+R4, 1,536 | 135253504 | 62.51 → 58.09 | 21.79 → 14.29 | 71.80 → 76.72 | 2405.13 → 2414.82 | −7095943.667928964 | 126 |
| A LG+R4, 768 | 135253510 | 63.45 → 60.95 | 22.94 → 18.19 | 73.45 → 78.22 | 5256.73 → 5267.69 | −4387246.157616166 | 120 |

The Mac Release/reference and GNU installed builds passed 111
and 78 CTests, respectively. The two focused Mac sanitizer tests
passed. The new grouped-tile test compares uneven groups against
separately solved segments and checks the singleton tails.
The standing audits reproduced 560 scientific rows and 336
fitted aioi states on both platforms.
[Standing comparison](../five_method_comparison.md)

## Shirokane Neoverse-N1

These installed GCC 13.2 AArch64 builds used the same 1,200-evaluation
fixed-model protocol and longer X1 alignments as the preceding comparison.
Eight pinned physical cores processed each fit. The GTR+R4 candidate
and baseline each ran twice. The LG+R4 product row gives the first
observation per build while the remaining observations are running.
The completed prototype sets each included two runs per build.

| Build and model | Job | Wall s | Final verification s | CPU s | Peak RSS MiB | Other equivalent pinned cores | Joint log-likelihood | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Installed B GTR+R4 | 135256349 | 281.50 → 256.69 | 63.21 → 38.43 | 305.86 → 305.36 | 2404.62 → 2411.19 | 0.69 → 1.00 | −7095943.667928963 | 126 |
| Installed A LG+R4, first pair | 135256350 | 989.63 → 899.68 | 206.41 → 127.22 | 346.90 → 345.16 | 5257.31 → 5264.31 | 5.47 → 5.42 | −4387246.157616169 | 120 |
| Prototype B GTR+R4 | 135255358 | 512.65 → 461.75 | 115.72 → 69.56 | 310.52 → 308.21 | 2404.66 → 2411.38 | 3.25 → 3.14 | −7095943.667928963 | 126 |
| Prototype A LG+R4 | 135255359 | 315.99 → 294.37 | 67.02 → 46.30 | 340.42 → 338.55 | 5257.25 → 5266.13 | 1.35 → 1.54 | −4387246.157616169 | 120 |

All listed observations reached the same evaluation ceiling and
returned a verified partial result. The completed job sets reproduced
the fitted model, likelihood components, rooted tree and ordered trace.
The installed native build passed 78 CTests and its 336 standing
fits matched the previous AArch64 build exactly. The registered
GeneRax methods failed in the AArch64 standing run. The Mac build
passed all 111 reference CTests, and all five Mac methods passed
the standing audit.
[Standing results and failure counts](../five_method_comparison.md)

The signed commands, input and binary digests, core placement,
individual observations and output archives are recorded in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
