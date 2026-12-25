# Release verification for the integrated 10,000-tip changes

25 December 2026 JST · aioi 0.1.61-dev · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**Both Release suites passed. All 560 fresh fits reproduced the
December 24 trees and accuracy metrics exactly.** Every aioi fit also
matched its evaluation count, stopping reason and objective components.
The native tests exercise the large-tree changes. The standing comparison
measures regression on small JC DNA inputs.

## Release and sanitizer checks

The supplied revision is `fc6f493003936539664b98591f6c159a29cc6bb4`.
The copy has no Git metadata. I hashed the 132 production files using the
[documented recipe](ordinary-root-dispatch-20261223.md#build-and-provenance)
and checked nine final files against the [candidate root](complex-rescore-adoption-20261225.md)
and [branch and outside](complex-branch-adoption-20261225.md) adoption
reports. The later report supplies the final `nni.cpp` hash. All nine
matched. All 21 specification files matched their manifest. The bundle
and its manifest stayed byte-identical throughout.

The shared Apple M2 Max had 12 logical CPUs and 64 GiB of memory.
The host ran macOS 27.0.1 (26A434), arm64. Both full C++20 builds used
CMake 3.31.8, AppleClang 21.0.0.21000334, Release `-O3 -DNDEBUG`,
testing and benchmarks enabled, and CPU BEAGLE source
`615c85312953c7febffc0d79b213d060e5302412`. Development checks used
Python 3.12.16, DendroPy 5.0.8 and jsonschema 4.26.0.

Release configuration through installation ran 09:30:48–09:32:22 JST.
The installed CLI reported `aioi 0.1.61-dev commit=unversioned`,
adaptive double-precision CPU scoring and a BEAGLE CPU verifier.
Its version contract passed. `aioi resources` confirmed CPU likelihood
support with BEAGLE `4.1.0 (PRE-RELEASE)`.

| Check | JST on December 25 | Passed | Elapsed s |
|---|---|---:|---:|
| Release with references | 09:32:22–09:34:05 | 116/116 | 102.64 |
| Native Release with references off | 09:33:03–09:34:22 | 91/91 | 79.30 |
| ASan and UBSan boundary, sequence and candidate CTests | 09:33:22–09:36:36 | 6/6 | 194.59 |
| ASan and UBSan edge and large workspace CTests | 09:33:18–09:36:24 | 2/2 | 185.69 |
| Instrumented hierarchy self-test | 09:33:18–09:33:22 | 1/1 | 3.83 |
| Repeat for complete edge and workspace logs | 09:40:49–09:43:28 | 2/2 | 158.56 |

Both full suites passed the same 91 native tests. All 25 additional
reference tests passed. No CTest failed, timed out or skipped. One
Python subtest skipped the Linux GNU time collector on macOS. The
test names and compiler warning counts by category matched December 24.
Each of the three builds emitted 102 compiler warnings. CMake reported
CMP0054 developer warnings in the MSC unknown and version contracts
in both full suites and in the installed version check.

The two initial sanitizer CTest groups overlapped in one build directory.
CTest kept the six-test log and shortened the large workspace test's
passing output in the other XML file. I repeated the two edge and
workspace tests after independent verification and retained their full
output. This gives eight distinct sanitizer CTests. All instrumented
checks used `-O1 -DNDEBUG` and halt on error. No ASan or UBSan
diagnostics appeared. Check durations include concurrent work.
No tests or builds from this study overlapped the timed comparison.

## Coverage of the integrated changes

* **Zero transfer and repeated mapped clades.** The
  [inside reuse test](../../tests/unit/inside_reuse_tests.cpp#L540)
  compared root η programs with ordinary scoring at 8,192 tips, including
  endpoints, budget exclusions and stale views. At 10,000 tips it tested
  both rejection and ordered replay of widely separated copies. See the
  [root](complex-root-adoption-20261225.md) and
  [repeat](complex-repeat-adoption-20261225.md) studies.
* **Positive transfer.** The [candidate table test](../../tests/unit/inside_reuse_tests.cpp#L105)
  compared serial and parallel tables at 4,097 tips and 256 species.
  It checked all 8,191 ordered entries, changed candidates, interrupted
  evaluation and retry. Both full suites recorded 92,572 inside reuse
  checks including 10,000 move and rollback sequences, up from 92,439
  checks on December 24. Directional root and root stream counts held
  at 60,336 and 728,160.
* **Compact FreeRate, packing and LG outside updates.** The
  [large workspace test](../../tests/unit/large_native_workspace_tests.cpp#L338)
  compared one and eight requested workers on 4,096 tips, including
  513 distinct LG patterns. Branch updates, evaluations, traces, scores
  and trees had to agree. The [parallel trials](../../tests/unit/large_native_workspace_tests.cpp#L436)
  included 8,192 tips and odd projection tails. The
  [edge regression](../../tests/unit/edge_exact_tests.cpp#L24) reported
  36,240 exact checks. Release used 10,240 GTR and 43,008 LG scratch
  doubles. Instrumentation disables the ordered Apple path and both
  scratch counts were zero. Sanitizers therefore checked the fallback.
  The [fit study](complex-fit-adoption-20261225.md) describes dispatch.
* **Boundary and hierarchy.** The SPR boundary test covered 60,000
  midpoints, clade screening, budgets and zero branches. The instrumented
  [hierarchy self-test](../../benchmarks/streamed_spr/clade_hierarchy.cpp)
  examined 6,007 placements, including 2,784 sparse moves. It recorded
  4,884 drops and 11,722 checks with zero violations.
* **Model and output contracts.** Native and development checks included
  multiple genes per species, duplication, loss, transfer, DNA, amino
  acids, codons and representative history replay. The FreeRate reference
  covered 15 fixed, nine invalid and two ML cases. The exact X1 oracle ran
  4,280 rational checks through six leaves. Production sums over histories for scoring.
  Small exact oracles can enumerate histories. A representative history
  describes one reconstruction. The standing audit checked every aioi
  objective, with representative traceback disabled.

## Standing five-method comparison

Session `20261225T093727-1dcc27b5` ran 09:37:27.479–09:40:23.645 JST
(176.17 s). The sandbox denied a preliminary `sysctl` query at 09:31:37.
Authorized local execution returned the CPU and memory at 09:31:43.
The unchanged runner also queried CPU identity during local execution. The cache and report
directories were new and imports were disabled. The runner checked the
frozen input and executable hashes before and after measurement.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1788 | 11.2680 | 12.23 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1852 | 11.3147 | 12.33 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2450 | 7.5566 | 12.05 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2293 | 7.8608 | 12.22 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5669 | 9.7665 | 15.47 | 42,007–272,374 |

All 112 dataset and repetition pairs had five eligible outputs and five
successes. All **560/560** processes exited 0 by the deadline. The
longest took 2.424 s. Missing, unavailable, failed, partial, timed out,
late, output error, cache error, resource fallback, imported and reused
counts were each **0/560**. No observation was censored. Each method
therefore had the same denominator for its common and success-only means.

The supplied suite matched the [registration](../../benchmarks/generax/fair_suite.json)
apart from the two relocated input paths.
Every method ran on 104 inside-reuse inputs (32 pure X1, 64 DTLX and
eight MSC) and eight archived DL inputs (both prefixes of the first four
DL families). These 112 inputs span 20 families, 6–20 genes,
8 or 16 species and 100 or 500 sites. The runner rotated the five
methods across inputs. Each method ran once per input, with no separate
warm-up or selection by accuracy.

The [standing protocol](../../benchmarks/generax/README.md#reusable-five-method-report)
shares the JC DNA alignment, species tree, mapping, NJ start with branch
lengths, seed 0, nominal SPR radius five, one worker and a 60 s
end-to-end ceiling. Initial D = 0.1, L = 0.2 and T = 0.1 (zero in DL).
GeneRax 2.1.3 used native stopping and omitted post-search traceback
while retaining reconciliation likelihood and rate optimization.
aioi used ML, all roots, root support off, 100 rounds and K = 24.
The 500,000 evaluation allowance includes 499,971 for search, up to
28 for diagnostics and one for final verification. All 336 aioi runs
stopped at `no-improving-tested-move`. GeneRax has no equivalent counter.

RF is normalized unrooted Robinson–Foulds distance to truth. Means
average within family first, then give each family equal weight.
Maxima and evaluation ranges describe individual runs. Peak RSS divides
the byte count from macOS `time -l` by 1,048,576. CPU time sums user
and system seconds.

GeneRax reported its non-MPI build in 224/224 logs. All 336 aioi
standard outputs reproduced their run records. Counting each record
once gave 5,626 warnings, including 3,936 species-specific exclusions of
undetected copies. Other categories covered complete detection, unused
species lengths, local search, optional traceback, conditional diagnostics
and the upper η bound. **η reached 1 in 10/112 DTLX fits**, eight on
DTLX and two on MSC inputs. The family-weighted mean absolute η error
was 0.1716 for 104 inputs in 16 families. Eight MSC inputs lack η truth.

## Paired comparison with December 24

The [scale-step receipt](scale-step-checks-20261224.json) covers
`07568a43`, session `20261224T222110-092c9558`, 22:21:10–22:24:06
JST. The recorded host, toolchain, normalized arguments, runner,
verifier, analysis scripts, suite and input manifest hashes matched.
I paired fits by dataset and method. The prior receipt's combined
inventory, tree and cache entry hashes also recomputed exactly.

* **560/560** final tree hashes matched. Rooted RF, unrooted RF,
  normalized unrooted RF, quartet error and root correctness also
  matched on all 560 pairs.
* **336/336** aioi evaluation counts, stop reasons, log sequence
  likelihoods, log reconciliation likelihoods and joint objectives
  matched exactly. All 112 η estimates, 104 defined absolute η errors
  and warning counts by category matched.
* The installed aioi executable and BEAGLE CPU plugin hashes changed. The BEAGLE
  shared library and GeneRax executable hashes matched. All 336 aioi
  execution keys changed. The 224 GeneRax keys matched and all 224
  fits ran again.

For file comparisons I indexed each current file hash by its paired
prior execution key, then compared each output name's aggregate with
the prior receipt. The original keys remain intact. Three of eight
aioi aggregates matched across 336 runs, covering trees, search traces
and species quality. Commands, diagnostics, run records and the two
process logs differed. For GeneRax, 23 of 48 aggregates matched,
including final trees, rates and fit statistics. File hashes can depend
on paths and timing. The prior receipt lacks full parameter vectors for
a separate field-by-field comparison.

All 560 seal times, wall times, complete inventory hashes and cache entry
hashes changed. CPU seconds changed for 295/560 fits and peak RSS changed
for 474/560. Changes below are relative to the prior family-weighted mean.

| Method | Prior wall s | Wall change | Prior mean peak MiB | Mean peak change | Prior CPU s | Current CPU s | CPU change |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 0.1741 | +2.69% | 11.2653 | +0.02% | 0.1495 | 0.1544 | +3.30% |
| GeneRax DTL | 0.1803 | +2.71% | 11.3104 | +0.04% | 0.1579 | 0.1615 | +2.30% |
| aioi DL | 0.2464 | -0.58% | 7.5072 | +0.66% | 0.2326 | 0.2299 | -1.13% |
| aioi DTL | 0.2295 | -0.09% | 7.7761 | +1.09% | 0.2154 | 0.2149 | -0.26% |
| aioi DTLX | 0.5719 | -0.88% | 9.7312 | +0.36% | 0.5571 | 0.5510 | -1.09% |

A wrapper timed the runner and verifier with `time.perf_counter()` and sampled
`os.getloadavg()[0]` about every five seconds. The one-minute load
ranged from 7.23 to 13.26 with a median of 8.53 over 36 samples,
compared with 5.47–8.22 and a median of 6.09 on December 24.
aioi mean wall times were 0.09%–0.88% lower. The unchanged GeneRax
executable took 2.69%–2.71% longer. One repetition under changing load
cannot establish a speed change.

## Independent verification and inventories

The [independent verifier](../../benchmarks/generax/fair_compare_verify.py)
ran 09:40:25.157–09:40:48.690 JST (23.53 s). It checked 560 complete
inventories, commands and process peaks, 224 GeneRax model and rate
contracts, 336 aioi schema, budget and trace records, 1,120 rooted and
unrooted RF distances and five family-weighted RF means.

A second audit matched all five reports to their immutable session
copies, recomputed the means and rehashed **13,440 files** under
560 distinct execution keys. Each GeneRax inventory held 48 files and
each aioi inventory eight. All 336 aioi run records and 5,210 trace
lines identified 0.1.61-dev. Every aioi objective equalled the log
sequence likelihood plus the log of the summed reconciliation likelihood
exactly. The log parameter prior was zero in all 336 runs.

The [sanitized receipt](complex-checks-20261225.json) preserves every
verifier field at top level and the original verifier file's SHA-256.
It includes the commands with normalized paths, metrics, JST seals and
hashes for each fit. Inventories map relative output names to SHA-256
and exclude `cache-entry.json`. Combined digests hash the map of
execution keys to inventory, tree or cache entry hashes. Both steps
use compact JSON with sorted keys and SHA-256.

| Evidence | SHA-256 |
|---|---|
| Production sources | `cc5f721f2a0a3292c0bc344ecdf62fc7b7ed8ba39a86319e27bc17a377636396` |
| Installed `bin/aioi` | `4b6b791b55624022e346995919f9209a4454e5080390032c01c330867f93eeb2` |
| GeneRax 2.1.3 | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |
| Relocated suite | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Specification manifest | `08cfe1fd80278e79652e7382d6fa82f73a723119967c8521fc0ab654725c00fa` |
| Original verifier JSON | `9e929caf13a5263652c405607fcaff3e80a9cd2b8af870fcda007dd19d5d69e8` |
| Combined inventories | `9324bcecb559fcff38cef7c138c5b2c1fd010a1bd4be61bd94b94f3d024bfe2e` |
| Final trees by execution key | `c8dc3b53b9fc62ed24ff8ad55a24bde42a49e391b391e839f3802d6c6be84f41` |
| [Sanitized receipt](complex-checks-20261225.json) | `225c2aa48fb479fbea3be1ae1929fc6b09e87afabbe5aafe5e2f79e8bd493f43` |

## Limits

The shared wall ceiling permits different consumed times and evaluation
counts. There is no matched-time progress series. This registered
small JC regression cannot measure the large-tree root programs,
positive-transfer parallel tables, compact FreeRate projections, packed
branch trials or LG outside updates. The [earlier Linux study](clade-linux-next-20261224.md#decisions-tradeoffs-and-limits)
used a different workload. This macOS run leaves full 10,000-tip ML
convergence, performance under binding deadlines, global optimality
and cross-host performance open.

## Reproduction

Set `P` to the supplied copy and `S` to a new private temporary directory
outside it. Put CMake 3.31.8 and CTest on PATH. Set `BEAGLE` to the pinned
source and `PY` to the development interpreter. Put the supplied
`dtlx-python` and `python` module directories on PYTHONPATH in that order.
Use the optimized GeneRax 2.1.3 executable as `GX`, the relocated
`fair-current-relocated-suite.json` as `SUITE` and the directory containing
the two frozen cohorts as `FROZEN`. The runner needs permission to read the
local CPU identity. The blocks below can run in sequence. During verification
the builds and tests overlapped, with separate build trees per configuration.

```sh
set -e
cd "$S"
export TZ=Asia/Tokyo TMPDIR="$S/" PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
cmake -S "$P" -B release -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DPython3_EXECUTABLE="$PY" \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build release -j4
cmake --install release
"$S/install/bin/aioi" --version
ctest --test-dir release -j4 --output-on-failure --output-junit "$S/release-tests.xml"
mkdir "$S/home" "$S/modules"
export HOME="$S/home" CLANG_MODULE_CACHE_PATH="$S/modules"
cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.61-dev \
  -P "$P/tests/integration/version_contract.cmake"
"$S/install/bin/aioi" resources
(
  unset PYTHONPATH
  cmake -S "$P" -B native -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
  cmake --build native -j4
  ctest --test-dir native -j4 --output-on-failure --no-tests=error \
    --output-junit "$S/native-tests.xml"
  U="$S/sanitize"
  export ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1
  cmake -S "$P" -B "$U" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
    -DAIOI_ENABLE_SANITIZERS=ON -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"
  cmake --build "$U" -j4 --target aioi_spr_boundary_tests aioi_sequence_branch_tests \
    aioi_sequence_candidate_tests aioi_parameter_bounds_tests \
    aioi_sequence_compact_tests aioi_candidate_dp_tests
  c++ -std=c++20 -O1 -DNDEBUG -fsanitize=address,undefined -fno-omit-frame-pointer \
    -I"$P/include" "$P/benchmarks/streamed_spr/clade_hierarchy.cpp" "$U/libaioi_core.a" \
    -L"$U/lib" -Wl,-rpath,"$U/lib" -lhmsbeagle -pthread -o "$U/hierarchy"
  "$U/hierarchy" --self-test
  ctest --test-dir "$U" -j2 --output-on-failure --no-tests=error \
    --output-junit "$S/sanitize-tests.xml" \
    -R '^(spr_boundary|sequence_(branch|candidate|compact)_correctness|parameter_bounds_correctness|candidate_dp_correctness)$'
  cmake --build "$U" -j2 --target aioi_edge_exact_tests aioi_large_native_workspace_tests
  ctest --test-dir "$U" -j2 --output-on-failure --no-tests=error \
    --output-junit "$S/sanitize-edges-tests.xml" \
    -R '^(edge_exact_regression|large_native_workspace_correctness)$'
)
```

The runner resolves archived paths relative to its source tree. Copy the
three scripts byte for byte and link only the two registered cohorts.
Run the independent verifier after the last timed command. Keep Python
assertions enabled.

```sh
mkdir -p runner/benchmarks/generax runner/benchmarks/results
for f in fair_compare.py conditions_metrics.py trees.py
do
  cp "$P/benchmarks/generax/$f" runner/benchmarks/generax/
  cmp "$P/benchmarks/generax/$f" "runner/benchmarks/generax/$f"
done
for cohort in inside-reuse-heldout generax-ml-heldout
do
  ln -s "$FROZEN/$cohort" runner/benchmarks/results/
done
test ! -e cache
test ! -e standing
env -i HOME="$HOME" TMPDIR="$TMPDIR" TZ=Asia/Tokyo PATH=/usr/bin:/bin:/usr/sbin:/sbin \
  PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
  "$PY" -B runner/benchmarks/generax/fair_compare.py --aioi "$S/install/bin/aioi" \
  --generax "$GX" --suite "$SUITE" --directory "$S/standing" --cache "$S/cache" --no-import
"$PY" -B "$P/benchmarks/generax/fair_compare_verify.py" --directory "$S/standing" \
  --cache "$S/cache" --output "$S/verify.json"
unset PYTHONPATH
ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 \
  ctest --test-dir "$S/sanitize" -j2 --output-on-failure --no-tests=error \
  --test-output-size-passed 100000000 --test-output-size-failed 100000000 \
  --output-junit "$S/sanitize-edges-repeat.xml" \
  -R '^(edge_exact_regression|large_native_workspace_correctness)$'
```
