# Cumulative DTLX checkpoint at 10,000 copies

The clean comparisons use Sim A's 10,000 gene copies from 1,000 species, fixed eta=.5 and 40 evaluations. Goal-start `aff12cd5` and checkpoint `21d30c91` both report Aioi 0.1.47-dev. The exact Git source and executable hashes are in the receipt. Both use matching GCC 13.2 Release flags and the same BEAGLE source and CPU kernels. The freshly built checkpoint passed 78/78 native tests. Each pair used the same eight pinned physical Shirokane cores and job-local XFS.

All eight runs reached the evaluation ceiling with application exit 6 and passed independent verification. Missing, failed and timed-out rows numbered zero. The fitted model, likelihood components, reconciliation state, tree, search trace and scientific work matched within each model. Each run used 40 topology evaluations, eight candidate refinements, zero accepted moves and one independent final verification. GNU time measures whole-process wall, process CPU and peak RSS.

| Model and condition | First arm | Wall s | Process CPU s | Peak RSS MiB | Estimated other selected-core activity |
| --- | --- | ---: | ---: | ---: | ---: |
| GTR+R4 clean, 134402426 | Baseline | 115.58 → 84.29 | 114.65 → 91.34 | 2291.83 → 2165.83 | 35.45% → 27.88% |
| GTR+R4 clean, 134402426 | Checkpoint | 114.24 → 84.09 | 113.40 → 91.16 | 2291.83 → 2165.83 | 35.73% → 30.98% |
| LG+R4 clean, 134402427 | Checkpoint | 116.48 → 86.42 | 115.40 → 93.44 | 3668.93 → 3542.93 | 36.94% → 43.74% |
| GTR+R4 profiled, 134402428 | Checkpoint | 118.98 → 87.02 | 118.28 → 94.80 | 2291.83 → 2165.83 | 1.12% → 2.32% |

Values run from baseline to checkpoint. The clean GTR pairs saved 26.39–27.07% whole wall and 19.61–20.33% process CPU. The clean LG pair saved 25.81% whole wall and 19.03% process CPU, with higher residual activity on the selected cores in the checkpoint window. All pairs saved about 126 MiB of peak RSS.

In the profiled GTR pair, the 842,746 structured solve calls took 45.919 → 35.365 seconds. The inside phase took 88.115 → 65.808 seconds, and final verification took 28.653 → 19.028 seconds. The number of recipient calls fell from 1,731,489 to 1,099,093 and paired recipient calls from 815,719 to 325,984. These inclusive timers describe overlapping parts of the same run.

The receipt includes the known inputs, model and CLI limits, executable hashes, physical-core placement, per-arm activity and verification. [Machine-readable receipt](cumulative-dtlx-10k-20261205.json.gz)
