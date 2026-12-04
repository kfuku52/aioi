# Root and branch likelihood performance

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

## Thirty-minute GTR+R4 DTL search

The same simulation was run with identical 1,800-second search ceilings in three crossovers. All six searches reached the wall limit and returned independently verified outputs. Whole-process elapsed time was 1,804.43–1,805.50 seconds including final verification and output. All six returned the same fitted model, rooted tree with branch lengths and joint log likelihood of −2,738,954.226329. The unrooted RF distance to the generating tree was 24. Each search compared 1,719,742 root placements.

| Host | Root scoring s | Evaluations | Topology proposals | Time to intermediate objective s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| node-c67be | 593.71 → 218.41 | 6,133,351 → 6,272,846 | 1,880,742 → 2,020,237 | 1299.31 → 929.75 | 1990.2 → 2047.3 |
| node-96dc3 | 408.85 → 171.33 | 6,285,515 → 6,382,078 | 2,032,906 → 2,129,469 | 971.66 → 736.96 | 1988.1 → 2041.8 |
| node-732cd | 412.02 → 174.15 | 6,262,102 → 6,367,432 | 2,009,493 → 2,114,823 | 1040.68 → 796.85 | 1988.9 → 2116.0 |

The recorded branch-sweep objective of −2,738,989.086640 was reached 235–370 seconds sooner. In all six progress logs the first committed observation of the eventual joint objective was near 1,799.8 seconds. The median paired process CPU increased 10.1%, and the number of scored topology proposals increased 4.8–7.4% in the same search time.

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
| Initial prototype, node-c67be repeat | 673.77 → 725.26 | 287.25 → 294.03 | 4331.0 → 4331.9 | round / round |
| Selected build, node-b9efa | 563.55 → 548.66 | 217.25 → 183.33 | 4327.4 → 4330.0 | round / round |

The selected build saved 2.6% process wall on its Kew pair and 15.6% in branch verification. The three equal-work prototype runs used the same cache path as the selected build on Kew. Their elapsed changes were 7.5% faster, 9.4% faster and 7.6% slower. The wall-limited baseline in the initial node-c67be allocation completed 1,009,074 evaluations and returned a verified partial. All equal-work pairs agreed in branch lengths, fitted model, likelihood and accepted-search trace.

The 256-pattern simulation uses 10,000 gene copies from 1,000 species and positive-transfer DTL. Three pairs of the original prototype had process changes of 2.6% slower, 7.1% slower and 12.2% faster at 705,000 evaluations. All endpoints matched. The selected AVX dispatch requires at least 4,096 tips and 384 patterns. This eligibility cutoff lies between the two tested protein pattern counts. Three fixed-work controls with the selected binary continued to match exactly on the short alignment. Whole-process times varied from 5.0% faster to 6.3% slower, and the changes included time in model fitting and SPR phases.

The build with both selected changes passed 111 reference-enabled CTests and reproduced all 560 freshly measured five-method scientific records. [Five-method comparison](../five_method_comparison.md)

## Eight-core orthogroup throughput

The empirical batch contains eight fits on four Triphyophyllum orthogroups. The LG+R4 DTL alignments have 502, 505, 508 and 1,149 copies with 501, 502, 790 and 3,134 sites, respectively. Two of these alignments also run LG+R4 DTLX. The 502-copy, 1,503-site DNA alignment runs GTR+R4 DTL and DTLX. Each layout uses the baseline executable at `3701bb5f`, the same starts and search rules and eight physical cores. There are two allocations per layout. Larger-cost families start first. Peak memory is the highest sampled sum of process RSS and includes shared pages counted by more than one process.

The commands use a 7,500-second search ceiling per fit and a one-billion-evaluation allowance. Each result retains its actual stop reason.

All six allocations ran on Intel Xeon 6966P-C hosts. The same seven fits in each allocation reached their usual stopping rule and matched in their trees, fitted parameters, work and objective values. OG0000005, the 1,149-copy LG+R4 DTL family, used its full search ceiling in all six allocations. Every run returned an independently verified endpoint.

| Concurrent fits × threads | Normally stopped / planned per allocation | Whole-batch wall min | Time to last normally stopped fit min | Normally stopped fits per hour over whole batch | Peak total RSS GiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 × 8 | 7/8 | 232.9–239.4 | 232.9–239.4 | 1.75–1.80 | 2.64–2.70 |
| 4 × 2 | 7/8 | 125.0 | 70.2 | 3.36 | 5.14–5.15 |
| 8 × 1 | 7/8 | 125.0 | 93.8–95.9 | 3.36 | 7.13 |

Time to the last normally stopped fit uses the cumulative recorded fit durations along each assigned core group. The serial allocations spent 125 minutes on the budget-limited family before completing their remaining four fits. In the concurrent allocations that family ran alongside the normal fits and determined the overall end time.

| Workers per fit | OG0000005 evaluations | Joint log likelihood at the 7,500-second search ceiling |
| ---: | ---: | ---: |
| 1 | 5,845,288–5,855,138 | −262,420.357263 in both runs |
| 2 | 6,226,185–6,322,038 | −262,019.125395 and −261,972.729853 |
| 8 | 6,600,479–6,601,410 | −261,858.175830 in both runs |

The 48 batch endpoints and 42 optimization-study endpoints all passed fixed-branch, fixed-model IQ-TREE sequence checks. The differences stayed within IQ-TREE's displayed precision at 5.00e-05 log units. All 21 registered optimization pairs and six throughput allocations returned complete archives. [Machine-readable commands, input and binary hashes, scores, timing and verification](batched-dtl-roots-20261204.json.gz)
