# Two GTR fixed-fit bands at odd compressed widths

The existing x86 fixed-branch GTR+R4 fit uses two private BEAGLE site bands at odd compressed widths 513–767 when exactly eight workers are requested and the compact-tip payload passes the existing admission threshold. The threshold now weights a compact tip by the actual width of its eligible half. The bands split at the floor half-width and retain the original site order for the weighted likelihood reduction. The four-band path retains its established even-width eligibility and capacity tests.

The fixtures are column slices of registered 10,000-tip inputs with their original gene trees. Simulation A retains 513 physical columns and 513 patterns. Kew 4757 retains 584 physical columns and 583 patterns, preserving the duplicate-column weight. The two spans are 256/257 and 291/292 patterns. Native GCC 13.2 Release build 134419526 passed 78 CTests per arm. All measurements used the sealed runtime, one common BEAGLE build and eight pinned physical cores within each pair. [Kew input registration](../../benchmarks/cpu_budget_r4/kew_4757_suite.json)

| Fixture and qualified order | Whole wall s | Fit wall s | Process CPU s | GNU peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| Sim A 513, baseline first, 134419718 | 20.13 → 11.15 | 18.839 → 9.908 | 20.01 → 20.17 | 1217.79 → 1223.80 |
| Sim A 513, candidate first, 134419718 | 20.04 → 11.42 | 18.814 → 10.172 | 19.93 → 20.68 | 1217.79 → 1223.80 |
| Kew 583, baseline first, 134419761 | 22.74 → 13.42 | 21.207 → 11.702 | 22.57 → 23.26 | 1603.84 → 1609.84 |
| Kew 583, candidate first, 134420004 | 22.50 → 12.88 | 21.050 → 11.418 | 22.37 → 22.65 | 1603.83 → 1609.83 |

Each pair reached 100 evaluations with fixed branches and root and had identical model, Q, tree, search trace and independently verified likelihood. The final scores were −1,842,361.5009674414 for Sim A and −758,615.252742616 for Kew 4757. Actual fit workers rose from one to two. Each independent site bank repeats the tree operations on its own patterns. Physical partial updates rose from 1,029,897 to 2,019,798 and transition updates from 2,059,794 to 4,039,596. The logical evaluation count stayed at 100.

All four reported pairs met the measured activity gate. Two registration attempts stopped before timing during Python setup. The first Kew enrollment omitted both candidates during quiet preview. The second Kew enrollment supplied its complete forward comparison and omitted the baseline from its reverse order. The reported Kew reverse is a fully fresh same-host pair. All missing arms remain recorded separately.

Direct controls matched ordered likelihood values under changed and repeated model states, zero and tied rates, nonuniform weights and ambiguity around the odd cut. The controls exercised 511, 512, 551, 767, 768, 769 and 1,414 patterns, non-eight worker requests, insufficient compaction and memory limits. The independent scorer matched after allocation and active-worker failures, with scientific error priority preserved.

The source composed with the skipped-SPR change passed 78 native CTests in each arm and all 14 linked layout checks. In the independent candidate-first Kew pair 134420230, whole wall fell from 22.36 to 12.99 seconds and fit wall from 20.845 to 11.502 seconds. Process CPU rose from 22.23 to 22.80 seconds and GNU peak RSS from 1603.84 to 1609.84 MiB. Other selected-core activity was 0.374% → 0.346%. All scientific output, work and the independently verified score matched at 100 evaluations. The timed candidate's likelihood translation unit matches the integrated source byte for byte.

The integrated Release/reference executable passed 111 CTests and 560 fresh standing fits with zero scientific differences from the preceding panel. The independent audit verified 560 output inventories, commands and RSS measurements, 336 native search contracts and 1,120 RF values. [Machine-readable receipt](gtr-odd-two-band-fixed-fit-20261205.json.gz)
