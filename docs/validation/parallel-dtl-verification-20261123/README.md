# Parallel final verification and rate diagnostics on 10,000 gene tips

Aioi can use up to four workers after the tree search in a constant-rate undated DTL fit. Each verification worker solves independent eight-column tiles with the same dense matrix and each right-hand side retains its own residual check. Rate diagnostics evaluate different parameter values concurrently and serialize results in their original order. The search and its CPU ceiling retain their existing behavior.

The following single-family runs used the registered asymmetric simulated family with 1,000 species, the supplied starting gene tree and all-edge root search. The Linux AArch64 guest had a four-CPU quota and a 6,500 MiB ceiling with swap disabled. GCC was 13.3.0. The default one-worker path in the new executable is the control. Each cell is one process on a shared Apple M2 Max host. [Input generator and hashes](../../../benchmarks/cpu_budget_r4/asymmetric_suite.json)

| Model | Evaluation ceiling | Elapsed seconds, 1 → 4 workers | Speedup | Whole-process CPU seconds, 1 → 4 | Peak RSS GiB, 1 → 4 |
|---|---:|---:|---:|---:|---:|
| GTR+R4 | 1 | 63.66 → 25.68 | 2.48× | 63.58 → 65.28 | 1.549 → 1.549 |
| LG+R4 | 1,000 | 66.14 → 28.66 | 2.31× | 66.07 → 68.02 | 2.084 → 2.084 |
| GTR+R4 | 554,103 | 210.07 → 164.59 | 1.28× | 209.94 → 213.98 | 1.621 → 1.621 |
| LG+R4 | 481,325 | 261.64 → 221.83 | 1.18× | 261.51 → 261.10 | 2.084 → 2.085 |

At 554,103 evaluations, final verification fell from 24.00 to 10.52 elapsed seconds and rate diagnostics from 52.81 to 19.90. At 481,325 evaluations the respective times were 26.68 → 12.01 and 34.06 → 9.91. Trees including branch lengths, substitution and rate estimates, scores, reconciliation differences, search work and numerical counters matched across all 15 fixed-work processes. This includes the previous committed build at GTR cap 1, two- and three-worker checks, a request for eight workers capped at four, and a serial Kew protein control.

Under actual search CPU ceilings, normal timing variability changed how far the single-worker search progressed. At 15 seconds the LG runs with one and four requested workers returned joint scores of −1,352,990.51 and −1,352,643.96 after 16,917 and 25,605 evaluations. Whole-process wall times were 75.56 and 37.11 seconds. At 120 seconds the corresponding GTR scores were −2,872,045.57 and −2,872,082.37 after 553,969 and 553,954 evaluations, with 197.52 and 151.39 seconds elapsed. All 19 Linux runs returned independently verified partial results at their evaluation or search CPU ceiling. There were zero missing, timed-out or failed Linux runs.

Use the asymmetric benchmark command with the stated evaluation ceiling, once with `--threads 1` and once with `--threads 4`, and request a timing sidecar. The JSON archive gives the argument vector, binary and input hashes, peak RSS, score components and exact returned-tree hash for each run. Additive worker phase times can overlap. The sidecar marks this with `exclusive_sum_includes_overlapping_workers`. The aggregate wall times in the table come from the parent process. [Benchmark commands](../../../benchmarks/cpu_budget_r4/README.md) · [Measurements and verification records](measurements.json.gz)

The current checkout passed all 97 reference-enabled CTests. The separate Release build passed all 83 CTests. Three selected Linux CTests, 24 macOS command-line checks and four ThreadSanitizer fits passed. The registered five-method comparison completed all 560 runs on 112 inputs, with matching scientific outputs and independent accuracy metrics. The 224 GeneRax executions were reused from November 22. The 336 Aioi executions ran on November 23. [Five-method comparison](../../five_method_comparison.md)
