# FreeRate gradient and line-search work on 10,000 tips

26 December 2026 JST · aioi 0.1.62-dev · snapshot `145c8c14` · M1/M4/M6 ·
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15 · RQ-08–12

[Independent patch](../../benchmarks/streamed_spr/freerate_sweep_work.patch) ·
[Previous fit work](fitted-model-work-20261225.md) ·
[Earlier grouped projections](complex-fit-20261225.md)

**The isolated fitter used less CPU in all 24 measured Mosaic and Skew
pairs.** Taking the median across two datasets and two starting states
gave 19.0% CPU savings for GTR+R4 and 17.0% for LG+R4. Across all eight
combinations the median was 15.4% for gradient CPU, 26.3% for line-search
CPU and 16.1% for fit wall time. Wall time fell in 22 of 24 pairs. All fixed-tree fit
outputs and work counts matched.

**All four CLI prefixes took longer on this Mac.** The pairs matched
on scientific results, charges and trace bytes. Reconciliation counters
varied with worker scheduling in a separate unchanged-build control.
These results support testing the patch on Linux. They do not establish
an end-to-end speedup.

## Where the time goes

In the supplied `rates4-summary.json`, the four `runtime/plain` one-hour
searches on eight physical Xeon 6966P-C cores all returned partial results.
Mosaic and Skew completed 57 and 50 rounds with DNA, 38 and 36 with protein.
Their sequence fits took 891 and 869 s for GTR+R4, 742 and 648 s for LG+R4.
The corresponding gradient / line-search times were 533 / 221, 518 / 222,
349 / 259 and 312 / 208 s. These inclusive scopes can nest. The 6,840 s
of Mosaic DNA `native_prepare` includes concurrent worker clocks and work
outside parameter fitting. The [X1 endpoints](handoff-endpoints-20261226.md)
and the [Linux trials](handoff-linux-20261225.md#fitted-model-work) concern
other builds or inputs. All comparisons here use fresh runs.

In a separate instrumented baseline I timed transition cache misses, DNA
row combinations including projection, grouped LG projection and LG
combination inside `prune_category`. Percentages divide summed intervals
by summed worker elapsed time in that routine, including waits. These are
approximate cost shares with timer overhead. I used per-thread differences
of `CLOCK_UPTIME_RAW` accumulated by category, timing cache miss handling
through key installation and both LG children together. I counted one row
per child-class pair at the parent. These probes used Mosaic and the same
fixed-tree caps as the paired process CPU tests below.

| State | Matrix fills per score | Combined rows per score | Matrix % | DNA rows % | LG project % | LG combine % | Zero / all categories | Unique positive / positive |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| DNA start | 73,731 | 11,766,592 | 5.3 | 84.4 | — | — | 16 / 448 | 428 / 432 |
| DNA refit | 73,378 | 11,657,539 | 2.2 | 89.1 | — | — | 15 / 336 | 321 / 321 |
| AA start | 66,937 | 9,922,006 | 16.3 | — | 48.0 | 26.2 | 12 / 96 | 77 / 84 |
| AA refit | 73,268 | 10,980,184 | 16.2 | — | 51.0 | 26.1 | 3 / 96 | 93 / 93 |

Counts average over all scores, summed across categories. Rows cover only
the indicated kernels. The logical `native_matrices` counter cannot distinguish
hits from fills. For each fixed tree the diagnostic keyed categories by
binary64 effective rate, scaling mode and a SHA-256 of the frequencies, Q,
eigenvalues and eigenvectors. Changing one weight can change every effective
rate. No positive key repeated in either refit. This ruled out relying on
cross-trial reuse for the main saving. The [stencil trials](r4-score-trajectories-20261123/free-rate-stencil.md)
also show why changing the finite differences could change budgeted results.

## Change and dispatch

The snapshot already has grouped class projections, projected DNA storage
and forest planning. The earlier complex fit trial found mixed results
from widening spectral sums alone. Here the LG transition code first
forms the 20 × 20 table of eigenvector entries times decay factors.
A projection then shares each loaded column across independent source
rows. Each decay product is computed once for all 20 destinations. The
measurements below cover the changes together and cannot establish an
isolated speedup for any one kernel.

* In the fixed model fitter’s `PatternBand`, batches of up to 128 class rows keep
  scalar logarithms out of the vector product and projection loop. Each
  row first adds its inherited scales, divides by the same positive maximum
  when required and adds the same scalar logarithm before any parent reads it.
  The maximum is over nonnegative products. Only its value is used. A zero
  row retains its impossible scale. Initial GTR trials compile a separate
  deferred path with the existing 2⁻⁶⁴ threshold and a short list of rows to
  update. Scalar refinement and refits keep per-node scaling.
* On a full-pattern split, LG spectral misses at finite distances above
  10⁻⁸ with cached eigenvector columns reuse the internal projection kernel.
  The first product is stored before the dot product. AppleClang 21 arm64
  rounds the first 16 products separately and fuses the last four, in order.
  It processes pairs of rows and handles an odd tail. Short distances,
  zero lengths and unavailable columns keep the previous transition routine.
* On the ordered GNU 13 x86-64 Release build, runtime AVX-512F enables
  four internal LG rows at once with exactly 8 + 8 + 4 destinations per
  row. Every sum is in ascending state order with `-ffp-contract=off`.
  The existing AVX pair and single-row paths handle the remainder.
  Without AVX-512F the old LG matrix fill and projection stay in use.
  Tip masks retain their column or full reduction paths.
* For a zero rate every edge is an identity. The root partial is exactly
  the bitwise intersection of tip masks. The scale is zero for a nonempty
  intersection and negative infinity otherwise. Only a full-pattern split
  with the expected binary tree size and no log-space categories uses this
  shortcut. Both workers for that category take the same branch. Only the
  consumer writes its root column. Tied categories still have distinct
  columns and weights, and the mixture folds in original pattern order.

The ordered row changes use the existing `AIOI_ORDERED_R4` gates. The target
route is a rooted shared native double fit, four FreeRate categories, no +I,
site blocks or explicit memory limit. Eight workers require at least 8,192
tips and 128 patterns. Forest planning here uses eight requested threads,
default FP controls, no CPU limit and at most 2,048 patterns, at least 512
for DNA. Apple LG here exceeds 5,120,000 tip × pattern cells. Failed forest
planning retains the existing two-band fallback. The tiled code also covers
existing eligible grouped projections outside a forest. For grouped LG,
the existing filter needs a nonzero rate, at least eight parent rows and
child projections within 2 MiB. For grouped DNA outside the projected
traversal the tiled path needs 32 parent rows and 512–2,048 patterns in
the band. Apple can evaluate two initial DNA gradient points at once
using four workers each. Instrumented
Mosaic start used 92 such DNA scores and 20 eight-worker scores. Its refit
and both LG probes used eight-worker forests throughout. The targeted Linux
eight-thread build normally evaluates one model at a time.

Additional fixed scratch includes up to 128 doubles and 128 byte indices
for row scales and 400 doubles for LG spectral weights. There is no new
heap cache. Existing allocation recovery, log-space pruning, ordered
comparisons, evaluation charges, deadline checks, incumbent restoration
and verification remain in place. No branch, SPR or optimizer code changes.

## Matched DTLX prefixes

Paired costs read A / B. A is the supplied snapshot. B adds only this patch.
Each case has 1,000 species and 10,000 genes with 1,536 distinct DNA
patterns or 768 distinct AA patterns. Gap fractions are 3.606% and 3.609%
for Mosaic and Skew DNA, 3.587% and 3.581% for Mosaic and Skew AA.
Each process used a fresh output directory. A ran Mosaic DNA, Mosaic AA,
Skew DNA and Skew AA, then B ran in reverse order. One observation per arm, no CLI warm-up. Builds, tests
and exploratory probes overlapped some runs on this shared Mac. Work and
output equivalence are the purpose of these prefixes. The timings cannot
isolate a whole-search speedup.

| Case | Wall s | CPU s | Peak MiB | Fit s | Gradient s | Line s | Scalar s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 116.68 / 296.23 | 291.88 / 316.23 | 4,095.8 / 4,128.7 | 24.03 / 27.97 | 15.42 / 18.54 | 2.52 / 3.19 | 6.85 / 6.83 |
| Skew DNA | 207.69 / 249.79 | 354.39 / 341.36 | 4,037.9 / 4,048.2 | 28.01 / 23.91 | 16.44 / 13.88 | 5.38 / 4.82 | 10.93 / 8.94 |
| Mosaic AA | 519.53 / 756.58 | 1,447.30 / 1,303.02 | 7,014.9 / 6,926.6 | 220.46 / 269.95 | 132.08 / 175.98 | 55.53 / 62.90 | 32.44 / 30.22 |
| Skew AA | 383.15 / 411.03 | 1,284.61 / 1,209.61 | 7,002.9 / 6,926.3 | 119.33 / 112.90 | 72.20 / 69.70 | 24.95 / 24.41 | 21.85 / 18.43 |

Wall, CPU and peak RSS cover the entire process. Fit and its subphases
are inclusive wall seconds. Scalar refinement can itself call gradients
and line searches, so these columns cannot be added. Batches count
independent gradient trial dispatches. J is the sum of the sequence log
likelihood and log reconciliation likelihood with zero prior. SHA-256 prefixes identify the matched length-bearing tree
and the complete ordered search trace.

| Case | Evaluations | Branch updates | Fits / gradients / lines / batches | Trace rows | Sequence | J | Tree / trace SHA-256 prefixes |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Mosaic DNA | 1,200,000 | 57,187 | 1 / 38 / 38 / 518 | 9 | -4904852.143548900 | -4934514.489639613 | `8ee4c64317f0` / `5a0d2ca1ec22` |
| Skew DNA | 1,199,999 | 57,048 | 1 / 47 / 47 / 560 | 9 | -4840133.933852081 | -4879308.904660148 | `f1a6abb16e7c` / `c4d5a1b9c693` |
| Mosaic AA | 1,200,000 | 58,502 | 2 / 56 / 56 / 0 | 16 | -4257255.573987511 | -4286916.568898957 | `2acc548d4dfc` / `18dde8d23545` |
| Skew AA | 1,200,000 | 57,937 | 2 / 46 / 45 / 0 | 14 | -4186401.581971080 | -4225582.934339565 | `2a63132db006` / `aaa06a1aa97c` |

B was slower by whole-process wall time in all four pairs. Process CPU
fell in three and rose on Mosaic DNA. Fit wall rose on Mosaic and fell on
Skew. Large differences occurred outside the edited code. For example,
Mosaic DNA branch optimization alone rose from 53.55 to 175.68 s with
57,187 branch updates on both sides. Mosaic AA spent 299.08 / 486.62 s
outside the sequence fits. Overlap, variable CPU availability and the
counters below prevent attribution to the patch. The separate estimator
runs remove branch and SPR work from the comparison.

All eight CLI returns were feasible partial results on `max-evaluations`
(exit 6). No missing, failed or timed-out runs. Each completed one round.
The η-zero boundary used 900,000 charges. Main search started and the
3,510 s local deadline never fired. T was 0.1 and η was zero at return.
No main joint refit started. The AA cases each include a second sequence
fit. Skew DNA stopped one charge below its cap in both arms.

I compared all bytes of the tree, trace and species-quality table, plus
all 78 counters and the call and unwind counts of all 82 phases. Within
each run stdout, report and diagnostics were identical. Across builds
the substitution parameters, scores, reconciliation state and search
budget matched.
The reports also included the same 1,005 advisories per
run, 1,000 of them species-specific complete-detection warnings.
The maximum absolute final reconciliation difference was 1.82e-11. Progress timestamps and sampling counts vary.

### Difference in reported reconciliation work

The strict comparison of every field **failed** on reconciliation
counters. All sequence counters and fit call counts matched. I kept
the differences in the audit and checked their relationships separately.
The only differing report field beyond paths, time and RSS was
`solver.current_parameter_generation_solves.structured`. Deltas are B minus A.

| Case | Structured A / B | Tree solves A / B | Δ solves | Positive calls A / B | Positive rows A / B | Δ positive rows | Exact counters / 78 | Exact phases / 82 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 185,997 / 185,184 | 449,369 / 448,556 | -813 | 35,013 / 35,012 | 65,215,425 / 65,212,428 | -2,997 | 74 | 78 |
| Skew DNA | 128,195 / 129,008 | 372,870 / 373,683 | +813 | 8,243 / 8,242 | 14,029,908 / 14,027,910 | -1,998 | 74 | 78 |
| Mosaic AA | 262,250 / 260,890 | 525,593 / 524,233 | -1,360 | 36,453 / 36,443 | 67,817,020 / 67,799,038 | -17,982 | 74 | 78 |
| Skew AA | 163,725 / 164,610 | 407,280 / 408,165 | +885 | 9,065 / 9,068 | 15,672,268 / 15,678,262 | +5,994 | 74 | 78 |

The structured delta also equals the changes in `dtl_tree_solves`
and `dtl_recipient_calls` and in the call counts for `dtl_linear_solve`,
`dtl_tree_solve` and `dtl_recipient_aggregation`. The change in
`dtl_recipient_positive_calls` equals the change in
`optimized_recipient_positive` calls. My hypothesis that the row delta
would equal 1,998 times the positive call delta held on Skew but failed
on both Mosaic cases. Mosaic DNA lost one net call and 2,997 rows.
Mosaic AA lost ten net calls and 17,982 rows. The
[`recipient_means` code](../../src/reconciliation/undated.cpp) counts
exceptional rows, a variable subset of 1,998 nonroot rows per call.
Every unwind count matched,
including eight each in DTL backend, certificate and tree factorization.
These differences preclude treating process cost as identical measured work.

A control using only A reproduced this behavior. In
[`score_distinct`](../../src/reconciliation/undated.cpp)
workers dynamically claim groups. Lane zero uses the caller's model.
The other lanes use private models and these asynchronous tasks do not
merge the thread-local timing counters. Consequently the reported
count can change with lane assignment.

To reproduce, construct `UndatedDtl` from Skew AA's supplied species
tree and mapping, complete detection, D/T/L = 0.1/0.1/0.2 and default
options. Collect the first twelve consecutive 8,192-move blocks from
`SprCandidates(start, 4)`. Use one fresh `SprDtlNeighborhood`
workspace per pass, with one worker once then eight workers five times.
Start a `TimingSession` after construction, call `score` on each block,
concatenate the values and compare the doubles bytewise.
All 98,304 scores matched in all six passes (SHA-256 prefix
`098e700c4aa2`). The serial pass recorded 26,229 tree solves and 15
positive calls. The five eight-worker passes recorded 1,540, 1,372,
877, 1,593 and 2,217 solves, and 1, 2, 1, 2 and 3 positive calls.
The same effect appeared on just the first Skew block.

Repeating the 12-block test on Mosaic AA also gave identical scores
(`be005f707203`). Serial tallies were 29,382 solves, 126 positive calls and
234,765 exceptional rows. With eight workers the five solve counts were
1,662, 1,752, 1,985, 1,872 and 1,731. The positive calls / rows were
2 / 3,996, 8 / 12,987, 8 / 15,984, 5 / 9,990 and 9 / 15,984. This directly
reproduces different row counts at equal calls and the converse. The
controls support a scheduling explanation but cannot recover aggregate
worker counts from either CLI report. No solver change is included.

## Fixed-tree controls

Starts use the supplied tree and default parameters with initial start
screening. Refits use the A prefix's returned tree, branch lengths and
fitted substitution parameters with screening off. They test later
gradient and line-search work with ordinary scaling. The X1 controls
have no gaps. They also differ in tree and sequences, so this contrast
cannot isolate a gap effect. Only the CLI pairs include reconciliation,
branch sweeps or SPR. Fixed-tree times measure `fit_sequence` alone.

Each case and state used one process per arm. Only one arm computed
at a time. Each call constructed a fresh estimator, reset to the same parameters
and score, and used eight requested workers with pattern classes.
A first pair warmed both arms. Three paired calls followed with order
reversed after each pair. Mosaic and Skew DNA refits and all AA starts
began AB. The remaining cases began BA. Measurement excludes only the
warm-up. The repeats began after the last CLI run and did not overlap
other benchmarks here. Values are arm medians, with savings computed as 100 times
one minus the median of paired B/A ratios. Wins count lower B times
out of three for each metric. Peak RSS covers the process including the
fresh BEAGLE check. G and L count gradient and line-search calls.
Phase CPU includes workers via process-clock differences.

| Case | State | CPU s | Saved % | Wall s | Saved % | CPU / wall wins | Peak MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | refit | 11.461 / 9.162 | +20.2 | 3.397 / 2.872 | +24.3 | 3 / 3 | 4,375.0 / 4,352.8 |
| Mosaic DNA | start | 6.897 / 5.543 | +18.5 | 2.623 / 2.072 | +17.6 | 3 / 2 | 4,392.6 / 4,388.6 |
| Skew DNA | refit | 11.503 / 9.253 | +19.6 | 3.013 / 2.258 | +15.5 | 3 / 3 | 4,371.7 / 6,743.9 |
| Skew DNA | start | 7.016 / 6.023 | +16.6 | 2.125 / 1.987 | +13.5 | 3 / 2 | 4,395.0 / 4,390.4 |
| Mosaic AA | refit | 18.050 / 15.051 | +17.1 | 3.955 / 3.519 | +11.0 | 3 / 3 | 10,122.7 / 10,061.8 |
| Mosaic AA | start | 16.591 / 13.811 | +16.8 | 3.755 / 3.133 | +16.6 | 3 / 3 | 10,122.3 / 10,120.0 |
| Skew AA | refit | 18.385 / 14.980 | +17.9 | 3.989 / 3.113 | +20.2 | 3 / 3 | 10,121.5 / 10,121.8 |
| Skew AA | start | 17.880 / 15.052 | +16.8 | 4.131 / 3.493 | +15.5 | 3 / 3 | 10,118.8 / 10,075.8 |
| X1-B DNA | start | 5.691 / 5.011 | +13.6 | 1.633 / 1.528 | +7.1 | 3 / 3 | 2,756.5 / 2,759.0 |
| X1-A AA | start | 12.239 / 10.992 | +10.2 | 2.414 / 2.255 | +3.5 | 3 / 3 | 5,451.1 / 5,451.7 |

| Case | State | Gradient CPU s | Line CPU s | Calls G / L | Fit log likelihood | BEAGLE Δ | CPU saved by pair % |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | refit | 8.580 / 6.967 | 2.858 / 2.195 | 3 / 2 | -4904848.485919055 | 0 | +20.8 / +20.2 / +14.5 |
| Mosaic DNA | start | 5.520 / 4.526 | 1.048 / 0.686 | 4 / 3 | -6577075.325692160 | 9.3e-10 | +22.7 / +14.7 / +18.5 |
| Skew DNA | refit | 8.545 / 7.118 | 2.871 / 2.134 | 3 / 2 | -4840130.378860092 | 0 | +19.6 / +17.0 / +20.5 |
| Skew DNA | start | 5.624 / 4.942 | 1.051 / 0.743 | 4 / 3 | -6507044.247237925 | 9.3e-10 | +19.6 / +16.6 / +12.7 |
| Mosaic AA | refit | 9.374 / 7.950 | 8.674 / 7.099 | 1 / 1 | -4257255.572890065 | 9.3e-10 | +17.1 / +17.5 / +14.2 |
| Mosaic AA | start | 12.894 / 11.017 | 2.113 / 1.437 | 2 / 1 | -5356814.486008835 | 0 | +16.8 / +17.1 / +15.9 |
| Skew AA | refit | 9.154 / 7.532 | 9.213 / 7.447 | 1 / 1 | -4186401.581704547 | 0 | +19.3 / +17.9 / +16.5 |
| Skew AA | start | 12.480 / 10.736 | 3.656 / 2.784 | 2 / 1 | -5268623.313784239 | 9.3e-10 | +16.8 / +15.8 / +19.7 |
| X1-B DNA | start | 4.911 / 4.302 | 0.490 / 0.395 | 4 / 3 | -6936087.007669227 | 0 | +14.2 / +13.6 / +10.6 |
| X1-A AA | start | 8.774 / 8.128 | 2.193 / 1.784 | 2 / 1 | -4345376.235638660 | 9.3e-10 | +9.9 / +10.2 / +10.2 |

Caps were 112 for DNA starts, 84 for DNA refits and 24 for AA. All 80
calls including warm-ups reached their exact cap with a partial fit.
All eight results per case and state matched at 17 digits on starting
and fitted scores, optimizer parameters, Q, rates and weights, with
identical work counters and phase calls. The independent score was
recomputed once per arm on the common returned model. BEAGLE Δ is
the absolute difference from that score, checked against 10⁻⁷. Both
processes exited normally in all ten comparisons. No missing results,
timeouts or runtime warnings. The two ungapped starts saved 13.6% and
10.2% CPU. Across all ten comparisons B used less CPU in all 30 measured
pairs for the fit, gradient and line search separately. It finished sooner
in 28 of 30. With just three measured pairs per row, these are descriptive
results on one machine.

### Peak memory follow-up

The Skew DNA refit had a 2,372.2 MiB higher peak in B. The other nine
process comparisons ranged from −60.9 to +2.6 MiB. I kept that outlier
and ran a separate diagnostic in fresh processes. Use the same Skew DNA
refit with order BAABBAAB and sample `ru_maxrss` with
`getrusage(RUSAGE_SELF)` after the initial score, after each timed fit,
after workspace release and after the independent BEAGLE evaluation.
Divide by 2²⁰ on Darwin. These extra calls are excluded from the paired
timing tables.

| Peak MiB | After initial score | After four fits | After release | After BEAGLE |
| --- | ---: | ---: | ---: | ---: |
| A | 2,684.5 | 2,737.9 | 2,737.9 | 4,842.9 |
| B | 2,684.0 | 2,732.4 | 2,732.4 | 4,840.5 |

All eight fits again matched the original scores, parameters and work.
Verification set both high-water marks in the repeat. The original peak
difference did not recur and its source remains unresolved.


### Complete fixed-tree refits

On each Mosaic refit I also let the estimator finish with a 10,000-charge
ceiling. Both builds completed with exactly the same charges, parameters,
Q, scores, counters and phase calls. DNA took 24 gradients and 24 line
searches, AA took 10 and 9. Each included one scalar refinement. Starting
log likelihoods were −4,904,852.143548900 and −4,257,255.573987510.
All four returned successfully with empty stderr.

These were single pairs without warm-up, AB for DNA and BA for AA,
overlapping the Mosaic AA prefix. Their wall times in particular reflect
unequal host load. They check complete estimator behavior on fixed trees.
Use the repeated pairs above for cost estimates.

| Case | Evaluations | CPU s | Wall s | Peak MiB | Gradient CPU s | Line CPU s | Fitted log likelihood | BEAGLE Δ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 1035 | 148.22 / 118.64 | 41.57 / 33.17 | 4,354.7 / 4,372.9 | 95.60 / 77.98 | 28.33 / 22.31 | -4904844.048379633 | 0 |
| Mosaic AA | 281 | 215.03 / 177.29 | 100.82 / 43.59 | 10,122.1 / 10,122.5 | 93.29 / 77.04 | 63.08 / 51.40 | -4257255.571973816 | 9.3e-10 |

## Reproduction

Use macOS 27.3.1 arm64, AppleClang 21.0.0, CMake 3.31.8, C++20 Release
and local CPU BEAGLE 4.1.0 at `615c85312953c7febffc0d79b213d060e5302412`.
No core binding. Python 3.12.16 drove the runs. The benchmark archive
`inputs.tar.gz` had SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
I checked it before extraction into fresh private scratch with the tar
data filter, allowing only regular files or directories with relative paths
and no parent components, bounding entry count and unpacked size. All 30
file hashes matched the [input inventory](handoff-linux-20261225.json).
Truth trees were excluded from fitting.

Use clean scratch copies A and B. Set PATCH to the linked file, BG to the
pinned source and BUILD to a fresh per-arm directory. The baseline only
needs target `aioi` for timing. The native test command applies to B.

```sh
(cd "$B" && patch -p1 -F0 < "$PATCH")
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 MKL_NUM_THREADS=1
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$BUILD" --parallel 4
ctest --test-dir "$BUILD" --output-on-failure --parallel 4
```

The default `etahour` plan arguments matched the supplied plain arm.
From the extracted root use DIR = `mosaic-dna`, `skew-dna`, `mosaic-aa` or
`skew-aa` with TYPE and MODEL = `dna` and `GTR+R4` or `aa` and `LG+R4`.
Only the binary, output paths and evaluation cap changed. The runner
recorded wall through exit with `perf_counter`, CPU as user plus system
and peak RSS in Darwin `wait4` bytes divided by 2²⁰.

```sh
mkdir "$OUT"
rc=0
"$BUILD/aioi" infer --species-tree "$DIR/species.nwk" --gene-tree "$DIR/start.nwk" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype "$TYPE" --model "$MODEL" --reconciliation DTLX --parameter-mode ml \
  --threads 8 --seed 0 --root-search all --root-support off --traceback-mode off \
  --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-batching on --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations 1200000 --max-rounds 100000 --max-wall-seconds 3600 \
  --profile-timing "$OUT/timing.json" --prefix "$OUT/aioi" \
  --progress-log "$OUT/progress.jsonl" --progress-interval 10 --freerate-scale-step off \
  >"$OUT/stdout" 2>"$OUT/stderr" || rc=$?
test "$rc" -eq 6 && cmp "$OUT/stdout" "$OUT/aioi.run.json"
```

<details>
<summary>Fixed-tree driver and phase CPU measurement</summary>

Save the following as `timedsweep.cpp` in scratch. It uses the same
public estimator as [model_fit_probe.cpp](../../benchmarks/cpu_budget_r4/model_fit_probe.cpp).
The first line of output is the starting score. Send a fresh timing file
name without spaces on stdin for each call and read one line before
advancing the other process. Each result gives CPU, wall, gradient CPU,
line-search CPU, charges, score and fitted values. Close stdin after the
fourth call per process. The last line is the independent BEAGLE score.

```cpp
#include "aioi/detail/cpu_budget.hpp"
#include "aioi/parameters.hpp"
#include "aioi/timing.hpp"
#include <chrono>
#include <cmath>
#include <fstream>
#include <iomanip>
#include <iostream>
using namespace aioi;
namespace aioi { extern thread_local double gradient_cpu, line_cpu; }
int main(int argc, char** argv) {
    if (argc != 6) return 2;
    ValidationReport r;
    r.alignment = parse_fasta(read_text(argv[1]), argv[3]);
    auto tree = parse_newick(read_text(argv[2]), false);
    bool dna = r.alignment.datatype == Datatype::dna;
    r.model = parse_model(dna ? "GTR+R4" : "LG+R4", r.alignment.datatype);
    r.reconciliation = "none";
    const auto cap = std::stoul(argv[4]);
    bool initial = std::string(argv[5]) == "-";
    SubstitutionParameters input;
    if (!initial) {
        std::ifstream f(argv[5]);
        auto load = [&](auto& v) { for (double& x : v) if (!(f >> x)) throw std::runtime_error("state"); };
        if (dna) { load(input.frequencies); load(input.exchangeabilities); }
        input.free_rate_rates.resize(4);
        input.free_rate_weights.resize(4);
        load(input.free_rate_rates);
        load(input.free_rate_weights);
    }
    auto start_model = make_substitution(r.model, r.alignment.datatype, input);
    SequenceLikelihood seq(r.alignment, start_model, true, true);
    seq.set_model_fit_workers(8);
    seq.enable_model_fit_pattern_classes();
    auto start = score_tree(tree, seq, nullptr, 0);
    seq.release_workspace();
    std::cout << std::setprecision(17) << start.sequence << std::endl;
    double last = 0;
    Substitution fitted;
    for (std::string file; std::cin >> file;) {
        seq.set_substitution(start_model);
        auto p = input;
        SearchModel search{seq};
        DtlParameters rates;
        std::unique_ptr<ReconciliationBackend> rec;
        ParameterEstimator fit(r, {}, "uniform", true, false, p, rates, rec, search);
        auto score = start;
        std::size_t used = 0;
        gradient_cpu = line_cpu = 0;
        TimingSession timing(true);
        auto before = detail::process_cpu_seconds();
        auto tick = std::chrono::steady_clock::now();
        auto done = fit.fit_sequence(tree, score, used, cap, initial);
        auto wall = std::chrono::duration<double>(std::chrono::steady_clock::now() - tick).count();
        auto cpu = detail::process_cpu_seconds() - before;
        last = score.sequence;
        if (done || used != cap || !std::isfinite(last) || last < start.sequence ||
            !seq.model_fit_pattern_classes_used() || seq.model_fit_workers_used() != 8) return 3;
        std::ofstream(file) << timing.json();
        fitted = make_substitution(r.model, r.alignment.datatype, p);
        std::cout << cpu << " " << wall << " " << gradient_cpu << " " << line_cpu << " " << used << " " << last;
        auto write = [](const auto& v) { for (double x : v) std::cout << " " << x; };
        write(p.frequencies); write(p.exchangeabilities);
        write(p.free_rate_rates); write(p.free_rate_weights);
        write(fitted.q); write(fitted.rates); write(fitted.weights);
        std::cout << std::endl;
    }
    seq.release_workspace();
    SequenceLikelihood check(r.alignment, fitted, false);
    auto verified = check.evaluate(tree);
    std::cout << verified << std::endl;
    return !std::isfinite(verified) || std::abs(last - verified) > 1e-7;
}
```

In scratch with SRC exported, generate a timing object with two process-clock differences.
The gradient and line scopes here run on the calling thread and do not
overlap each other. The process clock includes all their worker CPU. The
production binaries and the patch include no added timing code.

```python
from pathlib import Path
import os
p = (Path(os.environ["SRC"]) / "src/numerics/timing.cpp").read_text()
p = '#include "aioi/detail/cpu_budget.hpp"\n' + p.replace(
    "namespace aioi {", "namespace aioi {\nthread_local double gradient_cpu, line_cpu;")
p = p.replace("    if(session_) {parent_", """    if (session_ && phase_ == TimingPhase::fit_gradient) gradient_cpu -= detail::process_cpu_seconds();
    if (session_ && phase_ == TimingPhase::fit_line_search) line_cpu -= detail::process_cpu_seconds();
    if(session_) {parent_""")
p = p.replace("    const auto elapsed=static_cast", """    if (phase_ == TimingPhase::fit_gradient) gradient_cpu += detail::process_cpu_seconds();
    if (phase_ == TimingPhase::fit_line_search) line_cpu += detail::process_cpu_seconds();
    const auto elapsed=static_cast""")
Path("timed.cpp").write_text(p)
```

Compile separately against each arm. For refits, write one space-separated
line from A's `aioi.run.json` model arrays, flattening `frequencies` and
`exchangeabilities` for DNA only, followed by `category_rates` and
`category_weights` for both. Use round-trip precision. TREE is A's
`aioi.gene_tree.nwk` and STATE is that line's file. For starts use
`start.nwk` and a literal `-`. The ungapped directories are
`large-x1-b-dna` and `large-x1-a-aa`.

```sh
c++ -std=c++20 -O3 -DNDEBUG -I"$SRC/include" timedsweep.cpp timed.cpp \
  "$BUILD/libaioi_core.a" -Wl,-rpath,"$BUILD/lib" -L"$BUILD/lib" -lhmsbeagle \
  -o "$BUILD/timedsweep"
"$BUILD/timedsweep" "$DIR/alignment.fa" "$TREE" "$TYPE" "$CAP" "$STATE"
```

For the single complete runs use the same driver with the guard
`done || used != cap` changed to `!done || used > cap` so the run must
finish within 10,000 charges. Send exactly one timing filename. Keep
all other checks, including independent scoring, unchanged.
</details>

## Checks and limits

* Patch SHA-256 `dca1166845d1cc232b1f5e8629a1df777a9a31cd3b2b601d6fee9eb44f580d2c`.
  All 14 hunks applied with zero fuzz or offsets to a second clean copy.
  Both files matched the tested sources byte for byte. Reverse application
  also restored both original files exactly. The Release CLI
  builds each produced 100 warning diagnostics with the same messages.
  Building the test targets added no compiler warnings. Native CTest
  logged one existing CMP0054 developer warning in the version contract.
* B passed 86/86 native CTests including CPU and memory budgets,
  transaction and allocation recovery, and workspace recovery.
  The expanded large workspace regression
  compares one and eight workers on an uneven 8,192-tip tree for both
  alphabets. It adds two tied zero rates, all-missing and compatible
  ambiguous sites, a late conflict, duplicate compression, a one-charge stop
  and edges of 10⁻¹¹ and 2⁻⁹⁰⁰ to exercise the short and log paths.
  The expanded executable also passed against A and its 18 existing
  output lines matched B.
* The fresh patch replay passed 4/4 selected checks with reference tests
  enabled, NumPy 2.5.4, SciPy 1.18.1 and jsonschema. The independent
  FreeRate oracle covered 15 fixed cases, nine invalid cases and two ML
  cases. Run the following in a separate build with the development Python
  environment available.

```sh
cmake -S "$B" -B "$REF" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DPython3_EXECUTABLE="$PY"
cmake --build "$REF" --parallel 4 --target aioi aioi_large_native_workspace_tests
ctest --test-dir "$REF" --output-on-failure --parallel 4 \
  -R '^(model_transfer_reference|aa_cli_independent_reference|free_rate_independent_reference|large_native_workspace_correctness)$'
```

* A scratch C++ check extracted the changed kernels and compared bits with
  ascending scalar reductions. Counts were 2,273,866 with Apple arithmetic
  and 2,273,226 with separate multiplies and adds on Arm, each in Release
  and with focused ASan/UBSan. Cases included both scaling modes, zero rows,
  values adjacent to the threshold, tails around 128, up to 2,048 rows,
  output sentinels and 2,048 LG spectral distances. No sanitizer findings.
  AppleClang cross-compiled the likelihood translation unit for x86-64
  with the ordered macros selected in scratch. The quad kernel used ZMM
  instructions with no fused operations. This checks compilation and
  arithmetic separately. GNU 13 and AVX-512F execution remain unmeasured.
* Integration owns Linux timing, the full cross-platform suite, the
  five-method comparison and implementation status. Check the target
  with default Release flags and runtime AVX-512F, then compare the same
  traces and work before interpreting cost. No convergence or one-hour
  improvement follows from these prefixes.
