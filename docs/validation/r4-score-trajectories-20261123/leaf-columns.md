# Reusing independent leaf solves for multicopy reconciliation

The independent final DTL check builds a linear-system right-hand side for each gene tip from its mapped species. Ten thousand tips in the two multicopy families represent 1,000 different species. The default large-multicopy DTL verifier solves one representative column per species with the dense reference solver. It retains the independently computed full vector of matrix products and checks its residual against the original right-hand side for **every** logical tip and every matrix row. Internal nodes still use the reference joins. The scalar tail of the original batched computation retains its original arithmetic. The optimized inference cache contributes no values to this verifier.

## Whole-process measurements

On a shared Apple M2 Max, all nine equal-work parent/candidate pairs returned identical trees, scores, models, counted search work and numerical diagnostics. All 26 runs, including the eight time-limited fits, returned independently verified partial results. No process failed or timed out. The table includes the two controls where the optimization did not apply. RF uses synthetic truth on A/B and the input tree on the empirical locus. Wall and RSS include inference, verification and diagnostics. A peak memory increase occurred in the long macOS LG fit.

| Data | Model | Work or search CPU limit | Workers | Dense solves, parent / new | Whole CPU s, parent / new | Wall s, parent / new | Peak GiB, parent / new | Joint or sequence score change | RF, parent / new |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B | GTR+R4 | 2 | 4 | 19,999 / 10,999 | 26.18 / 18.24 | 36.12 / 30.56 | 2.16 / 2.16 | +0.00 | 120 / 120 |
| B | LG+R4 | 1,000 | 1 | 19,999 / 10,999 | 29.80 / 21.94 | 74.87 / 55.67 | 3.52 / 3.24 | +0.00 | 120 / 120 |
| B | LG+R4 | 1,000 | 4 | 19,999 / 10,999 | 29.59 / 21.88 | 46.79 / 36.54 | 3.37 / 3.11 | +0.00 | 120 / 120 |
| B | GTR+R4 | 2 | 1 | 19,999 / 10,999 | 27.31 / 18.81 | 73.39 / 48.51 | 2.16 / 2.16 | +0.00 | 120 / 120 |
| Kew | LG+R4 | 300 | 1 | 0 / 0 | 4.70 / 4.64 | 10.90 / 10.82 | 2.77 / 2.77 | +0.00 | 0 / 0 |
| B | GTR+R4 | 135 (6 GiB) | 4 | 19,999 / 19,999 | 38.28 / 38.08 | 90.81 / 93.44 | 1.67 / 1.67 | +0.00 | 120 / 120 |
| B | GTR+R4 | 2 (reverse order) | 4 | 19,999 / 10,999 | 26.28 / 18.34 | 32.86 / 21.56 | 2.16 / 2.16 | +0.00 | 120 / 120 |
| A | GTR+R4 | 554,103 | 4 | 19,999 / 10,999 | 221.34 / 212.23 | 314.55 / 354.37 | 2.35 / 2.42 | +0.00 | 66 / 66 |
| A | LG+R4 | 481,325 | 4 | 19,999 / 10,999 | 144.56 / 137.73 | 239.32 / 254.73 | 2.76 / 3.61 | +0.00 | 66 / 66 |
| B | GTR+R4 | 15 CPU s | 4 | 19,999 / 10,999 | 40.15 / 32.12 | 64.22 / 48.94 | 2.14 / 2.16 | -14.65 | 120 / 120 |
| B | LG+R4 | 15 CPU s | 4 | 19,999 / 10,999 | 43.63 / 35.34 | 68.47 / 60.11 | 3.53 / 3.03 | +49.13 | 120 / 120 |
| B | LG+R4 | 120 CPU s | 4 | 19,999 / 10,999 | 152.19 / 144.38 | 352.32 / 290.96 | 3.63 / 2.25 | +0.00 | 66 / 66 |
| B | GTR+R4 | 120 CPU s | 4 | 19,999 / 10,999 | 147.77 / 140.56 | 344.24 / 353.11 | 1.67 / 1.58 | -0.90 | 66 / 66 |

In the two reversed four-worker B GTR fits at two evaluations, the new verifier reduced total process CPU by 30% both times. At longer fixed work on family A the reduction was 4.1% for GTR and 4.7% for LG. At 120 search CPU seconds on B the LG endpoints had identical objectives, and the new GTR endpoint was 0.90 log units lower. Both models recovered RF 66 with either executable. The search CPU cap excludes final verification, so eliminating redundant final checks reduces total resource use without expanding that cap.

Against historical 899a80c8 on B, the 120-second GTR and LG fits finished 34,625.00 and 10,751.64 joint units higher, reaching the historical terminal scores at 42.27 and 99.75 search CPU seconds. The historical fits used one worker and reached RF 120. Both current arms used four workers and reached RF 66. The comparison to the immediate parent in the table isolates the verifier change.

The independent component was also measured on the earlier parent tree under GCC 13 AArch64 Linux. At matched fixed work on family A with four workers, GTR used 227.5 versus 206.8 whole CPU seconds at 554,103 evaluations and LG used 269.9 versus 261.2 seconds at 481,325 evaluations. All fixed comparisons retained equivalent fitted states; limited-memory and single-copy controls kept the original path. The two host/compiler measurements use different parent source trees. The separate GNU replication of the integrated binary on family B is pending.

The component evidence contains 40 smaller macOS controls, 24 large macOS and 22 large GNU executions, four ThreadSanitizer checks, and two independent dense numerical comparisons. The integrated candidate passed all 107 reference-enabled tests. Its standard five-method comparison uses the exact candidate executable. GeneRax DL/DTL and aioi DL/DTL/DTLX succeeded on all 112 registered inputs per method. [Integrated runs and historical targets](leaf-columns-mac.json.gz) · [Numerical, thread and component comparisons](leaf-columns-component.json.gz) · [Exact experimental source change](leaf-columns.patch.gz)

## Checkout verification

The checkout Release executable passed all 97 tests with the mathematical reference tests enabled. Three new 10,000-tip CLI runs reproduced the previously measured executable exactly in tree with branch lengths, substitution model and Q, likelihoods, search work, independent reconciliation diagnostics and counters. All three returned a verified partial fit at the evaluation ceiling.

| Input | Model / reconciliation | Workers | Evaluation cap | Whole CPU s | Wall s | Peak GiB | Physical dense solves | RF |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| B | GTR+R4 / DTL | 4 | 2 | 19.03 | 45.41 | 2.16 | 10,999 | 120 |
| B | LG+R4 / DTL | 4 | 1,000 | 21.86 | 49.11 | 3.21 | 10,999 | 120 |
| Kew 4757 | LG+R4 / sequence only | 1 | 300 | 4.61 | 14.08 | 2.77 | 0 | 0 |

The common five-method comparison ran all 560 executions afresh at a 60-second wall ceiling per fit. All 112 inputs succeeded for each method. Tree digests, objectives, accuracy metrics, fitted parameters and counted evaluations matched the preceding suite across all rows. Tests ran on a shared Apple M2 Max under concurrent campaign load. The fixed-work parent comparisons above measure the cost of the verifier change. [Actual Release checks, smoke inputs and outputs, and five-method audit](leaf-checkout.json.gz)

## GNU/Linux replication on multicopy family B

Both binaries were built with GCC 13 on AArch64 and run serially in a four-CPU container with 6,500 MiB of memory. All 22 processes returned verified budget-limited results. At fixed work all nine pairs agreed on their scientific results. Each pair used one run per arm. Wall and process CPU give different measures of the benefit under four workers.

| Family | Model | Limit | Workers | CPU seconds, parent / new | Wall seconds, parent / new | Δ objective | RF, parent / new |
|---|---|---:|---:|---:|---:|---:|---:|
| B | GTR+R4 | 2 evaluations | 1 | 64.44 / 55.41 | 64.48 / 55.47 | +0.00 | 120 / 120 |
| B | GTR+R4 | 2 evaluations | 4 | 65.46 / 57.58 | 25.91 / 24.35 | +0.00 | 120 / 120 |
| B | LG+R4 | 1,000 evaluations | 4 | 69.25 / 60.22 | 29.47 / 26.91 | +0.00 | 120 / 120 |
| B | LG+R4 | 1,000 evaluations | 1 | 67.02 / 60.03 | 67.08 / 60.12 | +0.00 | 120 / 120 |
| B | GTR+R4 | 561,506 evaluations | 1 | 228.10 / 220.04 | 228.20 / 220.11 | +0.00 | 66 / 66 |
| B | GTR+R4 | 561,506 evaluations | 4 | 235.25 / 221.13 | 185.54 / 178.72 | +0.00 | 66 / 66 |
| B | LG+R4 | 481,325 evaluations | 4 | 638.65 / 629.82 | 590.73 / 588.49 | +0.00 | 66 / 66 |
| B | LG+R4 | 481,325 evaluations | 1 | 663.59 / 633.24 | 663.76 / 633.31 | +0.00 | 66 / 66 |
| Kew 4757 | LG+R4 | 1 evaluations | 4 | 4.42 / 4.73 | 4.46 / 4.82 | +0.00 | 0 / 0 |
| B | LG+R4 | 15 CPU s | 4 | 78.73 / 68.27 | 38.01 / 35.23 | -63.19 | 120 / 120 |
| B | GTR+R4 | 120 CPU s | 4 | 199.10 / 189.61 | 150.39 / 147.74 | +0.00 | 66 / 66 |

At the longer fixed-work limits, four-worker process CPU fell by 6.0% for GTR and 1.4% for LG. The single-copy control performed no dense reconciliation solves and took 0.30 more process CPU seconds. At the 15-CPU-second search limit for LG, the new endpoint was 63.19 joint log units lower with the same RF. At 120 CPU seconds for GTR, both reached the same objective. [Container settings, source hashes, tests, 22 runs and equal-score crossings](gnu-leaf-checkout.json.gz)

## Sharing identical internal reconciliation solves

After constructing each internal node's right-hand side for independent reconciliation verification, the study binary compared every byte within its current batch. It solved identical columns once and checked the original residual for each logical column. The comparator already shared verified leaf columns. On macOS arm64, at fixed work with four threads, 10,000-tip family A GTR+R4/DTL used 216.92 versus 214.18 whole CPU seconds at 554,103 evaluations. B LG+R4/DTL used 523.19 versus 499.18 at 481,325 evaluations. On B the latter reduced physical dense solves from 10,999 to 7,872. Both runs returned the same fitted state, tree, DTL score and sequence likelihood as their respective controls. These long comparisons have one observation per arm.

In two reversed-order short pairs on B with four threads, mean CPU went from 18.38 to 16.70 seconds for DNA at two evaluations and from 22.03 to 20.17 for protein at 1,000. The one-thread DNA comparison went from 17.40 to 18.29. The explicit 6 GiB and empirical sequence-only controls performed the same number of physical solves in both arms. All 20 completed fixed-budget runs agreed on tree and scores. Six additional runs used CPU ceilings, under which completed work can vary. Both 10,000-tip DTLX runs with a fixed positive X rate timed out at the 3,600-second wall limit. Across the 28 enrolled processes, all 26 returned endpoints passed independent native and IQ-TREE sequence rescoring and native final reconciliation verification. The executable passed 107/107 release tests. [All elapsed times, residual checks, control results, failures and five-method regression](internal-reconciliation-solves.json.gz)
