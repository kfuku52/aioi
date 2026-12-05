# Cumulative joint inference on Simulation A

The 10,000 gene copies from 1,000 species have 768 DNA columns and 768 distinct patterns. Both arms used the registered alignment, gene tree, species tree and mapping. DTL used the registered GTR+R4 adaptive SPR search. DTLX used GTR+R4, supplied sequence and reconciliation parameters, fixed eta of 0.5 and a fixed root. [Earlier Simulation A checkpoint](cumulative-10k-checkpoint-20261205.md) · [Earlier fixed-eta comparisons](cumulative-dtlx-10k-20261205.md)

Each row compares the goal-start source `aff12cd5` with checkpoint `c3ce6d8d`. Both are Aioi 0.1.47-dev builds. Each pair used eight pinned physical cores on one Intel socket, job-local XFS and GCC 13.2 Release. Both builds passed 78 native CTests in each allocation. The BEAGLE CPU plugin's code and data sections matched within each pair. Whole ELF hashes differed and the receipt preserves the differing sections and actual library hashes.

| Model and native job | Order | Evaluations per arm | Whole wall s | Process CPU s | GNU peak RSS MiB | Residual selected-core activity |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| DTL GTR+R4, 134416007 | Goal start first | 1,050,000 | 119.25 → 112.28 | 449.04 → 436.75 | 1992.45 → 1871.60 | 0.53% → 0.74% |
| DTLX GTR+R4, 134416009 | Checkpoint first | 40 | 113.72 → 77.53 | 113.18 → 89.17 | 2291.82 → 2165.83 | 3.43% → 0.10% |

Metrics read from the goal start to the checkpoint. Both single pairs passed the registered host-activity checks. All four arms completed at the corresponding evaluation limit with application exit 6. There were no missing, failed or timed-out arms. These measurements describe matched work at the registered caps. The DTLX comparison covers 40 candidate scores with the supplied states and fixed root.

Within each pair, the fitted model, Q, reconciliation state, final scores, tree and search trace matched exactly. The independent objectives were −2,742,130.613821473 for DTL and −2,787,704.578075189 for DTLX. DTL evaluated 279,469 topology candidates and 158,443 root candidates, made 40,034 branch updates, and accepted two SPRs per arm. DTLX evaluated 40 topology candidates with zero accepted moves, root candidates or branch updates. The measured DTLX verifier used 25.22 → 25.17 seconds of CPU and 25.37 → 13.26 seconds of wall. The single pair leaves the cause of that verifier wall change open.

The receipt records exact input, runtime and output hashes, the registered commands, all four application exits, the terminal scheduler records and the independent verification results. [Machine-readable receipt](cumulative-sim-a-joint-20261205.json.gz)
