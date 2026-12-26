# Preparing repeated FreeRate edge profiles on 10,000 tips

26 December 2026 JST · aioi 0.1.62-dev · supplied snapshot `21599d93` · [independent patch](../../benchmarks/streamed_spr/repeated_native_edge.patch) · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16 · M1/M4/M6 · RQ-08–12, RQ-16–17

**Preparation, packing and two endpoint scores at fixed lengths used less CPU in 23 of 24 pairs.** Median paired savings were 10.28–11.58% on GTR+R4 and 21.66–23.41% on LG+R4. Skew AA gave the largest CPU saving on this control. In the capped CLI searches, **Skew AA took 10.37% more wall time and 3.27% more CPU**, losing all four pairs on both metrics. Those runs also spent more time outside the optimizer.

I recommend paired Linux testing before adoption. CLI preparation wall time fell in 18/24 measured pairs, branch wall in 16/24, process wall in 16/24 and process CPU in 16/24. All 30 CLI pairs including warm-ups matched on work and scientific results. These short searches stopped before SPR. They cannot establish a full-search speedup or convergence.

## Which clock measures preparation

The supplied `dnatop-summary.json` reports two full X1-B DNA runs of the earlier DNA optimization. Arm B in the AB order used 1,874.63 s wall and 5,603.95 s CPU on the Xeon 6966P-C with GCC 13.2. It made 160,504 branch updates in 17 rounds and charged 2,415,356,086 evaluations. The other order took 2,041.66 s for B. These are historical observations. Neither run used this patch. The [earlier endpoints](handoff-endpoints-20261226.md) used different builds.

* In [the supplied source](../../src/sequence/likelihood.cpp), `prepare_edge_likelihood` calls `Impl::prepare_native` and then enters `edge_outside`. Across the reported 1,281,657 profiles, 153.438 s in `edge_prepare` included 136.759 s in `edge_outside`. This leaves **at most 16.679 s** for those native checks, about 13 μs per edge, including other setup in the bound. The outside phase includes profile assembly.
* The 1,558.215 s reported for `native_prepare` also includes native tree evaluation and compact model fits. `FixedModelFit::Workspace::score` times parallel pruning on the caller. Additional workers time their own pruning, and [`TimingSession::merge_worker`](../../src/numerics/timing.cpp) adds their overlapping durations and calls. A single eight-worker fit score can contribute eight calls. The edge queue does not charge each outside slice as a native prepare call. The aggregate gives no exact split by caller. The reported 1,498,000 calls and edge counts come from the supplied task profile. The summary contains phase durations.
* Branch optimization took 526.357 s including 80.391 s of coordinate verification, 186.415 s of edge evaluation and 80.624 s of derivatives. Model fitting took 241.807 s. The [verification experiment](branch-verify-bands-20261226.md) changes dirty pruning and root integration. This patch changes only the outside queue and its regression tests. It preserves [ordered trial packing](complex-branch-adoption-20261225.md) and [model fitting](complex-fit-adoption-20261225.md). The [earlier DNA trial kernel](dna-edge-ordered-20261225.md) remains separate after [mixed Linux results](refine-linux-20261225.md).

## Implementation and scope

* A DNA outside-message cache miss previously walked the entire site slice once per category. The shared outside step now visits the four contiguous rows of a site together, finishes the four independent normalizations and then computes their log scales. The sibling transition is transposed once per category. Each dot still accumulates states in order, each row retains its own divisor and an impossible row keeps its negative infinite scale. The parent and sibling log scales retain their original grouping.
* For LG, four independent maxima shorten the chain of 20 comparisons. All lanes start at state zero, preserving the first element's behavior for unordered values. Either sign of a zero maximum selects the same path. Two adjacent categories read the same left basis in one pass with separate sums. A compact tip uses the same inside vector and right basis for all categories, so it can reuse one tagged projection. Internal vectors retain separate caches. A collision still recomputes the product. Apple uses fused left projections and GCC x86 uses separate multiply and add.
* Both models finish mixture normalization within the slice that assembled the rows. LG previously called `prepare_mixture` after the outside timer ended. **Use `edge_prepare` for comparisons** since it covers this work in both builds. Only positive rates and weights qualify. Full inside and outside rows, coefficients, category scales and log scales remain available for short distances, cancellation and log-space retries.
* Dispatch requires an incremental shared-root branch scope, eight requested threads, at least 4,096 taxa, 513–2,048 patterns, four positive FreeRate categories, four states or the LG exchangeability table, bounded tip rows, no packed cherries, no site blocking and no active memory or CPU limit. Paths with more than 63 edges keep the fallback. The caller sizes the outputs before dispatch. No new heap cache, task, synchronization point or longer-lived pointer is needed. The paired LG projections use four local 20-double output rows. Moving LG normalization into the worker also removes a temporary log-weight vector allocation per queued edge. The caller joins all slices before reuse.
* Ordered AppleClang 21 arm64 Release uses one outside slice. The Linux GCC 13 x86-64 path requires the existing AVX build and runtime support, ordered FP controls and an eligible eight-worker team. DNA additionally needs the ordered Release guard. Worker setup refusal retains ordinary assembly. Wall deadlines still apply. The branch loop, evaluation charges, reserved verification, acceptance, rollback, incumbent and final independent check are unchanged. No coordinate or trial is omitted.

## Matched CLI searches

[All six supplied starts](handoff-linux-20261225.md#what-the-numbers-mean) have 10,000 tips in 1,000 species. Mosaic and Skew have gaps. X1-B DNA and X1-A AA are ungapped. Every DNA column is a distinct pattern (1,536 sites) and every protein column is distinct (768 sites). A is the unmodified copy. B adds just this patch. Both use the same Release flags on shared Darwin 27.3.0 arm64, AppleClang 21.0.0.21000503, CMake 3.31.8, CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`, eight aioi threads, no affinity binding and one OpenMP and BLAS thread.

The 30 pairs including warm-ups returned 60 feasible partials, exit 6 on the evaluation limit, with no missing runs, errors, wall stops or timeouts. Within each case all pairs matched exactly on the branch-labelled Newick, raw search trace, used species-quality file, model, J and all score fields, reconciliation state, verified result, diagnostics in the run record, notices, stops and stage ledgers. The CLI echoed its saved record byte for byte. The comparison excluded the executable path, elapsed times and peak RSS. All 82 phase call and unwind counts and 78 work counters matched. Each CLI result contained 1,005 notices and no stderr. The baseline's eight unwinds each in `dtl_backend`, `dtl_certificate` and `dtl_tree_factorization` persisted in B. No edge or branch phase unwound.

Each block used the six-case order shown below. Each arm ran as a fresh process. The CLI warm-up pair ran AB on each DNA case and BA on AA. Each of four measured blocks reversed the preceding order. Timing summaries exclude warm-ups. The 3,600 s wall ceiling never fired. None reached SPR or model fitting. Skew AA charged 32,767 evaluations, one below the common 32,768 ceiling. X1-B DNA used 24,575 in the first stage and 8,193 in the second. All other cases split the allowance 24,576 and 8,192. Stage charges are for the η = 0 boundary and DTLX main search. The final column is the signed reconciliation log difference reported by the CLI. J includes the sequence log likelihood plus the log of the summed reconciliation likelihood, with zero prior here.

| Case | Stage charges | Profiles | Verifications | Updates | Final J | Final Δ log L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 24576 + 8192 | 1572 | 1563 | 1563 | -6530619.049376052 | -7.3e-12 |
| Mosaic AA | 24576 + 8192 | 1681 | 1656 | 1656 | -5322794.177503881 | -7.3e-12 |
| Skew DNA | 24576 + 8192 | 1575 | 1565 | 1565 | -6470395.891850528 | -7.3e-12 |
| Skew AA | 24576 + 8191 | 1646 | 1624 | 1624 | -5251779.913582319 | -7.3e-12 |
| X1-B DNA | 24575 + 8193 | 2097 | 2096 | 2096 | -7083011.812862640 | 0 |
| X1-A AA | 24576 + 8192 | 2243 | 2240 | 2240 | -4380492.812303402 | 0 |

These jobs prepared 108,140 edges, verified and accepted 107,440 branch changes, made 1,108,160 edge score calls and 640,110 derivative calls, and charged 1,966,070 evaluations. Each had one final verification. Across the 60 processes, subtracting exclusive preparation time and the outside child from inclusive preparation leaves **0.94–8.90 ms per search** for the nested native checks and any other children. The two stages did most native pruning outside edge preparation.

A separate instrumented candidate replayed all six CLI prefixes. Counters at the edge entry, native check, queue selection and slice normalization confirmed **10,814/10,814** planned edges, 5,450 of them tips, 16,502 newly built messages and one Apple slice per edge. Of 21,570 native preparation calls, 10,814 carried an edge ID. No path exceeded 63 edges. All six replays returned the same verified partials and traces as A. The counters wrote to stderr in this separate build only. None of its timings enter the comparisons.

The Python parent used a monotonic timer through exit and Darwin `wait4` user plus system time and peak RSS in bytes. No other build, test or timing job from this trial ran concurrently with a measured process. Each row gives medians per arm in seconds and the largest observed process peak in GiB. Savings use 100 × (1 − median of paired B/A). Positive values favor B. Wins count smaller B times. No timing outliers were removed. The phase tables use inclusive wall seconds. Branch CPU is estimated by differencing progress CPU snapshots from `initial` to `branches` within each of the two search stages and adding those differences.

Exploratory runs preceded both paired series. Changing the LG accumulator layout and moving mixture setup into the slice gave little benefit locally until the maximum reduction and paired projections changed too. I left out changes to the trial-buffer transpose and a shortcut for unit mixture scales. They added code without a clear improvement beyond the selected outside changes. The [previous Apple worker measurements](complex-outside-20261225.md) support keeping one outside slice on this host.

| Case | Wall s A / B | Saved · wins | CPU s A / B | Saved · wins | Peak GiB A / B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 21.54 / 16.99 | +19.86% · 4/4 | 27.33 / 25.26 | +7.15% · 3/4 | 3.304 / 3.305 |
| Mosaic AA | 32.59 / 24.15 | +28.50% · 4/4 | 44.78 / 39.87 | +8.22% · 4/4 | 5.435 / 5.434 |
| Skew DNA | 17.96 / 14.78 | +8.26% · 2/4 | 25.79 / 25.46 | +2.06% · 3/4 | 3.307 / 3.310 |
| Skew AA | 26.96 / 29.75 | -10.37% · 0/4 | 40.02 / 42.08 | -3.27% · 0/4 | 5.441 / 5.438 |
| X1-B DNA | 20.97 / 13.56 | +29.30% · 3/4 | 27.26 / 25.77 | +4.74% · 3/4 | 3.462 / 3.468 |
| X1-A AA | 27.58 / 26.01 | +3.44% · 3/4 | 43.08 / 40.73 | +6.15% · 3/4 | 5.429 / 5.429 |

| Case | Prepare s A / B | Saved · wins | Branch s A / B | Saved · wins | Branch CPU s A / B | Saved · wins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 0.524 / 0.387 | +29.38% · 3/4 | 3.859 / 2.793 | +22.19% · 3/4 | 3.752 / 3.580 | +4.81% · 3/4 |
| Mosaic AA | 1.079 / 0.572 | +44.46% · 4/4 | 8.191 / 4.301 | +38.31% · 4/4 | 15.719 / 11.994 | +15.73% · 3/4 |
| Skew DNA | 0.559 / 0.342 | +26.28% · 2/4 | 3.613 / 2.646 | +15.83% · 2/4 | 3.755 / 4.273 | -6.09% · 2/4 |
| Skew AA | 0.963 / 0.717 | +18.24% · 2/4 | 6.750 / 6.837 | -4.52% · 2/4 | 12.594 / 13.757 | -4.52% · 1/4 |
| X1-B DNA | 0.593 / 0.390 | +15.03% · 3/4 | 3.128 / 2.347 | +11.47% · 3/4 | 4.208 / 4.111 | +1.52% · 2/4 |
| X1-A AA | 1.363 / 1.014 | +26.78% · 4/4 | 9.671 / 7.764 | +19.07% · 2/4 | 17.940 / 15.875 | +13.42% · 3/4 |

<details>
<summary>Phase comparison and all 24 measured CLI pairs</summary>

Verify is coordinate verification. Other is whole-process wall time minus branch wall. The outside timer in B includes LG mixture setup.

| Case | Outside s A / B | Saved · wins | Verify s A / B | Saved · wins | Other s A / B | Saved · wins |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 0.515 / 0.382 | +28.90% · 3/4 | 2.343 / 1.705 | +21.29% · 3/4 | 18.268 / 14.668 | +20.04% · 3/4 |
| Mosaic AA | 0.998 / 0.566 | +39.94% · 4/4 | 6.102 / 3.105 | +38.24% · 3/4 | 25.030 / 20.260 | +27.77% · 3/4 |
| Skew DNA | 0.553 / 0.335 | +26.65% · 2/4 | 2.248 / 1.653 | +13.77% · 2/4 | 14.349 / 12.130 | +2.71% · 2/4 |
| Skew AA | 0.882 / 0.708 | +11.14% · 2/4 | 5.068 / 5.380 | -8.73% · 2/4 | 20.208 / 22.914 | -16.95% · 0/4 |
| X1-B DNA | 0.586 / 0.386 | +14.46% · 3/4 | 1.792 / 1.399 | +10.16% · 3/4 | 17.845 / 11.211 | +29.87% · 3/4 |
| X1-A AA | 1.255 / 1.006 | +20.58% · 3/4 | 7.345 / 5.966 | +18.84% · 2/4 | 17.883 / 18.248 | +1.71% · 3/4 |

| Block | Case | Order | Wall s A / B | CPU s A / B | Prepare s A / B | Peak GiB A / B |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1 | Mosaic DNA | BA | 16.334 / 12.479 | 27.165 / 24.022 | 0.223 / 0.359 | 3.303 / 3.302 |
| 1 | Mosaic AA | AB | 26.191 / 19.557 | 43.868 / 38.177 | 1.073 / 0.602 | 5.435 / 5.434 |
| 1 | Skew DNA | BA | 15.379 / 12.114 | 26.224 / 24.493 | 0.449 / 0.200 | 3.306 / 3.303 |
| 1 | Skew AA | AB | 26.899 / 29.908 | 40.960 / 43.189 | 0.699 / 0.709 | 5.440 / 5.437 |
| 1 | X1-B DNA | BA | 23.033 / 14.088 | 28.478 / 26.197 | 0.784 / 0.368 | 3.460 / 3.461 |
| 1 | X1-A AA | AB | 35.158 / 33.755 | 46.481 / 43.819 | 1.670 / 1.423 | 5.429 / 5.429 |
| 2 | Mosaic DNA | AB | 29.010 / 19.436 | 27.491 / 26.212 | 0.699 / 0.416 | 3.304 / 3.302 |
| 2 | Mosaic AA | BA | 59.841 / 40.890 | 45.701 / 44.360 | 1.393 / 1.077 | 5.435 / 5.434 |
| 2 | Skew DNA | AB | 38.000 / 39.793 | 28.355 / 28.240 | 0.948 / 0.974 | 3.307 / 3.303 |
| 2 | Skew AA | BA | 64.643 / 77.086 | 46.978 / 47.772 | 2.009 / 2.638 | 5.440 / 5.438 |
| 2 | X1-B DNA | AB | 36.823 / 29.400 | 31.044 / 30.530 | 0.942 / 0.896 | 3.394 / 3.461 |
| 2 | X1-A AA | BA | 34.187 / 35.058 | 45.873 / 50.328 | 1.558 / 1.456 | 5.428 / 5.429 |
| 3 | Mosaic DNA | BA | 25.757 / 25.317 | 31.181 / 31.232 | 0.578 / 0.472 | 3.303 / 3.302 |
| 3 | Mosaic AA | AB | 28.499 / 26.190 | 45.895 / 41.202 | 1.085 / 0.463 | 5.435 / 5.434 |
| 3 | Skew DNA | BA | 10.692 / 15.667 | 22.224 / 26.429 | 0.232 / 0.386 | 3.304 / 3.310 |
| 3 | Skew AA | AB | 19.346 / 20.333 | 36.469 / 37.087 | 0.737 / 0.458 | 5.441 / 5.438 |
| 3 | X1-B DNA | BA | 11.355 / 13.028 | 24.136 / 25.349 | 0.306 / 0.412 | 3.462 / 3.468 |
| 3 | X1-A AA | AB | 18.813 / 18.270 | 40.283 / 37.636 | 0.989 / 0.606 | 5.428 / 5.427 |
| 4 | Mosaic DNA | AB | 17.328 / 14.536 | 26.910 / 24.312 | 0.470 / 0.253 | 3.303 / 3.305 |
| 4 | Mosaic AA | BA | 36.676 / 22.108 | 41.098 / 38.547 | 0.985 / 0.541 | 5.434 / 5.432 |
| 4 | Skew DNA | AB | 20.543 / 13.883 | 25.365 / 24.423 | 0.670 / 0.298 | 3.304 / 3.307 |
| 4 | Skew AA | BA | 27.016 / 29.595 | 39.088 / 40.978 | 1.190 / 0.725 | 5.441 / 5.437 |
| 4 | X1-B DNA | AB | 18.912 / 11.641 | 26.049 / 24.007 | 0.402 / 0.300 | 3.460 / 3.462 |
| 4 | X1-A AA | BA | 20.979 / 16.270 | 39.813 / 35.656 | 1.169 / 0.601 | 5.429 / 5.427 |

</details>

The large process differences exceed what preparation alone could save. In particular, the X1-B DNA median paired wall reduction of 29.30% coincided with a 29.87% reduction outside branch optimization. Preparation consumed less than a second in the median baseline run. The shared host makes a causal whole-search estimate unreliable.

**Skew AA regressed on all four whole-process comparisons.** In block order B took 3.01, 12.44, 0.99 and 2.58 s longer. Work outside the branch phase took 1.86, 7.43, 2.79 and 3.55 s longer respectively. In the second pair, coordinate verification alone took 4.02 s longer and preparation took 0.63 s longer. In the last two pairs preparation and branch wall both fell. Skew DNA also used 6.09% more estimated branch CPU on the median paired comparison. These regressions remain relevant even where the isolated control improves.

## Fixed-length edge controls

A separate scratch driver repeated the first 2,048 postorder edges at the supplied lengths, with the initial model and shared native root. Each process entered one branch scope, reused one owned profile and trial buffer, and evaluated 0 and 10 at every coordinate. This preserves the real outside-message dependencies, assembly, packing and endpoint calculations. It excludes optimization, verification, reconciliation and topology changes.

Each of four paired blocks ran the six cases in the same order as the CLI. Edge block numbering starts at zero. DNA began AB, AA began BA, then both reversed in every block. Every process performed one warm-up pass and three measured passes. The tables use each process's median pass, giving four fresh process pairs per case. Prepare is `edge_prepare`. Pass wall and CPU include profile creation, trial packing, the two endpoint scores and writing hexadecimal results. They exclude alignment loading, setup, initial scoring, timer serialization and teardown. Peak RSS covers the process. Counts are messages built and reused per measured pass.

| Case | Built / reused | Prepare s A / B | Saved · wins | Pass wall s A / B | Saved · wins | Pass CPU s A / B | Saved · wins | Peak GiB A / B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 3101 / 56997 | 0.329 / 0.262 | +15.14% · 4/4 | 0.449 / 0.371 | +14.20% · 4/4 | 0.384 / 0.347 | +10.28% · 4/4 | 2.634 / 2.634 |
| Mosaic AA | 3101 / 56997 | 0.794 / 0.560 | +29.52% · 4/4 | 0.942 / 0.688 | +26.78% · 4/4 | 0.850 / 0.674 | +21.66% · 4/4 | 5.352 / 5.352 |
| Skew DNA | 3101 / 61817 | 0.283 / 0.240 | +14.26% · 3/4 | 0.385 / 0.341 | +10.52% · 3/4 | 0.373 / 0.335 | +10.46% · 3/4 | 2.634 / 2.636 |
| Skew AA | 3101 / 61817 | 0.751 / 0.544 | +27.47% · 4/4 | 0.876 / 0.710 | +20.59% · 3/4 | 0.861 / 0.659 | +23.41% · 4/4 | 5.353 / 5.353 |
| X1-B DNA | 3082 / 48152 | 0.288 / 0.250 | +13.73% · 3/4 | 0.391 / 0.358 | +9.43% · 3/4 | 0.384 / 0.339 | +11.58% · 4/4 | 2.633 / 2.633 |
| X1-A AA | 3099 / 57259 | 0.730 / 0.577 | +26.32% · 3/4 | 0.853 / 0.717 | +22.30% · 3/4 | 0.834 / 0.656 | +22.73% · 4/4 | 5.352 / 5.352 |

<details>
<summary>All 24 measured edge pairs, with pass wall and CPU</summary>

| Block | Case | Order | Wall s A / B | CPU s A / B | Prepare s A / B | Peak GiB A / B |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 0 | Mosaic DNA | AB | 0.375 / 0.356 | 0.371 / 0.347 | 0.277 / 0.252 | 2.633 / 2.634 |
| 0 | Mosaic AA | BA | 1.033 / 0.708 | 0.852 / 0.691 | 0.859 / 0.576 | 5.352 / 5.352 |
| 0 | Skew DNA | AB | 0.431 / 0.482 | 0.373 / 0.399 | 0.319 / 0.337 | 2.634 / 2.636 |
| 0 | Skew AA | BA | 1.023 / 0.683 | 0.869 / 0.665 | 0.875 / 0.554 | 5.352 / 5.353 |
| 0 | X1-B DNA | AB | 0.381 / 0.555 | 0.375 / 0.339 | 0.282 / 0.383 | 2.633 / 2.633 |
| 0 | X1-A AA | BA | 0.844 / 0.975 | 0.832 / 0.661 | 0.722 / 0.779 | 5.352 / 5.351 |
| 1 | Mosaic DNA | BA | 0.372 / 0.348 | 0.371 / 0.343 | 0.274 / 0.245 | 2.633 / 2.634 |
| 1 | Mosaic AA | AB | 0.852 / 0.663 | 0.849 / 0.658 | 0.729 / 0.539 | 5.351 / 5.352 |
| 1 | Skew DNA | BA | 0.376 / 0.335 | 0.373 / 0.334 | 0.276 / 0.236 | 2.634 / 2.634 |
| 1 | Skew AA | AB | 0.854 / 1.136 | 0.852 / 0.653 | 0.733 / 0.533 | 5.352 / 5.352 |
| 1 | X1-B DNA | BA | 0.413 / 0.351 | 0.402 / 0.344 | 0.304 / 0.246 | 2.633 / 2.632 |
| 1 | X1-A AA | AB | 0.863 / 0.687 | 0.837 / 0.651 | 0.738 / 0.558 | 5.350 / 5.351 |
| 2 | Mosaic DNA | AB | 0.524 / 0.387 | 0.437 / 0.364 | 0.392 / 0.272 | 2.633 / 2.633 |
| 2 | Mosaic AA | BA | 0.845 / 0.667 | 0.841 / 0.655 | 0.726 / 0.543 | 5.352 / 5.352 |
| 2 | Skew DNA | AB | 0.361 / 0.324 | 0.361 / 0.323 | 0.265 / 0.228 | 2.634 / 2.634 |
| 2 | Skew AA | BA | 0.847 / 0.650 | 0.843 / 0.643 | 0.726 / 0.525 | 5.353 / 5.352 |
| 2 | X1-B DNA | AB | 0.367 / 0.331 | 0.364 / 0.328 | 0.270 / 0.233 | 2.632 / 2.632 |
| 2 | X1-A AA | BA | 0.842 / 0.638 | 0.830 / 0.637 | 0.721 / 0.518 | 5.351 / 5.351 |
| 3 | Mosaic DNA | BA | 0.538 / 0.419 | 0.398 / 0.346 | 0.382 / 0.306 | 2.634 / 2.633 |
| 3 | Mosaic AA | AB | 1.697 / 1.031 | 0.926 / 0.729 | 1.408 / 0.856 | 5.352 / 5.351 |
| 3 | Skew DNA | BA | 0.395 / 0.347 | 0.379 / 0.337 | 0.291 / 0.243 | 2.634 / 2.634 |
| 3 | Skew AA | AB | 0.898 / 0.736 | 0.872 / 0.704 | 0.769 / 0.600 | 5.353 / 5.353 |
| 3 | X1-B DNA | BA | 0.401 / 0.365 | 0.392 / 0.340 | 0.295 / 0.255 | 2.633 / 2.632 |
| 3 | X1-A AA | AB | 1.008 / 0.747 | 0.893 / 0.677 | 0.858 / 0.596 | 5.350 / 5.352 |

</details>

All 48 controls exited 0 with no stderr, missing runs, partials or timeouts. Preparation wall fell in 21/24 pairs and pass wall in 20/24. The single CPU loss was Skew DNA in the first block (+7.1%). In the first X1-B pair B spent 35.9% longer in preparation despite using 9.7% less pass CPU. For Skew AA, all four pass CPU ratios were between 0.76 and 0.81. This isolates a repeatable saving in the measured operation while leaving the CLI regression unresolved.

Including warm-ups, 393,216 preparations produced 786,432 endpoint scores. The hexadecimal outputs, phase counts and counters matched across arms and repeats for each input and pass index. Packing held 30,720 doubles for GTR and 64,512 for LG. In separate untimed checks, the first 32 edges of each start were prepared with the default model and again after manually changing the FreeRate parameters and the DNA frequencies and exchangeabilities. The comparison included the raw bytes of all 384 profile pairs' inside and outside rows, log scales, coefficients, mixture centers, category scales, pattern weights and packed trials. It also included scores and the three values returned by the derivative routine at 0, 10⁻¹², 10⁻⁸, 10⁻⁶, 0.17 and 10. All 384 pairs matched byte for byte.

## Reproduction

Verify the read-only archive against SHA-256 `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` before extracting into empty private scratch. All 30 regular files matched the [inventory](handoff-linux-20261225.json). Python 3.12.16 rejected absolute paths, traversal, duplicates, links and special files before applying the tar data filter. The supplied etahour plan matched SHA-256 `cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6`. Use the command without the explicit boundary fraction for each case, changing the cap and paths as below. Set `DATA` to the extraction directory, `OUT` to an empty scratch directory, `REF` to a fresh reference build and `PYTHON` to the development interpreter. Use absolute paths.

Set `A` and `B` to pristine source copies, `BA` and `BB` to fresh scratch builds and `BG` to the pinned BEAGLE source. Set `PATCH` to the absolute patch path. Use a fresh output directory for every process. For Linux use the [existing GCC build and binding protocol](handoff-linux-20261225.md#builds-and-reproduction). The input directory order is `mosaic-dna`, `mosaic-aa`, `skew-dna`, `skew-aa`, `large-x1-b-dna`, `large-x1-a-aa`.

For process timing, save this wrapper as `measure.py` in scratch and set `MEASURE` to its absolute path. It records the CLI process only and passes its exit status back to the shell. Use the same wrapper for the control binary to obtain its peak RSS. Darwin reports bytes. Linux reports KiB.

```python
import json, os, subprocess, sys, time
start = time.perf_counter()
child = subprocess.Popen(sys.argv[1:])
_, status, usage = os.wait4(child.pid, 0)
wall = time.perf_counter() - start
child.returncode = os.waitstatus_to_exitcode(status)
with open("process.json", "x") as out:
    json.dump(dict(wall=wall, cpu=usage.ru_utime + usage.ru_stime,
                   peak=usage.ru_maxrss, exit=child.returncode), out)
sys.exit(child.returncode)
```

```sh
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
(cd "$B" && patch -p1 -F0 < "$PATCH")
build_arm() {
    cmake -S "$1" -B "$2" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
      -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
    cmake --build "$2" --parallel 4 --target "$3"
}
build_arm "$A" "$BA" aioi
build_arm "$B" "$BB" all
run_case() {
    bin=$1
    dir="$DATA/$2"
    mkdir "$OUT/$3"
    case "$2" in
        *-dna) type=dna; model=GTR+R4 ;;
        *-aa) type=aa; model=LG+R4 ;;
    esac
    (
        cd "$OUT/$3"
        rc=0
        "$PYTHON" "$MEASURE" "$bin" infer --species-tree "$dir/species.nwk" --gene-tree "$dir/start.nwk" \
          --mapping "$dir/mapping.tsv" --alignment "$dir/alignment.fa" \
          --datatype "$type" --model "$model" --reconciliation DTLX \
          --parameter-mode ml --threads 8 --seed 0 --root-search all \
          --root-support off --traceback-mode off --topology-moves spr \
          --spr-radius 0 --spr-staging radius4-adaptive --spr-batching on \
          --nni-batching positive-start --sequence-seed off --x-rate auto \
          --max-evaluations 32768 --max-rounds 100000 --max-wall-seconds 3600 \
          --profile-timing timing.json --prefix aioi --progress-log progress.jsonl \
          --progress-interval 10 --freerate-scale-step off >stdout 2>stderr || rc=$?
        test "$rc" -eq 6
        cmp stdout aioi.run.json
    )
}
run_case "$BA/aioi" mosaic-dna warm-A-mosaic-dna
run_case "$BB/aioi" mosaic-dna warm-B-mosaic-dna
```

<details>
<summary>Fixed-length control driver and build command</summary>

Save as `control.cpp` in scratch. Use a separate executable and fresh output directories for each arm. `-fno-access-control` lets the measurement driver enter the private search scope. The libraries and CLI use stock Release flags.

```sh
compile_control() {
    c++ -std=c++20 -fno-access-control -O3 -DNDEBUG -I"$1/include" control.cpp \
      "$2/libaioi_core.a" -L"$2/lib" -lhmsbeagle -Wl,-rpath,"$2/lib" -o "$2/control"
}
compile_control "$A" "$BA"
compile_control "$B" "$BB"
mkdir "$OUT/control-A" "$OUT/control-B"
(cd "$OUT/control-A" && "$PYTHON" "$MEASURE" "$BA/control" "$DATA/mosaic-dna" 2048 3)
(cd "$OUT/control-B" && "$PYTHON" "$MEASURE" "$BB/control" "$DATA/mosaic-dna" 2048 3)
cmp "$OUT/control-A/results" "$OUT/control-B/results"
```

```cpp
#include "aioi/parameters.hpp"
#include "aioi/timing.hpp"
#include "aioi/detail/branch_trials.hpp"
#include <chrono>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <iomanip>
#include <cmath>
#include <sys/resource.h>
#include <bit>
#include <algorithm>
using namespace aioi;
using clk=std::chrono::steady_clock;
static double cpu(){
    struct rusage u{};
    if(getrusage(RUSAGE_SELF,&u)) throw std::runtime_error("rusage");
    return u.ru_utime.tv_sec+u.ru_stime.tv_sec+1.e-6*(u.ru_utime.tv_usec+u.ru_stime.tv_usec);
}
int main(int argc,char** argv){
    std::filesystem::path dir=argv[1];
    const bool dna=dir.string().ends_with("dna");
    const auto type=dna?Datatype::dna:Datatype::aa;
    auto tree=parse_newick(read_text(dir/"start.nwk"),false);
    auto data=parse_fasta(read_text(dir/"alignment.fa"),dna?"dna":"aa");
    auto desc=parse_model(dna?"GTR+R4":"LG+R4",type);
    SubstitutionParameters p;
    initialize_free_rate(desc,p);
    auto model=make_substitution(desc,type,p);
    SequenceLikelihood seq(data,model,true,true);
    seq.enable_model_fit_pattern_classes();
    seq.set_model_fit_workers(8);
    if(dna) detail::enable_gtr_branch_root_fold(seq);
    if(seq.pattern_count()!=(dna?1536:768) || seq.backend()!="aioi-native-double-shared") return 2;
    std::ofstream out("results");
    out<<std::hexfloat<<seq.evaluate(tree)<<'\n';
    auto order=postorder(tree); order.resize(std::stoul(argv[2]));
    EdgeLikelihood profile;
    std::vector<double> scratch;
    auto scope=seq.branch_scope(tree);
    bool packed=seq.pack_branch_trials();
    for(unsigned iter=0;iter<=std::stoul(argv[3]);++iter){
        TimingSession session(true);
        double start=cpu(),prep=0,pack=0,lower=0,upper=0;
        auto begin=clk::now();
        for(auto id:order) {
            const auto a=clk::now();
            seq.prepare_edge_likelihood(tree,id,profile);
            const auto b=clk::now();
            const detail::BranchTrials trials(profile,packed?&scratch:nullptr);
            const auto c=clk::now();
            const auto l=trials.evaluate(0.);
            const auto d=clk::now();
            const auto h=trials.evaluate(10.);
            const auto e=clk::now();
            out<<id<<' '<<l<<' '<<h<<'\n';
            prep+=std::chrono::duration<double>(b-a).count();
            pack+=std::chrono::duration<double>(c-b).count();
            lower+=std::chrono::duration<double>(d-c).count();
            upper+=std::chrono::duration<double>(e-d).count();
        }
        std::cout<<std::fixed<<std::setprecision(5)<<iter<<" wall "<<std::chrono::duration<double>(clk::now()-begin).count()<<" cpu "<<cpu()-start<<" prep "<<prep<<" pack "<<pack<<" zero "<<lower<<" ten "<<upper<<" scratch "<<scratch.size()<<std::endl;
        std::ofstream("edge-"+std::to_string(iter)+".json")<<session.json();
    }
}
```

</details>

## Checks and remaining limits

The patch SHA-256 is `1ee1c9f93111b5d93b2779812e8f147df981a3300bb930dcc0a83ce33b6259dd`. Local CLI digests begin `5cfae6ad070b` and `bccbdd073228`. The Mac patch tool rejected an earlier one-sided test hunk. Adding context on both sides fixed it. The final 15 hunks apply and reverse with `-p1 -F0`, reproducing the built files and restoring the supplied bytes. Applying this patch and `branch_verify_bands.patch` in either order in scratch gave identical source and tests. No combined build enters these results. The 21 specification digests matched.

* The Release CLI build for A and all-target build for B succeeded. Both emitted the same 100 compiler warnings. The selected native tests passed **30/30**, including budget contracts, allocation failures, exact edges, branch and native workspaces, candidate recovery, shared-root, SPR and CLI checks. The edge driver reported 36,240 exact comparisons. A separate replay of the documented Mosaic DNA examples reproduced both CLI trees and traces (two exit-6 partials) and both endpoint files (two normal exits).
* The new branch test visits 63-edge paths, descends to 64 and returns within a single sweep. It uses 4,096 tips, 523 DNA and 528 AA patterns, 11 repeated columns, ambiguous states, gaps and zero and tiny lengths. It compares two runs with the CPU-limited fallback, including workspace release, work charges, trace, verified score, updates and tree. The odd DNA count also bypasses packed trials. The expanded sequence branch executable passed all 527 checks against both libraries. The separately instrumented test executable recorded 50 planned profiles and 12 paths deeper than 63.
* The two selected CTest oracles passed in a separate reference build. Maximum independent AA error was 1.43 × 10⁻¹⁴ or less. The FreeRate oracle covered 15 fixed cases (maximum error 1.89 × 10⁻⁹ or less), nine invalid inputs and two ML replays (both zero difference). Development dependencies were Python 3.12.16, NumPy 2.5.4, SciPy 1.18.1 and jsonschema 4.26.0.
* A small scratch harness compiled both versions of the outside kernels together. All 112 cases matched bytewise in Release and again with `-O2 -fsanitize=address,undefined`. It compared ten arrays including sibling and propagated values and scales, for 513, 520, 523, 768, 1,536, 2,047 and 2,048 sites, both alphabets, tips and internal inputs, with and without repeated classes. Inputs included colliding tags, zeros and subnormal values. The harness compared one baseline slice with either one candidate slice or eight sequential candidate slices processed in reverse order. This checks bounds and ordering. It does not test concurrent execution on GCC or provide a full sanitizer run.

```sh
rel='cpu_budget_correctness|edge_exact_regression|(native_workspace|large_native_workspace|shared_root|optimizer_workspace)_correctness|sequence_(transaction|workspace|allocation)_recovery'
rel="$rel|memory_budget_(contract|correctness)|streaming_allocation_recovery|native_leaf_projection_exact|sequence_(compact|preparation|branch|candidate|specialization)_correctness"
rel="$rel|(parameter_bounds|model_start|model|aa|timing)_correctness|spr_(boundary|stream_correctness|public_compatibility)|timing_contract|cli_contract|beagle_(sequence_allocator|compact_allocation)_recovery"
ctest --test-dir "$BB" --output-on-failure --no-tests=error --parallel 4 -R "^($rel)$"
"$BB/aioi_edge_exact_tests"
cmake -S "$B" -B "$REF" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PYTHON" -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$REF" --parallel 4 --target aioi
ctest --test-dir "$REF" --parallel 2 -V --output-on-failure --no-tests=error \
  -R '^(aa_cli_independent_reference|free_rate_independent_reference)$'
```

The parent run owns the paired Linux measurements, full suite, five-method refresh and implementation status. Recheck dispatch, matched work and the Skew AA regression on the target CPU before adoption. This independent patch leaves production source and benchmark scaffolding unchanged.
