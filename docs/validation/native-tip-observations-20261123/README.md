# Memory use of native tip observations at 10,000 gene tips

With at least 1,000 tips, the shared native pruning workspace can expand a tip’s site masks into a bounded set of 64 rows. Rows are keyed by taxon, and the most recently read row is protected while loading the other child of the same parent. Internal likelihood vectors retain their original precision and order of arithmetic. The workspace enables bounded rows when allocated for four FreeRate categories, 4 or 20 states and at least 64 patterns. Site-blocked workers and explicit memory plans use their existing storage policies.

## Whole-process measurements

Baseline is be16aea4, which independently verifies the final sequence likelihood in site blocks. The table gives the baseline followed by bounded native tip rows. The asymmetric simulation has 1,000 species and 10,000 gene tips and uses undated DTL with all-root search. Kew uses 10,000 gene tips from an empirical locus with sequence-only ML. All runs use one worker. Linux AArch64 GCC 13 runs had two vCPUs and a 6,500 MiB cgroup. The Apple M2 Max macOS runs shared a host with other jobs.

| Platform and family | Model | Evaluation ceiling | Pairs | Process CPU s | Wall s | Peak RSS GiB |
|---|---|---:|---:|---:|---:|---:|
| Linux Kew | LG+R4 | 160,000 | 1 | 156.51 / 157.35 | 156.56 / 157.44 | 4.109 / 3.410 |
| Linux Kew | GTR+R4 | 180,000 | 1 | 41.58 / 41.99 | 41.63 / 42.07 | 3.020 / 2.600 |
| Linux asymmetric DTL | GTR+R4 | 554,103 | 1 | 243.68 / 240.21 | 243.78 / 240.32 | 1.849 / 1.621 |
| Linux asymmetric DTL | LG+R4 | 481,325 | 1 | 270.56 / 266.40 | 270.66 / 266.50 | 2.464 / 2.084 |
| Linux Kew | GTR+R4 | 776,185 | 1 | 185.28 / 184.25 | 185.37 / 184.35 | 3.023 / 2.605 |
| macOS Kew | GTR+R4 | 180,000 | 2 | 42.40 / 41.71 | 87.17 / 88.17 | 3.658 / 3.238 |
| macOS Kew | LG+R4 | 160,000 | 2 | 76.84 / 76.86 | 153.46 / 167.58 | 4.623 / 3.420 |
| macOS asymmetric DTL | GTR+R4 | 554,103 | 1 | 111.04 / 108.39 | 204.49 / 221.85 | 2.819 / 2.617 |
| macOS asymmetric DTL | LG+R4 | 481,325 | 1 | 138.29 / 135.52 | 308.60 / 291.29 | 3.563 / 3.850 |

The two short Kew Linux comparisons used fresh runs of both executables. The other three Linux and all macOS controls were previously measured on the same host, with the same command settings and inputs. Each control’s binary hash, fitted outputs and completion time were checked. The JSON gives per-process wall and CPU, peak RSS, all component scores, tree hashes, fitted Q and rates, actual work and timestamps. Both versions returned independently verified partial results at the evaluation limit. Equal work here does not establish convergence.

In the fresh Linux protein pair, bounded native rows saved 716 MiB at 160,000 evaluations. Whole-process CPU varied across cases. On macOS the asymmetric LG+R4 fit had a larger process peak, 3.563 to 3.850 GiB in one pair. The relevant parts of memory and elapsed time can differ by host and workload. A previous run that bounded only native tip observations still reached 6.049 GiB on this protein alignment because uncached final verification held the largest allocation. After splitting independent verification into site blocks, search held the largest allocation and bounding the native rows lowered the process peak.

## Coverage

Linux completed 7/7 new fixed-work runs with two fresh controls. macOS completed 6/6 candidate runs against six indexed baseline runs. All observed pairs matched returned tree bytes, each likelihood component, fitted model and Q, conditional parameter-slice diagnostics and search work. The fixed-work runs have no timeouts or failures. The macOS Release suite passed 83/83. The expanded sister-edge regression passed on macOS and GNU/Linux, repeatedly traversing more than 64 tips and then reassigning labels between distant cherries. The existing native-workspace and memory-budget tests also passed on Linux. All 240 balanced/deep-tree edge profiles across GTR+R4 and LG+R4 matched byte for byte, including derivatives. The largest discrepancy against independent BEAGLE scoring in those checks was below 1e-7.

## Registered five-method comparison

The registered JC benchmark covers 112 inputs across 20 families. Each of the five methods completed 112/112 with a 60-second wall ceiling and nominal SPR radius five. Aioi had an additional limit of 500,000 evaluations and 100 rounds. The 336 aioi executions used the candidate binary. The 224 GeneRax executions reused exact execution keys and verified inventories from November 22, 2026 on the same host. No rows were missing, failed, partial or timed out. Tree hashes, fitted parameters, objectives, accuracy metrics and work counts matched the preceding build. Times in the table are family means under each method’s own stopping rule.

| Method | Verified | Normalized RF | Quartet error | Root correct | Wall s | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.0628 | 0.5188 | 0.202 | 11.25 |
| GeneRax DTL | 112/112 | 0.0981 | 0.0466 | 0.5250 | 0.209 | 11.30 |
| aioi DL | 112/112 | 0.1336 | 0.0667 | 0.5188 | 0.699 | 7.03 |
| aioi DTL | 112/112 | 0.1046 | 0.0510 | 0.5250 | 0.742 | 7.09 |
| aioi DTLX | 112/112 | 0.0866 | 0.0426 | 0.5188 | 2.232 | 9.01 |

[Commands, inventory, returned states and measurements](measurements.json)
