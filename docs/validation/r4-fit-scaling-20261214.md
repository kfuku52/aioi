# First compact GTR+R4 fit and joint weight refinement

## Decision

Defer row normalization during the initial rate screens and quasi-Newton
trials of a compact GTR+R4 coefficient fit. A row inherits both child
log scales. If its maximum is at least 2⁻⁶⁴, the two unscaled children
used at the next node can cost at most 128 additional exponent bits.
The linear kernel already checks an 800-bit width bound. A zero row
retains its original handling. Trials requiring log-domain categories
keep their original scaling.

Before the coordinate sweep, rescore the incumbent with the original
normalization. Then refine the three log weight ratios jointly for
up to 16 quasi-Newton iterations. The fourth weight anchors the ratios.
Changing any weight changes the normalization shared by all four rates.
A joint update can recover likelihood left by single-coordinate steps.
Keep the best evaluated state and charge the rescore and all proposals
to the existing evaluation and time budgets. The available budget can
interrupt any of these phases.

This path requires the initial R4 screens and an active compact GTR
workspace. The CLI screens unsupplied four-category FreeRate starts
from 1,000 tips. Later fits, LG+R4, noncompact fits and fixed-parameter
evaluation retain the previous policy. A change in floating-point
rounding can change gradient estimates and the optimizer trajectory.
We compared independently rescored endpoints and RF distances, and
tracked differences in the search records.

## Final build on December 14, 2026

The [individual results](r4-fit-scaling-20261214.json) compare the
same inputs on each side. Each Shirokane job used one host and eight
bound physical cores. RAM below is the maximum process peak RSS.

| 10,000 tips, GTR+R4 | Runs per build | Wall s | Fit s | Peak MiB | Δ log L | Tree RF | Truth RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Kew 4471, fixed tree | 2 | 68.44 → 44.75 | 64.79 → 41.07 | 3916.1 → 3916.1 | +21.57245 | — | — |
| Simulation B, DTL, one SPR round | 1 | 150.54 → 143.89 | 39.36 → 31.13 | 1879.3 → 1876.6 | +0.000291 | 0 | 112 → 112 |

* Job 135789971.1 on node-257f5 completed 4/4 coefficient fits. In execution
  order, wall seconds were 72.51 (control), 43.41 and 46.09 (candidate),
  then 64.37 (control). Mean wall time fell 34.6% and mean CPU time
  fell from 320.14 to 200.71 s despite using 2,145 vs 1,965 evaluations.
  Mean competing load was 1.30 → 1.17 cores. Replayed sequence log L
  rose from −1,521,939.91039 to −1,521,918.33795.
* Job 135789972.23 on node-732cd ran the candidate first. Both searches
  reached the one-round limit before the 2,000,000 evaluation or
  2,200 s wall limit. CPU time was 444.52 → 357.64 s. Competing load
  was 1.28 → 2.11 cores. The 4.4% elapsed reduction is one observation.
  Both accepted one SPR move, with unrooted RF 8 from the starting
  tree and RF 112 from the true tree (initial RF 120). The action
  sequence matched. The recorded scores, branch updates (111,995 →
  112,001), evaluations (1,994,125 → 1,993,756) and byte-level traces
  differed. Joint log L rose from −2,818,408.002024 to −2,818,408.001733.
  This comparison does not establish time to ordinary stopping or
  performance under DTLX.

### Mac accuracy checks

All five candidate fits completed within 4,096 evaluations and used
compact classes. Fresh scores matched the retained state within
10⁻⁷. The Mac was busy, with a one-minute load average above 200 on
12 logical CPUs during part of the work. These comparisons use
likelihood and evaluation counts. Timings are retained for audit.

| Fixed tree | Control evaluations | Candidate evaluations | Replayed Δ sequence log L |
| --- | ---: | ---: | ---: |
| Kew 4471, 10,000 | 1968 | 2084 | +119.964070 |
| X1 B, 10,000 | 1978 | 2079 | +115.303625 |
| Simulation B, 10,000 | 1556 | 1573 | −9.31 × 10⁻¹⁰ |
| Kew 4471, 502 | 1749 | 1469 | −4.51 × 10⁻⁹ |
| OG0000042, 502 | 1227 | 1265 | +1.46 × 10⁻¹⁰ |

The OG probe stopped exactly at 1,227 and 1,264 evaluations when capped
there. It completed at 1,265 with the same independently verified score.
The 502-tip checks explicitly opt in to the compact fit. The default
CLI start screen requires at least 1,000 tips.

## Reproduction and interpretation

* The control was Aioi 0.1.57-dev at `811b8114`. Each experiment changed
  only the indicated fitting strategy. Release builds used Apple Clang 21
  on an M2 Max or GCC 13.2 on Shirokane x86-64. OpenMP was limited to
  one thread. Each Shirokane comparison bound its processes to the
  same eight distinct physical cores. Other processes could use them.
* The two 502-tip alignments were Triphyophyllum OG0000042 (1,503 DNA
  sites or 501 amino acids) and Kew locus 4471 (1,416 or 472).
  All other trees had 10,000 tips. Kew 4471 and 4757 (195 amino acids)
  are empirical. Simulation B had 768 nucleotides or 256 amino acids.
  The additional X1 simulations used 1,536 nucleotides in B and 768
  amino acids in A. The Kew 4471 model probe uses the original fixed
  tree with branch lengths. The start of the inference benchmark differs.
* The [probe](../../benchmarks/cpu_budget_r4/README.md#fast-fixed-tree-model-fit)
  was called with `alignment.fa gene.nwk aa 4096 8 classes` or its DNA
  equivalent. The 502-tip tests requested one worker and explicitly
  enabled classes. Production inference chooses its own backend.
  The measurement harness used the same additional argument before
  the probe gained argument validation and a field reporting class use.
  Probe wall time includes input, initial scoring and an independent
  BEAGLE evaluation after releasing the fitting workspace. Fit time
  covers only the coefficient optimizer. Fixed trees give no RF evidence.
* Inference used `infer --parameter-mode ml --threads 8 --seed 0`,
  fixed rooting, radius-four SPR, no seed search, staging, batching,
  root support or traceback. Kew used sequence likelihood alone.
  Simulations used DTL. The recorded arguments, hashes and individual
  measurements accompany the tables. The final trees and fitted
  coefficients were rescored by the control with `evaluate` at fixed
  parameters. All unrooted RF distances use the full label set.
  Between-tree RF compares the two estimates. Truth RF is available
  only for simulations. Higher log likelihood is better.
* Arrows run from control to candidate. Times are process wall seconds
  averaged over the indicated number of runs per binary. Positive savings
  indicate a speedup. Memory is the maximum process peak RSS in MiB.
  Load estimates use busy time on the pinned CPUs less process CPU time,
  divided by wall time. Mac runs shared the machine without pinning.
  Fixed-fit replicates include reversed orders. Single pairs, particularly
  small differences in end-to-end times, are descriptive.

## Why the broader shortcuts were dropped

The following experiments preceded the DNA-only change. They are
separate from both the final build and the published comparison.

1. **LG throughout the fit.** On the Mac, the first three paired
   protein fits fell from 43.30 to 31.65 s (10,000-tip Kew 4471),
   13.64 to 11.64 s (502-tip OG) and 10.68 to 9.56 s (502-tip Kew).
   Two runs per binary reached nearly identical likelihoods. On X1 A,
   the log likelihood instead fell by 17,119.28. A fresh calculation
   confirmed the difference. The fitted weight on the slowest
   category moved from 0.224 to 0.102. Reject this policy.
2. **Restore ordinary scaling for the coordinate sweep.** The GTR
   pilot gained 3.375 log units on the Mac Kew 4471 fixed tree,
   but lost 26.368 on X1 B. The corresponding Shirokane Kew trial
   lost 427.830 despite a 35.0% wall reduction. Five extra joint
   iterations over all coefficients before the sweep still lost
   27.640 on X1 B. In contrast, refining the weights together
   after the sweep gained 115.304 there.
3. **Only defer scaling during the final coordinate sweep.** This
   preserved the sensitive gradient phase. On Mac X1 A it restored
   the control likelihood within 8.6 × 10⁻⁸ at 902 evaluations,
   with 1,087 vs 1,076 CPU seconds. On Shirokane Kew protein, the
   apparent 10.0% average wall saving includes a slow first control
   (62.71 s). Both candidates (50.94 and 50.69 s) took slightly
   longer than the second control (50.25 s). We did not establish
   a consistent benefit for LG.
4. **Joint weights with the broader LG change still enabled.** In
   a separate Shirokane GTR Kew allocation, two runs per binary
   averaged 130.58 → 80.86 s, peak 3,920.79 → 3,920.86 MiB and
   Δ log L +21.572. We removed the LG change and measured the
   resulting build separately. The repeated fit has a different
   host and load.

### Exploratory search limits and data quality

The [pilot records](r4-fit-scaling-20261214-pilots.json) include the
unsuccessful approaches. In these files, `base` denotes the control,
`skip` the respective trial, and `busy` the estimate of competing cores.
The Mac strategy names are `lg` (defer LG throughout), `checked` (restore
scaling before coordinate refinement), `restart` (five additional joint
iterations), `weights` and `weighted` (joint weight refinement), and
`late` (coordinate sweep only). The Linux combined build used the LG
shortcut and the checked DNA variant. Only `scale-gtr` and the Mac
`gtr` binary represent the final implementation.

The short pilot jobs used 479,001 evaluations for protein or 562,001
for DNA with a 2,400 s ceiling. All 20 stopped at the evaluation
limit before any topology change. On both Kew protein inputs no
coefficient fit ran. The short Kew DNA runs also bypassed the compact
kernel. None of these three controls measures the shortcut.

The other 18 pilot searches each accepted one move. Shirokane allowed
one round, 2,000,000 evaluations and 2,200 s. Mac allowed one round,
1,500,000 evaluations and 1,200 s. With the two final DTL runs included,
40/40 inference processes produced partial endpoints at planned limits,
26 by evaluation count and 14 by round, with no ordinary completions,
wall timeouts, missing endpoints or execution failures in the analyzed
pairs. Each pair matched on action order and RF was zero between
estimates. All 40 control replays agreed within 10⁻⁸ with the score
of their own endpoint.

The fixed-tree records contain 24/24 completed Linux fits and 52
distinct completed Mac fits, including controls shared across trials.
One additional Mac repeat was interrupted when the optional repeat
queue was stopped during high load. Subsequent optional repeats were
not launched. An initial exploratory Mac build with a missing compiler
definition was replaced and excluded. One dynamic library loading
failure before inference was rerun with the installed binaries.
There were no changes to the published benchmark binaries or results.

### Tests

Final Release CTest passed 111/111 including reference tests on the
Mac (50.73 s), and 78/78 native tests on Shirokane (54.35 s, build
135789970). The mixed-density GTR test compares a complete fit with
an independent traversal. The [standing five-method suite](../five_method_comparison.md)
checks the JC path separately.
