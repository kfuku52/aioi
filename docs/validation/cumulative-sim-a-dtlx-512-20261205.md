# Positive-eta DTLX through 512 NNI evaluations

Simulation A contains 10,000 simulated gene copies from 1,000 species, 768 DNA columns and 768 distinct patterns. Both processes used GTR+R4, supplied sequence and reconciliation parameters, fixed eta of 0.5, a fixed root, and NNI with branch optimization off. The 512-evaluation limit extends the earlier 40-evaluation check with the same fixture and fixed model. Profiling was enabled in both arms, with a common 3,000-second application wall ceiling and 3,150-second external limit. [Earlier matched Simulation A measurements](cumulative-sim-a-joint-20261205.md)

Native job 134416487 compared goal-start `aff12cd5` with checkpoint `d314adb9`, both Aioi 0.1.47-dev. GCC 13.2 Release builds passed 78 native CTests per arm. The processes loaded the same pinned BEAGLE libraries. The pair used the same eight physical cores on one Intel Xeon 6966P-C socket with local XFS, goal start first. Both arms passed the registered start and measured-activity checks.

| Metric | Goal start | Checkpoint |
| --- | ---: | ---: |
| Whole process wall (s) | 1249.17 | 908.93 |
| Process CPU (s) | 1241.05 | 916.71 |
| GNU peak RSS (MiB) | 2294.83 | 2167.33 |
| Other selected-core activity | 1.59% | 4.35% |
| Search wall (s) | 1222.61 | 894.64 |
| Structured solver calls | 11,861,143 | 11,861,143 |
| Structured solver time (s) | 645.66 | 477.40 |
| Exclusive recipient aggregation (s) | 422.11 | 264.66 |
| Independent final verification wall (s) | 25.66 | 13.40 |

Wall fell 27.24%, CPU fell 26.13% and peak RSS fell 127.50 MiB. The reported phase times describe parts of the same run. The solver and recipient work remained predominantly serial in this configuration. The checkpoint reported four effective workers including the parallel independent verifier. Recipient calls fell from 23,061,577 to 13,843,108.

Both arms reached exactly 512 candidate evaluations and accepted the same single NNI. Each returned application exit 6 at the evaluation cap. The reported model, Q, reconciliation state, tree, search trace and likelihood components were identical. The independently verified objective was −2,787,683.5912901093 in both arms. The incumbent-to-fresh difference was +4.66 × 10⁻¹⁰. This single pair measures a longer bounded prefix of the fixed-parameter search. Both arms produced verified budget-limited outputs. Missing, failed and timed-out counts were zero.

The receipt preserves the exact runtime and input hashes, commands, cores, output inventories, fresh checks, profiling and terminal scheduler records. [Machine-readable receipt](cumulative-sim-a-dtlx-512-20261205.json.gz)
