# Cumulative 10,000-tip checkpoint

This fixed-work checkpoint compares the optimization cycle's starting source `aff12cd5` with `8207db0d`. Both executables identify as Aioi 0.1.47-dev and were built from checked source archives using GCC 13.2 Release and BEAGLE 4.1.0. Each executable passed 78/78 native CTests. The exact source commits, executable digests, inputs, argument arrays and eight-physical-core placement appear in the receipt.

All 12 runs passed independent verification and returned results at their registered search limits with application exit 6. All scheduler wrappers completed successfully. Missing, failed and timed-out runs numbered zero. Within each workload the models, scores, returned trees with branch lengths and native search traces matched across both builds.

| Workload and limit | Arm order | Wall s | Process CPU s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: |
| Sim A GTR+R4/DTL, 1,050,000 evaluations | Baseline first | 129.31 → 149.26 | 450.00 → 448.41 | 1976.19 → 1889.84 |
| Sim A GTR+R4/DTL, 1,050,000 evaluations | Checkpoint first | 153.68 → 126.70 | 449.47 → 450.26 | 1972.12 → 1888.99 |
| Kew sequence-only LG+R4, 1,181,013 evaluations and one round | Baseline first | 527.08 → 517.59 | 984.75 → 852.50 | 4327.75 → 3317.21 |
| Kew sequence-only LG+R4, 1,181,013 evaluations and one round | Checkpoint first | 519.07 → 501.98 | 977.94 → 847.24 | 4328.12 → 3317.44 |
| Sim A GTR+R4/DTLX, fixed eta .5 and 40 evaluations | Checkpoint first, clean | 114.02 → 93.74 | 113.20 → 100.67 | 2291.83 → 2165.83 |
| Sim A GTR+R4/DTLX, fixed eta .5 and 40 evaluations | Baseline first, profiled | 115.07 → 95.16 | 114.37 → 102.52 | 2291.83 → 2165.83 |

Values run from baseline to checkpoint. Sim A has 10,000 gene copies mapped to 1,000 species and 768 DNA patterns. Empirical Kew 4471 has 10,000 protein sequences and 472 patterns. Each pair ran on one fixed set of eight physical Shirokane cores. GNU time supplies process elapsed, aggregate CPU and peak RSS. The receipt retains estimates of background activity on the selected cores.

The GTR+R4/DTL elapsed change reversed across orders as background activity varied, while process CPU stayed within 0.36% and peak RSS fell by 83–86 MiB. Related DTL recipient and solve telemetry varied across repeats. Kew's paired elapsed fell 1.80–3.29%, process CPU 13.36–13.43% and peak RSS 23.35% in both pairs. Both runs reached the same reported sequence objective, −579,729.6012271997, with identical work and profiling counters. The fixed-eta DTLX wall fell 17.30–17.79%, process CPU 10.36–11.07% and peak RSS 5.50%. Its profiled pair used fewer recipient calls and the same 845,399 linear solves.

The artifacts record the fixed search boundaries, pairs, raw-output inventory hashes and verifier results. [Machine-readable receipt](cumulative-10k-checkpoint-20261205.json.gz)
