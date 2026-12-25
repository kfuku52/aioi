# Adopting exact pattern work in FreeRate fits

25 December 2026 JST · aioi 0.1.62-dev · M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16 · RQ-08–12

A is `45e68769`, including the unrelated [worker synchronization fix](handoff-worker-sync-20261225.md).
B adds only the [measured patch](../../benchmarks/streamed_spr/fitted_model_work.patch).
It [reuses class projections](fitted-model-work-20261225.md#what-changed)
while preserving full model trials. `/usr/bin/patch -p1 -F0` matched
27/27 hunks exactly. Scratch reversal restored all three originals.
All 21 bundle hashes passed.

| File | Adopted SHA-256 |
|---|---|
| `src/sequence/fixed_model_pattern_classes.hpp` | `12f61c0a3ff7e45cda0d1de8c8227a24c0cd148570b78499ef043203852877cf` |
| `src/sequence/likelihood.cpp` | `44bf60363c4e64a15c17d0b22e1677a799c7797facace5557c6761eda43d60b0` |
| `tests/unit/large_native_workspace_tests.cpp` | `0070e8c7c81d72f130ac27970a77b0189c2de0ec3da2222c73c3763a92c8bb4c` |

## Supplied Linux comparison

Shirokane jobs `137196567.1–6` used eight Xeon cores and a ceiling of
655,360 evaluations on all six 10,000-tip cases below. After excluding
the first warm pair, each case had three measured pairs. Median paired
wall reductions were **4.97–19.03%** overall and **13.6–35.6%** in fitting.
Joint log likelihood, trees, search ledger, ordered trace, model and rates matched.

At 2.4 million evaluations, the first six pairs (`137196567.7–12`) also
matched. B took less wall time in **4/6**. Skew DNA and X1-B DNA took
longer despite lower CPU time. Longer repeats and the [earlier Linux study](refine-linux-20261225.md)
are separate. These caps leave convergence and equal-time quality open.

## Local evidence

Local checks followed the [trial protocol](fitted-model-work-20261225.md#reproduction)
on macOS 27.3.1 arm64 with AppleClang 21, CMake 3.31.8, pinned CPU
BEAGLE and four build jobs. The archive digest matched before extraction.
Each build retained A’s 100 compiler warnings.

| Focused CTests | Passed | `large_native_workspace_correctness` |
|---|---|---|
| Release | 29/29 | 26.22 s |
| ASan/UBSan Release `-O1 -DNDEBUG` | 9/9 | 241.60 s |
| ASan/UBSan Debug `-g0 -O1` | 19/19 | 762.19 s |

Release also passed the workspace test with `AIOI_FIT_REUSE=1` and the
model transfer reference. Sanitizer builds disable ordered Apple kernels.
There were no CTest skips or sanitizer findings. Separate AA and FreeRate
Python references could not run without jsonschema and SciPy.

* ASan/UBSan matched 150 original layouts, including 12 above 4,096
  patterns and 138 successful map retries after injected `bad_alloc`.
* All 31 dispatch checks matched serial scores bitwise across DNA and LG
  cutoffs, zero rates and log-space fallback. Rejected cuts and forest
  allocation failures restored two bands.
* Producers publish rows or exceptions before releasing the category latch.
  Focused ThreadSanitizer probes passed with fresh and reused workers.
  All four LG scratch failures propagated and retries matched.
* All 48 simulated CPU, wall and boundary stops matched A on reason,
  charges, score and fitted parameters.

Eight-worker fixed-tree fits used 112 evaluations on 1,536 DNA patterns
or 18 on 768 AA patterns. AB warmed each case before BA, AB, BA.
All **48/48** partial fits matched within case except for clocks.
Fresh BEAGLE differed by less than 9.32 × 10⁻¹⁰. Median fit wall seconds
A / B and median paired savings reflect unpinned runs overlapping other checks.

| Family | GTR+R4 | LG+R4 |
|---|---|---|
| Mosaic | 1.889 / 1.443 (22.9%) | 2.185 / 2.147 (6.8%) |
| Skew | 2.112 / 1.735 (25.9%) | 2.749 / 2.038 (26.9%) |
| X1-B DNA and X1-A AA | 1.915 / 1.385 (27.4%) | 2.125 / 1.868 (12.0%) |

Two DTLX CLI pairs using the default `etahour` schedule reached the
revised 655,360 evaluation ceiling (feasible exit 6).
Scores, trees, traces, models, search, 78 counters, 82 phase call counts
and 1,005 warnings matched within each pair. Mosaic DNA wall time was
78.13 / 62.21 s. Skew AA took 167.42 / 168.28 s despite faster fitting
(84.83 / 71.69 s). Branch optimization took 66.01 / 80.73 s.
One pair under varying load cannot isolate an end-to-end gain.

**Numerical limit.** Uncompressed fixed-tree pruning with NumPy’s
eigensolver exceeded an exploratory 10⁻⁷ absolute check in both arms on
Mosaic AA (1.54 × 10⁻⁶) and Skew AA (1.21 × 10⁻⁶). Uniformization agreed
with NumPy within 7.46 × 10⁻⁹. All 216,142 public transition matrices
matched byte for byte across builds. With those matrices the same pruning
code matched all six scores within 1.12 × 10⁻⁸.
