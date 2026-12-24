# Release verification for the opt-in FreeRate scale step

24 December 2026 JST · aioi 0.1.61-dev · M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**All Release tests passed and all 560 fresh fits reproduced the interval
release's trees and accuracy metrics exactly.** Every aioi fit also matched
its evaluation count, stopping reason and objective components.
The standing comparison left the scale step off by default.
The DNA and amino acid integration tests exercised both settings.
This report supplements the [interval checks](interval-checks-20261224.md)
and their [receipt](interval-checks-20261224.json).

## Build and test coverage

The supplied revision label is `07568a437c64a5e8dc375c52229b1cb323432d92`.
This copy has no Git metadata. Its [130-file source digest](ordinary-root-dispatch-20261223.md#build-and-provenance)
matches the [FreeRate option report](freerate-scale-option-20261224.md#reproduction-and-limits).
All 21 specification files matched their manifest before and after the runs.
The bundle and the manifest stayed byte-identical.

The shared Apple M2 Max had 12 logical CPUs and 64 GiB of memory.
The host ran macOS 27.0.1 (26A434) on arm64. Offline builds used
CMake 3.31.8, AppleClang 21.0.0.21000334, C++20 and CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Both full Release builds
used `-O3 -DNDEBUG` with testing and benchmarks enabled. Development
checks used Python 3.12.16, DendroPy 5.0.8 and jsonschema 4.26.0.

Release configuration through installation ran 22:15:39–22:16:34 JST.
The installed CLI reported `aioi 0.1.61-dev commit=unversioned`,
adaptive double-precision CPU scoring and a BEAGLE CPU verifier.
The version contract passed. `aioi resources` confirmed CPU likelihood
support with BEAGLE `4.1.0 (PRE-RELEASE)`.

| Check | JST | Passed | CTest elapsed s |
|---|---|---:|---:|
| Release with references | 22:16:34–22:18:00 | 116/116 | 85.94 |
| Separate native Release | 22:17:21–22:18:23 | 91/91 | 61.97 |
| Selected ASan and UBSan CTests | 22:17:57–22:20:53 | 4/4 | 176.09 |
| Instrumented hierarchy self-test | 22:17:55–22:17:57 | 1/1 | outside CTest |

Both full builds passed the same 91 native tests. All 25 additional
development tests passed. No CTest failed or was skipped. Python reported
one platform skip inside a passing test for the Linux GNU time collector.
Each of the three builds emitted 102 compiler warnings. The full builds
matched the interval release by warning category and test name. CMake
reported CMP0054 developer warnings in the MSC unknown and version
contracts in both full suites and in the direct installed version check.
Builds and tests overlapped. All finished before serial measurement.

* The [CLI contract](../../tests/integration/cli_contract.cmake) checked
  help, malformed options and unsupported commands. The
  [analysis contract](../../tests/integration/analysis_contract.cmake#L395)
  checked that omission and explicit off give identical model, scores,
  search, budget, output fields and trace bytes for five-tip GTR+R4
  and LG+R4 inputs. With the option on it required a gain after a
  parameter refit in one to five evaluations and checked the incumbent
  at both evaluation caps. Unsupported models and conflicting budgets
  had to exit 3.
* Native and reference coverage included multiple genes per species,
  duplication, transfer and loss, DNA, amino acid and codon scoring,
  FreeRate, the small exact X1 oracle and history replay. The independent
  FreeRate reference covered 15 fixed, nine invalid and two ML cases. Each
  full build reported 92,439 inside reuse checks, 60,336 directional root
  checks and 728,160 root stream checks. Representative histories
  are separate from the summed likelihood.
* With ASan and UBSan set to halt on error, `spr_boundary`,
  `sequence_branch_correctness`, `sequence_candidate_correctness` and
  `parameter_bounds_correctness` passed. The existing
  [hierarchy probe](../../benchmarks/streamed_spr/clade_hierarchy.cpp)
  tested 6,007 placements, including 2,784 sparse moves. It reported
  4,884 drops, 11,722 checks and zero violations. No sanitizer errors
  appeared.

## Standing comparison with the scale step off

Session `20261224T222110-092c9558` ran **22:21:10.670–22:24:06.235 JST**
(175.56 s). The sandbox denied `sysctl -n machdep.cpu.brand_string`
at 22:21:01 before any fit or creation of a cache or session directory.
Authorized local execution allowed the unchanged runner to read the CPU
identity. The cache started empty and imports were disabled. The runner
rechecked the frozen inputs and engine hashes after measurement.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 112/112 | 0.1300 | 0.1741 | 11.2653 | 12.19 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1803 | 11.3104 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2464 | 7.5072 | 12.00 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2295 | 7.7761 | 12.11 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5719 | 9.7312 | 15.02 | 42,007–272,374 |

All five methods returned usable outputs and succeeded on all 112 cases.
All 560 processes exited 0 before the deadline. The longest took
2.427 s. Missing, unavailable, failed, partial, timed out, late, output
error, cache error, resource fallback, imported and reused counts were
each 0/560. All 336 aioi commands omitted `--freerate-scale-step` and
all stopped at `no-improving-tested-move`.

The relocated suite matched the [registration](../../benchmarks/generax/fair_suite.json)
apart from its two input directory paths. All 104
inside-reuse cases (32 pure X1, 64 DTLX and eight MSC) and both
prefixes of the first four archived DL families ran all five methods.
The 112 cases span 20 families, 6–20 genes, 8 or 16 species and
100 or 500 sites. The runner rotated method order across cases with
one observation per method and case and no separate warm-up.

The [standing protocol](../../benchmarks/generax/README.md#reusable-five-method-report)
shares JC DNA, species tree, mapping, NJ start with lengths, seed 0,
nominal SPR radius five, one worker and a 60 s end-to-end ceiling.
Initial D = 0.1, L = 0.2 and T = 0.1 (zero for DL). GeneRax 2.1.3
used native stopping and suppressed post-search history reconstruction
while retaining likelihood and rate fitting. aioi used ML, all roots,
root support off, 100 rounds, K = 24 and a 500,000 evaluation cap.
Of these, 499,971 were available for search, up to 28 for diagnostics
and one for final verification. Consumed time and work varied. GeneRax
provides no equivalent evaluation count.

RF measures normalized unrooted Robinson–Foulds distance to truth.
Each mean averages cases within family and then weights families equally.
Maxima and count ranges refer to individual fits. Peak RSS comes from
macOS `time -l` in bytes divided by 1,048,576.

GeneRax reported the non-MPI build in 224/224 runs. The 336 aioi
records contained 5,626 warning entries, mostly about complete detection
and undetected copies. Other warnings covered unused species lengths,
local search, optional traceback and conditional diagnostics. **η hit
its upper bound in 10/112 DTLX fits**, eight on DTLX and two on MSC
inputs. The family-weighted mean absolute η error was
0.1716 across 104 inputs in 16 families with known η. The eight MSC
inputs have no η truth.

## Comparison with the interval release

The [6d795836 interval session](interval-checks-20261224.json) ran 14:28:47–14:31:51 JST
on the same recorded host with the same suite and input manifest hashes.
Pairing by dataset and method gave the following exact matches.

* **560/560** final tree hashes, rooted and unrooted RF distances,
  normalized unrooted RF, quartet errors and root correctness indicators.
* **336/336** aioi evaluation counts, stop reasons, log sequence likelihoods,
  log reconciliation likelihoods and joint objectives.
* **112/112** DTLX η estimates and **104/104** defined absolute η errors.
  The warning counts by category also matched.

The installed aioi executable and CPU plugin hashes changed. The BEAGLE
shared library and GeneRax executable hashes matched. All 336 aioi execution keys
changed and all 224 GeneRax keys matched. **Every fit ran again.**
For a byte comparison across builds, I grouped current file hashes by
output name and indexed each group by the paired interval keys. I then
compared each group's digest to the interval receipt. This left both
sets of execution keys intact.

The aggregate hashes for aioi trees, species quality files and **all
336 search traces** matched. The other five aggregates changed for the
commands, run records, diagnostics and two process logs. For GeneRax,
23 of 48 aggregates matched, including final trees, rates and fit
statistics. Differences involved commands, configuration, logs and
plots. The receipt lists the result for each file name. The interval receipt does not retain full parameter
vectors for an independent field-by-field comparison.

Seal times, wall times, inventory hashes and cache entry hashes changed
for 560/560 fits. CPU times changed for 345/560 and peak RSS for
504/560. Mean wall times were 4.14%–6.95% lower across the five methods.
The two largest decreases were for GeneRax, whose executable was unchanged.

| Method | Prior wall s | Wall change | Prior mean peak MiB | Mean peak change | Prior CPU s | Current CPU s | CPU change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 0.1868 | -6.81% | 11.2821 | -0.15% | 0.1613 | 0.1495 | -7.32% |
| GeneRax DTL | 0.1938 | -6.95% | 11.3291 | -0.17% | 0.1683 | 0.1579 | -6.20% |
| aioi DL | 0.2571 | -4.14% | 7.6496 | -1.86% | 0.2407 | 0.2326 | -3.38% |
| aioi DTL | 0.2413 | -4.90% | 7.8609 | -1.08% | 0.2254 | 0.2154 | -4.44% |
| aioi DTLX | 0.5977 | -4.30% | 9.8230 | -0.94% | 0.5774 | 0.5571 | -3.52% |

A wrapper used `time.perf_counter()` for elapsed time and sampled
`os.getloadavg()[0]` about every five seconds. The one-minute load
ranged from 5.47 to 8.22 with a median of 6.09 over 36 samples.
The prior session recorded a median of 11.77. Both tables use
family-weighted means. CPU time sums user and system time from
`time -l`. With one repetition and changing shared load,
these measurements cannot establish a change in performance.

## Independent verification and inventories

The [independent verifier](../../benchmarks/generax/fair_compare_verify.py)
ran 22:24:10.040–22:24:32.833 JST (22.79 s). It checked 560 complete
inventories, commands and exact process peaks, 224 GeneRax model and
rate contracts, 336 aioi schema, budget and trace records, 1,120 rooted and unrooted RF
distances and five family-weighted RF means.

A second audit matched all five report files to the session copies,
recomputed the means and rehashed 13,440 files across 560 distinct
execution keys. Each GeneRax inventory had 48 files and each aioi
inventory eight. All 336 aioi run records and 5,210 trace lines
identified 0.1.61-dev. Each aioi joint objective exactly equalled the log sequence
likelihood plus the log of the summed reconciliation likelihood. The log
parameter prior was zero throughout.

The [sanitized receipt](scale-step-checks-20261224.json) keeps the
verifier fields at top level and records the original `verify.json` hash.
It includes per-fit JST seal times, metrics and hashes for trees, inventories
and cache entries. An inventory hashes the map of run-relative paths to
file hashes excluding `cache-entry.json`. A combined digest hashes the map
of execution keys to the corresponding hashes. Both use SHA-256 over
compact JSON with sorted keys. Raw output hashes can depend on paths and
timestamps.

| Evidence | SHA-256 |
| --- | --- |
| Production sources | `cc100add4121171dc25949d9919430ecf32290a37b37b45c003d8a8621b73c4f` |
| Installed `bin/aioi` | `e7d83c03361852ab05c43d87dfe45482d729c8a60d5465ce3ced7670f39008aa` |
| GeneRax 2.1.3 | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |
| Relocated suite | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Specification manifest | `08cfe1fd80278e79652e7382d6fa82f73a723119967c8521fc0ab654725c00fa` |
| Original verifier JSON | `cbe1cb8c534c58eb86289d43836bfadecbfaefc7c4104ac6946db361cabee7e2` |
| Combined inventories | `a25d6d60324a188fe0c8cc09ee44687935a18dac015c69edfb1ad86909913177` |
| Final trees by execution key | `772c8ebc0e631116dbb3dc6893fa0542fa1d88c9a85664c2ffe54ad2245170c1` |
| [Sanitized receipt](scale-step-checks-20261224.json) | `3c312578668889b94a708a817abaf57ebdd0edfcedd854b232666cd6cc307afd` |

## Limits

This is a single shared-host regression on previously registered inputs.
The common wall ceiling does not align elapsed time or evaluation counts.
The suite has no matched-time progress series. Its single-worker JC fits
cannot measure the opt-in FreeRate step, high-rate interval screening,
LG survivor selection or large-tree positive-transfer root sharing.
The [FreeRate study](freerate-scale-option-20261224.md) and
[Linux context](clade-linux-next-20261224.md#decisions-tradeoffs-and-limits)
cover different workloads. This macOS check leaves full 10,000-tip ML
convergence, binding time limits and cross-host performance open.

## Reproduction

Use the supplied project copy as `P` and a private empty temporary
directory outside it as `S`. Put the stated CMake tools on `PATH`.
Set `BEAGLE` to the pinned source, `PY` to the development interpreter
and `PYTHONPATH` to the two supplied module directories, `dtlx-python`
then `python`. Use the optimized GeneRax as `GX`,
`fair-current-relocated-suite.json` as `SUITE` and the parent of the two
frozen cohorts as `RESULTS`. Use a host that permits the CPU query.

```sh
set -e
mkdir "$S/home" "$S/tmp" "$S/modules"
export TMPDIR="$S/tmp" CLANG_MODULE_CACHE_PATH="$S/modules"
export TZ=Asia/Tokyo PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
cd "$S"
cmake -S "$P" -B release -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DPython3_EXECUTABLE="$PY" \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build release -j4
cmake --install release
"$S/install/bin/aioi" --version
cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.61-dev \
  -P "$P/tests/integration/version_contract.cmake"
ctest --test-dir release -j4 --output-on-failure --no-tests=error
export HOME="$S/home"
"$S/install/bin/aioi" resources
(
  unset PYTHONPATH
  cmake -S "$P" -B native -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
  cmake --build native -j4
  ctest --test-dir native -j4 --output-on-failure --no-tests=error
  U="$S/sanitize"
  export ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1
  cmake -S "$P" -B "$U" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
    -DAIOI_ENABLE_SANITIZERS=ON -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"
  cmake --build "$U" -j4 --target aioi_spr_boundary_tests aioi_sequence_branch_tests \
    aioi_sequence_candidate_tests aioi_parameter_bounds_tests
  c++ -std=c++20 -O1 -DNDEBUG -fsanitize=address,undefined -fno-omit-frame-pointer \
    -I"$P/include" "$P/benchmarks/streamed_spr/clade_hierarchy.cpp" "$U/libaioi_core.a" \
    -L"$U/lib" -Wl,-rpath,"$U/lib" -lhmsbeagle -pthread -o "$U/hierarchy"
  "$U/hierarchy" --self-test
  ctest --test-dir "$U" -j2 --output-on-failure --no-tests=error \
    -R '^(spr_boundary|sequence_branch_correctness|sequence_candidate_correctness|parameter_bounds_correctness)$'
)
```

The runner resolves archived paths relative to its source tree. Use
byte-identical scripts in scratch with only the two frozen input
directories linked there. Keep assertions enabled and use the project
copy for the independent verifier and run schema.

```sh
mkdir -p runner/benchmarks/generax runner/benchmarks/results
for f in fair_compare.py conditions_metrics.py trees.py
do
  cp "$P/benchmarks/generax/$f" runner/benchmarks/generax/
  cmp "$P/benchmarks/generax/$f" "runner/benchmarks/generax/$f"
done
for cohort in inside-reuse-heldout generax-ml-heldout
do
  ln -s "$RESULTS/$cohort" runner/benchmarks/results/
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
