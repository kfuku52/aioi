# Repeated endpoint scoring in large DTLX root profiles

The active root-eta profile scores eta 0 and 1 during its starting grid and again when bounded maximization begins. On Simulation A with 10,000 gene copies, 1,000 species and GTR+R4, the four repeated calls across the first two roots took 6.161 seconds. That is 9.87% of the observed profile phase and an upper bound of 9.27% of the 66.43-second unannotated process prefix. Both processes used one physical Xeon 6966P-C core, default root and inside caches, a supplied starting tree and frozen fitted coefficients. The harness exercised the production active root cursor after setup, excluding the earlier ML fitting stages. [Machine-readable evidence](dtlx-root-eta-endpoints-20261205.json.gz)

| Root | Repeated eta | Baseline evaluator s | Raw joins | Structured solves |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0 | 0.5761 | 6,283 | 7,283 |
| 1 | 1 | 2.5187 | 30,212 | 31,213 |
| 2 | 0 | 0.5739 | 6,283 | 7,283 |
| 2 | 1 | 2.4923 | 30,212 | 31,213 |

Native job 134445631 tested reuse of each first finite serial endpoint score. Logical evaluation counts, budget checks and optimizer callbacks stayed in their original order. The baseline and candidate matched all 112 ordered trials per warm history through eight roots, including the original and child-reversed starting histories. The optimum, accepted tree, search trace, warm incumbent and nonroot tail matched. The fresh DenseLU comparison differed from the optimized reconciliation score by 2.29 × 10⁻¹⁰ in both arms, and the independently recomputed sequence score matched. At an evaluation cap of 18, both paths completed the first root and stopped partway through the second. At a 45-second deadline, both returned the same incumbent and refused the next expired evaluation. The baseline charged 21 profile trials and the candidate charged 24, with exact scores for their 21 common trials.

Each eight-root comparison omitted 307,968 structured solves, 291,960 raw joins, 241,312 directional cache stores and 241,312 evictions. Skipping those cache operations can change which stored evaluation supplies an equivalent clade in a later root and can change floating-point rounding. The prototype remains on hold at the default cache settings. The separate timing comparison was registered locally and withheld before scheduler submission.
