# Certifying repeated-coefficient rows in the dense verifier

On the 10,000-copy GTR+R4/DTL tree, a bound on roundoff reduced the time to evaluate and write all 19,997 conditional roots from 59.64 to 47.97 seconds. Reversing the execution order and also writing both JSON sidecars gave 58.88 and 48.42 seconds. Both arms used the ordered vectorized substitutions. They returned identical solutions and all root records agreed. [Source, compiler tests, error-bound analysis, execution records and independent numerical checks](certified-dense-row-residuals-20261203.json.gz)

## Scope and computation

The independent batched verifier inspects its original dense matrix once. It indexes rows with one coefficient repeated in at least seven eighths of their positions when at least three quarters of the rows qualify. The matrix size must be 256–8,192, coefficients must be finite with magnitude at most four and the process must use round-to-nearest. The optional row index is sized before allocation, occupies at most 8 MiB of entries and is disabled under an explicit memory budget.

For a common coefficient c, the product uses c times the sum of the right-hand side plus corrections for the exceptional columns. An upper bound covers rounding both the grouped product and the original ordered dot product. A row is skipped only when that bound plus the estimated residual is below half of the usual per-column tolerance for every active right-hand side. The other rows are evaluated in their original order. Solves that return original leaf products always evaluate the full ordered product. The stored factors and the independent matrix remain separate.

## Whole native evaluation

Both allocations used a single physical Shirokane core and 6 GiB of virtual memory. Simulated family C spans 1,000 species, 10,000 copies and 768 DNA sites. The timed process includes fixed-tree evaluation, dense verification, construction of the root distribution and writing 2.20 GB of output. The native measurements cover this fixed workflow.

| Output | Host | Ordered / screened wall s | Speedup | Ordered / screened peak GiB | Ordered / screened residual s |
|---|---|---:|---:|---:|---:|
| Output only | node-e1ac5 | 59.64 / 47.97 | 1.24× | 2.11 / 2.11 | 16.02 / 5.95 |
| Output and JSON sidecars | node-b4530 | 58.88 / 48.42 | 1.22× | 2.11 / 2.11 | 15.44 / 5.87 |

The complete scientific JSON projection, ordered Newicks, root scores and weights, returned edge and numerical work counters matched on both allocations. [Preceding vectorized solver and original 196–198-second controls](ordered-dense-solves-20261203.md)

## Numerical and regression checks

The independent audit crossed subnormal flushing modes in preparation and evaluation, contraction, cancellation, thresholds, extreme right-hand sides and both signs. Each compiler exercised 368,640 lane checks. All 118,415 cases where an original reference calculation failed its tolerance required dense evaluation, 57,608 cases qualified for skipping, and there were zero false accepts. The audit found an earlier 10⁻²⁸⁰ additive allowance could underestimate error under flushing. The integrated 10⁻²⁰⁰ allowance enclosed every observed discrepancy on both platforms. A further 110,592 lane checks at dimensions 257, 8,191 and 8,192 also had zero false accepts.

A public-interface regression covers a mixed matrix of eligible and dense rows, single and multiple workers, very small right-hand sides and a matrix with large pivot growth that must fail verification. Twelve GCC output streams using scalar, SIMD and forced-portable builds matched on synthetic and captured real matrices, including the returned original products and failure behavior. The five-method suite completed 560/560 with 1,120 independent RF comparisons. The source verification recorded release reference 100% tests passed, 0 tests failed out of 110, gcc release 100% tests passed, 0 tests failed out of 77, asan ubsan 100% tests passed, 0 tests failed out of 86. [Common five-method comparison](../five_method_comparison.md)
