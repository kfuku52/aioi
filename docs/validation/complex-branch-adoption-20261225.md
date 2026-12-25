# Ordered branch trials and LG outside updates

25 December 2026 JST · aioi 0.1.61-dev · snapshot `4d88693b`

M1/M4/M6 · AIOI_SPEC v0.3.0 §§7–8, 12–13, 15.2–15.3 · RQ-08–12

**Adopted both changes together.** No concrete defect surfaced. Supplied
Shirokane results showed identical trees and scores with about 5% less DNA
wall time from packing and 24–27% less LG wall time from outside updates
on two 2.4-million-evaluation jobs. Earlier [branch](complex-branch-20261225.md)
and [outside](complex-outside-20261225.md) CLI trials slowed down on a
shared Mac. The [sequential Mac control](complex-mac-20261225.md) reduced
outside time in 6/6 pairs and CLI time in 5/6 with identical trees and
traces. It stopped before SPR. No new benchmarks were run.

## Source verification

The `07568a43` archive and `probe.patch` matched the upload manifest and
[recorded hashes](complex-mac-20261225.md#reproduction). Applying the
combined trial in scratch and independently applying all 17
[branch](../../benchmarks/streamed_spr/complex_branch.patch) and 14
[outside](../../benchmarks/streamed_spr/complex_outside.patch) hunks over
root, repeat, fit and rescore with `patch -p1 -F0` gave identical bytes.
The other four trial files already matched production. Reversing both
patches restored the inputs.

| Adopted file | SHA-256 |
|---|---|
| `include/aioi/detail/branch_trials.hpp` | `7cb9e780a83a69a7abfa8f02f5437e9cde56d7292c5a3d64635eb10c54f9f903` |
| `include/aioi/likelihood.hpp` | `d88d20ff64216d0b611b2da17bae529206b69ba42ad0244c9a36ec71ee64194b` |
| `src/search/nni.cpp` | `b6b0d5d2dab71076772335af688174f95a49d323a10f17fad6d1ebb8d521e212` |
| `src/sequence/likelihood.cpp` | `900929b4e7230ebd4e7512cb9819d0db4500f67c23fab2348bc3d40e447eb41d` |
| `tests/unit/edge_exact_tests.cpp` | `12f4221a019741cbe6c8ce04979eb2aa67c2c87bef5b9bebcebae35aa8b6cfb3` |
| `tests/unit/large_native_workspace_tests.cpp` | `e2a6975a327840c9e20ee3645ef4d8a59a461572a06ac94ed59700873eaeaccd` |

## Safety review

Both paths require an incremental shared-root sweep, eight requested
threads, at least 4,096 taxa, ordered floating-point controls, no site
blocking and no active memory budget.

* **Trials.** One sweep owns up to 1,376,256 bytes of packed doubles.
  Each view expires before the next coordinate. Packing requires DNA or
  LG, four positive FreeRate rates and weights, 512–2,048 patterns in
  multiples of eight and MAD off. Allocation failure bypasses packing.
  A short distance, probability below `1e-9`, total at most `1e-200` or
  nonfinite center discards the partial sum and retries the entire trial
  through the existing evaluator. State, category and site order stay fixed.
* **Outside.** Positive-rate LG+R4 needs 513–2,048 patterns, bounded
  observations, no packed cherries and no CPU limit. The 63-edge cap
  bounds the queue to 125 steps and pins at most 64 tip rows through
  assembly. The owner sizes outputs and assigns tokens before dispatch.
  Planning exceptions release the workspace. Each slice and category
  caches input projections for one matrix. A tag mismatch in any of the
  64 slots forces recomputation. Outside factors and scales stay site-specific.
* **Execution.** Linux x86-64 GCC 13 checks runtime AVX for outside and
  AVX-512F for packing. Multiply and add stay separate. The caller and
  seven workers traverse dependencies in disjoint site ranges. The mutex
  publishes the plan and the caller waits for every worker before clearing
  it. Worker setup failure or inherited nonstandard controls retain the
  original path. AppleClang 21 arm64 uses serial outside updates. LG
  sibling and score dots round 16 products separately and fuse the last
  four. Propagation, basis and DNA score dots fuse throughout. Derivative
  probability sums use rounded products.
* **Search.** Packing stays serial. CPU and wall polls, trial charges,
  reconciliation and prior terms, the reserved full evaluation, `1e-7`
  verification check, `1e-8` improvement test and rollback are unchanged.

## Local verification

macOS 27.0.1 arm64, AppleClang 21.0.0, CMake/CTest 3.31.8, CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Both builds used
`CMAKE_BUILD_TYPE=Release`, `BUILD_TESTING=ON`, `AIOI_ENABLE_REFERENCE_TESTS=OFF`
and `--parallel 4`. The sanitizer build added `AIOI_ENABLE_SANITIZERS=ON`,
`CMAKE_CXX_FLAGS_RELEASE=-O1 -DNDEBUG` and halt on error.

| Selected CTests | Passed | Failed or skipped | GTR / LG scratch doubles |
|---|---|---|---|
| Release | 21/21 | 0 | 10,240 / 43,008 |
| ASan + UBSan | 4/4 | 0 | 0 / 0 |

```sh
common='cpu_budget_correctness|edge_exact_regression|sequence_(transaction|workspace)_recovery'
extra='(memory_budget|mad_rooting)_(correctness|contract)|streaming_allocation_recovery|native_leaf_projection_exact'
extra="$extra|sequence_(compact|preparation|branch|candidate|specialization)_correctness|sequence_allocation_recovery"
extra="$extra|(timing|native_workspace|shared_root|large_native_workspace|optimizer_workspace)_correctness"
ctest --test-dir "$RELEASE" -j 1 --output-on-failure --no-tests=error -R "^($common|$extra)$"
ctest --test-dir "$SANITIZED" -j 1 --output-on-failure --no-tests=error -R "^($common)$"
```

Both builds passed 36,240 bitwise edge checks and emitted the same 102
compiler warnings, none on added lines. Sanitizer CTests used the fallback.
Release also compared one and eight requested threads on 4,096 tips and
513 LG patterns. All 21 specification hashes matched.

### Temporary correctness checks

* Two 4,096-tip LG+R4 ladders with 520 patterns started at depths 63
  and 64. One thread, eight threads and eight with a CPU limit agreed
  within each ladder on all lengths, tree, trace, score and work. Each
  used 256 evaluations and made 16 updates. Fresh uncached scores matched
  exactly. The CLI has no per-kernel dispatch counter.
* Release passed 504 bitwise comparisons and 126 invalid-length checks
  across packing boundaries, failed allocation, changed rounding, disabled
  scratch, WAG and a nonfinite final center.
* The extracted packed kernel under `-O1` ASan/UBSan matched 240 Release
  results bitwise and took all 60 expected fallback decisions at 512,
  520 and 2,048 patterns. The Release library supplied the packed buffers.
* Direct dispatch of the extracted worker and outside code passed 6,400,188
  bitwise comparisons against scalar arithmetic under ASan/UBSan and again
  under ThreadSanitizer at `-O1`. Five paths covered 0–125 steps, 2/4/8
  participants, collisions and team reuse. No sanitizer diagnostics arose.
  This arm64 check did not execute native x86 AVX or AVX-512F.

Full Release and reference suites, the five-method comparison, cluster
validation and integrated reporting remain with the parent run.
