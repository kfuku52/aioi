# FreeRate searches on empirical Triphyophyllum families

Receipt prepared 2026-12-02T08:59:38+09:00. The main comparison uses OG0000042 and a common IQ-TREE 3.1.4 starting tree for each alphabet. There are 502 gene copies from 24 species, 1,503 nucleotide columns and 501 amino-acid columns. Elapsed time includes inference and final verification. Independent rescoring is outside the clock. All score changes are relative to the starting tree. Larger values are better. These empirical families have no known true topology.

## GTR+R4

| Method | Physical cores | Wall min | Δ sequence | Δ joint, fixed DTL | Δ joint, GeneRax EVAL | Endpoint |
|---|---:|---:|---:|---:|---:|---|
| GeneRax DTL | 1 | 16.21 | -10.15 | +21.17 | +30.53 | completed |
| GeneRax DTL, MPI | 4 | 11.18 | -10.15 | +21.17 | +30.53 | completed |
| GeneRax DTL, MPI | 8 | 3.21 | -10.15 | +21.17 | +30.53 | completed |
| Aioi DTL, individual SPR | 1 | 18.89 | -3.76 | +30.33 | +31.48 | completed |
| Aioi DTL, grouped SPR | 1 | 13.72 | +3.85 | +21.53 | +20.43 | completed |
| Aioi DTLX, individual SPR | 1 | 34.78 | -3.69 | +30.40 | +31.55 | partial: max-wall-seconds |
| Aioi DTL, individual SPR | 4 | 12.09 | -3.76 | +30.33 | +31.48 | completed |
| Aioi DTL, grouped SPR | 4 | 9.24 | +3.85 | +21.53 | +20.43 | completed |
| Aioi DTLX, individual SPR | 4 | 34.76 | -3.76 | +30.33 | +31.48 | partial: max-wall-seconds |
| Aioi DTL, individual SPR | 8 | 12.11 | -3.76 | +30.33 | +31.48 | completed |
| Aioi DTL, grouped SPR | 8 | 8.81 | +3.85 | +21.53 | +20.43 | completed |

## LG+R4

| Method | Physical cores | Wall min | Δ sequence | Δ joint, fixed DTL | Δ joint, GeneRax EVAL | Endpoint |
|---|---:|---:|---:|---:|---:|---|
| GeneRax DTL | 1 | 89.22 | +8.16 | +62.41 | +71.28 | completed |
| GeneRax DTL, MPI | 4 | 34.69 | — | — | — | wall-timeout |
| GeneRax DTL, MPI | 8 | 15.27 | +9.03 | +66.94 | +80.34 | completed |
| Aioi DTL, individual SPR | 1 | 34.50 | +25.77 | +69.90 | +70.85 | partial: max-wall-seconds |
| Aioi DTL, grouped SPR | 1 | 27.64 | +36.19 | +94.25 | +86.32 | completed |
| Aioi DTLX, individual SPR | 1 | 34.59 | +29.69 | +73.82 | +74.77 | partial: max-wall-seconds |
| Aioi DTL, individual SPR | 4 | 34.50 | +35.84 | +78.98 | +77.92 | partial: max-wall-seconds |
| Aioi DTL, grouped SPR | 4 | 19.31 | +36.19 | +94.25 | +86.32 | completed |
| Aioi DTLX, individual SPR | 4 | 34.59 | +35.84 | +78.98 | +77.92 | partial: max-wall-seconds |
| Aioi DTL, individual SPR | 8 | 20.00 | +29.62 | +73.74 | +74.70 | partial: max-wall-seconds |
| Aioi DTL, grouped SPR | 8 | 16.81 | +36.19 | +94.25 | +86.32 | completed |

## Time and score at equal core counts

On OG0000042, the individual-move GTR+R4 search took 12.09 min on four cores, against 11.18 min for GeneRax. At eight cores the times were 12.11 and 3.21 min. On LG+R4 the grouped search took 27.64 min on one core and 16.81 min on eight, against 89.22 and 15.27 min for GeneRax. At eight cores its sequence, fixed-DTL joint and GeneRax-EVAL joint gains exceeded GeneRax by 27.16, 27.31 and 5.98 log units. Grouping on DNA improved the sequence-only score but reduced the GeneRax-EVAL joint gain by 11.05 relative to individual moves. Selection of the illustrated settings used results from this family. The two protein holdouts below test a different starting-tree regime.

Both Aioi settings used all-root scoring, screened seed selection, adaptive radius-four staging and a stop gain of 1. The individual setting applies one chosen SPR move at a time. The grouped setting checks the exact joint objective before adding each compatible move. The common sequence score fits branch lengths and model parameters on the emitted unrooted topology using two starting length vectors. The fixed-DTL joint score adds the best root under fixed D=0.1, T=0.1, L=0.2. The EVAL column adds a reconciliation score refitted with GeneRax on each tree.

### Eight-core wall ceilings matched to GeneRax

Aioi used the measured GeneRax eight-rank wall time as its search ceiling, 192.56 s for DNA and 916.09 s for protein. Its process wall time also includes verification and output. The table includes the last tree emitted when the ceiling was reached.

| Method | Physical cores | Wall min | Δ sequence | Δ joint, fixed DTL | Δ joint, GeneRax EVAL | Endpoint |
|---|---:|---:|---:|---:|---:|---|
| GeneRax DNA | 8 | 3.21 | -10.15 | +21.17 | +30.53 | completed |
| Aioi DNA, individual SPR | 8 | 3.21 | -7.58 | +22.27 | +22.22 | partial: max-wall-seconds |
| Aioi DNA, grouped SPR | 8 | 3.21 | +4.86 | +23.37 | +16.63 | partial: max-wall-seconds |
| GeneRax protein | 8 | 15.27 | +9.03 | +66.94 | +80.34 | completed |
| Aioi protein, individual SPR | 8 | — | — | — | — | running-at-snapshot |
| Aioi protein, grouped SPR | 8 | — | — | — | — | running-at-snapshot |

### Final binary on four cores

The principal Aioi timing rows used f56ff9e0. The subsequent cb02a718 build added a fused DTL residual check and extended the unrestricted SPR execution path for selected 1,000–2,000-tip inputs. The following four runs used that final binary, with a 990-second search ceiling. The inventory records the tree and executable hashes.

| Method | Physical cores | Wall min | Δ sequence | Δ joint, fixed DTL | Δ joint, GeneRax EVAL | Endpoint |
|---|---:|---:|---:|---:|---:|---|
| DNA, individual SPR | 4 | 12.18 | -3.76 | +30.33 | +31.48 | completed |
| DNA, grouped SPR | 4 | 10.25 | +3.85 | +21.53 | +20.43 | completed |
| AA, individual SPR | 4 | — | — | — | — | running-at-snapshot |
| AA, grouped SPR | 4 | — | — | — | — | running-at-snapshot |

At the matched 192.56-second DNA ceiling, the individual SPR tree scored 1.10 log units above GeneRax with common fixed DTL rates and 8.31 below with GeneRax-refitted rates. Grouped SPR increased the sequence-only gain and widened the EVAL deficit. The paired resource limits and separate stopping flags are available in the inventory.

## Diagnostic runs and stopping rules

The diagnostic runs enabled 15-second progress and phase timing. The budget was 3,000 search seconds. The corresponding ordinary invocations used 2,070 seconds at one or four cores and 1,200 seconds at eight cores. A successful practical stop requires the configured small gains on two full neighborhoods and a final branch/model check. A wall-limited result retains its incumbent. Neither kind of endpoint certifies a global optimum.

### GTR+R4

| Method | Physical cores | Wall min | Δ sequence | Δ joint, fixed DTL | Δ joint, GeneRax EVAL | Endpoint |
|---|---:|---:|---:|---:|---:|---|
| Aioi DTL, individual SPR | 1 | 19.12 | -3.76 | +30.33 | +31.48 | completed |
| Aioi DTL, grouped SPR | 1 | 13.75 | +3.85 | +21.53 | +20.43 | completed |
| Aioi DTL, individual SPR | 4 | 13.80 | -3.76 | +30.33 | +31.48 | completed |
| Aioi DTL, grouped SPR | 4 | 9.83 | +3.85 | +21.53 | +20.43 | completed |
| Aioi DTLX, individual SPR | 1 | 50.27 | -3.76 | +30.33 | +31.48 | partial: max-wall-seconds |
| Aioi DTLX, individual SPR | 4 | 41.11 | -3.70 | +30.39 | +31.54 | completed |

### LG+R4

| Method | Physical cores | Wall min | Δ sequence | Δ joint, fixed DTL | Δ joint, GeneRax EVAL | Endpoint |
|---|---:|---:|---:|---:|---:|---|
| Aioi DTL, individual SPR | 1 | 50.00 | +35.86 | +79.00 | +77.94 | partial: max-wall-seconds |
| Aioi DTL, grouped SPR | 1 | 29.31 | +36.19 | +94.25 | +86.32 | completed |
| Aioi DTL, individual SPR | 4 | 49.36 | +41.30 | +84.42 | +83.32 | completed |
| Aioi DTL, grouped SPR | 4 | 16.25 | +36.19 | +94.25 | +86.32 | completed |
| Aioi DTLX, individual SPR | 1 | 50.10 | +35.63 | +80.07 | +80.84 | partial: max-wall-seconds |
| Aioi DTLX, individual SPR | 4 | 50.10 | +40.23 | +83.37 | +82.31 | partial: max-wall-seconds |

## Comparison with the longer searches

The earlier ordinary Aioi DTL endpoints on this IQ-TREE start took 17.35 h for DNA and 95.11 h for protein. Their independent changes were +5.59 / +26.75 / +24.51 and +38.17 / +87.77 / +89.09, respectively, in the same column order. This includes historical timings from different executions and search policies. Under the same earlier staged stopping rule, the pushed GTR+R4 build took 175.54 min and the accelerated build took 56.30 min. The serialized trees, 3,240,636 topology proposals and common refit scores matched, with 8,502,390 and 8,502,391 counted evaluations. Phase timing on the four-core GTR+R4 practical search attributed 379 of 828 wall seconds to reconciliation evaluation, including 350 s for the DTL inside recurrence. Shared SPR scoring consumed 166 s. The phase timings are inclusive. The primary matched-work benchmark separately reproduced all six 250,000-evaluation traces, with median speedups of 4.18× for DNA and 6.76× for protein.

## Protein holdouts

Both protein holdouts began from randomized parsimony trees from IQ-TREE 3.1.4, seed 7. Their initial likelihoods and possible gains differ from the optimized OG0000042 starting point. OG0000041 has 505 copies, two represented species and 502 amino-acid columns. OG0000040 has 508 copies, 24 represented species and 790 columns. The following entries cover fixed time points and the GeneRax runs.

### OG0000041

| Method | Physical cores | Wall min | Δ sequence | Δ joint, fixed DTL | Δ joint, GeneRax EVAL | Endpoint |
|---|---:|---:|---:|---:|---:|---|
| GeneRax DTL | 1 | 160.01 | — | — | — | scheduler wall timeout |
| Aioi reference, 15 min | 1 | 15.00 | +958.72 | +958.73 | +958.72 | partial: max-wall-seconds |
| Aioi adaptive fit, 15 min | 1 | 15.01 | +1136.81 | +1136.82 | +1136.81 | partial: max-wall-seconds |
| Aioi shared pattern fit, 15 min | 1 | 15.00 | +1237.70 | +1237.71 | +1237.70 | partial: max-wall-seconds |
| Aioi reference, 60 min | 1 | 60.01 | +1181.28 | +1181.29 | +1181.28 | partial: max-wall-seconds |
| Aioi updated individual SPR, 60 min | 1 | 60.01 | +1722.10 | +1722.10 | +1722.10 | partial: max-wall-seconds |
| Aioi updated grouped SPR, 60 min | 1 | 60.01 | +2873.44 | +2873.45 | +2873.44 | partial: max-wall-seconds |

### OG0000040

| Method | Physical cores | Wall min | Δ sequence | Δ joint, fixed DTL | Δ joint, GeneRax EVAL | Endpoint |
|---|---:|---:|---:|---:|---:|---|
| GeneRax DTL | 1 | 97.99 | — | — | — | scheduler wall timeout |
| Aioi reference, 15 min | 1 | 15.01 | +1746.53 | +1826.05 | +1811.75 | partial: max-wall-seconds |
| Aioi adaptive fit, 15 min | 1 | 15.01 | +2816.09 | +2908.05 | +2897.49 | partial: max-wall-seconds |
| Aioi shared pattern fit, 15 min | 1 | 15.01 | +2776.47 | +2868.86 | +2857.78 | partial: max-wall-seconds |
| Aioi reference, 45 min | 1 | 45.01 | +2414.69 | +2511.21 | +2496.83 | partial: max-wall-seconds |
| Aioi adaptive fit, 45 min | 1 | 45.01 | +3166.24 | +3282.34 | +3278.61 | partial: max-wall-seconds |
| Aioi shared pattern fit, 45 min | 1 | 45.01 | +3188.65 | +3312.15 | +3312.71 | partial: max-wall-seconds |
| Aioi practical stop, individual SPR | 1 | 0.20 | — | — | — | failed, scheduler exit 152 |
| Aioi practical stop, grouped SPR | 1 | 0.25 | — | — | — | failed, scheduler exit 152 |
| Aioi individual SPR, 4 min, 10 GiB request | 1 | 4.01 | — | — | — | partial: max-wall-seconds (independent profile pending) |
| Aioi grouped SPR, 4 min, 10 GiB request | 1 | 4.01 | — | — | — | partial: max-wall-seconds (independent profile pending) |
| Guard prototype, 4 min, 10 GiB request | 1 | 4.01 | — | — | — | partial: max-wall-seconds (independent profile pending) |

## Matched search work at larger tree sizes

On the 10,000-copy simulation with 1,000 species, four-core Aioi DTL tested 500,000 evaluations on 768 nucleotides and 481,325 evaluations on 256 amino acids. Three matched pairs per alphabet gave 2.23× and 2.92× median speedups over the preceding implementation. Trees, traces, scores and parameters matched. These searches tested only 13 and 8 topology candidates, respectively. The real 10,000-species Kew check compared 19,996 fixed-branch NNI sequence scores on 1,416 nucleotides or 472 amino acids. Neither experiment measures full 10,000-tip search convergence. [10,000-tip clocks and work counts](free-rate-large-model-workers-20261202.json)

On the independent 1,149-copy Triphyophyllum protein OG0000005 (3,134 columns), two paired runs of the final binary used 124–128 s for 8,837 unrestricted SPR proposals, versus 222–238 s for its parent. Peak memory increased by approximately 101 MiB. These fits estimated model parameters and held branch lengths fixed. Each pair matched exactly on the output tree, scores, parameters, counted work and trace. [Paired output hashes and medium-tree controls](free-rate-midrange-spr-transfer-20261202.json)

## DTLX and quality controls

With phase timing enabled and a 3,000-second search ceiling, the four-core DNA DTLX fit reached its configured stopping rule in 41.11 min. Its fitted eta was 0.0104922. The common DTL re-evaluation gave −3.70 / +30.39 / +31.54. The one-core DNA and protein DTLX fits reached the 3,000-second ceiling. For protein, the four-core run also reached that ceiling, with fitted eta 0 and a common profile of +40.23 / +83.37 / +82.31. The tables distinguish native stopping from a retained partial tree, and the JSON records fitted eta and the native objective separately.

On the independent protein holdouts, the earlier 60-minute OG0000041 search improved the fixed-DTL joint score by 1,181.29, compared with 1,722.10 from individual SPR and 2,873.45 from grouped SPR. On OG0000040 the equivalent 45-minute comparison was 2,511.21 in the reference build, 3,282.34 with adaptive fitting, and 3,312.15 with shared patterns. These are equal-wall partial trees, measured from family-specific starting trees. GeneRax reached the scheduler limits of 160 and 98 minutes, respectively.

## Eight simultaneous SPR cuts on eight cores

The committed implementation allows up to four simultaneous cut scorers. A trial raised the maximum to eight while holding affinity at eight physical cores. The following measurements cover 250,000 evaluations on the same node and cores within each pair. All returned pairs reproduced the full proposal trace, tree, parameters and scores. Each arm used the same stopping rule. Peak RSS is for the entire process.

| Model | Pair | Four cut workers, s | Eight cut workers, s | Speedup | Four / eight peak MiB |
|---|---:|---:|---:|---:|---:|
| GTR+R4 | 1 | 79.35 | 79.00 | 1.00× | 859 / 896 |
| GTR+R4 | 2 | 77.99 | 79.29 | 0.98× | 859 / 896 |
| GTR+R4 | 3 | 79.04 | 78.06 | 1.01× | 858 / 896 |
| LG+R4 | 4 | 95.00 | 91.35 | 1.04× | 1263 / 1308 |
| LG+R4 | 5 | 92.73 | 90.29 | 1.03× | 1263 / 1307 |
| LG+R4 | 6 | 101.81 | 99.61 | 1.02× | 1263 / 1307 |

6 of 6 registered pairs returned by the snapshot. The eight-cut experiment used approximately 37 MiB more peak RSS on DNA and 45 MiB more on protein. On 250,000 matched evaluations the median paired ratios were 1.00× and 1.03×, respectively. Full DNA fits with eight simultaneous cuts took 13.18 min for individual moves and 9.20 min for grouped moves, compared with 12.11 and 8.81 min under the four-cut ceiling. The grouped protein search with eight simultaneous cuts finished in 16.17 min, compared with 16.81 min for the four-cut ceiling. Both yielded the same independently refitted scores. The higher worker cap remains experimental.

## Verification

For the final binary, the macOS reference suite passed 107/107, ASan/UBSan passed 83/83 and the Shirokane Linux native suite passed 79/79. All 112 inputs completed for each of the five pre-registered default methods. Their 560 final trees, scores and accuracy records matched the pushed baseline. The separate empirical runs above are one measurement per input, policy and core count. For DTLX the external fixed-DTL/GeneRax columns score the emitted topology using a common DTL model. The native DTLX objective and fitted eta are in the receipt.

[Full execution inventory and independent fixed-topology scores](free-rate-empirical-search-20261202.json) · [Matched-work 10,000-tip searches](free-rate-large-model-workers-20261202.json) · [Five-method default comparison](../five_method_comparison.md)
