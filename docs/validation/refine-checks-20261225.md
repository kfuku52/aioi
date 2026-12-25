# Release verification for LG midpoint sharing, DNA FreeRate and DTLX handoff

25 December 2026 JST · aioi 0.1.61-dev · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**The installed Release passed its version contract. All 91 native tests
and 25 reference tests passed.** All five methods finished all 112 JC DNA inputs.
All 560 tree hashes matched the morning results.
The experimental DTLX handoff stayed off in every standing fit.

**A separate uninstrumented O1 diagnostic failed the WAG+R4+I
arithmetic check in 3/3 attempts**, including one with floating-point
contraction disabled. The production and sanitizer configurations
passed that check.

[Machine-readable results](refine-checks-20261225.json) include the independent
verifier's original fields, per-fit measurements and output hashes.

## Build and verification

The task identifies revision `6d9153ef89d2259592f3fe090154770399c96609`.
The supplied copy lacks Git metadata for independent commit verification.
I [hashed 132 production files](ordinary-root-dispatch-20261223.md#build-and-provenance)
and matched the two [LG](lg-midpoint-reuse-adoption-20261225.md) and three
[DNA](dna-fit-branch-adoption-20261225.md) file hashes. The
[DTLX patch](dtlx-boundary-share-adoption-20261225.md) matched its
recorded digest. The updated lines in all 38 hunks matched the supplied
source at their recorded positions across seven files. All 21 bundled
files matched the specification manifest. The bundle and manifest stayed byte-identical.

For RQ-10, RQ-12 and RQ-20, both builds used the local C++20 CPU
implementation. The native configuration excluded the Python oracles.
The shared Apple M2 Max had 12 physical and 12 logical CPUs and 64 GiB
of RAM. macOS 27.0.1 (26A434) arm64, CMake 3.31.8, AppleClang
21.0.0.21000334 and `-O3 -DNDEBUG` were common to both full Release
builds. Both enabled testing and benchmarks and used the local
BEAGLE CPU source at `615c85312953c7febffc0d79b213d060e5302412`.
Development checks used Python 3.12.16, DendroPy 5.0.8 and jsonschema 4.26.0.

The reference-enabled build ran from configuration through installation
at 13:13:38–13:14:46 JST. The installed CLI reported
`aioi 0.1.61-dev commit=unversioned`, adaptive double-precision CPU
scoring and BEAGLE CPU verification. `aioi resources` confirmed CPU
likelihood support with BEAGLE `4.1.0 (PRE-RELEASE)`.

| Check | December 25 JST | Passed | Elapsed s |
|---|---|---:|---:|
| Release with references | 13:14:47–13:16:46 | 116/116 | 118.61 |
| Native Release with references off | 13:15:30–13:17:04 | 91/91 | 94.19 |
| Full repeat with expanded XML limits | 13:17:41–13:19:01 | 116/116 | 80.48 |
| ASan and UBSan selected CTests | 13:15:54–13:20:12 | 7/7 | 258.67 |
| ASan and UBSan hierarchy self-test | 13:15:50–13:15:54 | 1/1 | 3.55 |

The full configurations ran the same 91 native tests. Their test names
matched the [morning receipt](complex-checks-20261225.json). These full suites had
zero failed, skipped, disabled or timed-out CTests. In each reference
pass the Python suite skipped one GNU time collector subtest on macOS.
The original CTest log was complete. Its default XML export shortened eight
entries, so I repeated the entire suite with expanded output limits.
These builds and tests overlapped one another and finished before measurement.

Each of the three main builds emitted 100 compiler warnings, down
from 102 in the morning.
The implicit integer-to-floating-point conversion count fell from 16
to 14. The other warning counts held steady. CMP0054 developer warnings appeared in
the MSC unknown and version contracts in each full suite and in the
installed version check. No sanitizer diagnostics appeared.
The two additional diagnostic builds also emitted 100 warnings each.

## Integrated checks

Durations below come from the complete repeat, native-only suite and
selected instrumented run. A dash indicates a test outside the sanitizer
selection.

| CTest | Release s | Native s | ASan and UBSan s |
|---|---:|---:|---:|
| `cpu_budget_correctness` | 0.01 | 0.55 | 0.36 |
| `analysis_contract` | 11.36 | 14.12 | — |
| `sequence_candidate_correctness` | 33.56 | 39.17 | 221.72 |
| `large_native_workspace_correctness` | 32.49 | 25.57 | 218.39 |
| `spr_boundary` | 28.23 | 32.02 | 174.43 |
| `sequence_branch_correctness` | 7.79 | 11.14 | 102.19 |
| `sequence_compact_correctness` | 0.40 | 0.62 | 12.99 |
| `edge_exact_regression` | 1.66 | 2.38 | 27.27 |

* [CPU budget](../../tests/unit/cpu_budget_tests.cpp) and
  [analysis contract](../../tests/integration/analysis_contract.cmake#L577)
  checked local and global deadlines, charged CPU, incumbent retention,
  invalid and unsupported settings, the absent default field and equality
  with a nonbinding fraction. Forced handoffs checked the ledger, progress,
  trace and acceptance or rejection of a positive η. Exhausting evaluations
  alone could not trigger a timed handoff.
* [Sequence candidate](../../tests/unit/sequence_candidate_tests.cpp#L471)
  reported 1,920,381 checks in each full run, up from 1,812,566 in the
  morning. The 4,099-tip LG+R4 fixture uses 19 sites, zero branches and
  ambiguous states. It compares eight-worker midpoint reuse with the
  ordinary 16-worker path at radius four, including interrupted batches,
  sparse access and a warm revisit. It also samples whole-tree scores.
* [Large native workspace](../../tests/unit/large_native_workspace_tests.cpp#L338)
  compared one and eight requested workers on an 8,192-tip, 521-pattern
  GTR+R4 forest with unequal subtrees and a refit. The 4,096-tip branch
  cases include 520 DNA and 513 LG patterns. Tests require matching
  branch updates, evaluations, trees, scores and traces. The edge test
  reported 36,240 checks. The SPR boundary test covered 60,000 midpoints,
  budgets, clade screening and zero branches.
* [Hierarchy](../../benchmarks/streamed_spr/clade_hierarchy.cpp) checked
  6,007 placements, including 2,784 sparse moves. The instrumented
  self-test recorded 11,722 checks, 4,884 drops and zero violations.
  The sanitizer build used `-O1 -DNDEBUG` with halt on error. It omits
  ordered Apple transitions and the associated LG reuse fixture. Its
  sequence candidate count was 1,812,436. GTR and LG branch scratch
  sizes were zero, versus 10,240 and 43,008 doubles in Release.
  All 18 LG and WAG phase hashes matched across both full Release builds.

For RQ-09 and RQ-18, the [inside reuse test](../../tests/unit/inside_reuse_tests.cpp#L610)
used 10,000 tips to exercise rejection and ordered replay of repeated
mapped clades. It reported 92,572 checks across its fixtures in each
full run. This tests large-tree operations without a complete ML fit.

For RQ-04, RQ-05, RQ-08 and RQ-11, the suites covered multiple gene
copies per species, duplication, transfer, loss, DNA, amino acids,
codons, rate variation and representative history replay. For RQ-16
and RQ-17, the objective audit below complements the X1 reference,
which reported 4,280 exact rational checks.
Small oracles can enumerate histories. Production scores sum history
likelihoods and can report a representative reconstruction separately.
The standing commands omitted representative traceback.

## Standing five-method comparison

The [registered protocol](../../benchmarks/generax/README.md#reusable-five-method-report)
ran **560/560 fresh fits** at 13:20:28.418–13:23:34.948 JST in 186.53 s.
Session `20261225T132028-066725e5` used a new cache with `--no-import`.
All 112 dataset and repetition pairs yielded a complete set of five
successes. Missing, unavailable, failed, partial, timeout, late, censored,
output error, cache error, resource fallback, imported and reused counts
were each **0/560**. All processes exited zero. The longest took
3.6476 s.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1952 | 11.2856 | 12.25 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1984 | 11.3333 | 12.36 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2584 | 7.6311 | 12.17 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2406 | 7.9401 | 12.31 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.6331 | 10.0068 | 15.27 | 42,007–272,374 |

| Method | Mean quartet error | Correct root fraction | Mean CPU s | Maximum wall s |
|---|---:|---:|---:|---:|
| GeneRax DL | 0.0628 | 0.5188 | 0.1651 | 0.6997 |
| GeneRax DTL | 0.0466 | 0.5250 | 0.1707 | 0.8663 |
| aioi DL | 0.0667 | 0.5188 | 0.2414 | 1.8184 |
| aioi DTL | 0.0510 | 0.5250 | 0.2236 | 1.5381 |
| aioi DTLX | 0.0426 | 0.5188 | 0.5849 | 3.6476 |

RF is normalized unrooted Robinson–Foulds distance to truth. Means
average within family and then across 20 equally weighted families.
Maxima and evaluation ranges describe individual fits. Peak RSS uses
macOS `time -l` bytes divided by 1,048,576. CPU time sums user and
system seconds.

The relocated suite matched the [registration](../../benchmarks/generax/fair_suite.json)
except for two directory paths.
The 104 inside-reuse inputs cover 32 pure X1, 64 DTLX and eight MSC
cases. Eight DL inputs use both prefixes of the first four archived
DL families. The data span 6–20 genes, 8 or 16 species and 100 or 500
sites. All five methods used the same JC DNA alignment, species tree,
mapping and NJ start with branch lengths on each input. Selection
preceded scoring. One repetition rotated the method order by input.

Each fit had one worker, seed 0, nominal SPR radius five, a 60 s
end-to-end wall ceiling and initial D = 0.1, L = 0.2 and T = 0.1
(zero under DL). GeneRax 2.1.3 used its own stopping rule and skipped
post-search history reconstruction while retaining reconciliation
likelihood and rate optimization. aioi used ML and searched all roots with root
support off, up to 100 rounds and K = 24. The 500,000 evaluation
allowance covers 499,971 search trials, up to 28 diagnostics and one
final check. All 336 aioi runs stopped at `no-improving-tested-move`.
GeneRax has no comparable evaluation counter.

GeneRax reported its non-MPI build in 224/224 fits. Standard output
matched the saved run record for all 336 aioi fits. Counting each record
once gave 5,626 warnings, including 3,936 species-specific exclusions
of undetected copies. Other warnings covered local search, optional
traceback, conditional diagnostics, complete detection, unused species
lengths and the upper η bound. η reached 1 in 10/112 DTLX fits, eight
on DTLX inputs and two on MSC. Mean absolute η error was 0.1716 over
104 cases in 16 families. Eight MSC cases have no η truth.

## Verification and comparison with the morning run

The [independent verifier](../../benchmarks/generax/fair_compare_verify.py)
ran 13:23:34.994–13:24:02.800 JST in 27.81 s. It verified 560 inventories,
commands and exact process peaks, 224 GeneRax model and rate contracts,
336 aioi schema, budget and trace records, 1,120 rooted and unrooted
RF distances and five family-weighted RF means.

A separate audit checked the five reports against their immutable session
copies, rehashed 13,440 output files under 560 distinct execution keys
and recomputed family means. Each GeneRax fit had 48 files and each
aioi fit eight. All 336 aioi run records and 5,210 trace entries
identified 0.1.61-dev. No aioi command supplied the handoff option,
no run emitted `dtlx_boundary_wall` and no trace recorded the handoff
action. Each objective exactly equalled log sequence likelihood plus
log summed reconciliation likelihood with zero log parameter prior.

The [prior receipt](complex-checks-20261225.json) covers `fc6f4930` at
09:37:27–09:40:23 JST on December 25, session
`20261225T093727-1dcc27b5`. The recorded host, toolchain, normalized arguments,
suite, input manifests, runner, analysis scripts, verifier and GeneRax
executable all matched. I reproduced the three combined digests for
the prior inventories, trees and cache entries, then paired each fit by
dataset and method.

* All 560 final tree hashes, rooted and unrooted RF distances,
  normalized unrooted RF, quartet errors and root correctness values matched.
* All 336 aioi evaluation counts, stop reasons, sequence and reconciliation
  log likelihoods and joint scores matched exactly. So did all 112 η
  estimates, 104 defined absolute η errors and warning category counts.
* The prior receipt lacks full parameter vectors. Equal trees and scores
  do not establish bitwise equality of every fitted parameter.

The installed aioi and BEAGLE CPU plugin digests changed. The BEAGLE
shared library matched. All 336 aioi execution keys changed. GeneRax
retained 224 keys and ran all 224 fits again. All 560 complete inventory
and cache entry hashes changed. Files can contain paths or timings.
Indexing current file hashes by paired prior execution key reproduced
three of eight aioi aggregates across the 336 fits, covering final trees,
search traces and species quality. For GeneRax, 23 of 48 aggregates
matched, including final trees, rates and statistics.

| Method | Prior wall s | Wall change | Prior peak mean MiB | Peak mean change | Prior CPU s | CPU change |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 0.1788 | +9.20% | 11.2680 | +0.16% | 0.1544 | +6.92% |
| GeneRax DTL | 0.1852 | +7.12% | 11.3147 | +0.16% | 0.1615 | +5.69% |
| aioi DL | 0.2450 | +5.45% | 7.5566 | +0.98% | 0.2299 | +4.97% |
| aioi DTL | 0.2293 | +4.92% | 7.8608 | +1.01% | 0.2149 | +4.07% |
| aioi DTLX | 0.5669 | +11.68% | 9.7665 | +2.46% | 0.5510 | +6.16% |

Changes use the morning family means as denominators. One-minute load
samples about five seconds apart had a median of 10.78
(range 9.37–22.31, 38 samples). The morning median was 8.53
(range 7.23–13.26). The two runs used one repetition with no separate
warm-up. This study ran no builds, tests or audits during measurement.
Other activity on the shared host was uncontrolled. Mean wall times
rose for all five methods, including both unchanged GeneRax controls.
These observations do not isolate a performance change in aioi.

## Additional workspace diagnostic after measurement

**The uninstrumented `-O1 -DNDEBUG` build failed twice** at
[the WAG+R4+I comparison](../../tests/unit/large_native_workspace_tests.cpp#L598).
This is a separate configuration from the production Release and the
sanitizer build. All checks used the existing test unchanged.

| Additional CTest runs | December 25 JST | Passed | Elapsed s |
|---|---|---:|---:|
| Uninstrumented O1 | 13:24:59–13:25:36 | 0/1 | 36.01 |
| Same executable, repeated | 13:25:41–13:26:18 | 0/1 | 36.14 |
| O1 with `-ffp-contract=off` | 13:26:48–13:27:26 | 0/1 | 37.74 |

The 18 LG+G4+I and WAG+G4+I phase hashes differed between Release
and the sanitizer build. Both plain O1 runs reproduced all 18 sanitizer
hashes. Disabling contraction changed all 18 hashes again. These hashes include raw floating-point arrays.
[CMake](../../CMakeLists.txt#L123) enables the ordered Apple path only
under specific compiler settings. Within each build, the comparisons
against independent BEAGLE likelihoods passed the 10⁻⁷ absolute tolerance
through these phases.

The later WAG+R4+I check uses 1,000 tips and 67 sites. Both plain O1
attempts returned CTest exit 8 with `FreeRate protein pruning changed the native arithmetic`.
The preceding root and edge comparisons against BEAGLE passed. The
exact check compares the concatenated native root score, edge coefficients
and inside partials with the same substitution model using generic
pruning. The message does not identify the first differing value.
Disabling floating-point contraction in a fresh build also led
to the same failure with CTest exit 8. The cause remains open.
The morning receipt lacks this uninstrumented O1 check,
so the onset is unknown. The next run should isolate the first differing
component and generation in that configuration. No assertion was changed.

## Evidence and limits

The [sanitized JSON](refine-checks-20261225.json) retains the original
verifier fields at top level, normalized commands, JST seals and per-fit
metrics, inventory, tree and cache entry hashes. Each inventory hashes
the map of relative file names to SHA-256 excluding `cache-entry.json`.
Combined digests hash maps from execution keys to the corresponding
digests. Both steps use compact, sorted-key JSON.

| Evidence | SHA-256 |
|---|---|
| Production sources | `e75472fcf584aa3fcd03675ec093a01981f32a6dd888ea110e86acc51f91c0d7` |
| Installed `bin/aioi` | `190f227a2bd5d51d94d6df218c9efe0d7245b866514e099caff8e02b826a30b2` |
| GeneRax 2.1.3 | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |
| Relocated suite | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Specification manifest | `08cfe1fd80278e79652e7382d6fa82f73a723119967c8521fc0ab654725c00fa` |
| Protocol | `41cb9ea717135ef3e4a855bef34afd3295165af69784f9a5750f5194a16da479` |
| Original verifier JSON | `9bb6c8b3991cf1b08c710c62f0d138162034e6d513b5cd3539259d5d5f9262d6` |
| Combined inventories | `5c2af4975c7f29f70452cb0a4c144059271d8720342ecc2129514d20a1f4fe78` |
| Trees by execution key | `20c0ece77edadb8dfe791f74655fbf2634409fbb6f35db6eef571ec138d4a333` |
| Sanitized JSON | `076d072b227fbfecb4b43552bd9a8672f6a7ee06e74dade48785adad0576a1cb` |

The common wall ceiling permits different consumed time and work. No
matched-time progress series was collected. The small JC suite cannot
measure the LG or DNA FreeRate changes, the opt-in handoff or performance
under binding deadlines. The [Linux study](clade-linux-next-20261224.md#decisions-tradeoffs-and-limits)
used a different workload. This verification leaves cross-host behavior,
full 10,000-tip ML convergence and global optimality open. The
[handoff study](dtlx-boundary-share-adoption-20261225.md#diagnostic-issues-and-proposed-corrections)
documents two outstanding diagnostic issues under opt-in use. A partial
fit can leave `eta_estimated` false after an update. A seed deadline
can leave an earlier boundary stop reason. No production changes were made.

## Reproduction

Use the supplied project copy as `P` and a new private temporary directory
outside it as `S`. Put CMake 3.31.8 and CTest on PATH. Set `BEAGLE` to the
pinned source, `PY` to the development interpreter and `PYTHONPATH` to
the supplied `dtlx-python` and `python` module directories in that order.
Use the optimized GeneRax binary as `GX`, the relocated
`fair-current-relocated-suite.json` as `SUITE` and the parent of the two
authorized frozen cohorts as `INPUTS`. The steps below can run sequentially.
The full-output CTest command reproduces the expanded repeat.
The native, sanitizer and diagnostic builds and expanded repeat used
the scratch home and module cache shown below. The initial Release
build and first CTest pass used the default environment for those two paths.

```sh
set -e
cd "$S"
export TZ=Asia/Tokyo TMPDIR="$S/" PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
mkdir home modules
export HOME="$S/home" CLANG_MODULE_CACHE_PATH="$S/modules"
cmake -S "$P" -B release -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DPython3_EXECUTABLE="$PY" \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build release -j4
cmake --install release
"$S/install/bin/aioi" --version
cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.61-dev \
  -P "$P/tests/integration/version_contract.cmake"
"$S/install/bin/aioi" resources
full_ctest() {
  build="$1"
  shift
  ctest --test-dir "$build" -j4 --output-on-failure --no-tests=error \
    --test-output-size-passed 100000000 --test-output-size-failed 100000000 \
    --output-junit "$S/$build.xml" "$@"
}
full_ctest release
(
  unset PYTHONPATH
  cmake -S "$P" -B native -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
  cmake --build native -j4
  full_ctest native
  U="$S/sanitize"
  export ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1
  cmake -S "$P" -B "$U" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
    -DAIOI_ENABLE_SANITIZERS=ON -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"
  cmake --build "$U" -j4 --target aioi_spr_boundary_tests \
    aioi_sequence_candidate_tests aioi_sequence_branch_tests aioi_sequence_compact_tests \
    aioi_large_native_workspace_tests aioi_edge_exact_tests aioi_cpu_budget_tests
  c++ -std=c++20 -O1 -DNDEBUG -fsanitize=address,undefined -fno-omit-frame-pointer \
    -I"$P/include" "$P/benchmarks/streamed_spr/clade_hierarchy.cpp" "$U/libaioi_core.a" \
    -L"$U/lib" -Wl,-rpath,"$U/lib" -lhmsbeagle -pthread -o "$U/hierarchy"
  "$U/hierarchy" --self-test
  full_ctest sanitize -R '^(spr_boundary|sequence_(branch|candidate|compact)_correctness|large_native_workspace_correctness|edge_exact_regression|cpu_budget_correctness)$'
)
```

The runner resolves archived inputs relative to its source tree. Copy
only the three scripts and link the two frozen cohorts in scratch.
The sandbox denied the CPU identity query. Authorized local execution
let the unchanged runner perform the check. No fit ran during preflight.
Keep Python assertions enabled. A wrapper measured elapsed time with
a monotonic clock and sampled `os.getloadavg()[0]` during the runner.
Run the independent verifier after measurement.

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
env -i HOME="$HOME" TMPDIR="$TMPDIR" TZ=Asia/Tokyo PATH=/usr/bin:/bin:/usr/sbin:/sbin \
  PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
  "$PY" -B runner/benchmarks/generax/fair_compare.py --aioi "$S/install/bin/aioi" \
  --generax "$GX" --suite "$SUITE" --directory "$S/standing" --cache "$S/cache" --no-import
"$PY" -B "$P/benchmarks/generax/fair_compare_verify.py" --directory "$S/standing" \
  --cache "$S/cache" --output "$S/verify.json"
```

Run the additional diagnostics after the standing comparison and its
verification. Keep all three outcomes and use the same O1 executable
for the second observation. Run this block in a subshell to retain the
first nonzero exit code.

```sh
(
set -e
workspace_check() {
  ctest --test-dir "$1" -j4 --output-on-failure --no-tests=error \
    --test-output-size-passed 100000000 --test-output-size-failed 100000000 \
    --output-junit "$S/$2.xml" -R '^large_native_workspace_correctness$'
}
build_workspace() {
  cmake -S "$P" -B "$1" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DCMAKE_CXX_FLAGS_RELEASE="$2" -DAIOI_ENABLE_SANITIZERS=OFF \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
  cmake --build "$1" -j4 --target aioi_large_native_workspace_tests
}
unset PYTHONPATH
build_workspace control "-O1 -DNDEBUG"
build_workspace fp "-O1 -DNDEBUG -ffp-contract=off"
first=0
repeat=0
contraction=0
workspace_check control control || first=$?
workspace_check control control-repeat || repeat=$?
workspace_check fp fp || contraction=$?
printf 'O1 %s, repeat %s, contraction off %s\n' "$first" "$repeat" "$contraction"
if test "$first" -ne 0
then
  exit "$first"
fi
if test "$repeat" -ne 0
then
  exit "$repeat"
fi
exit "$contraction"
)
```
