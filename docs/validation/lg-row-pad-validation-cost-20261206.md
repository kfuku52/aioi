# Scalar validation at AVX20 transition-row publication

**Held.** Even ideal removal of all scalar validation reached an estimated 0.239 seconds over 99 changed Kew4757 fits, short of the registered 0.88-second threshold. The existing upload and pruning kernels are unchanged.

Native GNU job 134480724 used Kew4757 signed 10,000-tip LG+R4, 195 original compressed patterns, the same 97 and 98 pattern interned fit banks and four matrix workers per bank. It reused the five actual stock-captured ParameterEstimator model proposals and restored the incumbent once. The canonical CPU plugin was the signed 134479740 candidate (SHA 1452afdf45e3a97755e474686e3f8c35bf44484d50bcaf02893a3c8f986c0e09). Its GCC 13.2 disassembly shows a scalar eight-byte pointer increment and integer comparison for every one of 1,600 values before any write to the real matrix destination. The scratch probe only added sampled clocks and independently readable scales. Native hardware was Intel Xeon 6966P-C HC014 with cores 6, 10, 13, 15, 19, 21, 23, and 26. Residual occupancy was 0.483% canonical, 0.136% control, and 0.205% sampled.

| Bank | Exact pad calls per model | Samples | Validation adjusted mean / median / p95, ns | Inclusive validate + publish adjusted mean / median / p95, ns |
|---|---:|---:|---:|---:|
| 97 patterns | 8,184 | 383 | 506 / 485 / 490 | 1,692 / 1,638 / 2,046 |
| 98 patterns | 4,921 | 228 | 490 / 489 / 496 | 1,647 / 1,600 / 2,082 |

Back-to-back clock overhead was 16 ns median. Both banks used the normal batched transition producers and real destination matrices; the sampled inclusive end follows all scalar parity sums and writes. The six no-validation-timer control lane spans were 258.57–260.17 ms (97) and 260.39–262.35 ms (98). The 98-pattern bank determined each solve's joined completion, including the restore. The 97-pattern bank did more scalar checking without completing later. Per changed-model critical-lane adjusted validation averaged 491 ns/upload, versus the 1,090 ns minimum practical-removal threshold.

The optimistic model subtracts estimated validation from each control lane's elapsed time and takes the difference of original and adjusted joined maxima. With the same nonvalidation work and no additional API/dispatch costs, it estimates 2.415 ms average relief per changed fit. A looser calculation that credits the biggest complete measured lane charge (4.928 ms) for every one of 99 proposals still yields only 0.488s. These are extrapolations from the measured signed proposal population, not measured whole-process speedups. Sampling scopes include real destination writes and exclusion of the scientific observer from any whole-timing claim.

All paired site and cumulative-scale words, signed Q/rates/weights, weighted and fresh restored scores, and physical BEAGLE counters agree exactly. Canonical plain-path weighted state scores also match. The trial ended after the scalar cost measurement.

[Machine-readable evidence](lg-row-pad-validation-cost-20261206.json.gz)
