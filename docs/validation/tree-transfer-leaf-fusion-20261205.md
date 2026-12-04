# Fuse terminal work in the structured DTL solve

The structured solver now materializes each leaf's returned double when its parent produces the rounded extended-precision incoming value. The independent residual computes the same leaf equation when the parent produces the leaf's incomparable sum. It loads the returned double directly when a leaf contributes to a subtree sum. This removes terminal scratch traffic and separate leaf walks. The singleton root retains its original boundary value. The factorization, upward elimination, RHS snapshot, error restoration, tolerance and independent residual arithmetic stay in their established order within each equation.

## Captured replay and native inference

The registered simulation contains 10,000 gene copies mapped to 1,000 species. On the actual positive-eta 40-evaluation GTR+R4/DTLX capture, 842,746 structured solves took 45.26 seconds inclusive. Medians of 110 sampled solves were 23.44 µs upward, 5.04 µs RHS snapshot, 8.26 µs downward conversion and 17.22 µs residual. A separate GCC x86 replay matched every returned double bit across those inputs. The eight repeated microbenchmark arms reduced median time from 54.31 to 46.27 µs per solve.

| Workload | Arm order | Process wall s | Process CPU s | GNU peak RSS MiB |
| --- | --- | ---: | ---: | ---: |
| GTR+R4/DTLX, 40 evaluations, 134399315 pair 1 | Baseline | 92.73 → 86.81 | 99.81 → 93.85 | 2165.832 → 2165.828 |
| GTR+R4/DTLX, 40 evaluations, 134399315 pair 2 | Candidate | 93.24 → 87.13 | 100.35 → 94.17 | 2165.832 → 2165.832 |
| LG+R4/DTLX, 40 evaluations, 134399317 | Baseline | 95.83 → 90.02 | 102.83 → 97.07 | 3542.934 → 3542.930 |

Values run from baseline to candidate. Both models used fixed eta=.5 and shared eight physical Shirokane cores within each pair. Every arm reached the same evaluation limit with identical fitted parameters, likelihood components, tree, trace and verification. All 842,746 structured solves and cache fields matched. CPU and elapsed each fell by about six seconds in all three pairs. In the reverse GTR pair, estimated residual selected-core occupancy grew from 30.89% to 33.69%. The footprint remained within a page across the positive-eta pairs.

The first ordinary GTR+R4/DTL guard (134399690) reached 1,050,000 evaluations and matched all scientific results and cache statistics. Wall was 123.78 → 141.41 seconds, CPU was 447.95 → 443.31 seconds and peak RSS was 1,876.07 → 1,872.67 MiB. Residual activity on the selected cores was 6.00% → 18.11%. The reported final-generation solve counts were 218,061 → 217,669, consistent with the schedule-sensitive counters observed in previous repeats.

The opposite-order profiled ordinary GTR+R4/DTL guard (134400104) also matched at 1,050,000 evaluations. Wall was 151.07 → 140.24 seconds, CPU 450.95 → 449.19 seconds and peak RSS 1,869.64 → 1,869.06 MiB, at 26.34% → 19.47% estimated residual selected-core activity. The direct solve phase fell from 36.031 to 31.237 seconds across 678,668 → 678,234 calls, equivalent to 53.09 → 46.06 µs per call. Inside recursion fell from 29.36 to 27.18 seconds. The slight variation in recipient and solve counts followed the ordinary guard pattern. Both ordinary pairs had lower process CPU in the candidate and whole-wall differences varied with selected-core activity.

## Exactness and rejected-solve checks

The focused native x86 Release and asserted GCC UBSan replays matched returned bits, including signed inputs, subnormals, a singleton tree, four rounding modes and adjacent tolerances around a residual acceptance boundary. Rejected invalid or overflowing inputs retained exact RHS bytes and the subsequent retry matched. The Linux AArch64 GCC build separately reproduced all corresponding outputs with binary128 long double. The active-path probe verified accepted enclosure, scalar verification when the interval overlaps the tolerance, and scalar verification under directed rounding. The existing independent fresh final verifier matched the native inference results.

Both Linux x86 Release builds passed 78/78 native tests. The integrated macOS Release/reference build passed 111/111 CTests and all 560 fresh standing fits matched the preceding scientific records. The independent audit checked 1,120 RF values along with the command, output inventory and process peak RSS for each standing run. A rebuild after clarifying the scratch initialization comment reproduced the verified executable hash.

## Reproduction

Build the registered baseline and candidate with the recorded Release compiler and numerical libraries. Use the frozen inputs, arguments and pinned physical CPUs. The receipt records the phase census, checked microbenchmark and rejected-solve tests, native paired results, hardware and selected-core activity and the standing verification. [Machine-readable receipt](tree-transfer-leaf-fusion-20261205.json.gz)
