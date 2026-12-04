# Pack site repeats in LG cherry partials

The native shared-root workspace can omit dense conditional likelihood rows for initial LG cherries with at most one exact site class per four patterns. The optimization requires four effective FreeRate slots, 128–512 patterns, at least 4,096 taxa and the bounded native observation path under the ordinary memory policy. It stores one row per exact ordered pair of leaf masks. Per-pattern scales keep their original layout. A bounded dense bank expands rows for the existing kernels and pins them while parallel descriptors can read them. An edited node can take a private dense row if it loses its eligible shape. Protein-specific state shares the existing workspace pointer, leaving the ordinary dense row loop on its own compile-time path.

## Matched work on eight Shirokane cores

Kew 4471 is an empirical 10,000-sequence protein alignment with 472 patterns. Both LG+R4 pairs completed the first topology round at exactly 1,181,013 sequence evaluations. The simulation control uses 10,000 gene copies, 1,000 species and 768 DNA patterns. The GTR+R4/DTL arms reached 1,050,000 evaluations. All runs exited at their specified search boundaries. Kew scores, tree, accepted trace, model and counters matched exactly. GTR scientific records and byte-level tree and trace checks matched. Opportunistic DTL solve telemetry differed within repeats of each GTR binary.

| Workload, baseline and job | First arm | Process wall s | Process CPU s | GNU peak RSS MiB |
| --- | --- | ---: | ---: | ---: |
| Kew LG+R4, `fb37e5fa`, 134393178 | Baseline | 527.27 → 529.99 | 827.52 → 830.33 | 4108.46 → 3317.04 |
| Kew LG+R4, `bd47a706`, 134394165 | Candidate | 508.79 → 515.99 | 819.76 → 820.67 | 4107.16 → 3317.10 |
| Simulation A GTR+R4/DTL, `bd47a706`, 134394164 pair 1 | Baseline | 137.33 → 124.42 | 450.39 → 452.88 | 1913.46 → 1915.31 |
| Simulation A GTR+R4/DTL, `bd47a706`, 134394164 pair 2 | Candidate | 125.66 → 131.75 | 448.76 → 453.20 | 2038.54 → 1930.69 |

Values run from baseline to candidate. Kew peak RSS fell by 790–791 MiB (19.2%) in both pairs. At final verification entry, RSS fell from 3,546.20 to 2,731.93 MiB and from 3,522.09 to 2,731.46 MiB. Completion RSS was within 0.36 MiB in each pair. Kew whole wall rose 0.52% and 1.42%, with CPU increases of 0.34% and 0.11%. The original mixed-state layout had a larger consistent GTR wall increase. The selected layout isolated the packed row loop and left GTR elapsed effects mixed by arm order. The unchanged GTR baseline repeats also showed 125 MiB of peak RSS variation in the final SPR phase.

## Exactness controls

Both composed GCC 13.2 Release builds passed 78/78 native CTests. The x86 workspace retained the same size and checked member offsets. Direct profile probes sampled eligible packed cherries and dense internal edges on both empirical and simulated data. They matched all profile fields and each coefficient against independently calculated ordered dense dot products for parsed LG+R4 and LG+R3+I, as well as likelihood and derivatives at five branch lengths. Native controls covered explicit memory, a forced pthread refusal, zero-rate terms, model changes to and from WAG, ambiguous masks, topology and label edits, branch rollback and workspace recreation.

The source on top of `567241de` reproduced the tested sequence translation unit byte for byte. Both latest native x86 Release builds passed 78/78 CTests and the direct Kew and simulation gates. Five focused GCC UBSan and `_GLIBCXX_ASSERTIONS` probes matched Release outputs without sanitizer diagnostics. The instrumented `likelihood.cpp` and harnesses recorded 21,347 packed writes and 453 bank-pinned branch dispatches in the model and parallel fixture. The GTR control registered zero packed operations.

The latest short GTR+R4/DTL checks used the same first full model-fit boundary at 296,143 evaluations. Both orders matched trees, traces, model, scores and all counters. Candidate-first job 134395499 measured 72.45 → 85.78 seconds wall and 318.20 → 319.24 seconds CPU. Baseline-first job 134395838 measured 85.73 → 71.22 seconds wall and 318.10 → 318.12 seconds CPU. Selected-core active time in the second job fell from 458.16 to 363.94 CPU-seconds over the two command windows. First and second arm elapsed times clustered by execution order. These guards support scientific parity and describe the observed timing variability.

The integrated macOS Release/reference build passed 111/111 CTests. The 560 fresh standing fits reproduced the scientific records of the preceding build, with 1,120 independently audited RF values. This standing JC suite covers smaller-alignment regressions. The native x86 runs supply the large LG and GTR evidence.

## Reproduction

Build each baseline and candidate with the recorded compiler and BEAGLE settings. Use the frozen alignment and tree inputs, exact command arguments and physical-core placement in the receipt. The full Kew timings use distinct baseline source snapshots and the same patched sequence implementation across the composed and integrated controls. [Machine-readable receipt](lg-packed-cherries-20261205.json.gz)
