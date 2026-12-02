# Forward substitution for large species matrices

Each dense solve carries eight independent right-hand sides. On processors with AVX-512F, forward substitution processes these eight values in one vector for matrices of dimension 1,024 or greater. Within each lane it retains the original order of multiplication and subtraction. Smaller matrices use the existing dispatch. [Inputs, code, timing rows and checks](large-dense-forward-20261203.json.gz)

## Complete conditional-root evaluation

The simulated family has 10,000 copies across 1,000 species and 768 DNA sites. Both binaries used the same GTR+R4/DTL parameters, the same fixed tree and one physical AMD EPYC 9654 core. Each process evaluated and wrote all 19,997 conditional roots. Both pairs matched on the complete scientific projection, individual weights, order, Newick strings, scores and numerical work counters.

| Output | Host | Previous / current wall s | Speedup | Previous / current peak GiB |
|---|---|---:|---:|---:|
| Output only | node-09ae2 | 50.98 / 46.77 | 1.09× | 2.11 / 2.11 |
| Output and JSON sidecars | node-09ae2 | 52.34 / 49.87 | 1.05× | 2.11 / 2.11 |

The opposite-order pilot took 48.12 / 44.66 seconds and 51.83 / 49.40 seconds for the previous and forward-only solvers. Extending vectorization to later stages yielded 44.56 and 48.20 seconds in those two runs. The forward-only change avoids extra implementations in the residual and backward stages. These runs time fixed-tree evaluation with root support.

## Dimension and portability checks

Across the two screening experiments, 108 kernel measurements compared six implementations and 144 more compared the final implementation, its predecessor, and its forced-portable build. Each of 24 initial and 24 final output streams matched its reference byte for byte. The final dimension screen used leading submatrices of one captured 1,999-dimensional matrix and three sets of eight right-hand sides. Each dimension has six paired timing blocks from two solve modes.

| Dimension | Median previous / current solve time |
|---:|---:|
| 127 | 1.002× |
| 511 | 1.002× |
| 767 | 1.025× |
| 1,023 | 0.980× |
| 1,024 | 1.056× |
| 1,025 | 1.047× |
| 1,535 | 1.073× |
| 1,999 | 1.094× |

The native GCC executable reproduced the earlier complete search placement checks on initial and emitted trees. The Apple build passed 110 release/reference tests and 86 sanitizer tests, and GCC passed 77 tests. The five-method comparison completed all 560 inputs-by-method runs and 1,120 independent RF checks with identical scientific outputs to the previous build. [Common five-method comparison](../five_method_comparison.md)
