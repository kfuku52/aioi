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

## Persistent eta workers on a 502-copy DTLX family

The prototype reused the three fixed-positive-eta workers across a root scan. The Mac replay compared 41,217 ordered eta trials from the DNA and protein forms of Triphyophyllum OG0000042. Both paths produced identical binary records of trial parameter, reconciliation likelihood and ascertainment correction.

The GTR+R4 Shirokane crossovers started from the same IQ-TREE tree and used eight physical cores in each allocation. All six fits reached the normal two-small-unrestricted-round stopping criterion at 13,952,333 evaluations. The fitted eta was zero, and the joint log likelihood was −154,189.899263 in all six fits. Tree hashes, fitted branches and coefficients, likelihood components and accepted traces matched.

| Host | Process wall s | Eta profiling s | Peak RSS MiB |
| --- | ---: | ---: | ---: |
| node-e6c8e | 1066.81 → 1041.67 | 455.26 → 452.98 | 600.5 → 599.4 |
| node-78718 | 1029.95 → 1091.01 | 454.51 → 468.47 | 600.8 → 598.6 |
| node-f0a71 | 1068.60 → 1067.51 | 454.49 → 452.80 | 600.9 → 601.3 |

The median paired process wall reduction was 0.1%, ranging from 5.9% slower to 2.4% faster. The measured variation favored retaining the existing worker launch path.

## Projected sibling rows in LG+R4 branch sweeps

The AVX protein branch scorer can reuse the matrix projection of the unchanged child while a sweep changes the opposite side. It uses the branch and model identities already tracked by the DNA projection cache. Each stored row is in the same category and site pattern order as the AVX calculation. The targeted replay compared all 50,563 accepted-or-rejected branch verifications on Kew 4471. The branch ID, proposed length, verified sequence score and objective matched bit for bit.

Kew 4471 has 10,000 single-copy species and 472 protein patterns. The search optimizes branches and the LG+R4 model, then completes one sequence-only adaptive SPR round. Equal-work runs completed 1,181,013 evaluations and 259,142 proposals. The 900-second ceiling interrupted one baseline before the end of that round. Its candidate completed the round, and the comparison was repeated at a 1,500-second search ceiling.

| Build and host | Process wall s | Branch verification s | Peak RSS MiB | Stop |
| --- | ---: | ---: | ---: | --- |
| Initial prototype, node-bc30b | 801.83 → 741.61 | 361.23 → 310.48 | 4329.6 → 4332.1 | round / round |
| Initial prototype, node-324bc | 568.73 → 515.12 | 213.46 → 175.21 | 4329.9 → 4328.5 | round / round |
| Initial prototype, node-c67be | 905.31 → 797.87 | 405.92 → 357.74 | 4330.3 → 4333.7 | wall / round |
| Selected build, node-b9efa | 563.55 → 548.66 | 217.25 → 183.33 | 4327.4 → 4330.0 | round / round |

The selected build saved 2.6% process wall on its Kew pair and 15.6% in branch verification. The two completed initial prototype pairs saved 7.5% and 9.4% process wall. The wall-limited baseline in the third initial pair completed 1,009,074 evaluations and returned a verified partial. All equal-work pairs agreed in branch lengths, fitted model, likelihood and accepted-search trace.

The 256-pattern simulation uses 10,000 gene copies from 1,000 species and positive-transfer DTL. Three pairs of the original prototype had process changes of 2.6% slower, 7.1% slower and 12.2% faster at 705,000 evaluations. All endpoints matched. The selected AVX dispatch requires at least 4,096 tips and 384 patterns. This eligibility cutoff lies between the two tested protein pattern counts. Three fixed-work controls with the selected binary continued to match exactly on the short alignment. Whole-process times varied from 5.0% faster to 6.3% slower, and the changes included time in model fitting and SPR phases.

The build with both selected changes passed 111 reference-enabled CTests and reproduced all 560 freshly measured five-method scientific records. [Five-method comparison](../five_method_comparison.md)
