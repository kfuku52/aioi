# FreeRate fitting and three other Linux trials on 10,000 tips

26 December 2026 JST · [Linux receipt](weekend-fit-20261226.json) · [Implementation status](../implementation_status.md) · [Five-method comparison](../five_method_comparison.md)

**Only the FreeRate sweep change was adopted.** Tasks 1–6 of Shirokane
array `137310324` compared the two builds at 1.2 million evaluations.
The patch reduced CPU in 18/18 measured pairs and wall time in 17/18.
Median savings by case were 6.34–23.63% CPU and 2.36–24.72% wall. At 8 million,
CPU fell in 4/4 pairs and wall in 3/4. Branch verification, edge preparation
and the positive-transfer solver gave mixed results for the whole process.

All **316/316** Shirokane CLI executions used historical **0.1.62-dev**
sources. All returned feasible partial results at `max-evaluations`
(exit 6). There were **0 normal stops, 0 missing, 0 failed and 0 timed out**.
Both arms agreed on the scientific results in all 158 pairs, including
42 warm-ups. The FreeRate change landed in `1b476938` in **0.1.63-dev**.
The [local checks](#local-release-checks) cover the later snapshot
`2a97bb3e`. No new timing experiment was run.

This evidence covers M1/M4/M6 and build checks for M7 under
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§3, 6–9, 11–13, 15–16,
RQ-04–06, RQ-08–12, RQ-16–18 and RQ-20–21.

## Reading the pairs

The [six simulated inputs](refine-linux-20261225.md#inputs-and-measurement)
each have 1,000 species and 10,000 genes. GTR+R4 DNA has 1,536 aligned
sites and 1,536 distinct patterns. LG+R4 AA has 768 sites and 768 patterns.
[Mosaic and Skew](complex-inputs-20261225.md) have gaps, with start RF
602 and 626 respectively in both alphabets. Ungapped X1-B DNA starts at
128 and X1-A AA at 122. X1 represents topological discordance without
identifying its cause.

* J in nats adds the sum of site log likelihoods, including pattern
  multiplicities, to the log of the **sum over reconciliation histories**.
  The prior contributes zero. Higher is better within the same case and
  model. RF is raw unrooted Robinson–Foulds distance to truth
  (`truth_rf`), the symmetric difference of nontrivial splits. Lower is
  better. Signed changes are B minus A. Both ΔJ and ΔRF are zero in
  every pair, so the tables give one value each. All six inputs have truth.
  An empirical comparison would measure RF between the observed trees.
* A is `runtime/plain` and B is `runtime/probe` with one patch. Use
  `first_commands` and the chronological `records[].arm` to recover the
  order. All agree with `order`. Ignore label suffixes when assigning arms.
  Each task ran sequential pairs on eight scheduler-bound physical cores.
  Other work could share the host. V6 and F1 used AMD EPYC 9654.
  The other 40 tasks used Intel Xeon 6966P-C.
* Parentheses around an order mark the **first pair** of a repeated task.
  Timing summaries exclude only that pair. A single pair would be kept
  in full. All 42 tasks here repeated, including the deep runs with only
  one measured pair left. No outliers or tasks were removed.

F denotes FreeRate sweeps, V branch verification, E edge preparation
and S the positive-transfer solver. In the schedule, the two win counts
share the measured-pair denominator for that row.

| Tasks | Evaluation cap | Wall / external s | Odd task order | Even task order | Warm + measured pairs | Partial / planned CLI | B wins wall / CPU |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: |
| F1–6 | 1,200,000 | 3600 / 3840 | (AB) BA AB BA | (BA) AB BA AB | 6 + 18 | 48/48 | 17 / 18 |
| F7–10 | 8,000,000 | 5400 / 5640 | (AB) BA | (BA) AB | 4 + 4 | 16/16 | 3 / 4 |
| V1–6 | 32,768 | 1800 / 2040 | (AB) BA AB BA AB | (BA) AB BA AB BA | 6 + 24 | 60/60 | 18 / 20 |
| V7–12 | 2,400,000 | 3600 / 3840 | (AB) BA AB | (BA) AB BA | 6 + 12 | 36/36 | 7 / 9 |
| E1–6 | 32,768 | 3600 / 3840 | (AB) BA AB BA AB | (BA) AB BA AB BA | 6 + 24 | 60/60 | 12 / 9 |
| E7–12 | 2,400,000 | 3600 / 3840 | (AB) BA AB BA | (BA) AB BA AB | 6 + 18 | 48/48 | 10 / 16 |
| S1–4 | 180,000 | 1800 / 2040 | (AB) BA AB BA | (BA) AB BA AB | 4 + 12 | 32/32 | 6 / 8 |
| S5–8 | 8,500,000 | 5400 / 5640 | (AB) BA | (BA) AB | 4 + 4 | 16/16 | 2 / 2 |

Both arms used one evaluation below the cap on F7–8, V2, V6, V12, E2,
E6, E12, S4 and S6. All others used the full cap. Wall limits were
ceilings. Evaluation counts matched within each pair while consumed times varied.
Except on S1–4, the η-zero boundary had a 75% evaluation allowance,
the default 0.975 wall handoff never fired and final η stayed zero.
S5 used 6,374,999 of 6,375,000 boundary evaluations and all 8,500,000
evaluations overall. The other original starts used the full boundary allowance.
All processes entered main search. None started a main joint rate fit.

**Tables report A / B medians.** GNU time gives wall seconds through exit,
CPU seconds as user plus system and peak process RSS in KiB. Each time
has its paired saving in parentheses, 100 × (1 − median of within-pair B/A).
Negative means slower. The wins column counts lower B wall (W) and CPU
(C) times. For example, F2 saved 4.31% wall by paired ratios even
though its arm medians give 5.02%. Phase seconds are inclusive and may
overlap across calls and workers. They cannot be added to infer wall time.
The largest observed RSS across all runs was 6,757,880 KiB.

## FreeRate sweeps

F is `next/fit26`. The [FreeRate trial](freerate-sweep-work-20261226.md#change-and-dispatch)
batches scale updates, reuses LG projections and handles eligible zero-rate
categories by intersecting tip masks. It keeps gradient points, acceptance
tests, charges and verification intact. The phase is `sequence_parameter_fit`.

| Task and case | Wall s | CPU s | Wins (W, C) | RSS KiB | Fit s | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| F1 Mosaic DNA | 285.35 / 278.63 (+2.36%) | 644.24 / 598.88 (+6.34%) | 3, 3 | 3215108 / 3205536 | 61.22 / 50.10 (+18.18%) | -4934514.488456 | 602 |
| F2 Skew DNA | 162.48 / 154.32 (+4.31%) | 453.18 / 421.89 (+6.80%) | 2, 3 | 3174304 / 3176124 | 46.21 / 37.74 (+15.80%) | -4879307.924855 | 626 |
| F3 Mosaic AA | 355.81 / 318.43 (+7.99%) | 1275.87 / 1025.03 (+19.69%) | 3, 3 | 6608612 / 6609244 | 164.23 / 140.40 (+20.21%) | -4286916.564726 | 608 |
| F4 Skew AA | 300.54 / 263.65 (+8.46%) | 1323.20 / 1062.60 (+20.05%) | 3, 3 | 6582916 / 6582828 | 134.54 / 97.33 (+29.34%) | -4225582.935316 | 632 |
| F5 X1-B DNA | 256.98 / 221.63 (+14.50%) | 1020.55 / 833.29 (+18.78%) | 3, 3 | 3330568 / 3324932 | 136.98 / 100.47 (+28.67%) | -6664474.142445 | 98 |
| F6 X1-A AA | 343.02 / 267.14 (+24.72%) | 1773.78 / 1354.55 (+23.63%) | 3, 3 | 6684068 / 6684864 | 196.36 / 119.50 (+39.95%) | -4224871.952057 | 98 |
| F7 Mosaic DNA | 838.21 / 820.95 (+2.06%) | 3352.69 / 3005.34 (+10.36%) | 1, 1 | 3462768 / 3495812 | 167.14 / 114.87 (+31.28%) | -4901208.540185 | 394 |
| F8 Skew DNA | 781.25 / 809.04 (-3.56%) | 3194.93 / 2852.32 (+10.72%) | 0, 1 | 3480468 / 3494524 | 179.02 / 170.27 (+4.89%) | -4842613.469693 | 418 |
| F9 Mosaic AA | 1795.89 / 1626.23 (+9.45%) | 6094.10 / 5479.75 (+10.08%) | 1, 1 | 6713544 / 6649620 | 387.02 / 291.55 (+24.67%) | -4250396.477044 | 332 |
| F10 Skew AA | 1639.66 / 1608.52 (+1.90%) | 5803.27 / 5370.79 (+7.45%) | 1, 1 | 6630596 / 6673292 | 315.17 / 226.41 (+28.16%) | -4186669.760920 | 378 |

**F1–6 supplied the [evidence for adoption](freerate-sweep-work-adoption-20261226.md#matched-linux-prefixes).**
Each process finished one round. Fit time fell in 18/18 measured pairs,
with case savings of 15.80–39.95%. Gradient, line search and scalar refinement times each
fell in 18/18. Only the last F2 pair took longer on B, with wall time
of 162.48 / 166.65 s despite CPU time of 453.18 / 417.76 s.
The consistent CPU reductions and matched outputs justified integrating
the patch after the [timed handoff refinement](verified-handoff-refine-adoption-20261226.md).
Both measured builds predate that refinement. The change preserves the
CLI, file formats and likelihood definition.

**F7–10 provide a separate depth check.** DNA completed 12 rounds and
AA 13. Fit time fell in 4/4 and CPU by 7.45–10.72%. On F8 the fit saved
8.75 s, while branch optimization took 221.13 / 241.19 s and SPR midpoint
scoring took 79.61 / 89.38 s. Total wall rose 27.79 s. Recorded other-core
time rose from 497.08 to 1031.26 s. Shared load could contribute, but
one measured pair cannot identify a cause or establish repeatability.
Peak RSS medians moved in both directions.

## Branch coordinate verification

V is `dna/bverify`. The standalone [branch trial](branch-verify-bands-20261226.md#what-changes)
reuses repeated rows within site bands and distributes LG root integration.
The phase is `branch_coordinate_verify`. Both alphabets were tested.

| Task and case | Wall s | CPU s | Wins (W, C) | RSS KiB | Verify s | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| V1 Mosaic DNA | 16.12 / 15.96 (+1.44%) | 31.27 / 31.10 (+0.93%) | 3, 4 | 2795724 / 2797280 | 0.746 / 0.601 (+4.84%) | -6530416.251331 | 602 |
| V2 Skew DNA | 15.87 / 15.78 (+1.39%) | 30.09 / 29.85 (+1.11%) | 3, 3 | 2798800 / 2798026 | 0.836 / 0.777 (+6.92%) | -6470358.541752 | 626 |
| V3 Mosaic AA | 26.25 / 26.09 (+0.74%) | 43.98 / 43.31 (+1.16%) | 2, 3 | 5669636 / 5669852 | 1.438 / 1.149 (+23.03%) | -5322285.011813 | 602 |
| V4 Skew AA | 26.41 / 25.82 (+1.63%) | 42.75 / 42.17 (+1.23%) | 4, 4 | 5674244 / 5675052 | 1.767 / 1.551 (+12.28%) | -5251763.570294 | 626 |
| V5 X1-B DNA | 17.29 / 16.77 (+2.84%) | 33.29 / 32.56 (+1.94%) | 4, 4 | 2794052 / 2795112 | 1.072 / 0.906 (+16.25%) | -7083079.728159 | 128 |
| V6 X1-A AA | 51.00 / 51.39 (+0.03%) | 89.09 / 91.53 (+0.31%) | 2, 2 | 5672848 / 5672798 | 8.897 / 8.419 (+14.23%) | -4380481.292211 | 122 |
| V7 Mosaic DNA | 251.73 / 258.56 (-2.65%) | 1051.30 / 1038.03 (+1.26%) | 1, 2 | 3348258 / 3350012 | 28.21 / 32.25 (-13.71%) | -4920761.067364 | 594 |
| V8 Skew DNA | 243.99 / 235.50 (+2.88%) | 993.31 / 981.25 (+1.21%) | 1, 2 | 3350066 / 3348584 | 37.90 / 28.85 (+21.38%) | -4865639.183609 | 614 |
| V9 Mosaic AA | 407.26 / 424.36 (-4.24%) | 1639.11 / 1640.16 (-0.08%) | 1, 1 | 6639460 / 6643124 | 79.57 / 75.86 (+4.66%) | -4274054.577854 | 576 |
| V10 Skew AA | 373.65 / 366.37 (+1.95%) | 1634.23 / 1640.84 (-0.40%) | 1, 0 | 6622324 / 6623310 | 68.67 / 61.96 (+9.21%) | -4212256.369083 | 610 |
| V11 X1-B DNA | 310.14 / 313.63 (-1.14%) | 1370.00 / 1357.28 (+0.93%) | 1, 2 | 3495890 / 3504162 | 38.05 / 39.52 (-4.61%) | -6662600.724338 | 62 |
| V12 X1-A AA | 466.32 / 453.41 (+2.76%) | 2386.72 / 2384.32 (+0.10%) | 2, 2 | 6691962 / 6687256 | 71.08 / 58.91 (+16.98%) | -4222936.500416 | 32 |

At 32,768 evaluations no round finished. Verification fell in 21/24
pairs, with 4.84–23.03% case savings. Whole-process wall savings
were only 0.03–2.84%. At 2.4 million the gapped cases finished two
rounds and X1 four. Verification fell in 9/12, yet V7 and V11 had
slower median verification and three cases took longer overall.
On V9 verification was faster in both pairs but wall rose 4.24%
and CPU rose 0.08% by paired medians. **Not adopted.**

## Repeated native edge preparation

E is `next/edge26`. The standalone [edge trial](repeated-native-edge-20261226.md#implementation-and-scope)
groups DNA outside rows and reuses LG projections. Use `edge_prepare`
because it includes mixture normalization on both arms. The narrower
outside timer changed scope. `native_prepare` also covers other work.

| Task and case | Wall s | CPU s | Wins (W, C) | RSS KiB | Prepare s | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| E1 Mosaic DNA | 17.79 / 17.58 (+1.37%) | 32.94 / 32.94 (-0.14%) | 4, 1 | 2795266 / 2796034 | 0.180 / 0.148 (+17.38%) | -6530416.251331 | 602 |
| E2 Skew DNA | 16.13 / 16.23 (-0.34%) | 31.09 / 31.17 (-0.02%) | 2, 2 | 2798028 / 2798798 | 0.184 / 0.166 (+10.37%) | -6470358.541752 | 626 |
| E3 Mosaic AA | 25.31 / 24.75 (+1.36%) | 42.11 / 42.31 (-0.47%) | 2, 2 | 5670996 / 5669678 | 0.370 / 0.298 (+22.46%) | -5322285.011813 | 602 |
| E4 Skew AA | 26.10 / 25.04 (+4.94%) | 40.95 / 41.71 (-0.67%) | 3, 2 | 5673258 / 5675822 | 0.394 / 0.332 (+19.00%) | -5251763.570294 | 626 |
| E5 X1-B DNA | 17.61 / 17.91 (-1.73%) | 33.61 / 33.73 (-0.37%) | 0, 1 | 2793710 / 2793598 | 0.285 / 0.292 (+7.06%) | -7083079.728159 | 128 |
| E6 X1-A AA | 24.02 / 24.34 (-1.72%) | 43.36 / 44.77 (-3.24%) | 1, 1 | 5668098 / 5668868 | 0.496 / 0.476 (+11.72%) | -4380481.292211 | 122 |
| E7 Mosaic DNA | 274.10 / 276.51 (+4.24%) | 1048.33 / 1045.40 (+0.56%) | 2, 2 | 3349268 / 3350560 | 11.91 / 10.15 (+13.01%) | -4920761.067364 | 594 |
| E8 Skew DNA | 236.51 / 230.27 (-1.98%) | 1003.00 / 999.66 (+0.34%) | 1, 2 | 3349504 / 3348512 | 9.96 / 7.66 (+11.17%) | -4865639.183609 | 614 |
| E9 Mosaic AA | 529.99 / 503.22 (+3.67%) | 1668.70 / 1635.77 (+1.72%) | 2, 3 | 6682184 / 6689428 | 29.64 / 28.77 (+3.47%) | -4274054.577854 | 576 |
| E10 Skew AA | 396.24 / 391.03 (+1.24%) | 1693.14 / 1661.32 (+1.71%) | 2, 3 | 6621536 / 6620300 | 24.81 / 21.82 (+7.95%) | -4212256.369083 | 610 |
| E11 X1-B DNA | 340.09 / 338.18 (-0.95%) | 1361.16 / 1349.62 (+0.73%) | 1, 3 | 3504680 / 3489488 | 14.14 / 13.21 (+6.62%) | -6662600.724338 | 62 |
| E12 X1-A AA | 487.14 / 484.35 (+0.57%) | 2437.52 / 2347.22 (+3.53%) | 2, 3 | 6691928 / 6706420 | 29.09 / 24.64 (+18.44%) | -4222936.500416 | 32 |

Each E task matched the corresponding V result and round count.
Preparation fell in 22/24 short and 16/18 longer pairs. The short
baseline preparation medians were only 0.18–0.50 s. All six short
case medians used more CPU by paired ratios. At 2.4 million, CPU fell
in 16/18 pairs but wall fell in 10/18. E8 and E11 took longer by
paired wall ratios despite lower CPU. **Not adopted.**

## Positive-transfer solver

S is `next/solve26`. The standalone [solver trial](positive-transfer-kernel-20261226.md#what-changes)
reschedules independent tree forks in blocks and separates donor work
from speciation. The phase is `dtl_linear_solve`, which includes worker
time. Its changes need separate assessment from process CPU and wall.

| Task and case | Wall s | CPU s | Wins (W, C) | RSS KiB | Solve s | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| S1 Mosaic DNA | 49.42 / 49.38 (-0.33%) | 122.37 / 122.44 (-0.04%) | 1, 1 | 3301264 / 3300532 | 40.96 / 41.28 (-1.28%) | -4897619.270828 | 134 |
| S2 Skew DNA | 45.71 / 44.03 (+4.00%) | 113.02 / 112.26 (+0.75%) | 3, 3 | 3212808 / 3212672 | 35.79 / 35.03 (+0.87%) | -4840026.643207 | 236 |
| S3 Mosaic AA | 64.92 / 66.48 (-0.99%) | 147.97 / 148.59 (+0.71%) | 1, 2 | 6159860 / 6160132 | 42.56 / 42.78 (-1.32%) | -4247785.231454 | 140 |
| S4 Skew AA | 57.50 / 60.24 (-4.67%) | 124.34 / 124.43 (+0.48%) | 1, 2 | 6061400 / 6059504 | 35.95 / 37.66 (-2.17%) | -4184545.299302 | 282 |
| S5 Mosaic DNA | 999.87 / 1005.76 (-0.59%) | 3946.60 / 3974.21 (-0.70%) | 0, 0 | 3435044 / 3466672 | 375.03 / 374.56 (+0.13%) | -4900616.792675 | 366 |
| S6 Skew DNA | 911.84 / 865.84 (+5.04%) | 3669.27 / 3685.35 (-0.44%) | 1, 0 | 3480380 / 3479756 | 276.59 / 270.27 (+2.28%) | -4842209.371501 | 392 |
| S7 Mosaic AA | 1544.28 / 1442.22 (+6.61%) | 6084.27 / 5995.57 (+1.46%) | 1, 1 | 6678432 / 6652988 | 364.38 / 370.98 (-1.81%) | -4250353.048296 | 328 |
| S8 Skew AA | 1619.31 / 1667.19 (-2.96%) | 6197.28 / 6157.82 (+0.64%) | 0, 1 | 6629388 / 6634864 | 295.49 / 320.97 (-8.62%) | -4186649.062856 | 376 |

**S1–4 are fitted restarts.** The `-fit1800` suffix denotes a ceiling.
All 32 processes took **43.49–67.06 s**, including warm-ups. They used
the frozen positive-transfer B states from tasks 1–4 of the
[25 December fitwall array](handoff-linux-20261225.md#one-hour-search) `137210332`.
A boundary fraction of `1e-15` triggered handoff after one evaluation.
All η profiles completed and accepted a positive value after 20 trials
on DNA or 21 on AA and one verification each. Final η in task order
was 0.00481218, 0.00158176, 0.00500026 and 0.00270034. No round
finished. Solve time fell in 4/12 measured pairs and wall in 6/12.

**S5–8 start from the original trees.** DNA completed 12 rounds and AA 14.
Solve, wall and CPU each fell in 2/4 pairs, on different subsets.
S6 saved 5.04% wall while using 0.44% more CPU. S7 saved 6.61% wall
despite a 1.81% slower solve. S8 used 0.64% less CPU but took 2.96%
longer. The [earlier fixed-tree CPU gains](positive-transfer-kernel-20261226.md#eight-worker-dtl-and-η-fitting)
did not translate into a consistent Linux process gain. **Not adopted.**

## Reproduction and audit

The receipt's `base` identifies the source at build time. The corresponding
`dated_lineage` entry maps that label to `now` at the time of the checks.
The `src`, `include`, `tests` and trial patch directories and `CMakeLists.txt`
were verified identical across each relabeling. Version metadata was
updated separately. Build and array are the job IDs in `build` and `job`.
Match the array ID and task number to the `job` field within `finished`.
For example, F8 is `137310324.8`. Plan, change and CLI values are SHA-256
prefixes for the plan, normalized patch and Linux executables.

| Series | Build / array | Build label → current | Standalone patch | Plan | Change | CLI A / B |
| --- | --- | --- | --- | --- | --- | --- |
| F | `137310323` / `137310324` | `f7490b23` → `f774cb80` | [freerate_sweep_work](../../benchmarks/streamed_spr/freerate_sweep_work.patch) | `341cf5e83bfd` | `b164a5b42610` | `50c4236cf40a` / `2d3907e7c6c0` |
| V | `137299405` / `137299406` | `b83bdcee` → `57c14313` | [branch_verify_bands](../../benchmarks/streamed_spr/branch_verify_bands.patch) | `29dc81d4fab9` | `babb6ca601b6` | `3da841f6b783` / `d00aa0b81f93` |
| E | `137306502` / `137306504` | `f7490b23` → `f774cb80` | [repeated_native_edge](../../benchmarks/streamed_spr/repeated_native_edge.patch) | `53874887be10` | `0d5b6556eb58` | `50c4236cf40a` / `0f130c188d25` |
| S | `137309166` / `137309167` | `f7490b23` → `f774cb80` | [positive_transfer_kernel](../../benchmarks/streamed_spr/positive_transfer_kernel.patch) | `870b2cfa249a` | `5805d1eb6918` | `50c4236cf40a` / `821d231f1be6` |

1. Follow the [Linux harness](handoff-linux-20261225.md#builds-and-reproduction).
   Verify the archive digest below before extracting into empty scratch.
   Allow only unique regular files in the [30-file inventory](handoff-linux-20261225.json).
   Reject absolute paths, traversal and links. Use Python 3.12 tarfile's
   data filter and verify every digest. Withhold `truth.nwk` for evaluation.
2. Build each arm separately with GCC 13.2, C++20 Release, the handoff
   include flag, default CPU dispatch and BEAGLE 4.1.0 at
   `615c85312953c7febffc0d79b213d060e5302412`. Apply only the listed patch
   to a clean B copy using `patch -p1 -F0`. The [normalized diff recipe](refine-linux-20261225.md#provenance-and-reproduction)
   concatenates `diff -u` in sorted relative path order with `a/` and
   `b/` labels. All four digests matched here from scratch copies of the
   affected files. To recover those files from `2a97bb3e`, reverse
   `sparse_conflict_rescue`, `freerate_sweep_work` and
   `verified_handoff_refine` in that order. For V also reverse
   `late_lg_clades` and `lg_rescore_integrated`. These reversals check
   the patch inputs only. Use the recorded build sources for timing.
3. Use eight bound physical cores (`-pe def_slot 8 -binding linear:8`).
   For each letter in `order`, replay that arm's `first_commands` entry with a fresh
   output directory and the corresponding external timeout for each
   launch. Set BIN to the arm and DIR to the receipt's `case`. Use
   TYPE and MODEL of `dna` and `GTR+R4` or `aa` and `LG+R4`.
   Set CAP and WALL to the listed limits. Supply
   extra arguments only for S1–4.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
mkdir result
env time -f '%e %U %S %M' -o result/time "$BIN" infer \
  --species-tree "$DIR/species.nwk" --gene-tree "$DIR/$TREE" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype "$TYPE" --model "$MODEL" --reconciliation DTLX \
  --parameter-mode ml --threads 8 --seed 0 --root-search all \
  --root-support off --traceback-mode off --topology-moves spr \
  --spr-radius 0 --spr-staging radius4-adaptive --spr-batching on \
  --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations "$CAP" --max-rounds 100000 --max-wall-seconds "$WALL" \
  --profile-timing result/timing.json --prefix result/aioi \
  --progress-log result/progress.jsonl --progress-interval 10 \
  --freerate-scale-step off "$@"
```

Use `TREE=start.nwk` except for S1–4. Those require the archived
`fit.nwk` with lengths and `fit.json` with duplication, transfer and
loss in that order, written with Python's default `json.dumps` and LF.
The four tree digests and four reconstructed rate file digests matched
`runs["next/solve26"]["replay"]` against the earlier `fitwall` B returns.
Use `TREE=fit.nwk` and pass `--dtlx-boundary-wall-fraction 1e-15`,
`--dtl-parameters "$DIR/fit.json"`, `--free-rate-rates` and
`--free-rate-weights` exactly as in `first_commands`. DNA also takes
`--frequencies` and `--exchangeabilities`. A fresh wall run may reach
a different state. The other replay entries are unused here.

The Linux audit rechecked upload hashes, task archives and their members.
It compared returned stdout with the saved results. The compact receipt
has **42/42 finished tasks** and empty exception lists. For every task
`diff` is empty across all rows, including warm-ups, for scores, reported
search work and stop, tree with lengths, trace, model, rates and RF.
Separately, `differences` is empty for hashes of the raw scores, search,
model and reconciliation state sections. The largest absolute final
reconciliation difference was 1.46 × 10⁻¹⁰ against a 10⁻⁶ tolerance.

Local checks reproduced all 126 wall, CPU and RSS summaries and the 42
phase summaries from 316 records. Split consecutive records into pairs,
index each by arm, apply the warm-up rule and compute arm medians, median B/A and counts
of `B < A` for each metric. Use the same procedure on `phases`. Compare
science fields and digests before removing warm-ups. The six start RF
values were reproduced with DendroPy 5.0.8 on unrooted trees.

| Verified SHA-256 | Digest |
| --- | --- |
| [Unchanged receipt](weekend-fit-20261226.json), 718,931 bytes | `4d81df9ec499b5c3fc903103525051038120b3097fa21353023d6c89b501db71` |
| Six-case input archive | `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` |
| Ordered inventory with final LF | `2120d1def46b6a8b52377736a9bd2e0bfd1da9be22c1fef72b44f9c368ebc538` |
| Earlier etahour plan, provenance only | `cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6` |

## Local Release checks

Fresh scratch builds of **0.1.63-dev** at the supplied `2a97bb3e` used
macOS 27.3.1 arm64, AppleClang 21.0.0, CMake and CTest 3.31.8 and the
same CPU BEAGLE revision. In this source copy, `aioi --version` reported
`commit=unversioned`, schema 0.1.0 and spec 0.3.0.
All 21 preserved specification files matched their manifest.
Development references used Python 3.12.16, NumPy 2.5.4, SciPy 1.18.1
and jsonschema 4.26.0. Use a new BUILD per row and BG for BEAGLE source.
Pass `-DPython3_EXECUTABLE="$PY"` through `"$@"` only with REF on.
BENCH adds the benchmark correctness tests.

```sh
cmake -S . -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_BUILD_BENCHMARKS="$BENCH" \
  -DAIOI_ENABLE_REFERENCE_TESTS="$REF" "$@"
cmake --build "$BUILD" --parallel 4
ctest --test-dir "$BUILD" --parallel 4 --output-on-failure
```

| BENCH | REF | CTest jobs | Passed / run | Failed | Exit | Elapsed s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| OFF | OFF | 4 | 86/86 | 0 | 0 | 142.27 |
| OFF | ON | 4 | 106/106 | 0 | 0 | 186.94 |
| ON | OFF | 4 | 91/91 | 0 | 0 | 145.53 |
| ON | ON | 4 | 116/116 | 0 | 0 | 146.79 |

All four configurations and builds succeeded. No CTest failed, timed
out or skipped. The reference subsets passed 20/20 and 25/25. Each
automatically skipped one Linux-only GNU time collector subtest on macOS.
Each FreeRate reference run checked 15 fixed cases (maximum absolute error
1.88 × 10⁻⁹), nine invalid cases and two ML fits with zero replay
error. Each build emitted 100 compiler warnings, including 51 signedness
conversions and 23 shadowed names. CTest recorded one CMP0054 developer
warning per default suite and two per expanded suite.

## Limits and related checks

Matching arms establish reproducibility at these budgets. The
[interim 0.1.62-dev audit](weekend-first-20261226.md#freerate-fit-limits)
found two independent LG+R4 pruning failures at 10⁻⁷ nat. Uniformization
minus the fitted score was −1.531 × 10⁻⁶ on Mosaic AA and −1.205 × 10⁻⁶
on Skew AA. Shared transition matrices can preserve agreement across
builds. The [separate experimental correction](protein-transition-speed-20261226.md)
passed those cases. Neither this Linux comparison nor the local CTests
establish a production fix. The [subsequent integration checks](sparse-conflict-rescue-adoption-20261226.md#local-verification)
at `b7f20c6e` passed 52/52 focused native, 5/5 reference and 24/24
sanitizer tests. Those checks are separate from the full Release suites above.

These capped runs establish neither convergence nor equal-time accuracy.
The [six earlier normal endpoints](handoff-endpoints-20261226.md) used
different builds and no internal wall limit. The [interim five-method
regression](weekend-first-20261226.md#installed-five-method-regression)
completed 112/112 JC DNA fits within 60 s per fit
each for GeneRax DL and DTL and aioi DL, DTL and DTLX, with zero missing,
failed, partial or timed-out fits. That 0.1.62-dev result supplies no
GeneRax comparison for these large cases. Final 0.1.63-dev Linux and
five-method verification are separate from this report.
