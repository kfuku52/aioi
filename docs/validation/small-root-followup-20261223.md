# OG42 root profiles after adaptive η screening

23 December 2026 JST · 0.1.60-dev · 502 tips · 24 species

**The slowdown did not reproduce. Production code is unchanged.**
The [earlier experiment](ordinary-root-dispatch-20261223.md)
found 5.8% longer DNA and 5.5% longer protein passes, with peak RSS up
5.9% and 11.0%. Across the two ordinary timed blocks the snapshot was
slower in 2/10 DNA and 1/10 protein pairs. In the same executable the
old screen was slower in 3/4 pairs on each input. The evidence supports
keeping the current code. It does not establish a speedup.

**DNA peak RSS remains unresolved.** In the late block it rose 15.4%
as median CPU and wall time fell. Median peaks through the first root
were 249.0 / 249.7 MiB (baseline / snapshot). By teardown they reached
311.5 / 359.5 MiB, with 8,040.5 / 12,649.5 median minor faults per
pass. The early DNA block
showed a 2.7% decrease in median RSS.

## Paired passes

Medians are **A / B**, `196bed8d` / snapshot `3c295c9c` (code `df8d76bd`).
In the same-binary control, one B executable switched only the nine-knot
`prepare_screen` body between A and B. “Slower pairs” counts B slowdowns.
Changes compare arm medians. “Rest” is wall time minus screen time per pass.
Compare within blocks only. Tracing perturbs allocation and timing.

| Block | Data | Slower pairs | Wall s | Δ wall | CPU s | Screen ms | Rest s | Peak MiB | Δ peak |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Early | DNA | 2/6 | 6.682 / 6.554 | -1.9% | 25.01 / 24.45 | 80.23 / 80.70 | 6.600 / 6.480 | 451.9 / 439.8 | -2.7% |
| Early | AA | 0/6 | 6.170 / 5.943 | -3.7% | 23.35 / 22.51 | 76.32 / 75.06 | 6.088 / 5.868 | 569.0 / 552.1 | -3.0% |
| Timing off | DNA | 1/4 | 5.889 / 5.699 | -3.2% | 22.15 / 21.46 | off | — | 411.8 / 440.1 | +6.9% |
| Timing off | AA | 2/4 | 5.613 / 5.490 | -2.2% | 21.67 / 20.59 | off | — | 512.8 / 508.6 | -0.8% |
| Same binary | DNA | 1/4 | 6.067 / 5.876 | -3.1% | 23.03 / 22.64 | 72.99 / 72.26 | 5.991 / 5.802 | 353.8 / 324.3 | -8.3% |
| Same binary | AA | 1/4 | 5.751 / 5.688 | -1.1% | 22.24 / 21.80 | 72.15 / 76.40 | 5.679 / 5.612 | 470.6 / 435.7 | -7.4% |
| Allocation trace | DNA | 2/2 | 6.087 / 6.191 | +1.7% | 23.17 / 23.46 | 81.80 / 87.49 | 6.005 / 6.103 | 374.1 / 381.6 | +2.0% |
| Allocation trace | AA | 0/2 | 7.447 / 6.258 | -16.0% | 26.41 / 23.49 | 88.88 / 76.27 | 7.358 / 6.182 | 628.3 / 595.6 | -5.2% |
| Late | DNA | 0/4 | 6.128 / 6.007 | -2.0% | 23.48 / 23.04 | 73.21 / 73.62 | 6.054 / 5.933 | 311.5 / 359.5 | +15.4% |
| Late | AA | 1/4 | 5.985 / 5.721 | -4.4% | 23.03 / 22.21 | 73.88 / 76.34 | 5.911 / 5.645 | 479.8 / 453.3 | -5.5% |

## Where memory grew

Counting ordinary C++ `new` requests by thread showed **nine extra calls
and 9,048 extra bytes in B’s screen**, including the temporary cutoff
vector and work lists. A requested 96,683,385 bytes in 350,910 calls.
From screen return through teardown, totals and per-thread request-size
fingerprints matched per input in all 12 traces (multiply by 1,000,003
and add size modulo 2⁶⁴). `malloc_zone_statistics` live bytes varied by at most 144
per input just after screening and again before teardown.

| Measured traces | Subsequent calls | Cumulative bytes | Peak through screen MiB | Final live MiB¹ | Zone allocated MiB¹ | Peak RSS MiB |
|---|---:|---:|---:|---:|---:|---:|
| DNA | 73,452,526 | 9,954,944,304 | 225.1–226.5 | 242.338 | 360–440 | 341–407 |
| Protein | 71,316,093 | 9,670,059,312 | 347.4–347.8 | 365.627 | 552–756 | 512–714 |

¹ Measured before pool teardown. The allocator footprint varied during fitting
despite stable live storage. Even in one binary, paired DNA peak RSS
changes ranged from −31% to +36%.

At fixed input all enabled work counters matched, including 11,473,625
DNA and 11,139,712 protein joins. Only `nni.cpp.o` and `undated.cpp.o`
differed among 49 core objects.
The pre-link instructions for `profile_root_eta_impl`, `evaluate_optimized`
and `join_impl` matched (`nm -n` symbol ranges in `otool -l` text sections).
Final code placement can still differ.

## Work and safety

* With 1,003 gene and 47 species nodes, [both builds](../../src/search/nni.cpp)
  call `root_eta_bound_samples` in waves of 4, 4 and 1.
  [B uses stride one](../../include/aioi/detail/root_eta_screen.hpp).
  Every interval is adjacent. Empty masks leave all edges live in the
  [directional solver](../../src/reconciliation/undated.cpp). Traces
  confirmed no masks on B and no cached starts or compacted survivor
  lists on either arm. Each fit tried five distinct starts before Brent.
* All 100 screened passes completed. Across 40,040 measured row pairs,
  the 1,001 rows per pass matched byte for byte within each input at
  17 significant digits. The [archived TSV hashes](ordinary-root-dispatch-20261223.json),
  objective sums and replay of the `>1e-8` improvement rule all matched.
  Both builds chose edge 424 (rooted RF 0),
  with η 0.301749507 / 0.301750199 and joint scores −168839.409952 /
  −83201.259337 for DNA / protein.
* The 9,009 grid scores (nine physical and logical per root) plus
  14,678 DNA or 14,490 protein profile trials gave **23,687 / 23,499**
  charges. Unscreened scalar replay on B matched every retained fit
  (999 DNA, 1,001 protein), including η and all score fields. Each
  retained fit cost nine more trials than scalar. DNA skips 360 and
  361 each charged nine and reported −∞. Both scored −168865.077618
  in 15 scalar trials, 12.426 below the start and 24.433 below the
  incumbent on arrival.
* On both builds and inputs, all 9,009 directional grid values matched
  scalar evaluation exactly at the corresponding edge and η. Release
  CTest on B passed 3/3 in 40.98 s (`root_stream_correctness`,
  `inside_reuse_correctness`, `directional_root_correctness`).

## Reproduction and limits

The baseline archive SHA-256 and PAX commit, both source inventories
and all eight input hashes matched the [previous audit](ordinary-root-dispatch-20261223.md#build-and-provenance).
Both inputs used the same floored start. GTR+R4 DNA (1,503 sites, η₀=0.35)
and LG+R4 protein (501 sites, η₀=0.45) used D=T=0.1, L=0.2, detection
one, free η, default caches, no MAD and no application time or memory limits.

Used the prior Release commands and thread limits on macOS 27.0.1
arm64 with AppleClang 21, CMake 3.31.8, BEAGLE `615c8531` and Python
3.12.16 `-B`. A temporary driver based on [root_eta_profile.cpp](../../benchmarks/streamed_spr/root_eta_profile.cpp)
included each unchanged NNI source and linked its own core.
`ordinary "$fixture" "$datatype" 8 2000000 "$mode"` used four workers
through `RootProfileWorkers::take` on every row. `timed` enabled
`TimingSession` and `plain` disabled it. Wall and process CPU (user + system)
span cursor, cache and pool setup through teardown, excluding input, initial scoring and
buffered TSV output. RSS is whole-process Darwin `wait4` bytes / 2²⁰.

Fresh processes ran serially without affinity or overlapping builds.
Each block alternated arms after one excluded warm-up pair per input.
The late block reversed the starting order. Another benchmark could overlap
early. The earlier driver was available only as a description and hash.
Host load, binary layout and allocator state remain confounded. An
isolated repeat with the original driver would help resolve DNA RSS.
These fixed-tree checks do not measure full ML. With production unchanged, the
10,000-tip fixtures, full CTest and five-method suite were not rerun.

<details>
<summary>Raw pairs in process order, including excluded warm-ups</summary>

E early, U timing off, S same binary, T allocation trace, L late.
Pair 0 is warm-up. Start and order refer to process launches in JST.
Values always use A/B and were rounded after analysis.

SHA-256 prefixes for the reconstructed driver, A, B and the switch
executable were `a721e6be6965851d`, `8972318546abac7e`,
`deec45b60f953347` and `c2ec0c0a48c4a185`.

```text
block data # order   start     wall s A/B     CPU s A/B      screen ms A/B   RSS MiB A/B
E     AA   0 AB     18:29:38  6.1238/6.7597  23.209/23.985   72.30/73.62     538.06/588.03
E     DNA  0 BA     18:29:52  6.3953/6.2046  24.323/22.850   78.49/82.33     449.70/466.70
E     DNA  1 AB     18:30:05  6.4891/6.6320  24.534/24.605   89.73/75.40     453.09/433.88
E     AA   1 BA     18:30:18  5.7760/5.7269  21.874/21.889   74.15/72.97     537.22/478.14
E     AA   2 AB     18:30:30  6.2585/5.8555  23.567/22.625   83.31/73.16     569.56/560.19
E     DNA  2 BA     18:30:42  6.1604/5.9680  23.526/22.713   73.46/79.56     391.36/389.97
E     DNA  3 AB     18:30:55  6.4182/6.4763  23.708/24.292   76.27/73.74     450.67/454.67
E     AA   3 BA     18:31:08  6.5306/6.2775  24.733/23.303   75.24/82.78     620.86/573.75
E     AA   4 AB     18:31:21  6.0806/5.9456  23.139/22.317   79.53/76.08     484.38/539.81
E     DNA  4 BA     18:31:33  7.5015/6.7317  26.582/24.767   84.19/87.04     559.75/441.30
E     DNA  5 AB     18:31:47  8.0290/6.8129  27.660/25.214   86.00/82.30     559.75/556.38
E     AA   5 BA     18:32:02  6.0621/5.9402  22.580/22.397   73.57/74.04     665.23/544.03
E     AA   6 AB     18:32:15  6.5198/6.2128  24.533/23.428   77.40/78.17     568.47/573.14
E     DNA  6 BA     18:32:28  6.8758/5.5761  25.484/21.179   74.87/81.83     400.78/438.36
U     AA   0 AB     18:32:54  5.2060/5.6116  19.953/21.555   off             518.27/521.36
U     DNA  0 BA     18:33:05  5.9173/5.4706  21.826/20.674   off             430.14/425.30
U     DNA  1 AB     18:33:17  5.7870/5.5656  21.968/21.082   off             362.75/376.73
U     AA   1 BA     18:33:28  5.5677/5.7105  21.498/20.934   off             484.91/509.00
U     AA   2 AB     18:33:40  5.6579/5.8423  21.839/22.372   off             540.64/585.06
U     DNA  2 BA     18:33:52  5.7126/5.7567  21.705/21.816   off             392.97/442.75
U     DNA  3 AB     18:34:03  5.9919/5.7810  22.326/21.899   off             430.69/455.73
U     AA   3 BA     18:34:15  5.7836/5.2691  22.154/20.130   off             573.89/508.25
U     AA   4 AB     18:34:26  5.5544/5.2585  21.448/20.237   off             479.30/423.50
U     DNA  4 BA     18:34:38  6.5210/5.6412  24.528/21.102   off             460.61/437.48
S     AA   0 AB     18:34:50  5.9254/6.1985  22.542/22.444   76.46/74.36     481.12/520.39
S     DNA  0 BA     18:35:02  6.1753/6.6925  23.210/24.074   93.74/96.76     390.98/433.92
S     DNA  1 AB     18:35:16  6.0819/6.1046  23.289/23.410   73.16/73.08     324.38/353.92
S     AA   1 BA     18:35:28  5.6686/5.6538  21.999/21.723   72.23/80.83     405.95/452.92
S     AA   2 AB     18:35:39  5.5742/5.3390  21.643/20.705   72.32/71.55     431.89/418.44
S     DNA  2 BA     18:35:51  6.2011/5.7964  23.107/22.278   72.81/70.05     383.19/294.62
S     DNA  3 AB     18:36:03  6.0519/5.7992  22.916/22.251   78.71/71.44     429.41/294.56
S     AA   3 BA     18:36:15  5.8341/5.7221  22.473/21.874   72.07/71.96     560.89/393.94
S     AA   4 AB     18:36:27  6.2650/6.7299  23.457/25.080   70.93/93.33     509.27/596.16
S     DNA  4 BA     18:36:40  5.9741/5.9535  22.950/23.011   71.72/76.71     294.64/400.73
T     AA   0 AB     18:36:52  6.2571/5.9030  23.407/22.662   72.73/71.31     507.41/453.70
T     DNA  0 BA     18:37:05  6.1606/6.0017  23.537/22.888   72.12/71.63     414.03/387.39
T     DNA  1 AB     18:37:17  6.0745/6.2270  23.164/23.645   73.79/83.52     341.03/394.48
T     AA   1 BA     18:37:30  8.4457/6.2809  28.670/23.181   90.59/71.55     714.25/512.48
T     AA   2 AB     18:37:45  6.4475/6.2348  24.148/23.796   87.17/80.99     542.30/678.80
T     DNA  2 BA     18:37:58  6.0993/6.1541  23.176/23.283   89.80/91.47     407.23/368.80
L     AA   0 BA     18:38:38  5.9001/6.2561  22.728/23.489   76.70/84.35     532.98/548.61
L     DNA  0 AB     18:38:50  6.1930/5.9730  23.502/22.807   72.29/71.59     414.44/342.50
L     DNA  1 BA     18:39:02  6.1450/6.0684  23.594/23.040   73.36/73.77     316.52/380.86
L     AA   1 AB     18:39:15  5.5829/6.1286  21.414/23.651   73.68/78.72     489.95/470.14
L     AA   2 BA     18:39:27  6.0536/5.7677  23.134/22.402   79.00/73.97     469.55/436.53
L     DNA  2 AB     18:39:39  5.9915/5.7769  22.938/22.164   73.06/73.17     306.53/337.39
L     DNA  3 BA     18:39:51  6.2663/5.9780  23.994/23.040   73.00/74.22     356.50/338.19
L     AA   3 AB     18:40:03  5.9307/5.4144  22.922/20.853   72.90/73.75     457.36/485.84
L     AA   4 BA     18:40:15  6.0384/5.6749  23.250/22.008   74.09/79.32     498.36/430.97
L     DNA  4 AB     18:40:27  6.1105/6.0365  23.370/23.059   74.16/73.47     299.12/386.08
```

</details>
