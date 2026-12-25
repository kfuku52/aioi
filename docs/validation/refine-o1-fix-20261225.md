# Apple arm64 FreeRate protein pruning at O1

25 December 2026 JST · aioi 0.1.61-dev · snapshot `06235324`, production
`6d9153ef` · M1 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§13 and 15.2 ·
RQ-08, RQ-10, RQ-12, RQ-20

**Both failing O1 configurations now match the original generic pruning
results bit for bit.** The [diagnosis](refine-o1-20261225.md) found that
AppleClang 21 fused all 20 products into their sums at plain O1 and none
with contraction off. The specialized row rounded 16 products separately
and fused four. The root scores alone hid the discrepancy.

Only the [non-cherry dispatch](../../src/sequence/likelihood.cpp#L2520)
changed. The [CMake marker](../../CMakeLists.txt#L123) selects the verified
Release and RelWithDebInfo schedule. Combined ASan and UBSan retain the
[all-fused schedule](../../src/sequence/likelihood.cpp#L224). Other builds
without the marker and all fast-math builds bypass this specialization.
The Apple guard encloses both Clang feature queries. The reductions,
cherry shortcut, DNA dispatch, tests and line numbers outside the guard
are unchanged.

## Exact checks

The unmodified [large workspace test](../../tests/unit/large_native_workspace_tests.cpp#L598)
ran in each configuration. Times are CTest seconds. The three baseline
failures returned exit 8 at the first WAG+R4+I generation. Passing runs
completed the weight update and subsequent DNA checks.

| Configuration | Before passed | After passed | Before s | After s |
|---|---:|---:|---:|---:|
| Release `-O1 -DNDEBUG` | 0/2 | 2/2 | 40.34, 61.52 | 38.13, 46.51 |
| Same with `-ffp-contract=off` | 0/1 | 1/1 | 38.48 | 38.62 |
| Default Release `-O3 -DNDEBUG` | 1/1 | 1/1 | 19.16 | 22.16 |
| RelWithDebInfo `-O2 -g -DNDEBUG` | 1/1 | 1/1 | 34.22 | 24.86 |
| Release `-O1 -DNDEBUG` with ASan and UBSan | 1/1 | 1/1 | 194.44 | 184.80 |

The likelihood object and workspace executable are byte-identical before
and after in both default Release and O1 with ASan and UBSan. The default
Release workspace executable SHA-256 is
`664861e31cb616ccd69eb2aa30ae4e933f08e2ab90f72b0e6b4a69f249724d42`.
RelWithDebInfo retained identical objects and all 11 file-backed executable
sections despite different linked files. Each O1 build without sanitizers
changed only the likelihood object and archive offsets. All 403 external
definitions matched. All 18 LG and WAG Gamma phase hashes matched within
each build across the change.

Separate temporary probes followed the [reproducer](refine-o1-20261225.md#reproduction)
through both generations, returning 1 on any mismatch. One used the exact
fixture and the other changed only the model to LG+R4. The table counts
unequal doubles against generic pruning across both generations, including
the root, coefficients and inside partials.

| Model | Doubles | O1 before | O1 contraction off before | Either after |
|---|---:|---:|---:|---:|
| WAG+R4+I | 25,602 | 10,198 | 8,536 | 0 |
| LG+R4 | 20,482 | 10,272 | 8,851 | 0 |

The original plain O1 WAG dump reproduced the diagnosis SHA-256. Both
patched probes matched the original generic bytes, including signed zeros.
Independent BEAGLE root and edge checks retained the absolute `1e-7` limit.
The largest edge difference across all probes was `5.82e-11`.

## Paired timing

CTest runs overlapped other work and failures stopped early. After testing,
the WAG probe timed [lines 583–586](../../tests/unit/large_native_workspace_tests.cpp#L583)
with a steady clock, summing both generations per process. On the same
shared host with unchanged worker settings, warm up each arm once, then
alternate execution order for eight pairs. Every dump repeated its arm's
original bytes. The last column gives the median paired change in elapsed
time and its range.

| Build | Before median ms | After median ms | Paired change |
|---|---:|---:|---:|
| Default Release | 55.13 | 55.19 | +0.52% (−0.82 to +2.91%) |
| Plain O1 | 88.63 | 79.44 | −10.81% (−11.32 to −9.27%) |
| O1 with contraction off | 88.98 | 80.88 | −8.90% (−12.68 to −4.73%) |

Release split 4/8 in each direction with identical probe code. The generic
path took less time in all 16 O1 pairs, whose baselines failed exact
comparison. These measurements cover only this fixture.

## Reproduction and scope

Use the [offline commands](refine-o1-20261225.md#reproduction) on macOS
27.0.1 arm64 with SDK 27.0, AppleClang 21.0.0.21000334, CMake 3.31.8,
local BEAGLE `615c85312953c7febffc0d79b213d060e5302412` and four build
jobs. Use separate directories per row, omit the flags override for
defaults and rebuild each directory after the change. References and
benchmarks stayed off. Python 3.12.16 and NumPy 2.3.5 checked the dumps.

For the extended checks build the corresponding `aioi_*_tests` targets.
Select `^(sequence_.*|native_leaf_projection_exact|native_workspace_correctness|shared_root_correctness|optimizer_workspace_correctness|edge_exact_regression|large_native_workspace_correctness)$`.
Plain O1 passed 14/14 including the repeat. O1 ASan and UBSan passed
14/14 with halt on error and no sanitizer diagnostics. Release ran the
large test separately, then passed 14/14 with `version_contract` in its
place using the rebuilt `aioi`. All **46/46** patched CTest executions
passed with no skips, disabled tests or timeouts.

Each clean build emitted 100 compiler warnings. Each
incremental build repeated 34 of them with no new warning. The version
check reported CMP0054. An early scratch RelWithDebInfo probe link preceded
archive creation and succeeded after the build finished.

Preprocessing confirmed generic dispatch for O3 with contraction off,
ASan alone, UBSan alone and fast math. Both fast-math probes emitted four
NaN warnings each. A non-Apple guard probe with an undefined feature
query also passed. AppleClang exposed identical macro sets with and
without `-ffp-contract=off`. The guard cannot detect that override when
both sanitizers are active. Only their default contraction mode was tested.
Linux equivalence, the full suite, the five-method comparison and
implementation status belong to the separate parent run.

The [132-file production digest](ordinary-root-dispatch-20261223.md#build-and-provenance)
changed from `e75472fcf584aa3fcd03675ec093a01981f32a6dd888ea110e86acc51f91c0d7`
to `f4649edd8144d5432d6e7427459983753dd669756c678fe00c603c3d955cb0ac`.
All 21 specification files and the original manifest verified.
