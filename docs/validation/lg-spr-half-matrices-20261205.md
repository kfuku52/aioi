# Pooled half-edge transition matrices in large LG+R4 SPR

The AVX radius-four SPR scorer for large LG+R4 alignments keeps all full-edge matrices. It allocates original half-edge matrices for the current cut batch and retains those shared with the next batch. Zero-length edges use the same immutable identity matrix at both distances. Each suppressed parent's replacement edge retains its own matrices. Workers read the pool after it is prepared. Refilling after an exception starts with empty pool bookkeeping.

## Matched 10,000-tip searches

Simulation A has 10,000 gene copies mapped to 1,000 species, with 256 amino-acid sites and 256 patterns. Every LG+R4/DTL arm returned a verified partial at 705,000 evaluations and 134,604 topology proposals, with joint log likelihood −1,311,319.3918527097. Each pair used the same start, all-edge root search and a 900-second wall ceiling. Kew 4471 has 10,000 aligned sequences, 10,000 species labels and 472 amino-acid sites and patterns. Its sequence-only arms stopped at the requested end of the first topology round with 1,181,013 evaluations, 259,142 proposals and sequence log likelihood −579,729.6012271997. The evaluation and wall ceilings were 2,000,000 and 1,200 seconds. All crossover arms exited 6 at the specified search boundary.

Paired arms ran sequentially on the same eight physical cores with GCC 13.2 Release on Shirokane. The exploratory pool and final pool use the same slot policy for LG+R4. The final pool also narrows the model gate to LG and resets the pool after a failed fill. In the final simulation crossover, another job could share host bandwidth on disjoint CPU cores.

| Workload and pool | Host and first arm | Peak RSS MiB | Process wall s | Process CPU s | SPR midpoint s |
| --- | --- | ---: | ---: | ---: | ---: |
| Simulation A, exploratory | node-f21d6, baseline | 3161.28 → 2940.06 | 195.97 → 178.74 | 562.47 → 557.17 | 38.408 → 37.915 |
| Simulation A, exploratory | node-f0a71, pool | 3162.18 → 2940.05 | 180.65 → 191.80 | 566.93 → 559.05 | 38.975 → 37.521 |
| Simulation A, final | node-ec424, baseline | 3161.28 → 2942.14 | 201.40 → 187.76 | 565.36 → 558.00 | 38.951 → 37.274 |
| Simulation A, final | node-ec424, pool | 3160.70 → 2938.94 | 180.44 → 184.34 | 563.14 → 556.47 | 38.185 → 36.874 |
| Kew 4471, exploratory | node-a17f2, baseline | 4330.03 → 4107.56 | 521.73 → 506.28 | 850.80 → 833.00 | 38.658 → 36.544 |
| Kew 4471, exploratory | node-ec424, pool | 4328.46 → 4103.96 | 526.65 → 506.21 | 851.35 → 843.74 | 43.982 → 37.095 |

The table gives baseline → pool from GNU time and the embedded phase timer. Alignment, model parameters, scores, output trees with branch lengths, accepted-search traces and work counts matched within each pair. Simulation A had two variable dynamic DTL timing counters. The final simulation pool saved 219.14–221.76 MiB of peak RSS and 1.31–1.68 seconds in SPR midpoint scoring. The whole process ran 6.77% faster in baseline-first order and 2.16% slower in pool-first order. Kew's exploratory pool saved 222.47–224.49 MiB of peak RSS and both pairs ran 2.96–3.88% faster. The instrumentation-only Kew pair varied by 5.6% in whole wall for equal work. The peak RSS reduction reproduced across both workloads and execution orders.

## Allocation and validation

The instrumentation counted 19,998 eagerly constructed original half-edge matrices per workspace. Across 31 simulated batches and 10 Kew batches, the pooled design needed at most 2,176 and 1,920 slots after rounding to stable chunks. It omitted 217.57 and 220.69 MiB of half-edge matrix payload, before metadata and allocator effects. It rebuilt 9,022 and 15,885 matrices on the observed batch sequences. The highest sampled process RSS occurred inside SPR scoring.

A 4,096-tip deep-tree control scored 54 GTR+R4, LG+R4 and WAG+R4 moves. Baseline, final pool and injected-failure builds produced bitwise identical rows, including cancellation and retry. Sampled moves also matched independent pruning. The scoring modules and fixture completed without UBSan diagnostics. The macOS Release/reference build passed 111/111 CTests.

The same Release source completed 560 fresh JC fits in the standing comparison. All 560 scientific records matched the preceding Release run. The independent audit checked 560 output inventories and peak RSS records, 336 native search contracts and 1,120 RF values. All five methods ran 112 inputs with one worker and a shared 60-second wall ceiling. Consumed time and likelihood-evaluation counts varied. Missing, unavailable, failed, partial, timed-out and reused counts were zero. [Standing five-method table](../five_method_comparison.md)

## Reproduction

Build Release from `c672b9ee` and from the pool source with the same BEAGLE dependency. Use a Shirokane AVX-capable allocation, verify eight physical CPU IDs and alternate the arm order. Restore the alignment, rooted starting tree, species tree and mapping from the per-file hashes in the receipt and rerun the recorded argument arrays with those paths. Jobs 134389482 and 134389485 measured the no-op probes. Jobs 134389855 and 134389856 ran the exploratory pool crossovers. Job 134390000 ran the final Linux pool. The receipt includes both executable digests, archive digests, work limits, comparisons and the local standing-panel audit. [Machine-readable receipt](lg-spr-half-matrices-20261205.json.gz)

[Address-stable site-row memory experiment](lg-spr-address-stable-rows-20261206.md)
