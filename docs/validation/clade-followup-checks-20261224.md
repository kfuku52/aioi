# Release verification for isolated zeros and ranked DNA SPR

24 December 2026 JST · aioi 0.1.61-dev · M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**The installed Release passed verification.** All 116 Release CTests passed and
the independent verifier checked 560 fresh fits. The five family-weighted
RF means match the [earlier clade run](clade-screen-production-20261223.json).
The standing comparison uses one worker. The [integrated search](../../src/search/nni.cpp)
uses the hierarchy only on full 320,000-placement compact ranked DNA
panels with no protected edges. See the boundary and hierarchy checks
below and the [separate Linux study](clade-linux-next-20261224.md) for
evidence about the eight-worker path.

## Build identity and coverage

The supplied revision is `8bce7815e7c718ec9fe01f9f258373072507b215`.
The copy has no Git metadata. The installed CLI reports
`aioi 0.1.61-dev commit=unversioned`, adaptive CPU double and BEAGLE
4.1.0 CPU double verification. The SHA-256 values for [nni.cpp](../../src/search/nni.cpp)
and [clade_hierarchy.hpp](../../src/search/clade_hierarchy.hpp) match the
[recorded integrated trial](clade-integrate-20261224.md#build-identities).
The [receipt](clade-followup-checks-20261224.json) includes both hashes
and the installed file inventory. The receipt's SHA-256 is
`f59ddcea1deff8ecc6fae63044181337e3c62b102cb925382a8e769e93264662`.

| Item | SHA-256 |
|---|---|
| [Production sources](ordinary-root-dispatch-20261223.md#build-and-provenance) · 130 files | `081596a43b848e44999f6e9e1e852f3d8c11fffc6f868bae157ad48be35cacd4` |
| Installed `bin/aioi` | `06d3d323f53b3bbe3f34c079b1957bf45d52efdb76ab139c4d554331206696dc` |
| GeneRax 2.1.3 | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |
| Relocated suite descriptor | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Preserved specification manifest | `08cfe1fd80278e79652e7382d6fa82f73a723119967c8521fc0ab654725c00fa` |

This shared Apple M2 Max ran macOS 27.0.1 arm64, AppleClang
21.0.0.21000334, C++20 and CMake 3.31.8. The offline build used BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Development checks used
Python 3.12.16, DendroPy 5.0.8 and jsonschema 4.26.0.
Release configuration through installation ran from 08:22:39 to 08:23:55.
Both ordinary builds enabled benchmarks and used `-O3 -DNDEBUG`.
The installed version contract and CPU resource check passed.
Each build emitted 102 compiler warnings. The direct contract check
emitted the CMake CMP0054 developer warning.

| Check | JST | Passed | Elapsed s |
|---|---|---:|---:|
| Release with references | 08:23:56–08:25:22 | 116/116 | 85.72 |
| Release without references | 08:25:54–08:26:54 | 91/91 | 59.72 |
| ASan and UBSan CTests | 08:24:41–08:27:38 | 3/3 | 176.17 |
| Instrumented hierarchy self-test | 08:27:38–08:27:40 | 1/1 | 2.06 |

The first two suites share the same 91 native test names. All 25
additional reference CTests passed. CTest ran every registered test.
Python skipped one Linux-only GNU time collector subtest on macOS.
Builds and checks overlapped and finished before the timed comparison.
The bundle's 21 files matched the manifest before and after the run.
The manifest itself also retained its original digest.

The sanitizer build used `-O1 -DNDEBUG` with both sanitizers set to halt
on error. [SPR boundary tests](../../tests/unit/spr_boundary_tests.cpp)
compare seven-worker exact scoring with eight-worker screening, protect
isolated zero endpoints and check fallback on adjacent zeros. The tests
cover a 127-edge interval and compare 62 placements beneath a tied
parent with exact regrafts. The sequence candidate and parallel SPR
reconciliation tests also passed. The standalone self-test reported
6,007 placements, 4,884 drops, 2,784 sparse moves and 11,722 overlapping
checks with zero violations. These selected checks do not establish
convergence at 10,000 tips. Linux and leak checks were outside this run.
This JC DNA run leaves the [earlier raw protein discrepancies](clade-linux-next-20261224.md#decisions-tradeoffs-and-limits) open.

## Fresh standing comparison

The [registered regression suite](../../benchmarks/generax/README.md#reusable-five-method-report)
ran from 08:27:58 to 08:31:03 JST (185.24 s), session `20261224T082758-ecaacb1f`.
The sandbox denied the preflight CPU query. Authorized local execution
read the CPU identity through the unchanged runner. No fit ran during
preflight. The runner validated the frozen inputs before and after
measurement. The suite matches `fair_suite.json` after relocating the
two input directories.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1876 | 11.2737 | 12.22 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1942 | 11.3300 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2609 | 7.5769 | 12.28 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2448 | 7.6938 | 12.03 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.6051 | 9.7391 | 15.19 | 42,007–272,374 |

All five methods ran once per case in cyclic order. All 112 cases
qualified for both the common-output and all-success analyses.
Missing, unavailable, failed, partial, timed out, late, cache error,
output error, resource fallback, imported and reused counts were each
0/560. All timings are fresh.

The means give each of the 20 families equal weight after averaging
within each family. RF is normalized unrooted Robinson–Foulds distance
to truth. Maxima and evaluation ranges use individual fits. Peak RSS
in MiB equals the byte count from `time -l` divided by 1,048,576.

The 104 inside-reuse inputs comprise 32 pure X1, 64 DTLX and eight MSC
cases. Eight more inputs use both prefixes of the first four archived DL
families. The cases have 6–20 genes, 8 or 16 species and 100 or 500 sites.
All methods shared the JC DNA alignment, species tree, gene mapping
and NJ start for each case. They used seed 0, nominal SPR
radius five, D = 0.1, L = 0.2, T = 0.1 (zero for DL), one worker and
a 60 s end-to-end ceiling. GeneRax used native stopping without history
traceback. aioi searched all roots with support off, up to 100 rounds,
K = 24 and 500,000 counted evaluations. The search cap was 499,971
with 28 diagnostic slots and one final verification reserved.

The longest fit took 2.521 s. Actual time and work varied.
GeneRax has no comparable evaluation counter. The five RF means and
three aioi evaluation ranges matched the earlier 00:10:34–00:13:54 JST
run at recorded precision. These aggregate results do not establish
per-case tree identity. The host's one-minute load average
ranged from 31.14 to 45.69 in 38 samples at roughly five-second
intervals. Other work could run concurrently. One repetition cannot
resolve a speed change. This suite records endpoints only.

## Independent audit and inventories

The [verifier](../../benchmarks/generax/fair_compare_verify.py) ran
08:31:03–08:31:27 JST (24.00 s) after measurement. It checked
560 complete inventories, 560 recorded process peaks, 560 commands,
224 GeneRax model and rate contracts, 336 aioi schemas, budgets and
traces, 1,120 rooted and unrooted RF distances and five family means.
All 560 execution keys were distinct. The protocol's aioi hash matched
the installed CLI. All 336 native runs and 5,210 trace lines
reported 0.1.61-dev.

The [sanitized receipt](clade-followup-checks-20261224.json) preserves
the verifier's top-level fields. It hashes the original `verify.json`,
protocol, result files, summary and comparison. The five report files
matched their session copies byte for byte. A second inventory pass
rehashed 13,440 files across the 560 runs, excluding each
`cache-entry.json`. Each GeneRax fit had 48 files and each aioi fit
had eight. Each row records the seal time, execution key, file count,
inventory and tree digests, RF, wall time, peak RSS in bytes and counted
evaluations where available. The raw outputs remain in scratch.

To reproduce each inventory digest, hash the compact, sorted-key JSON
map from run-relative file name to lowercase SHA-256 using the runner's
`digest` function. Hash the map of execution keys to those digests
the same way for the combined value. Session paths and timestamps can
change raw output hashes on a rerun.

| Evidence | SHA-256 |
|---|---|
| Unextended verifier output | `71b81418bc3af25b6aa57f53bb935c51b4d7668108ca1d30d5cec85b67d05af3` |
| All run inventories | `01dc8d70c4b17a51b1fa99b5f889f3cbc2c1a05d435553b94c43a287c96ae55f` |
| Final tree hashes by execution key | `bb6b5fee48111a6a4203f5b0c8c21d7f6de20525dd1dde844907783bd147c95c` |

## Reproduction

Start with the supplied project copy in `P` and an empty private temporary
directory outside it in `S`. Put the CMake tool directory on `PATH`. Set
`BEAGLE` to the pinned source tree and `PY` to the development interpreter.
Use the supplied `dtlx-python` and `python` module directories in that
order on `PYTHONPATH`. Set `GX` to the optimized GeneRax 2.1.3 executable,
`SUITE` to `fair-current-relocated-suite.json` and `HELD` to the common
parent of the two frozen input directories. No input files need editing.

```sh
set -e
export TZ=Asia/Tokyo PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
cd "$S"
mkdir "$S/tmp"
export TMPDIR="$S/tmp"
cmake -S "$P" -B "$S/release" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DPython3_EXECUTABLE="$PY" \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build "$S/release" -j4
cmake --install "$S/release"
"$S/install/bin/aioi" --version
"$S/install/bin/aioi" resources
cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.61-dev \
  -P "$P/tests/integration/version_contract.cmake"
ctest --test-dir "$S/release" -j4 --output-on-failure --output-junit "$S/tests.xml"
(
  unset PYTHONPATH
  cmake -S "$P" -B "$S/native" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
  cmake --build "$S/native" -j2
  ctest --test-dir "$S/native" -j4 --output-on-failure --output-junit "$S/native_tests.xml"
)
```

Build the existing [hierarchy driver](../../benchmarks/streamed_spr/clade_hierarchy.cpp)
only in the separate sanitizer tree. The temporary include links the driver
to the instrumented core. It adds no CTest or source change.

```sh
cat > "$S/hierarchy.cmake" <<'CMAKE'
function(add_probe)
  add_executable(clade_hierarchy benchmarks/streamed_spr/clade_hierarchy.cpp)
  target_link_libraries(clade_hierarchy PRIVATE aioi_core)
  set_target_properties(clade_hierarchy PROPERTIES CXX_EXTENSIONS OFF)
  target_compile_options(clade_hierarchy PRIVATE -Wall -Wextra -Wpedantic -Wshadow)
endfunction()
cmake_language(DEFER CALL add_probe)
CMAKE
cmake -S "$P" -B "$S/sanitize" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DAIOI_ENABLE_SANITIZERS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DCMAKE_PROJECT_aioi_INCLUDE="$S/hierarchy.cmake"
cmake --build "$S/sanitize" -j4 --target aioi_spr_boundary_tests \
  aioi_sequence_candidate_tests aioi_parallel_spr_reconciliation_tests clade_hierarchy
(
  export UBSAN_OPTIONS=halt_on_error=1 ASAN_OPTIONS=halt_on_error=1
  ctest --test-dir "$S/sanitize" --output-on-failure -j2 \
    -R '^(spr_boundary|sequence_candidate_correctness|parallel_spr_reconciliation)$' \
    --output-junit "$S/san_tests.xml"
  "$S/sanitize/clade_hierarchy" --self-test
)
```

Use byte-identical copies of the runner and its two analysis modules in
scratch. The two links resolve archived file names. Start with absent
cache and report directories. Run the verifier from the supplied project
so it uses the original run schema. Keep Python assertions enabled.

```sh
mkdir -p "$S/runner/benchmarks/generax" "$S/runner/benchmarks/results"
for script in fair_compare.py conditions_metrics.py trees.py
do
  cp "$P/benchmarks/generax/$script" "$S/runner/benchmarks/generax/$script"
  cmp "$P/benchmarks/generax/$script" "$S/runner/benchmarks/generax/$script"
done
for d in inside-reuse-heldout generax-ml-heldout
do
  ln -s "$HELD/$d" "$S/runner/benchmarks/results/$d"
done
test ! -e "$S/cache"
test ! -e "$S/standing"
"$PY" -B "$S/runner/benchmarks/generax/fair_compare.py" --aioi "$S/install/bin/aioi" \
  --generax "$GX" --suite "$SUITE" --directory "$S/standing" --cache "$S/cache" --no-import
"$PY" -B "$P/benchmarks/generax/fair_compare_verify.py" --directory "$S/standing" \
  --cache "$S/cache" --output "$S/verify.json"
```
