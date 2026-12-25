# Isolated DNA FreeRate fitting control

25 December 2026 JST · aioi 0.1.61-dev · M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15.2–15.3 · RQ-08–12

**A is pristine `08c625a9`. T adds only the [fit patch](../../benchmarks/streamed_spr/dna_fit_isolated.patch).**
The local fitted states matched byte for byte. Production is unchanged.
The [earlier Linux hour](complex-linux-20261225.md#where-the-hour-went)
on `fc6f4930` spent 902.5 and 828.3 s fitting mosaic and skew DNA.
Those inclusive timers and the [combined trial](dna-fit-branch-20261225.md)
cannot establish a speedup for T.

## Separation

Patch SHA-256 `c7ce4bfb9ef750abe253e6ab78774ba3fc9e55c0c54abccfb628451a39b40871`.
All 22 zero-context hunks retain the exact payloads from
[`dna_fit_branch.patch`](../../benchmarks/streamed_spr/dna_fit_branch.patch).
Coordinates below refer to A.

| File | Retained hunks | Scope |
| --- | --- | --- |
| `src/sequence/likelihood.cpp` | 20/57 | Gate after line 84 and all hunks starting at 3374 through 4823 |
| `tests/unit/large_native_workspace_tests.cpp` | 2/4 | Complete `dna_forest_trials` after 376 and its call after 434 |

The original branch tests remain intact. The extra 520-site branch case
and its opt-in are absent. Branch workers, dirty rows, root integration,
outside messages, edge profiles and SPR remain byte-identical to A.
Both hunk coordinates were checked. Forward and reverse application in
scratch matched all 227 files under `src`, `include` and `tests` without
offsets or fuzz.

## Dispatch

* The forest needs a rooted shared native GTR+R4 fit without an invariant
  component, exactly eight requested threads, at least 8,192 tips and
  512–2,048 patterns. Blocking, a memory budget or a CPU limit excludes
  the split. A wall deadline alone allows it. Evaluation charges and
  deadline checks stay in the existing optimizer.
* Each rate has two workers. One prunes a postorder prefix of complete
  subtrees. The other handles independent nodes and waits on the rate
  latch before reading saved roots. Planning falls back to two bands if
  the join count is outside 1–64, prefix plus dependent work exceeds 56%
  of the estimate or a DNA planning allocation fails. LG uses the shared
  slot bookkeeping with its existing single-subtree cut.
* Stock GCC 13 x86-64 Linux Release requires ordered FP controls, SIMD
  enabled and runtime AVX. Only a split extends grouping to DNA there.
  Projections retain the eight-parent-class minimum and 2 MiB active
  child-row limit per scratch vector.
  AppleClang 21 arm64 with ordered transitions and FPCR zero retains its
  existing grouping and paired initial gradient probes. The four-state
  product needs a grouped single-category projection, at least 32 parent
  classes and 512–2,048 patterns **in that band**. On Apple this can also
  apply without a split. Zero rates and unsafe scales keep their identity
  and log paths.

## Local verification

macOS 27.0.1 arm64, AppleClang 21.0.0, CMake 3.31.8, CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Apply once to a fresh T
copy. Build A and T separately with one OpenMP and one OpenBLAS thread.

```sh
(cd "$T" && patch -p1 -F0 < "$PATCH")
cmake -S "$SOURCE" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build "$BUILD" --parallel 4
ctest --test-dir "$BUILD" --output-on-failure -j4
```

* Native CTest passed **86/86 in each arm**, including
  `large_native_workspace_correctness`. Build warnings fell from 102 to 100
  with two implicit integer conversions removed and no new diagnostics.
* T passed **9/9 Release ASan/UBSan controls** with 100 build warnings
  and no sanitizer findings. The [same nine tests and flags](dna-fit-branch-20261225.md#reproduction-and-checks)
  used `-O1 -DNDEBUG`, halt on error and CTest `-j2`. This build disables
  ordered Apple scheduling and exercises the fallback.
* The uneven 8,192-tip, 521-pattern regression includes gaps, ambiguity,
  zero lengths and repeated rates. The same estimator spent seven evaluations
  each on the initial fit and refit. A scratch driver confirmed class use
  at one and eight workers. Scores, frequencies, exchangeabilities, rates
  and weights matched across A, T and a portable control built by omitting
  `AIOI_ORDERED_APPLE_TRANSITION` from T's likelihood object.
  Each 304-byte state pair had SHA-256
  `2d53b11b74528c638303d48f2f60ab1e48028aa2e512a6e3846dd2dd2ee6471b`.
* LLVM coverage recorded two forest plans, 40 latch waits and 269,976
  DNA product calls. Two additional runs with full atomic counters stopped
  early under a 120 CPU-second limit. The retry reached 122.81 CPU s
  before the eight-worker refit. Ordinary Release and dispatch-only
  counters passed at the same limit with identical bytes. The latter
  confirmed two bands in both fits. Compiling the driver separately
  cleared an LLVM profile mismatch warning.
* Independent NumPy 2.3.5 pruning of all 521 uncompressed sites used
  the closed-form transition for the observed equal exchangeabilities.
  Absolute score errors were 9.31 × 10⁻¹⁰ and zero against a 10⁻⁷ limit.
  The optional Python suite was off. The supplied runtime lacks
  `jsonschema` and SciPy.

## Shirokane handoff

The archive of [complex inputs](complex-inputs-20261225.md) matched SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
All ten selected files matched the [receipt](complex-linux-20261225.json).
Both synthetic families have 10,000 genes, 1,000 species and 1,536 distinct
DNA columns. Mosaic has 553,856 gaps and skew 554,419. The eight DNA commands
in `complex`, `complexscan`, `complexhour` and `newhour` matched the
[Linux recipe](complex-linux-20261225.md#reproduction).

Pair A and T on the same eight bound Xeon 6966P-C cores with GCC 13.2,
default Release flags and fresh processes. Alternate order across repeats.
For DTLX ML use 655,360 evaluations with 1,300 s or 2,400,000 with 2,700 s.
Check exit 6, feasible final verification, exact work, score components,
parameters, length-bearing tree and ordered trace before comparing wall,
CPU, peak RSS and fit timers. Keep failed and partial pairs visible.
The 3,600 s controls cap evaluations at 10¹² and allow unequal work.
Linux dispatch, paired timings, long searches, integration and the standing
five-method comparison remain separate. No local 10,000-tip replay was run.
