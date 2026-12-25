# Release verification after the Apple protein O1 dispatch fix

25 December 2026 JST · aioi 0.1.61-dev · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**The three uninstrumented O1 checks that failed earlier all passed.**
The installed Release passed its version contract. The full suite passed
116/116 twice, the native build passed 91/91 and the instrumented build
passed 8/8 selected CTests plus the hierarchy self-test.

**All 560 fresh fits finished before their deadlines.** All 560 final tree
hashes and RF results matched the [earlier run](refine-checks-20261225.json).
The [JSON receipt](refine-final-20261225.json) includes the independent
verifier result, per-fit measurements and output hashes. The standing
JC DNA comparison checks for regressions. The workspace test provides
the direct evidence for the protein fix.

## Apple arm64 workspace reruns

The [previous verification](refine-checks-20261225.md#additional-workspace-diagnostic-after-measurement)
recorded three exit-8 failures at the first WAG+R4+I comparison on
`6d9153ef`. The [dispatch guard](../../src/sequence/likelihood.cpp#L2520)
now leaves uninstrumented O1 on the generic path for this non-cherry
protein calculation. Both uninstrumented builds lacked
the ordered Apple marker. Both full Release builds had it. The link
records show no sanitizer runtime dependency for either O1 control.

| Existing `large_native_workspace_correctness` | Prior passes | Prior s | Current JST | Current passes | Current s |
|---|---:|---:|---|---:|---:|
| `-O1 -DNDEBUG` | 0/1 | 36.01 | 14:05:46–14:07:10 | 1/1 | 84.38 |
| Same executable, repeated | 0/1 | 36.14 | 14:07:10–14:08:12 | 1/1 | 61.95 |
| `-O1 -DNDEBUG -ffp-contract=off` | 0/1 | 37.74 | 14:06:29–14:07:55 | 1/1 | 85.94 |

The two plain runs used the same executable. All three reruns returned
zero. The [unchanged assertion](../../tests/unit/large_native_workspace_tests.cpp#L583)
compares the bytes of the root score, edge coefficients and inside
partials against generic pruning before and after a weight update.
They also compare root and edge scores with BEAGLE and continue
through DNA workspace checks. The old runs stopped early.
Elapsed times cannot establish a speed change.

Each rerun matched all 18 LG+G4+I and WAG+G4+I phase hashes from
the corresponding prior configuration. The two full Release builds
also agreed on all 18. Plain O1 matched instrumented O1 on 18/18
and contraction-off O1 on 0/18. These Gamma hashes depend on compiler
settings. They cover a separate section of the test from the FreeRate
assertion. See the [fix study](refine-o1-fix-20261225.md) for its
separate numeric probes.

## Build and test evidence

The supplied revision is `32e48f849b1299efd93a43aef7030e15b7011f66`.
The copy lacks Git metadata, so commit identity comes from the task.
The [132-file digest](ordinary-root-dispatch-20261223.md#build-and-provenance)
matched the fix study. Of the 24 paths in the previous receipt's
provenance list, only `src/sequence/likelihood.cpp` changed. All 21
specification files matched the preserved manifest. The bundle and its
manifest stayed byte-identical.

The shared host was an Apple M2 Max with 12 physical and 12 logical
cores and 64 GiB RAM, macOS 27.0.1 (26A434) arm64 and SDK 27.0.
Both full builds used CMake 3.31.8, AppleClang 21.0.0.21000334,
C++20, Release `-O3 -DNDEBUG`, tests and benchmarks enabled, and
BEAGLE CPU from `615c85312953c7febffc0d79b213d060e5302412`.
Configuration through installation ran 14:03:20–14:04:16 JST.
The installed CLI reported `aioi 0.1.61-dev commit=unversioned`,
adaptive CPU double scoring and BEAGLE CPU verification. The
`resources` command confirmed CPU support and BEAGLE 4.1.0 (PRE-RELEASE).
Python 3.12.16, DendroPy 5.0.8 and jsonschema 4.26.0 served development
checks. The separate native build disabled Python references.

| Check | JST | Passed | Elapsed s |
|---|---|---:|---:|
| Release with references | 14:04:17–14:06:19 | 116/116 | 121.98 |
| Release with expanded XML | 14:06:19–14:08:07 | 116/116 | 107.21 |
| Native Release without references | 14:05:46–14:07:46 | 91/91 | 119.96 |
| ASan and UBSan at O1 | 14:06:18–14:10:29 | 8/8 | 250.77 |
| Instrumented hierarchy self-test | 14:06:15–14:06:18 | 1/1 | 3.03 |

Both full builds ran the same 91 native tests. Each reference-enabled
pass added the same 25 oracles and development checks. The test
names matched the previous receipt. Across 334 CTest executions
including the three controls there were zero failures, timeouts,
disabled tests or skipped CTests. Inside each reference pass, the
[Linux collector](../../benchmarks/generax/fair_aa_linux_tests.py#L184)
skipped its GNU time subtest on macOS. The first pass retained the full
CTest log. Its default JUnit export shortened eight entries. The full
repeat used larger limits and retained every entry in full.

All five clean CMake builds emitted 100 compiler warnings each. Category
counts matched the previous Release, including 51 sign conversions,
23 shadowing warnings and 14 implicit integer-to-floating conversions.
The MSC unknown and version contracts each emitted a CMP0054 developer
warning in all three full runs. The installed version contract emitted
one more. No sanitizer diagnostics appeared. Build and test intervals
overlapped before the standing comparison.

### What the checks exercised

* Both full Release configurations reported 1,920,381
  [candidate checks](../../tests/unit/sequence_candidate_tests.cpp#L471),
  including shared LG+R4 midpoints with 4,099 tips, ambiguous states
  and zero branches. The [large workspace](../../tests/unit/large_native_workspace_tests.cpp#L338)
  exercised an 8,192-tip GTR+R4 forest, refitting and 4,096-tip
  branch updates. Release branch scratch sizes were 10,240 GTR and
  43,008 LG doubles. Instrumented O1 omitted the ordered path, with
  1,812,436 candidate checks and zero branch scratch doubles in both
  cases. Each configuration reported 36,240 exact edge checks.
* The [DTLX budget checks](../../tests/unit/cpu_budget_tests.cpp)
  and [analysis contract](../../tests/integration/analysis_contract.cmake#L577)
  covered local and global deadlines, evaluation exhaustion, omitted
  and nonbinding options, forced handoff, incumbent retention, trace
  and progress. The option remained off in the standing suite.
  The sanitizer selection covered the budget checks. Both full Release
  configurations ran the CLI contract.
* SPR boundary checks covered 60,000 midpoints.
  The instrumented [hierarchy self-test](../../benchmarks/streamed_spr/clade_hierarchy.cpp)
  tested 6,007 placements including 2,784 sparse moves and reported
  11,722 checks, 4,884 drops and zero violations. Inside reuse covered
  10,000 tips and recorded 92,572 checks across fixtures.
* RQ-04, RQ-05, RQ-08 and RQ-11 have coverage
  for mapped copies, duplication, individual transfer, loss, DNA,
  protein, codons, rate variation and representative history replay.
  RQ-09 and RQ-18 have large-tree component checks. The CPU builds,
  install and separate reference option exercise RQ-10, RQ-12 and
  RQ-20. For RQ-16 and RQ-17 the objective audit below complements
  4,280 exact X1 reference checks. Small oracles enumerate histories.
  The inference objective uses a summed reconciliation likelihood and
  a representative history can be requested separately.

## Standing five-method comparison

The [registered regression protocol](../../benchmarks/generax/README.md#reusable-five-method-report)
ran 14:10:54.712–14:13:56.099 JST in 181.39 s. Session
`20261225T141055-ee0992cc` had results for **all five methods on 112/112 inputs**
in one repetition. All 560 processes returned zero. Missing,
unavailable, failed, partial, timed out, late, censored, output error,
cache error, resource fallback, imported and reused rows were each
0/560. Censoring counts any timeout, late output or unfinished process
at the deadline once. There were no historical timing imports.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1826 | 11.2784 | 12.22 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1904 | 11.3243 | 12.33 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2535 | 7.6256 | 12.33 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2377 | 7.8474 | 12.16 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5863 | 9.6172 | 15.28 | 42,007–272,374 |

| Method | Mean quartet error | Correct root fraction | Mean CPU s | Maximum wall s |
|---|---:|---:|---:|---:|
| GeneRax DL | 0.0628 | 0.5188 | 0.1582 | 0.7149 |
| GeneRax DTL | 0.0466 | 0.5250 | 0.1661 | 0.7188 |
| aioi DL | 0.0667 | 0.5188 | 0.2373 | 1.7916 |
| aioi DTL | 0.0510 | 0.5250 | 0.2212 | 1.5466 |
| aioi DTLX | 0.0426 | 0.5188 | 0.5671 | 2.4634 |

RF is normalized unrooted Robinson–Foulds distance from truth. Means
average each family first and then weight the 20 families equally.
All-five eligible and all-five successful means use the same cases.
Maxima and ranges describe individual fits. CPU seconds sum user and
system times. Peak RSS uses macOS `time -l` bytes divided by 1,048,576.

The relocated suite matched [the registration](../../benchmarks/generax/fair_suite.json)
apart from the two directory paths. It used all 104 inside-reuse
inputs (32 pure X1, 64 DTLX and eight MSC) and both sequence prefixes
of the first four archived DL families (eight inputs). These cover
6–20 genes, 8 or 16 species and 100 or 500 sites. All five methods
ran once on every input in cyclic order, without selection by outcome.

Each fit used the same JC DNA alignment, species tree, mapping and NJ
start with branch lengths for its case. The shared settings were one
worker, seed 0, nominal SPR radius five, D = 0.1, L = 0.2, T = 0.1
(zero under DL) and a 60 s end-to-end wall ceiling. GeneRax 2.1.3
used native stopping and skipped post-search history reconstruction
while retaining reconciliation likelihood and rate optimization.
aioi used ML, all roots, root support off, 100 rounds and K = 24.
The 500,000 evaluation limit covers 499,971 search trials, up to 28
diagnostics and one final verification. All 336 aioi fits stopped at
`no-improving-tested-move`. GeneRax lacks a comparable evaluation
counter. Actual work and consumed time differed.

GeneRax reported its non-MPI build in all 224 fits. The 336 aioi
records contained 5,626 warnings, counting each record once. Of these,
3,936 concerned undetected copies excluded by species. The rest
concerned local search, optional traceback, conditional diagnostics,
complete detection, unused species branch lengths and the upper η
bound. The warning counts matched the prior receipt. η reached 1 in
10/112 DTLX fits, eight on DTLX inputs and two on MSC. Mean absolute
η error was 0.1716 over 104 inputs in 16 families. The eight MSC
inputs have no η truth.

## Independent verification and prior comparison

The [independent verifier](../../benchmarks/generax/fair_compare_verify.py)
ran 14:13:59.700–14:14:23.993 JST in 24.29 s. It checked
560 inventories, commands and exact process peaks, 224 GeneRax model
and rate contracts, 336 native schema, budget and trace records,
1,120 rooted and unrooted RF distances and five family-weighted
RF means. The receipt keeps its original fields at top level.

A second audit matched the five reports against their session copies
and rehashed 13,440 files under 560 distinct execution keys.
Each GeneRax inventory contained 48 files and each aioi inventory
eight, excluding the cache entry. All 336 native records matched stdout.
Every record and all 5,210 trace entries identified 0.1.61-dev.
In all 336 fits, the objective exactly equalled the sum of the sequence
and reconciliation log likelihoods. The log parameter prior was zero. No command set
`--dtlx-boundary-wall-fraction`, no run emitted `dtlx_boundary_wall`
and no trace recorded a handoff.

The [prior receipt](refine-checks-20261225.json) covers
`6d9153ef` at 13:20:28–13:23:34 JST, session
`20261225T132028-066725e5`. The recorded host, toolchain, suite,
input manifests, normalized commands, runner, analysis scripts,
verifier and GeneRax binary matched. I reproduced the prior inventory,
tree and cache entry aggregates, paired fits by dataset and method
and recomputed the family means.

* All 560 trees, rooted and unrooted RF distances, normalized unrooted
  RF, quartet errors and root correctness values matched. All 336 native
  evaluation counts, stops, sequence and reconciliation log likelihoods
  and joint scores matched exactly. So did the 112 η estimates and 104
  defined absolute errors.
* Indexing current output hashes by paired prior execution key reproduced
  three of eight aioi aggregates, covering trees, traces and species
  quality, and 23 of 48 GeneRax aggregates including trees, rates and
  statistics. Hashing the 336 parsed aioi model objects the same way
  also reproduced the prior model digest.
* The installed aioi and BEAGLE CPU plugin hashes changed. The BEAGLE
  shared library hash matched. All 336 aioi keys changed. GeneRax
  retained its 224 keys and ran all 224 fits afresh. All 560 complete
  inventories and cache entries changed. They include paths or timings.

| Method | Prior wall s | Wall change | Prior mean peak MiB | Peak change | Prior CPU s | CPU change |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 0.1952 | −6.47% | 11.2856 | −0.06% | 0.1651 | −4.20% |
| GeneRax DTL | 0.1984 | −4.04% | 11.3333 | −0.08% | 0.1707 | −2.71% |
| aioi DL | 0.2584 | −1.88% | 7.6311 | −0.07% | 0.2414 | −1.71% |
| aioi DTL | 0.2406 | −1.22% | 7.9401 | −1.17% | 0.2236 | −1.09% |
| aioi DTLX | 0.6331 | −7.39% | 10.0068 | −3.89% | 0.5849 | −3.06% |

Percentages use the earlier family means as denominators. The median
one-minute load was 10.59 (37 samples, range 7.46–22.98),
compared with 10.78 (9.37–22.31) earlier.
Wall means fell for all five methods,
including both unchanged GeneRax controls.
Both comparisons used one repetition without a separate warm-up.
This study ran no builds, tests or audits during measurement.
Concurrent work and thermal conditions on the shared host were
uncontrolled. These observations cannot isolate the effect of the fix
on runtime or memory.

## Evidence and limits

The [JSON receipt](refine-final-20261225.json) retains per-fit metrics,
completion timestamps, normalized commands, test results and hashes.
Each inventory hash covers the map of relative filenames to SHA-256 values, excluding
`cache-entry.json`. Combined hashes cover maps from execution keys to
inventory, tree, cache entry or individual file digests. All maps use
compact, sorted-key JSON.

| Evidence | SHA-256 |
|---|---|
| Production sources | `f4649edd8144d5432d6e7427459983753dd669756c678fe00c603c3d955cb0ac` |
| Installed aioi | `b929edef63fbf1cc116f2996a6ffa78528d8712f6a6c574e4c869bd2185bc576` |
| GeneRax 2.1.3 | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |
| Relocated suite | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Specification manifest | `08cfe1fd80278e79652e7382d6fa82f73a723119967c8521fc0ab654725c00fa` |
| Protocol | `62114051839c43060ed014922a1c054d1a9374095c68e458ffc6e032dc5b6b83` |
| Original verifier JSON | `d89acb4c3a33894d79612b58ce1a978bf4013410625c4ca0223cc982ed069b4e` |
| Combined inventories | `cab605a5165e66610f73fdc0431e66a4deaa1ba8fb90efec2857078a94989340` |
| Trees by execution key | `f1922d68a49a8c1bb704bff8393826f37c36de9b5e4b7a16149662f4e9ab1080` |
| Cache entries by execution key | `1ed519973ea3ee653cfbcc38a7afd4b78ad1a0f42d066c00bb191a7541abd641` |
| Prior receipt | `076d072b227fbfecb4b43552bd9a8672f6a7ee06e74dade48785adad0576a1cb` |
| Current sanitized JSON | `b7c161ab3ebc69bf74a09d8bf98b2e47766bbb9f1bb30ea93e9c995b177acc1a` |

The longest fit took 2.4634 s of the 60 s ceiling. The protocol collected
no synchronized progress series. The JC suite cannot measure LG sharing, DNA FreeRate,
the opt-in timed handoff or O1 performance. The [Linux study](clade-linux-next-20261224.md)
used different hardware and workloads. This run leaves Linux behavior,
full 10,000-tip ML convergence and global optimality open. The
[handoff study](dtlx-boundary-share-adoption-20261225.md#diagnostic-issues-and-proposed-corrections)
describes two diagnostic limits outside these default fits. A partial
update can leave `eta_estimated` false and a seed deadline can leave
the earlier boundary stop reason. No production code or tests changed.

## Reproduction

Use a new private directory `S` outside the supplied copy `P`. Put the
CMake 3.31.8 tools first on PATH. Set `PY` to Python 3.12.16, `BEAGLE`
to the pinned source, `GX` to the optimized GeneRax 2.1.3 binary, `SUITE`
to `fair-current-relocated-suite.json` and `INPUTS` to the parent of the
two frozen directories. Set PYTHONPATH to the supplied `dtlx-python`
and `python` directories in that order. Use Python assertions throughout.
Run these steps sequentially to reproduce coverage. Build and test
durations here include overlap between configurations.

```sh
set -e
umask 077
cd "$S"
export TZ=Asia/Tokyo TMPDIR="$S" PYTHONDONTWRITEBYTECODE=1
cmake -S "$P" -B release -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DPython3_EXECUTABLE="$PY" \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build release -j4
cmake --install release
"$S/install/bin/aioi" --version
cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.61-dev \
  -P "$P/tests/integration/version_contract.cmake"
ctest --test-dir release -j4 --output-on-failure --output-junit "$S/release.xml"
cp release/Testing/Temporary/LastTest.log release.first.log
mkdir home modules
export HOME="$S/home" CLANG_MODULE_CACHE_PATH="$S/modules" PYTHONNOUSERSITE=1
"$S/install/bin/aioi" resources
run_suite() {
  build=$1
  label=$2
  shift 2
  ctest --test-dir "$S/$build" -j4 --no-tests=error --output-on-failure \
    --test-output-size-passed 100000000 --test-output-size-failed 100000000 \
    --output-junit "$S/$label.xml" "$@"
}
configure_native() {
  build=$1
  shift
  cmake -S "$P" -B "$S/$build" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" "$@"
}
run_suite release repeat
(
  unset PYTHONPATH
  configure_native native -DAIOI_BUILD_BENCHMARKS=ON
  cmake --build native -j4
  run_suite native native
  configure_native plain -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" \
    -DAIOI_ENABLE_SANITIZERS=OFF -DAIOI_BUILD_BENCHMARKS=OFF
  configure_native off -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG -ffp-contract=off" \
    -DAIOI_ENABLE_SANITIZERS=OFF -DAIOI_BUILD_BENCHMARKS=OFF
  cmake --build plain -j4 --target aioi_large_native_workspace_tests
  cmake --build off -j4 --target aioi_large_native_workspace_tests
  work='^large_native_workspace_correctness$'
  run_suite plain plain -R "$work"
  run_suite plain plain2 -R "$work"
  run_suite off off -R "$work"
  export ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1
  U="$S/sanitize"
  configure_native sanitize -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" \
    -DAIOI_ENABLE_SANITIZERS=ON
  cmake --build "$U" -j4 --target aioi_spr_boundary_tests \
    aioi_sequence_candidate_tests aioi_sequence_branch_tests aioi_sequence_compact_tests \
    aioi_large_native_workspace_tests aioi_edge_exact_tests aioi_cpu_budget_tests \
    aioi_parallel_spr_reconciliation_tests
  c++ -std=c++20 -O1 -DNDEBUG -fsanitize=address,undefined -fno-omit-frame-pointer \
    -I"$P/include" "$P/benchmarks/streamed_spr/clade_hierarchy.cpp" "$U/libaioi_core.a" \
    -L"$U/lib" -Wl,-rpath,"$U/lib" -lhmsbeagle -pthread -o "$U/hierarchy"
  "$U/hierarchy" --self-test
  run_suite sanitize sanitize -R '^(spr_boundary|parallel_spr_reconciliation|sequence_(branch|candidate|compact)_correctness|large_native_workspace_correctness|edge_exact_regression|cpu_budget_correctness)$'
)
```

The sandbox denied the local CPU query before measurement. Authorized
local execution returned the host details and let the unchanged runner
perform its own identity check. No fit ran during preflight. The runner
resolves archived paths relative to its source tree. Link only the two
frozen cohorts. Start with absent cache and report directories. An outer
wrapper recorded JST, monotonic elapsed time and one-minute load averages
from `os.getloadavg()[0]` approximately every five seconds during the
runner. The verifier ran after it exited.

```sh
mkdir -p runner/benchmarks/generax runner/benchmarks/results
for f in fair_compare.py conditions_metrics.py trees.py
do
  cp "$P/benchmarks/generax/$f" runner/benchmarks/generax/
  cmp "$P/benchmarks/generax/$f" "runner/benchmarks/generax/$f"
done
for cohort in inside-reuse-heldout generax-ml-heldout
do
  ln -s "$INPUTS/$cohort" runner/benchmarks/results/
done
test ! -e cache
test ! -e standing
env -i HOME="$HOME" TMPDIR="$TMPDIR" TZ=Asia/Tokyo PATH="$(/usr/bin/getconf PATH)" \
  PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
  "$PY" -B runner/benchmarks/generax/fair_compare.py --aioi "$S/install/bin/aioi" \
  --generax "$GX" --suite "$SUITE" --directory "$S/standing" --cache "$S/cache" --no-import
"$PY" -B "$P/benchmarks/generax/fair_compare_verify.py" --directory "$S/standing" \
  --cache "$S/cache" --output "$S/verify.json"
```
