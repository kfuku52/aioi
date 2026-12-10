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
