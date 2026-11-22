# Recorded time to a verified baseline score at 10,000 tips

The standard R4 CPU-budget runner now identifies the earliest recorded primary-search state reaching the baseline's terminal objective and the first accepted NNI or SPR. Each uses the CPU timestamp of the committed state. Elapsed wall time is recorded when the logger writes the snapshot.

The replay below covers both released-source builds in the first six 15-second groups and the first 120-second group of the Linux AArch64 panel, in registered execution order. The baseline is `899a80c8` and the comparison build is `7970c0b3`. The shared guest had two vCPUs, a 6,500 MiB no-swap ceiling, and GCC 13. Each process used one worker, the supplied gene tree, and the same inputs and arguments as its partner. The asymmetric multicopy family has 1,000 species and uses joint undated DTL with all-edge root search. Kew loci 4471, 4691 (TL17) and 4757 each have 10,000 distinct species and use a fixed root and the sequence likelihood. Each cell represents one pair.

| Family | Model | Search CPU limit (s) | Terminal objective difference vs baseline | First recorded CPU s reaching baseline | First accepted NNI/SPR CPU s |
|---|---|---:|---:|---:|---:|
| Kew TL17 | LG+R4 | 15 | +1.43 | 15.00 | — |
| Asymmetric | GTR+R4 | 15 | +2,461.30 | 14.13 | — |
| Kew 4757 | GTR+R4 | 15 | +13.11 | 15.00 | — |
| Kew 4757 | LG+R4 | 15 | +0.28 | 15.00 | — |
| Asymmetric | LG+R4 | 15 | +186.62 | 14.07 | — |
| Kew 4471 | GTR+R4 | 15 | −5.83 | — | — |
| Asymmetric | GTR+R4 | 120 | −98,148.65 | — | 85.52 |

A dash indicates no such recorded event. Periodic checkpoints first captured the two crossings near 14 seconds. The complete replay covered 421 primary-search snapshots from 14 processes. All 14 returned verified partial results at their CPU ceilings. There were zero missing, failed or timed-out processes.

At 120 seconds, the SPR reduced the unrooted RF distance to the simulated tree from 106 to 66. Compared with the baseline, the reconciliation term improved by 10,486.86 log units and the sequence term fell by 108,635.51. Whole-process CPU was 187.29 seconds for the baseline and 196.52 for the comparison build. Peak RSS was 5.139 and 1.622 GiB, respectively. Branch, model and topology changes accumulated between the two revisions. This comparison measures their combined effect on the returned state.

[Per-run inputs, commands, scores, tree hashes, times and progress evidence](release-pairs.json) · [Benchmark and reproduction options](../../../benchmarks/cpu_budget_r4/README.md)
