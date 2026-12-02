# Ordered vectorized dense verification

On Shirokane, evaluating all 19,997 roots of one 10,000-copy GTR+R4/DTL tree and writing the 2.20 GB report took 60.09 seconds with vectorized dense substitution and residuals, down from 196.74 seconds. The reverse-order comparison with sidecar files took 69.40 and 198.21 seconds. Each comparison used a single bound physical core for all its arms. All root rows, weights, returned-root flags, ordered Newicks, likelihoods and work counters agreed. [Source and binary digests, numerical fixtures, scripts and measurements](ordered-dense-solves-20261203.json.gz)

## Whole process on a fixed tree

Simulated family C has 10,000 gene copies in 1,000 species and a 768-nt alignment. Each invocation included scoring, independent dense verification and report output to node-local disk. JSON validation ran after the timed process. Both allocations used a 6 GiB virtual-memory ceiling.

| Transport | Host | Previous wall s | Ordered AVX wall s | Speedup | Previous / ordered CPU s | Previous / ordered peak GiB |
|---|---|---:|---:|---:|---:|---:|
| Output only | node-2fdb1 | 196.74 | 60.09 | 3.27× | 195.44 / 59.67 | 2.11 / 2.11 |
| Output only | node-e1ac5 | 198.21 | 69.40 | 2.86× | 197.05 / 68.99 | 2.11 / 2.11 |

The output-only process spent 49.50, 40.47, 94.91 seconds in forward substitution, backward substitution and residual evaluation respectively. The ordered implementation spent 12.43, 19.57, 16.46 seconds in those phases. It vectorizes eight independent right-hand sides and preserves each scalar accumulation order. The original matrix still supplies each residual and each returned leaf product. CPU-feature detection and the existing build option govern dispatch.

A separate grouped residual screen on top of the ordered solver took 48.32 seconds in the output-only run and 56.45 seconds in the sidecar run. This experiment used the same solutions and root outputs. The ordered vector operations account for the timing gains in the table.

## Triphyophyllum OG0000042 and numerical controls

The 502-copy family spans 24 species, 1,503 nt or 501 amino acids. Each cell had four paired process measurements with alternating order. A conditional report had 1,001 roots. Scores and the complete scientific output agreed in all 32 pairs.

| Model | Reconciliation | Root support | Median previous / ordered wall s | Median paired speedup |
|---|---|---|---:|---:|
| GTR+R4 | DL | off | 0.1816 / 0.1795 | 1.007× |
| GTR+R4 | DL | conditional | 0.1978 / 0.1941 | 1.022× |
| GTR+R4 | DTL | off | 0.1815 / 0.1811 | 1.003× |
| GTR+R4 | DTL | conditional | 0.1979 / 0.1939 | 1.022× |
| LG+R4 | DL | off | 0.4587 / 0.4552 | 1.006× |
| LG+R4 | DL | conditional | 0.4711 / 0.4679 | 1.007× |
| LG+R4 | DTL | off | 0.4584 / 0.4555 | 1.001× |
| LG+R4 | DTL | conditional | 0.4721 / 0.4700 | 1.006× |

The low-level tests compared all output bytes for synthetic matrices, dimensions, irregular batch widths, pivoting, exception recovery, leaf products and one or four workers, plus captured empirical and 10,000-copy matrices. The 20/20 streams matched the existing dense implementation, including a separate build that forced SIMD off. For 1,999-row DTL matrices with eight right-hand sides, the median repeated native solve fell from 2.477 to 0.499 seconds and the corresponding solve returning original leaf products from 2.465 to 0.496 seconds. All 54 block timings completed with matching results.

On Apple M2 Max, a separate 416-process residual experiment compared explicit two-, four- and six-row NEON implementations with the compiler’s normal loops under fused and separate multiply/add compilation. Compatible arithmetic modes preserved the results. The six-row fused prototype had median CPU speed ratios of 0.93× on the smaller matrices and 1.04× on the large ones. These results keep the existing Apple kernel in use.

## Regression and scope

Integrated test results include release reference 100% tests passed, 0 tests failed out of 110, asan ubsan 100% tests passed, 0 tests failed out of 86, gcc release 100% tests passed, 0 tests failed out of 77. The five-method suite completed all 560 fits, covering 112 common datasets in 20 families and 1,120 independent RF checks. All scientific fields matched the preceding release build. There were 336 fresh Aioi timings and 224 verified GeneRax timings from December 2. [Five-method comparison](../five_method_comparison.md)

Two eight-core ordinary-search comparisons were registered separately for GTR+R4 and LG+R4 on family C. There were no completed pairs at this snapshot. The large speedups above measure fixed-tree evaluation with a complete conditional-root report.
