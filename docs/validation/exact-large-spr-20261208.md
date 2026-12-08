# Exact large-tree SPR scoring

The Shirokane benchmarks use the signed simulated 10,000-copy,
1,000-species inputs. The sequence panels use B GTR+R4 with 768 DNA
columns and B LG+R4 with 256 protein columns. Each pair ran sequentially
in one eight-physical-core allocation on AMD EPYC 9654 with GCC 13.2
Release. The replay wall includes startup, traversal and writing scores.

## Zero-transfer inside joins

Without transfers, a species outside the ancestors of a clade's mapped
tips has zero inside support. The large-tree eta-zero evaluator records
the species LCA in its interned clade and solves the same triangular
system along the path from the LCA to the species root. The dense result
contains zero entries elsewhere. The solver uses the original label
multiplicity factor, residual tolerance and normalization. The gate is the existing
large inside evaluator at at least 511 species nodes and 8,191 gene
nodes, with exactly zero transfer and eta.

Job 134757146 applied the ancestor solver to source `aac0c253` in three
paired, alternating-order 8,192-placement unrestricted SPR windows
per dataset and transfer condition. All 12 ordered score streams
matched byte for byte, including the positive-transfer controls.

| Simulation | Offset | Transfer | Base median s | Ancestor median s | Base peak MiB, range | Ancestor peak MiB, range |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B | 100,000 | 0 | 2.55 | 1.44 | 84.66–85.29 | 82.47–83.80 |
| C | 1,000,000 | 0 | 2.96 | 1.78 | 84.36–84.57 | 82.68–82.74 |
| B | 100,000 | 0.01 | 18.56 | 18.74 | 82.02–82.70 | 81.95–82.35 |
| C | 1,000,000 | 0.01 | 20.62 | 20.74 | 81.85–81.98 | 81.96–81.98 |

## Native site-pattern pairs

For large x86-64 DNA and protein native pruning with up to 2,048
patterns, a bounded reusable table records the first occurrence of
each ordered pair of child pattern representatives. It replaces the
temporary per-row hash nodes. Budgeted runs retain the existing path.
Only representative building changes. Pruning and accumulation use
the same site order and representatives.

Job 134757299 compared the prototype to `aac0c253`. All 18 paired
4,096-placement score streams matched byte for byte. Each window ran
three times, reversing order once. The eight requested workers used
four site workers in the measured frontiers.

| Model | Radius | Offset | Base median s | Reused table median s | Wall reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 0 | 0 | 5.22 | 3.28 | 37.2% |
| GTR+R4 | 0 | 100,000 | 10.03 | 5.56 | 44.6% |
| GTR+R4 | 4 | 0 | 4.80 | 3.09 | 35.6% |
| LG+R4 | 0 | 0 | 4.03 | 3.11 | 22.8% |
| LG+R4 | 0 | 100,000 | 7.20 | 5.19 | 27.9% |
| LG+R4 | 4 | 0 | 3.38 | 2.74 | 18.9% |

Peak RSS stayed within 1 MiB per pair. The separate branch-projection
reuse trial 134756681 also matched the ordered scores. Its timings
varied around the baseline.

## CLI and regression checks

Each fixed-work CLI pair used DTL with fixed zero transfer and R4
parameters, fixed rooting, unrestricted SPR and the same 800,000-evaluation
limit. The pairs reproduced the fitted model, counts, trace, tree
with branches, likelihoods and independent reconciliation verification.

| Job | Panel | Change | Base wall s | Trial wall s | Base peak MiB | Trial peak MiB |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| 134757490.1 | B GTR+R4 | Ancestor-path solve | 562.79 | 535.03 | 1,427.73 | 1,428.33 |
| 134757490.2 | C LG+R4 | Ancestor-path solve | 320.52 | 286.64 | 1,649.93 | 1,648.85 |
| 134757791.1 | B GTR+R4 | Site-pattern table after ancestor solve | 531.77 | 359.44 | 1,429.45 | 1,428.21 |
| 134757791.2 | C LG+R4 | Site-pattern table after ancestor solve | 301.58 | 248.38 | 1,647.95 | 1,647.83 |

The ancestor-path solve reduced whole-process wall by 4.9% for GTR+R4
and 10.6% for LG+R4. The subsequent site-pattern table reduced wall
by 32.4% and 17.6% in separate matched pairs.

The combined macOS arm64 Release/reference source passed 101 CTests.
The Shirokane GNU x86-64 Release source passed 78 native CTests.
The macOS `b09cbffef7b674d8b103d156ac9ef340f9019241e5bdb8d6c57dd452f6f5433a`
binary completed all 560 fresh standing fits. All measured tree hashes,
objective values, eta and RF/quartet metrics matched the December 7
records. The output inventory audit checked 13,440 file hashes.
