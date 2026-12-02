# Remaining time in repeated NNI scans

Aioi can estimate the remaining time in a cached NNI pass from the measured cost of the same candidate positions in the preceding complete pass. On four archived 10,000-copy searches, the median second-pass error fell from 43–45 minutes to 2–13 seconds. The reference is the end of the NNI pass. Each search had its own timing history. [Measurements and input hashes](nni-progress-eta-20261203.json.gz)

| Model | Model-fit workers | Scored estimates | Historical shape used | Median error, rolling → candidate, s | End-time interval, s |
| --- | --- | --- | --- | --- | --- |
| GTR+R4 | 4 | 138 | 136 | 2,572.7 → 13.0 | 3.9 |
| GTR+R4 | 8 | 139 | 137 | 2,562.3 → 12.1 | 21.5 |
| LG+R4 | 4 | 137 | 135 | 2,656.6 → 1.5 | 53.8 |
| LG+R4 | 8 | 141 | 139 | 2,693.9 → 7.9 | 52.8 |

The DNA and protein alignments contained 768 nucleotides and 256 amino acids. The jobs ran on eight physical cores with 60-second progress records. Only past observations entered each forecast. The historical log brackets the true scan end between the last NNI record and the subsequent accepted move. Error is the distance from that interval. Four first passes supplied the history and four second passes supplied the 555 comparisons. The third passes reached their five-hour search ceilings. [10,000-copy search design](large-freerate-workers-20261202.md)

Aioi samples elapsed time at 128 positions only for streamed NNI with batched sequence likelihoods. Matching search identity and candidate count, a completed pass and a measurable departure from constant throughput are required. The earlier shape must also improve predictions of work already completed in the current pass. A four-block window updates the speed scale. An unobserved change in the final candidates can still produce an optimistic estimate. [Progress fields and scope](../inference_progress.md)

Four additional reversed-order repetitions of the same five-hour design and four product and cache runs were registered for timestamp replay before any of their final archives arrived. 4 of eight archives had complete progress records. These are separate processes on simulation A.

| Allocation | Model | Implementation | Round | Predictions | Historical shape selected | Median error, rolling → candidate, s |
| --- | --- | --- | --- | --- | --- | --- |
| longsearch 1 | GTR+R4 | bandv | 2 | 137 | 135 | 2,785.26 → 3.08 |
| longsearch 2 | GTR+R4 | fused | 2 | 140 | 139 | 2,786.41 → 14.16 |
| longsearch 3 | LG+R4 | bandv | 2 | 137 | 136 | 2,687.45 → 3.09 |
| longsearch 4 | LG+R4 | fused | 2 | 136 | 134 | 2,469.02 → 34.32 |

The independent 10,000-species Kew 4471 alignment contained the first nucleotide of each of 472 codons. A single two-thread GTR+R4 process supplied simultaneous rolling and candidate forecasts and synchronous pass-end times. 780 of 811 periodic observations had estimates from both methods. The historical shape was selected 0 times and 0 observations differed in whether an estimate was available. Median absolute errors for the three complete scans were 9.26 → 9.26 s, 7.67 → 7.67 s, 6.94 → 6.94 s.

A separate 5,032-copy simulation across 500 species supplied another prospective test. In the intermediate `cff809b7` build, the third full scan used the historical shape for 89 observations and its median error changed from 2.16 to 1.62 seconds. The original, candidate and diagnostic executables returned identical scientific outputs. The integrated estimator reproduced every prediction in the timestamp replay of both source revisions.

## Resource use and interruption

On Apple arm64 the enabled session implementation grew from 944 to 3,104 bytes, including one fixed-size 2,128-byte history. Each work scope grew from 160 to 176 bytes. Three runs of five million scopes per build with logging disabled recorded zero ordinary C++ heap allocations.

The following complete pairs used the same 10,000-species Kew input, two threads and a ceiling of three NNI rounds. Each process returned the same tree with branch lengths, likelihood and ordered search trace. The macOS host was shared. CPU time is user plus system and peak resident memory is the process high-water mark from `wait4`. Rows show original → candidate.

| Pair | 30 s progress logging | Order | CPU, s | Wall, s | Peak RSS, MiB |
| --- | --- | --- | --- | --- | --- |
| 1 | off | original first | 250.16 → 257.42 | 970.88 → 934.50 | 1,507.33 → 1,506.06 |
| 1 | on | candidate first | 257.35 → 262.99 | 1,037.73 → 1,110.95 | 1,519.36 → 1,507.31 |
| 2 | off | candidate first | 243.68 → 247.83 | 836.26 → 800.61 | 1,516.84 → 1,541.05 |
| 2 | on | original first | 261.40 → 257.70 | 1,159.68 → 879.22 | 1,493.39 → 1,498.38 |

With progress logging disabled, candidate CPU time changed by +2.9%, +1.7% and peak RSS changed by -1.3 MiB, +24.2 MiB. With progress logging enabled, candidate CPU time changed by +2.2%, -1.4% and peak RSS changed by -12.0 MiB, +5.0 MiB. Each change compares the candidate with the original in one of the two blocks on a shared host. The wall values reflect substantial scheduler variation during these fixed-work runs.

A controlled replay that slowed only the unseen final candidates increased mean absolute error from 290.40 to 411.46 seconds. On flat and reversed cost profiles the candidate selected the rolling forecast throughout. In a separate 13,248,000-checkpoint arithmetic measurement, the median incremental process CPU time was 1.68 ns per checkpoint across five paired repetitions. The cost excludes the writer and operating-system counters.

The resource inventory contains 8 of 8 registered processes. The cancellation inventory contains 8 of 8 registered comparisons. Both builds preserved complete JSON lines when interrupted during NNI and exited on SIGINT. With logging on or off, both builds returned identical partial trees and traces at the evaluation ceiling. The standing five-method suite reproduced all 560 scientific rows and passed 1,120 independent RF checks. The integrated release source is based on `fa335d7b`. Its exact input trees, per-file patch hashes, executable hashes, test results and forecast series are retained in the [machine-readable record](nni-progress-eta-20261203.json.gz).
## Integrated release build

The same six changed source and documentation files were incorporated after streamed conditional-root output. The combined binary passed 110/110 release and reference tests and 86/86 sanitizer tests on macOS, plus 77/77 native GCC 13.2 tests on Shirokane. Its 336 fresh Aioi fits and 224 verified GeneRax executions completed the 560-row suite. Every scientific row matched the preceding streamed-output build, including the tree, objective, accuracy, η and status. The combined source and executable hashes and all three test inventories appear in the measurement record.
