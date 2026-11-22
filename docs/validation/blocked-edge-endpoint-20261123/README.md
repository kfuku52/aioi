# Reusing the resident site block when scoring branches

On the 1,000-species, 10,000-tip asymmetric family, retaining one block of conditional likelihoods between consecutive edge preparations reduced whole-process CPU by 17–19% on Linux and 22% on macOS for LG+R4 with a 1,000-evaluation ceiling. Every fixed-work pair returned identical tree lengths, topology, objective components, model parameters and logical search work.

When an explicit memory budget divides the alignment into site blocks, only one block is resident. Each branch-optimization step needs an edge profile covering all patterns. The new traversal starts at the resident end of the alignment. It stores every contribution at its original pattern index. Subsequent root scoring retains the original summation order. The policy uses the same block widths, allocation plan and final independent verifier.

## Fixed work on the multicopy simulation

The component comparison used the same Release settings, one requested worker and a 6 GiB aioi memory limit in each pair. The parent is 1c027103. The candidate changes only the order of visits to the blocks in edge preparation. GNU 13 on Linux AArch64 used a 2-CPU container quota and 6,500 MiB with no additional swap. Apple Clang used a shared M2 Max host. Each of the two main evaluation limits was run twice, in opposite binary order. Wall time on the shared host includes concurrent workloads. Peak RSS comes from the child process.

| Model and evaluation cap | Platform | Trial | Whole CPU s, parent → candidate | Wall s, parent → candidate | Peak RSS GiB, parent → candidate |
|---|---|---:|---:|---:|---:|
| LG+R4, 1,000 | Linux | 1 | 481.24 → 398.82 | 481.31 → 398.99 | 1.185 → 1.184 |
| LG+R4, 1,000 | Linux | 2 | 484.64 → 394.65 | 484.70 → 394.54 | 1.184 → 1.185 |
| LG+R4, 1,000 | macOS | 1 | 429.58 → 335.84 | 1,136.85 → 692.66 | 2.227 → 2.438 |
| LG+R4, 1,000 | macOS | 2 | 447.62 → 348.36 | 940.88 → 754.13 | 2.220 → 2.220 |
| GTR+R4, 130 | Linux | 1 | 77.98 → 73.55 | 78.08 → 73.62 | 1.197 → 1.198 |
| GTR+R4, 130 | Linux | 2 | 78.51 → 73.13 | 78.62 → 73.27 | 1.197 → 1.197 |
| GTR+R4, 130 | macOS | 1 | 40.57 → 34.93 | 110.16 → 88.57 | 1.670 → 1.671 |
| GTR+R4, 130 | macOS | 2 | 42.68 → 37.42 | 102.50 → 95.67 | 1.686 → 1.680 |

At the 6 GiB limit, each protein fit used 58 of 256 patterns per block and the count of native partials fell from 13,799,310 to 11,060,560. At the 1,000-evaluation ceiling the protein pairs consumed 1,000 search evaluations on Linux and 999 on macOS. Each arm used the same count as its paired comparator. The paired DNA fits used 256 patterns per block and the count fell from 1,139,943 to 780,089. With automatic memory selection the LG 1,000-evaluation control fit in a single workspace. Both programs then computed 21,112 partials. CPU was 67.89 → 67.18 seconds on Linux and 32.40 → 33.33 on macOS. The explicit memory limit can materially increase the cost of this workload.

The component panel ran all 44 registered processes. The 32 evaluation-limited and eight CPU-limited fits returned verified partials. Four 32 MiB controls returned the expected resource rejection (exit 5). There were zero missing fits, unexpected failures or wall timeouts. At 15 search CPU seconds the LG joint score was identical within each pair, with Linux CPU 78.81 → 82.52 seconds and macOS CPU 45.00 → 44.52. At 120 search CPU seconds the GTR joint score improved by 406.08 on Linux and 411.32 on macOS. These timed outcomes include differences in search progress. [Full component measurements and output inventories](original-measurements.json.gz)

## Integrated build on the held-out Kew alignment

The current integration adds the same change to 340f6d0c. Its entire likelihood translation unit matches the measured component. All 107 reference-enabled CTests passed. Kew locus 4757 has 10,000 species, with 585 nucleotide or 195 translated amino-acid columns. Its four new fixed-work fits used the deposited starting tree and one worker on macOS. Both binaries returned matching scores, fitted models, trees including lengths, diagnostics and exactly 300 evaluations. These resource figures are single observations per arm.

| Model | Requested memory | Patterns per block, parent / candidate | CPU s, parent → candidate | Wall s, parent → candidate | Peak RSS GiB, parent → candidate |
|---|---|---:|---:|---:|---:|
| LG+R4 | 3GiB | 55 / 55 | 67.70 → 49.57 | 195.41 → 148.88 | 2.192 → 2.206 |
| GTR+R4 | 2GiB | 128 / 128 | 28.23 → 23.69 | 81.45 → 67.74 | 0.894 → 0.915 |

On this locus the CPU reduction was 26.8% for LG+R4 and 16.1% for GTR+R4. The extra macOS and GNU integration runs registered in the archive are ongoing. They are outside the completed totals reported here.

## Independent fixed-tree likelihoods

IQ-TREE 3.1.4 and aioi each rescored the four returned trees with the emitted branch lengths, state frequencies, substitution model and four FreeRate categories fixed. The four native replays reproduced the reported sequence scores within 10⁻⁶, and the four IQ-TREE replays within 10⁻⁴. For the multicopy family this verifies the sequence component of the joint objective. IQ-TREE performed zero topology-search iterations in these checks.

| Data | Model | Search evaluations used in source fit | Returned sequence log likelihood | Aioi replay minus returned | IQ-TREE replay minus returned |
|---|---|---:|---:|---:|---:|
| Kew 4757 | LG+R4 | 300 | -226826.569717 | +0.000000000 | +0.000016746 |
| Kew 4757 | GTR+R4 | 300 | -788769.145150 | +0.000000000 | +0.000049694 |
| Asymmetric multicopy | LG+R4 | 999 | -1317499.313112 | +0.000000000 | +0.000011926 |
| Asymmetric multicopy | GTR+R4 | 130 | -2902154.269354 | +0.000000000 | -0.000046179 |

The archive contains the four exact trees and models, the eight commands and input/output inventories. [Fixed-tree likelihood replay](fixed-state-replay.json.gz)

## Five-method regression

All 560 requested fits succeeded on the 112 registered inputs with the common 60-second wall ceiling. The aioi ceilings were 500,000 evaluations and 100 rounds. The comparison used nominal SPR radius five. All 336 aioi results came from the integrated executable. Both GeneRax methods reused exact execution keys and verified inventories dated November 22. On the shared macOS host, all scientific fields compared with the preceding production build agreed. Each method has zero missing, partial, failed and timed-out rows. Family-weighted means follow the standing protocol.

| Method | Success / requested | Reused | Mean normalized RF | Mean quartet error | Mean wall s |
|---|---:|---:|---:|---:|---:|
| GeneRax DL | 112 / 112 | 112 | 0.1300 | 0.0628 | 0.202 |
| GeneRax DTL | 112 / 112 | 112 | 0.0981 | 0.0466 | 0.209 |
| aioi DL | 112 / 112 | 0 | 0.1336 | 0.0667 | 1.067 |
| aioi DTL | 112 / 112 | 0 | 0.1046 | 0.0510 | 1.068 |
| aioi DTLX | 112 / 112 | 0 | 0.0866 | 0.0426 | 3.295 |

The archive includes the integrated source hashes, executable digest, exact benchmark protocol, input and output hashes for the Kew checks, all 560 standing keys and their independent verification. The timed 10,000-tip experiments measure bounded search. [Integrated evidence](integration.json.gz) · [Standing protocol](../../../benchmarks/generax/README.md)

## Integrated GNU/Linux run against 899a80c8

With the integrated implementation, all four 6 GiB LG+R4 multicopy fits used exactly 1,000 evaluations. In parent, candidate, candidate, parent order they consumed 505.89, 413.85, 402.99 and 489.03 whole-process CPU seconds. That is a mean reduction of 17.9%, with the same returned tree, branch lengths, model and objective. Native partial-row visits fell from 13,799,310 to 11,060,560. At the 130-evaluation GTR+R4 ceiling, parent CPU was 79.69 seconds and candidate CPU was 74.59 seconds, with row visits falling from 1,139,943 to 780,089.

At a 120-second search CPU ceiling and 5 GiB limit, the newest implementation exceeded the historical multicopy LG joint objective by 1.28 units and the Kew 4471 LG sequence objective by 0.000032 units. It reached the historical terminal objectives at 107.74 and 114.37 recorded search CPU seconds. The stopping check runs at work boundaries and whole-process times include verification. No run in the table accepted a topology move. RF is relative to the true simulated tree on multicopy A and the supplied tree on Kew.

| Data | Version | Final objective | Evaluations | RF | Whole CPU s | Wall s | Peak GiB |
|---|---|---:|---:|---:|---:|---:|---:|
| Kew 4471 | 899a80c8 | -590,979.342778 | 152 | 0 | 127.95 | 128.07 | 1.10 |
| Kew 4471 | Integrated | -590,979.342746 | 158 | 0 | 129.09 | 129.18 | 1.10 |
| Kew 4471 | Parent | -590,979.342778 | 152 | 0 | 130.61 | 130.64 | 1.10 |
| A | Parent | -1,353,897.024023 | 306 | 106 | 182.79 | 182.91 | 1.05 |
| A | Integrated | -1,353,895.742455 | 346 | 106 | 181.92 | 181.98 | 1.05 |
| A | 899a80c8 | -1,353,897.024023 | 306 | 106 | 191.11 | 191.24 | 1.05 |

The panel contained 18 executions on Linux AArch64 with GNU 13, a two-CPU container quota and a 6,500 MiB cgroup ceiling. All 16 eligible fits returned independently verified partials at their prescribed limits. Both 32 MiB controls rejected the job at planning as expected. There were zero missing runs, unexpected failures or timeouts. The archive retains actual memory-dependent cache allowances and terminal occupancy. Baseline resident memory can differ even for repeats of the same binary; the fixed-work checks additionally verified the elected block width, entry conservation, unchanged hit counts and byte ceilings. [Commands, all outcomes, timing, RF and historical crossings](blocked-gnu-integrated.json.gz)
