# Checking the structured DTL solve at 10,000 gene tips

On Linux AArch64 with GCC 13, the structured DTL solver now checks an interval bound for the residual of the returned double-precision solution. The interval encloses the result of the existing binary128 residual computation. When any equation overlaps the tolerance boundary, the solver checks the complete RHS in binary128. The elimination, return values, and tolerance are identical. The bounds occupy scratch slots that the elimination has finished using.

The fast path applies to species trees with at least 1,023 nodes under an optimized Release build, ordinary floating-point settings, and automatic memory management. Directed rounding, traps, flush-to-zero, explicit memory plans and other platforms use the existing verifier. The final fresh dense-LU verification of the fitted reconciliation score still runs separately.

## Inference measurements

These are paired single-worker process measurements against `fa77fc78` under Linux AArch64, GCC 13, two vCPUs and a 6,500 MiB no-swap ceiling. The asymmetric family has 10,000 gene tips across 1,000 species, with shared constant undated DTL parameters and all-edge root search. Kew 4471 measures the sequence-only path. Process CPU includes search, verification and diagnostics. Each cell contains one fresh pair. All 12 runs returned verified partial results at their evaluation limits. The model, substitution matrix, tree, scores, work, diagnostics and independent reconciliation check matched in all six pairs.

| Family and model | Evaluation limit | Process CPU s, previous → current | Wall s, previous → current | Peak GiB, previous → current | Structured solver s, previous → current |
|---|---:|---:|---:|---:|---:|
| Asymmetric GTR+R4 | 1 | 74.59 → 63.63 | 74.71 → 63.75 | 1.549 → 1.550 | 37.06 → 26.28 |
| Asymmetric GTR+R4 | 2 | 74.76 → 63.78 | 74.81 → 63.82 | 1.549 → 1.549 | 37.31 → 26.32 |
| Asymmetric GTR+R4 | 554,103 | 241.35 → 209.52 | 241.47 → 209.69 | 1.622 → 1.621 | 112.46 → 80.42 |
| Asymmetric LG+R4 | 1,000 | 78.27 → 66.53 | 78.32 → 66.60 | 2.084 → 2.084 | 37.55 → 26.33 |
| Asymmetric LG+R4 | 481,325 | 269.33 → 257.55 | 269.44 → 257.62 | 2.084 → 2.084 | 37.43 → 26.24 |
| Kew 4471 GTR+R4 | 180,000 | 42.48 → 42.93 | 42.59 → 43.07 | 2.599 → 2.599 | 0 → 0 |

The 1- and 2-evaluation ceilings both stopped at one evaluation. The two longer DTL fits saved 13.2% and 4.4% of total process CPU. These comparisons measure cost at fixed work. The independent GeneRax and IQ-TREE search stopping criteria are outside this experiment.

## Equal search CPU ceilings

Eight single-worker processes used the same asymmetric 10,000-tip family, initial tree and model in the AArch64 GCC 13 container. Each process returned a verified partial result at its search CPU limit. Each pair has one run per binary. The joint score includes the sequence and reconciliation log likelihoods. RF is the unrooted split distance from the simulated tree. Whole-process CPU includes the independent final verification and parameter diagnostics.

| Model | Search limit (s) | Evaluations, old → new | Joint score gain | RF, old → new | Whole CPU s, old → new |
|---|---:|---:|---:|---:|---:|
| GTR+R4 | 15 | 101,952 → 116,315 | +1,592.35 | 106 → 106 | 83.10 → 73.38 |
| GTR+R4 | 120 | 553,913 → 553,946 | +10,502.78 | 66 → 66 | 196.38 → 198.90 |
| LG+R4 | 15 | 22,622 → 26,292 | +158.59 | 106 → 106 | 84.85 → 74.82 |
| LG+R4 | 120 | 298,227 → 308,287 | +819.19 | 106 → 106 | 192.98 → 180.45 |

At the 120-second GTR ceiling, both runs accepted one SPR move. The new build reached the control's terminal joint score at the first recorded SPR update at 87.26 search CPU seconds. The control recorded this update at 99.61 seconds. At termination, the additional gain split into +24.05 in sequence log likelihood and +10,478.73 in reconciliation log likelihood. The limit is polled between operations, and actual search CPU was 124.77 seconds in the control and 120.08 in the new build. Whole-process CPU rose 2.52 seconds in this pair, and peak RSS rose from 1.560 to 1.621 GiB. The remaining three pairs accepted zero topology moves and all of their gains came from the sequence term. The experiment covers one synthetic family and provides no convergence estimate. [Commands, checksums, score components and recorded search updates](cpu-budgets.json)

## Numerical checks and reproduction

On 1,999-node systems taken from the asymmetric DTL fits, the median solver CPU for 832 right-hand sides fell from 0.460 to 0.309 seconds at the initial parameters and from 0.459 to 0.308 seconds at the refitted parameters. Each median uses three repetitions. Both implementations retained 416,184 bytes. All 36 replay processes matched the expected status and result bits, including signed inputs, tolerances around the measured acceptance boundary, directed rounding, explicit memory limits, and solver reuse after rejection.

Release CTest passed 83/83 on macOS. The three affected Linux Release CTests passed. An additional regression located adjacent failing and passing double-precision tolerances against the frozen solver and verified exact rollback and retry on 1,000-species trees. That regression passed on Linux AArch64 and macOS.

Use the registered asymmetric and Kew generators with the input hashes in the measurement file. The per-arm commands specify the evaluation caps, models, rooting and reconciliation modes. The recorded standing five-method comparison used the same candidate source and its macOS executable. [Input preparation](../../../benchmarks/cpu_budget_r4/README.md) · [Process measurements, numerical replays and five-method audit](measurements.json) · [Five-method comparison](../../five_method_comparison.md)
