# Cumulative performance on two additional 10,000-species Kew loci

The registered Kew Tree of Life release 4.0 suites select 10,000 eligible species per locus using the deposited sequence and tree inventory. This checkpoint uses the full derived DNA alignment of locus 4757 (LOC_Os05g06330, 585 columns and 584 distinct patterns) and the full translated protein alignment of locus 4691 (TL17, 184 columns and patterns). The preparation reproduced every registered input checksum. [Locus 4757 suite](../../benchmarks/cpu_budget_r4/kew_4757_suite.json) · [TL17 suite](../../benchmarks/cpu_budget_r4/kew_4691_suite.json)

The common native build 134414486 built goal-start `aff12cd5` and checkpoint `ce36dc15` with GCC 13.2 Release and one common BEAGLE runtime. Both Aioi 0.1.47-dev binaries passed 78/78 native CTests. The trials use eight physical cores, the published induced starting tree, a fixed root and sequence-only R4 inference with adaptive radius-four SPR. Each pair ran on one pinned Intel socket with matching arguments and timing instrumentation. The DNA pair ran the goal-start build first. The TL17 protein pair ran the checkpoint first.

| Locus, model and job | Matched evaluations | Process wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| 4757 GTR+R4, 134414487 | 1,169,811 | 229.36 → 118.90 | 342.40 → 350.30 | 1311.21 → 1235.52 | 3.08% → 4.59% |
| 4691 LG+R4, 134414488 | 1,025,241 | 300.23 → 256.47 | 539.87 → 419.50 | 2360.60 → 1844.06 | 22.74% → 18.46% |

Arrows read from the goal-start build to the checkpoint. Both pairs met the host-activity gates. On 4757, wall fell 48.16% and peak RSS fell 5.77%, while process CPU rose 2.31%. On TL17, wall fell 14.58%, process CPU fell 22.30% and peak RSS fell 21.88%.

All four runs completed exactly one topology round and independent final verification, then returned exit 6 at the requested round limit. The fitted model and Q, sequence likelihood, tree with branch lengths, accepted move and raw search trace matched in each pair. The DNA pair scored 258,207 topology candidates, applied 54,016 branch updates and independently verified log likelihood −753,010.6432441551. Its 54,023 branch coordinate verifications took 139.76 → 33.87 seconds. The protein pair scored 260,086 topology candidates, applied 39,731 branch updates and independently verified −201,242.08524295109. Its 39,733 coordinate verifications took 58.56 → 42.20 seconds and model fitting took 48.94 → 33.81 seconds.

The receipt records the separately enrolled input and model pairs, the source and executable digests, the same-host affinities, all four output inventories and end-of-search proof. [Machine-readable receipt](cumulative-kew-heldout-loci-20261205.json.gz)
