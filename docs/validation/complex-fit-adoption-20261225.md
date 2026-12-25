# Compact FreeRate fit adoption · 2026-12-25 JST

aioi 0.1.61-dev, snapshot `17191158`. M4/M6, AIOI_SPEC v0.3.0 RQ-08–10,
§§7.4, 12–13 and 15.2. Applied the [measured patch](../../benchmarks/streamed_spr/complex_fit.patch)
with `patch -p1 -F0`. Independent replay of all 21 hunks against the
saved originals reproduced both files byte for byte.

| File | SHA-256 after application |
| --- | --- |
| `src/sequence/likelihood.cpp` | `4e33418ef853747e6215c1943474bb76d3102e08ba2f1b3a2da537fc0e0de48a` |
| `tests/unit/large_native_workspace_tests.cpp` | `05161d728467fb84a1007e31cec2e8059979bdf704b2a4f66a0cd54d52791500` |

## Dispatch and safety

Compact fitting requires a supported backend, rooted GTR+R4 or LG+R4,
no invariant component, no site blocking and no active memory budget.
It normally requires 64 patterns. Supported Arm builds allow 16 at
8,192 or more tips. Projection requires eight or more parent classes
and at most 2 MiB of active child rows per scratch vector. Capacity and
total workspace can exceed this. Grouping relaxes only the usual 1.5
child-to-parent row ratio.

| Platform | Projection gates and ascending state sums |
| --- | --- |
| Apple arm64 | New grouping requires AppleClang 21, stock Release or RelWithDebInfo, ordered transitions, no fast math and FPCR zero. From 8,191 nodes, single-category workers group four internal DNA rows or two internal LG rows. DNA fuses all terms. LG rounds the first 16 products separately and fuses the last four. Serial LG remains direct. |
| Linux x86-64 | AVX requires build and runtime support. Default GNU 13 Release extends grouping to single-category LG from 8,191 nodes. The single-residue shortcut also applies to existing single-category LG projections below that threshold. `-ffp-contract=off` separates multiplies and adds. |
| Linux Arm | Ordered GNU 13 Release retains fused LG sums and the 999-node LG reuse threshold with FPCR zero. |

Only valid single-residue masks select LG columns. Other masks use full
partials. Odd tails store one row. Zero lengths retain identity transitions.
Zero rates bypass projection and unsafe ranges retain log scaling.

Eight workers require at least 8,192 tips and 128 patterns. On ordered Apple
builds the LG subtree split also requires **more than 5,120,000 taxa × patterns**
and both size and work filters. Otherwise those workers keep two site bands.
Equality preserves eligibility for independent gradient trials.

Layouts own masks and child indices. Workers grow private scratch before
taking pointers and overwrite both ranges before combining. Each producer
signals its category latch even on error. Consumers check for errors before
reading the cut subtree. Each category resets transition keys on every score.
The root sum follows pattern order. Gradient pairs fit the remaining evaluation
budget and the optimizer reinstalls the best parameters before returning
from an incomplete search.

## Local checks

macOS arm64, AppleClang 21.0.0, CMake 3.31.8, local BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Isolated builds used
`BUILD_TESTING=ON`, `AIOI_ENABLE_REFERENCE_TESTS=OFF`, `AIOI_BEAGLE_SOURCE_DIR`,
`cmake --build "$build" --parallel 4` and
`ctest --test-dir "$build" --output-on-failure --parallel 4`.
All three builds emitted the same 102 warnings, none on added lines.

* Release passed **86/86**, including 216 independent native workspace checks.
  The new 4,096-tip, 71-site test mixes varied lengths, a zero edge, zero and
  repeated rates, ambiguity and gaps. It checks a five-evaluation stop, exact
  scores and parameters for 1/3/8 requested workers and fresh scoring within
  `1e-7`. The worker assertion is conditional on compact dispatch, which
  uses 1/3/4 workers here. With the original likelihood and expanded test,
  all 18 output lines matched Release. Those lines cover the existing
  workspace cases. The new regression checks its results internally.
* Release with `AIOI_ENABLE_SANITIZERS=ON` passed **7/7** selected tests
  with no ASan or UBSan diagnostics. These covered native, large native,
  shared-root and optimizer workspaces plus sequence allocation,
  transaction and workspace recovery.
* A temporary probe required compact dispatch. All 72 scores matched
  the original bitwise across eight cases, three worker requests and
  model changes followed by restoration. At 8,192 tips, 625 LG patterns
  kept two bands and 626 split the balanced tree. A skewed tree kept two
  bands. A `2^-900` edge exercised log scaling. Reversing concurrent gradient
  models preserved scores and the incumbent with a shared layout and
  separate scratch. ThreadSanitizer reported no races in all eight probe
  cases. Instrumentation covered the probe and likelihood translation unit.
* Direct Apple kernel probes matched **4,582,368** scalar outputs bitwise
  in each of Release and ASan/UBSan, including boundary rows, odd tails,
  identity matrices and invalid high mask bits. Guards stayed intact.
  CMake disables ordered Apple grouping and the Apple subtree split under
  sanitizers. The sanitized kernel probe called the projections directly.
* Both likelihood sources cross-compiled for macOS x86-64. Their AVX LG
  loops used separate multiplies and adds. Linux runtime checks are pending.

## Debug ASan/UBSan

CTest recorded **82 passes and four timeouts**. After 32 passes,
`ctest -F` resumed from the verified checkpoint and restarted all four
interrupted tests. Of 54 remaining tests, 50 passed and four reached
CTest's default 1,500-second timeout (exit 8). The sandbox denied
`/bin/ps` during timeout handling.

All four timed-out executables then ran to completion outside CTest, each
with exit 0. The working directory, Debug binaries and sanitizer settings
were unchanged. At most four tests ran concurrently.

| Standalone rerun | Seconds | Coverage |
| --- | ---: | --- |
| `sequence_candidate_correctness` | 1,347.49 | 1,812,436 candidate checks |
| `spr_boundary` | 1,172.26 | 60,000 midpoints, fitted replay and zero branches |
| `inside_reuse_correctness` | 2,338.66 | 92,439 checks including 10,000 moves and rollbacks |
| `large_native_workspace_correctness` | 1,997.10 | Expanded regression and all 18 workspace output rows |

The combined Debug results cover the same 86 tests as Release with no
ASan or UBSan diagnostics. No adoption issue was found in the local review.

See the [prior 10,000-tip measurements](complex-fit-20261225.md).
Benchmarking, the five-method comparison and integrated status are separate.
