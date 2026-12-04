# Parallel scoring for large undated DTL root scans

The whole-root table scores batches of independent directional rows and root joins. Each worker owns its reconciliation backend and applies the same recipient aggregation, tree solve and normalization as the ordinary single-join calculation. A batch holds up to 32 independent joins, using up to four workers. The search consumes root scores in the original candidate order and independently checks scores close to the incumbent. The active path is the existing four-state FreeRate, fixed-eta-zero, positive-transfer DTL scan with the default cache limits and no explicit analysis memory limit.

## Fixed evaluations on Shirokane

The baseline is `3701bb5f`. Simulation A contains 10,000 gene copies from 1,000 species and 768 DNA sites. All pairs use GTR+R4 and the same adaptive SPR search, start, inputs, budget and eight-physical-core affinity within their allocation. One pair ran the candidate first. All six commands returned verified results at 1,050,000 evaluations, with 279,469 topology proposals and 158,443 scored root candidates each.

| Host | Process wall s | Root scoring s | Process CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| node-af65d | 152.63 → 127.50 | 45.17 → 20.54 | 447.03 → 451.32 | 1971.7 → 1977.4 |
| node-324bc | 175.88 → 157.94 | 45.36 → 21.01 | 451.89 → 452.84 | 1971.4 → 1972.4 |
| node-2565d | 167.93 → 151.48 | 45.60 → 20.60 | 451.30 → 449.76 | 1972.8 → 1974.0 |

Median paired wall reduction was 10.2% for the process and 54.5% for root scoring. All pairs reproduced the precise likelihood components, fitted model, tree with branch lengths and exact accepted-search trace. Independent IQ-TREE 3.1.4 checks with fixed fitted parameters and branch lengths agreed to 2.97e-05 log units, within the output rounding precision. The dense final DTL log likelihood differed by 2.22e-10 from the search result.

## Ordered candidate replay

On Apple arm64 and separately with GCC 13.2.0 on Shirokane, the equal-parameter check compared all 19,997 candidate scores for each transfer propensity in 0.00001, 0.001, 0.003 and 0.01. With D=0.4 and L=0.2, all 79,988 scores and the winning root in each check matched the ordinary cursor exactly. Expired scans returned no table.

The root-only Release build passed the 111 reference-enabled CTests. The standing regression completed 560 fresh fits with identical scientific records and 1,120 independently recalculated RF values. [Five-method comparison](../five_method_comparison.md)
