# LG+R4 tip-sibling messages in ordinary DTLX branch sweeps

The direct singleton shortcut remains on hold. Both native baseline sweeps exceeded the gross work threshold of 0.592 seconds. Both also exceeded the registered 10% competing-load limit. The separate translated experiment matched the scientific outputs exactly. Its measured kernel reductions imply approximately 0.542 seconds for D and 0.497 seconds for E if those fractions applied to the native baseline, below the 0.592-second target. That transfer is an estimate. The native allocation covered baseline only.

## Native baseline census

Single Shirokane allocation 134492117 ran both selected full-start workloads on HC014 Intel Xeon 6966P-C, GCC 13.2.0, glibc 2.28, with the matching pinned BEAGLE libraries. The base was b77285d797f2c3b85d76b4c9876d7c44e87a4352 with the sealed scratch observer. D/B came from DE-V1-06 and E/A from DE-V1-14. Only the eight named inference files were used. Each started in the ordinary DTLX-auto, ML, LG+R4, branch-on command with eight requested workers. The observer stopped immediately after the first complete eta-zero-boundary postorder branch sweep. Standard final verification and export returned exit 6 for both, with reconciliation verifier log difference 0. The scheduler job completed with status 0 after 112.085 seconds.

| Family and start | Real coordinates | Search evaluations | Committed updates | Eligible tip-sibling s | Internal sibling s | Propagation s | Profile assembly s | Whole sweep s | GNU whole elapsed s | Peak RSS MiB | Estimated competing load |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| D/B | 19,998 | 396,136 | 19,997 | 1.006606 | 1.030397 | 0.804449 | 6.136996 | 20.923732 | 29.73 | 1,872.42 | 29.65% |
| E/A | 19,998 | 389,281 | 19,998 | 1.004404 | 1.030716 | 0.805915 | 6.086644 | 20.601748 | 29.93 | 1,882.80 | 24.27% |

Both sweeps missed 10,000 eligible tip-sibling messages, 9,998 internal-sibling messages and 9,998 propagation messages, and assembled 19,998 edge profiles. Total outside timing was 9.247820 seconds for D and 9.199921 for E. The kernel timer includes unchanged row scaling and is a gross opportunity bound, so the target requires removing at least 58.81% and 58.94% of that respective work. No candidate timing was placed on HC014.

The unchanged D/E NUMA-aware selector chose CPUs 33, 41, 46, 48, 49, 53, 54 and 57 from the 64-CPU scheduler-delivered envelope. Both native pre-exec receipts matched that tuple on package 0, NUMA node 1, with distinct non-SMT physical cores. The preview measured at most 0.25% busy on each selected core. Actual load is estimated using selected CPU ticks minus the recorded process CPU time over each inference window. It exceeded qualification for both records. The prior full 1,771-second D/E runs contribute the historical work denominator of 30 sweeps and 599,940 profiles each, with 243.571 and 243.960 seconds of exclusive outside time and respective competing loads of 23.71% and 43.85%.

The strict native control ran GCC 13.2 with FP contraction disabled. All 258,048 binary64 lanes matched the original sibling kernel. Its fixture included 163,137 positive zeros, 21,807 negative zeros, 5,520 negative-infinite scales, ambiguous rows, subnormal data, identity categories and all four rounding modes. The normal-environment guard rejected all three FTZ/DAZ settings. The verified native receipt files include the compiled executable and loaded library hashes, original input inventories, complete per-family CLI captures, actual affinity and placement logs, and scheduler accounting.

## Translated x86 controls and timing diagnostic

The x86 replay ran separately under Linux amd64 translation on Apple M2 Max with GCC 13.5. The unchanged dense route and one-hot route used the same scratch executable and both executed every coordinate. They matched the exported standard verification results, full scientific JSON records, Newick bytes and search traces. Four disjoint 256-coordinate windows verified the ordered array fingerprints, retained binary64 samples, actual query and derivative results, and committed branch state. In the candidate arm each changed message and scale was also checked directly byte-for-byte against the old dense kernel.

| Family and start | Search evaluations | Committed updates | Singleton sites | Dense fallback sites | Coordinates captured | Ordered records | Eligible baseline s | Eligible candidate s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| D/B | 396,288 | 19,997 | 2,524,830 | 35,170 | 1,024 | 29,032 | 1.478979 | 0.682579 |
| E/A | 389,609 | 19,998 | 2,340,422 | 219,578 | 1,024 | 29,258 | 1.455899 | 0.736167 |

The capture processes ran concurrently for each pair and include instrumentation, so the translated times are diagnostic. The direct kernel differences were 0.796400 seconds for D and 0.719733 for E. The standalone translated signed-zero, finite logic and four rounding controls matched. Its MXCSR emulation ignored DAZ, so strict FTZ/DAZ evidence comes from the native control. Full ordered digests and small raw binary64 samples are retained in each translated capture.

The experiment stopped at the native baseline gate.

[Machine-readable evidence](lg-dtlx-tip-sibling-branch-sweeps-20261206.json.gz) · [Held-out full-run profiles](dtlx-10k-heldout-start-diversity-20261206.md)
