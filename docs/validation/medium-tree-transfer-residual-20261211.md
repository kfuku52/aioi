# Ordered tree-transfer checks on medium species trees

GNU x86-64 Release can use the existing nominal residual bound and ordered
symmetric sibling shortcut from 47 species-tree nodes (24 species). The
elimination retains binary80 arithmetic. If the outward allowance cannot
certify the residual under the current floating-point controls, it runs the
full independent extended-precision check. The acceptance tolerance and
dense verification are unchanged.

Two Triphyophyllum orthogroups and an independent 541-tip DTL simulation
supplied 192 actual right-hand sides each, with one fitted coefficient
system per input. The paired processes replayed each signed input in both
orders on one pinned physical core. All 576 returned vectors matched bit
for bit and there were zero rejected right-hand sides.

| Replay input | Species-tree nodes | EPYC 9654 μs per solve | Xeon 6966P-C μs per solve |
| --- | ---: | ---: | ---: |
| OG0000042, LG+R4 | 47 | 1.890 → 1.772 | 0.988 → 0.838 |
| OG0000056, GTR+R4 | 47 | 1.930 → 1.798 | 0.988 → 0.820 |
| DTL simulation, LG+R4 | 499 | 20.265 → 17.099 | 10.265 → 8.012 |

The separate nominal-only and symmetric-only trials are in jobs 135177320
and 135177323. Skipping divisions for exact zero leaves was tested in the
same jobs. The two OG inputs had no such leaves, and the variant slowed
down on Xeon across all three captures. The combined replays are jobs
135178334 and 135178337.

| Eight-core DTLX input | Job | Whole process s | Structured solve phase s | Peak RSS MiB | Joint log-likelihood | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| OG0000042, 502 tips LG+R4 | 135178341.2 | 98.13 → 94.67 | 15.32 → 13.29 | 660.38 → 660.11 | −80680.09992473538 | — |
| OG0000056, 434 tips GTR+R4 | 135178347.15 | 98.48 → 99.72 | 10.37 → 9.19 | 1401.80 → 1401.58 | −206289.51297592977 | — |
| DTL simulation, 541 tips LG+R4 | 135178351.2 | 97.82 → 97.11 | 85.51 → 85.44 | 516.71 → 511.83 | −47301.77370086923 | 114 |

Every arm reached the matched 160,000-evaluation ceiling at fixed η=0.2.
Fitted models, branch-labelled trees, traces and structured solve counts
were identical within each pair. All structured solves completed. The
selected cores had other activity, equivalent to 2.56 → 2.51, 4.26 → 4.79,
and 2.80 → 2.51 cores across the processes. These comparisons establish the
shorter solve phase on the two empirical inputs. Whole-analysis wall gains
vary by case.

Both arms of the 502-tip LG+R4 ordinary-stop comparison (135178352.2)
used 10,829,318 evaluations and 255,735,209 structured solves. The
joint log-likelihood was −80,258.4464814963 and paired tree RF was zero.
The solve phase took 602.86 → 574.79 seconds. Whole elapsed was
2,093.10 → 2,090.47 seconds and peak RSS was 799.73 → 800.43 MiB.
Other pinned-core activity averaged 3.19 → 3.02 cores. This ordinary
pair corroborates the phase improvement and shows a 0.13% elapsed
difference for the complete run.

The GNU dense-oracle and workspace CTests and all 111 macOS
Release/reference tests passed. Captures, runtimes, commands, hashes and
receipts are in `/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
[Standing five-method verification](../five_method_comparison.md)

## Nominal residual checks for certified AArch64 solves

GNU 13 AArch64 Release uses the nominal binary64 residual and an outward
error bound after the existing two-component solver has certified the
rounded solution. Inconclusive residual bounds use the prior enclosure.
The rounded vector, tolerance and independent final verifier retain the
same arithmetic. The nominal sweep reuses the previous source workspace.

The Shirokane jobs used eight pinned Neoverse-N1 cores. The X1 simulations
have 10,000 tips with 1,536 nucleotide or 768 amino-acid columns. Eta,
model parameters, root and branches were fixed. The empirical
Triphyophyllum OG0000042 runs use 502 copies, 1,503 nucleotide or 501
amino-acid columns, fixed eta 0.2 and fitted model and branches. All
empirical runs stopped after eight rounds. The earlier GTR job ran in
both orders. Each comparison
preserved the likelihoods, model parameters, branch-labelled tree, RF,
evaluation counts and ordered traces.

| Job | Input | Evaluations | Whole wall s | Summed structured solve s | CPU s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 135353856 | X1 B GTR+R4 DTLX | 1200 | 247.60 → 233.09 | 94.31 → 81.48 | 113.82 → 109.81 | 2452.75 → 2452.56 | 126 to truth |
| 135353859 | X1 A LG+R4 DTLX | 1200 | 180.64 → 172.00 | 64.36 → 56.19 | 131.54 → 125.84 | 5304.44 → 5304.25 | 120 to truth |
| 135305665.1 | OG0000042 GTR+R4 DTLX | 1366525 | 1071.17–1250.49 → 1037.41–1040.86 | 1123.96–1274.89 → 939.46–945.99 | 1563.79–1577.13 → 1495.86–1507.48 | 522.81–523.75 → 522.75–523.69 | 70 to input |
| 135353855.1 | OG0000042 GTR+R4 DTLX, current build | 1366525 | 757.85 → 715.46 | 832.05 → 697.32 | 1529.77 → 1451.60 | 522.56 → 526.69 | 70 to input |
| 135353855.2 | OG0000042 LG+R4 DTLX, current build | 1192051 | 1891.26 → 1918.23 | 1017.81 → 888.92 | 2953.14 → 2874.39 | 788.81 → 789.19 | 468 to input |

Summed structured solve times include overlapping worker calls. The
nominal residual certified 152,992 of 152,994 rounded GTR solutions and
176,756 of 176,758 LG solutions in the large runs. Two separate OG audits,
135305666.1 and 135305666.2, independently reran all 78,665 optimized
solutions per model against binary128 and reproduced every returned bit.
The GCC Release build 135353853 passed 78 CTests and the additional
tree-transfer test in binary128 audit mode.

The current empirical LG pair spent 12.7% less time in structured solves,
with 2.7% lower CPU time and 1.4% higher whole wall time. Competing activity
was 3.17 and 3.28 pinned core equivalents.

The native standing job 135356329 verified 560 outcomes and 1,120 RF
distances. All 336 fitted states and traces matched its baseline.
The Mac Release/reference build passed 111 CTests and verified 560
standing outcomes with 336 fresh aioi executions.
[Standing five-method comparison](../five_method_comparison.md)
