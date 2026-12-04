# Directional DTLX root scoring at positive eta

For constant undated DTLX, the independent scorer can now evaluate positive
eta across all root candidates. Each directed inside value reads its two child
values and their children. For each internal child the scorer evaluates both
reverse rotations in the same order as an independent full-tree solve. The
ordered mixture feeds the existing likelihood, weight and seeded-support
reporting code. The earlier eta-zero public entry point stays available, and
the workspace allowance can still select per-root evaluation.

## Complete report comparisons

Triphyophyllum OG0000042 has 502 gene copies, 24 species and 1,503 nucleotide
sites. Both binaries used one worker, fixed JC and DTL rates 0.12/0.04/0.20,
eta=.5 and seed 21. Each row is one paired process measurement.

| Platform | Root diagnostics | Baseline wall s | Candidate wall s | Baseline peak MiB | Candidate peak MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| AMD EPYC 9654, GCC 13.2 Release | Conditional | 11.78 | 4.51 | 80.68 | 80.74 |
| AMD EPYC 9654, GCC 13.2 Release | Off | 10.56 | 3.29 | 80.57 | 80.54 |
| Apple M2 Max, final combined source | Conditional | 5.69 | 1.92 | 110.61 | 106.23 |
| Apple M2 Max, final combined source | Off | 4.98 | 1.35 | 104.39 | 106.34 |

The 1,001 log reconciliation values and both diagnostic and event-sampling
weights matched exactly. The loss and event reports agreed in both modes
with all 256 draws completed. The Linux conditional root phase fell from
7.398 to 0.044 seconds and the weights-only phase from 7.142 to 0.042 seconds.
Both modes reduced whole-process dense RHS solves from 3,009,006 to 19,512.

In seven measured pairs after warmup, a 32-tip complete Linux case with
default reporting and sampling had identical outputs. Median process wall
was 74.00 and 62.51 ms, with median root-phase wall of 12.92 and 1.48 ms.
Four asymmetric 32–100-tip cases reproduced all 452 scores, weights and
seeded reports at eta=.5 and eta=1. Further controls reproduced the results
under a MAD prior, 0.7 detection and scaled or memory-limited operation.
A concordant 33-tip fixture at zero duplication and transfer reproduced
the reports with 58 of its 63 roots infeasible.

## Large scoring and preflight check

Shirokane job `134386091` ran on an AMD EPYC 9654 with ordered AVX, AVX512
and the paired backward kernel available. At eta=.5 on registered 10,000-copy,
1,000-species simulation A, the candidate returned 19,997 finite scores and
weights summing to one. Root scoring took 143.20 seconds and the process
peaked at 691.26 MiB. The independent baseline completed only the three
prespecified roots at indices 0, 9,998 and 19,996. Their values all matched
exactly. The subset took 68.75 seconds with 295.55 MiB peak. These are
different workloads. The watchdog ceilings were 300 and 150 seconds
respectively, and both commands completed.

The final Mac source and its 552dfb9f baseline evaluated the same
10,000-copy starting tree at fixed eta=.5, JC and default draws with root
diagnostics off. The sampling preflight produced zero root-diagnostic calls
in both arms. Both support reports preserved
`Event decision expression ceiling exceeded`, and both processes exited 0.
Their wall times were 28.94 and 28.71 seconds. The direct all-root scorer
check above measures likelihoods and normalized weights.

## Regression checks and reproduction

Three timed Mac pairs on the eta-zero dense path gave identical 1,001-score
tables. Their medians were 5.15 and 4.86 seconds with overlapping individual
times. Three eta-zero optimized search pairs reproduced all 19,997 scores
with medians of 2.89 and 2.86 seconds. The existing two-argument public entry
point was present on both GCC builds. An object compiled with the baseline
header linked against the candidate and scored all 61 edges. The added X1
entry point rejected negative, above-one, infinite and NaN eta values. A
one-byte workspace allowance declined the directional table.

The final combined macOS Release build passed 111/111 CTests with benchmarks
and reference oracles enabled. Both Linux builds passed the event-decision
and DTLX-cache-failure checks. The fresh standing comparison used one worker
and a 60-second ceiling per fit. All 560 scientific records matched the
preceding panel. The independent audit verified 560 inventories, 560
command and peak RSS records, 336 native schema/budget/trace contracts and
1,120 RF values.

Use the [eta-zero run protocol](dtlx-eta-zero-roots-20261204.md) with
`--x-rate fixed:0.5`. The positive probe calls
`independent_x1_root_likelihoods` and uses full-tree `evaluate` for the three
baseline indices. Linux screening used baseline `7ff9e4a4` and the reviewed
patch. The final macOS comparisons used baseline `552dfb9f` with the
sampler preflight.

| Artifact | SHA-256 |
| --- | --- |
| GCC positive-eta proof executable | `84b45c5dbafe3cf60a9a1640c17f3277d9340d6fdfbb0eb5722d90b09fe3a3dd` |
| Shirokane proof archive | `8a04bb6c88c9a3856bc39287be3dd1f676f70951a8b4ee1cd3ff612240787223` |
| Final macOS executable | `f0d3c4717acc3dee3daf3a87f2db6f83a955c95aeec706edcbffd30fa35ef842` |
| Standing protocol | `6e6d8513b41c1e1c00500cc503e1af7ab972f6cdb12efc5c3909f3fa9bbc90f1` |
| Standing results | `e455ce8c02a564829a29581064ee76134b4c5beada63bae0ebdeaf0178b0fb98` |
