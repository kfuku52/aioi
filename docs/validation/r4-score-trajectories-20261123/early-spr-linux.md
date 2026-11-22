# Isolating the early SPR from the FreeRate starting model

On independent multicopy family B, the first early SPR recovered RF 66 under both GTR+R4 and LG+R4 without an initial FreeRate grid. It corrected 150,732,300,632 quartets and lost zero out of 416,416,712,497,500. At 15 search CPU seconds its joint score was lower than both the GTR-start-only control (Q) and the combined early FreeRate screen and SPR. Accepting the rearrangement improved on its own current state. The terminal score at a common time limit also reflected the branch and model fitting each arm completed.

All 22 new processes used one worker and the same frozen GNU/Linux AArch64 binary under a 2-vCPU, 6,500-MiB limit. Each finished with an independently verified CPU-limited fit. There were no failures, wall timeouts or cgroup OOM kills in the new runs. The combined arm scores its 32-pattern model proposals on the full data before accepting a state. Kew RF measures distance from the supplied empirical topology. For B, RF measures distance from the simulated truth. The table gives the terminal objective of the move-only arm minus each comparator. Whole CPU includes final verification.

| Data | Model | Search CPU limit, s | Move-only RF | First SPR, CPU s | vs Q | vs screen + SPR | vs 899a80c8 | Whole CPU s |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| B | GTR+R4 | 15 | 66 | 11.52 | -2,065.13 | -37,051.92 | +128,326.62 | 73.01 |
| B | LG+R4 | 15 | 66 | 11.85 | -271.85 | -18,789.74 | -138.22 | 74.67 |
| B | LG+R4 | 120 | 66 | 11.53 | +617.43 | -3,950.42 | — | 179.57 |
| B | GTR+R4 | 120 | 66 | 11.11 | +166.25 | +932.60 | +28,645.45 | 196.61 |
| B repeat | LG+R4 | 15 | 66 | 12.01 | -228.89 | -18,777.59 | -155.64 | 75.43 |
| B repeat | GTR+R4 | 15 | 66 | 11.61 | -2,203.04 | -37,336.85 | +128,711.94 | 73.29 |
| B fresh pair | GTR+R4 | 15 | 66 | 10.90 | -1,952.15 | -36,762.47 | +128,616.07 | 72.51 |
| B fresh pair | LG+R4 | 15 | 66 | 11.81 | -417.23 | -18,786.49 | -134.97 | 74.57 |
| Kew TL17 | LG+R4 | 15 | 0 | — | +0.00 | -388.44 | -3.06 | 17.15 |
| Kew 4757 | GTR+R4 | 15 | 4 | 1.57 | +28.99 | -2,454.05 | +29,101.32 | 15.55 |
| Kew TL17 | LG+R4 | 120 | 0 | — | +60.12 | -424.49 | +168.29 | 122.34 |
| Kew 4757 | GTR+R4 | 120 | 4 | 1.85 | +9.84 | +93.60 | +32,230.15 | 120.84 |
| B, true start | GTR+R4 | 15 | 0 | — | -2,428.52 | — | — | 77.80 |
| B, true start | LG+R4 | 15 | 0 | — | -1,090.93 | — | — | 76.30 |

At 120 seconds on B the move alone gained 932.60 joint units against the combined arm under GTR+R4 and lost 3,950.42 under LG+R4. The historical 120-second LG comparison on B is unavailable because Linux killed its process. Both true-start controls retained the correct topology under both schedules. Attempting the extra proposal still cost search time and reduced the 15-second terminal scores relative to fresh Q by 2,428.52 (GTR) and 1,090.93 (LG). At 120 seconds on Kew, the move-only result gained 93.60 sequence log units against the combined schedule on locus 4757, and lost 424.49 on TL17.

The fresh short Q/move-only pairs and fresh empirical move-only/combined pairs used the same container as each other. Other references reuse verified executions of the same binary, settings and exact inputs on that host, apart from the deliberately historical 899a80c8 binary. Each referenced date, execution key and output hash is in the archive. Matches to a historical score use the first recorded search checkpoint. [All 22 new runs, references, peak memory, elapsed wall time and verified quartet changes](early-spr-linux.json.gz)
