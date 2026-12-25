# Main delivery verification for aioi 0.1.62-dev

25 December 2026 JST · M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**Release passed 116/116 CTests and Debug passed 91/91 with ASan and
UBSan.** The installed version, CLI and analysis contracts passed.
The [independent verifier](../../benchmarks/generax/fair_compare_verify.py)
checked **560/560 fresh fits**. All 560 final tree hashes and RF results matched the prior Release.

**The new default applies only with an internal wall limit.** The
[registered comparison](../../benchmarks/generax/README.md#reusable-five-method-report)
uses an external deadline. Its 112 DTLX fits therefore check behavior
when the local deadline is absent. Separate checks on both Release
binaries exercised the default, numeric overrides and `off`.

The [JSON receipt](main-delivery-062-20261225.json) includes the original
verifier fields, measured commands with paths normalized, per-fit results,
test outcomes, timings and inventory hashes.

## Candidate and local checks

The supplied main revision is `c9875f0217f3685ce62bf0489a2c926db60a6e27`.
The supplied origin/main base is `0dacff59787a0169237534c2f611c8b5832ce36e`
with 64 outgoing commits before these reports. The project copy has no
Git metadata. This local check identifies the observed source by its
[132-file digest](ordinary-root-dispatch-20261223.md#build-and-provenance).
All 21 files in the original specification bundle matched their SHA-256
manifest. The bundle, manifest and production sources stayed byte-identical.

The shared host was an Apple M2 Max, 12 physical and 12 logical cores,
64 GiB RAM, macOS 27.0.1 (26A434) arm64. Both builds used CMake 3.31.8,
AppleClang 21.0.0.21000503, SDK 27.3, C++20 and the pinned offline
BEAGLE CPU source `615c85312953c7febffc0d79b213d060e5302412`.
Both builds enabled tests and benchmarks. Release used `-O3 -DNDEBUG` and
development references with Python 3.12.16, DendroPy 5.0.8 and
jsonschema 4.26.0. Debug used `-g0 -O1` with both sanitizers,
frame pointers, halt on error and UBSan stack traces. References were
off in Debug. Builds used six jobs and CTest used seven.

| Check | JST | Passed | Seconds |
|---|---|---:|---:|
| Release with references | 15:35:46.228–15:37:48.345 | 116/116 | 122.050 |
| Debug ASan and UBSan | 15:36:54.601–15:53:26.302 | 91/91 | 991.630 |
| Installed version | 15:35:45.833–15:35:46.122 | 1/1 | 0.290 |
| Installed CLI | 15:40:58.391–15:40:58.685 | 1/1 | 0.295 |
| Installed analysis | 15:40:58.725–15:41:15.744 | 1/1 | 17.020 |

Both Release executables reported `aioi 0.1.62-dev commit=unversioned`, adaptive
CPU double scoring and BEAGLE CPU double verification. Installed
`resources` confirmed BEAGLE 4.1.0 (PRE-RELEASE) and CPU availability.
Configuration and build took 2.122 and 87.816 s for Release and 0.928
and 162.952 s for Debug. Installation took 0.136 s. Builds and tests
overlapped. The slowest Debug case, `large_native_workspace_correctness`,
passed in 688.95 s. These durations include shared-host contention.

Both suites ran the same 91 native tests. Release added 25 development
checks. No CTest failed, timed out, skipped or was disabled. The
[Linux collector](../../benchmarks/generax/fair_aa_linux_tests.py)
skipped its GNU time integration subtest once on macOS. Neither sanitizer
reported an error. Each build emitted 100 compiler warnings, matching
the prior Release by category, including 51 sign conversions, 23
shadowing warnings and 14 integer-to-floating conversions. Each suite
reported CMP0054 developer warnings in the MSC unknown and version
contracts. The separate installed version contract repeated one.

* RQ-04, RQ-05, RQ-08 and RQ-11 cover mapped copies, duplication,
  individual transfer, loss, DNA, amino acid and codon models, rate
  variation, tree output and representative history replay.
* RQ-09 and RQ-18 have component evidence from the large workspace,
  inside reuse and 60,000 SPR midpoints. Release and Debug reported
  1,920,381 and 1,812,436 candidate sequence checks respectively.
  Each ran 36,240 exact edge checks. Release used 10,240 GTR and 43,008
  LG branch scratch doubles. Debug used zero for both. The ordered
  Apple path depends on build flags.
* For RQ-10, RQ-12 and RQ-20, the reference-disabled native build,
  CPU execution, CMake install and separate reference path passed.
* For RQ-16 and RQ-17, the X1 oracle reported 4,280 topology and parameter
  checks. The inference objective uses a summed reconciliation likelihood.
  Representative traceback is separate. Small oracle enumerations do
  not establish a full-scale search optimum.

## DTLX wall scheduling

The [default change](default-boundary-20261225.md) sets the local target
to 0.975 times the explicit finite wall allowance from analysis entry.
It applies to DTLX ML `infer` with automatic X rate, root η profiling,
conversion search off and at least 200 search evaluations left after
guide work. A numeric override must be strictly between zero and one.
`off` restores the former schedule. Global limits continue across stages.

The [analysis contract](../../tests/integration/analysis_contract.cmake)
covers invalid values, unsupported combinations, guide work, progress
and early expiry. I also replayed its short JC fit on
[`seed_eta/gain.fa`](../../tests/fixtures/seed_eta/gain.fa) against
both the build and installed binaries at 15:36:11.396–15:36:11.589 JST.
All ten runs stopped at 200 evaluations with the expected exit 6. Each row
below represents two runs with matching selected fields.

| Fraction argument | Target s | Reached | Boundary | Profile and check | Main | Verified objective | η estimated |
|---|---:|---|---:|---:|---:|---:|---|
| default | 58.5 | no | 150 | 0 | 50 | −374.2194363410422 | false |
| 0.975 | 58.5 | no | 150 | 0 | 50 | −374.2194363410422 | false |
| 0.7 | 42 | no | 150 | 0 | 50 | −374.2194363410422 | false |
| off | — | — | 150 | 0 | 50 | −374.2194363410422 | true |
| 1e-15 | 6 × 10⁻¹⁴ | yes | 1 | 17 | 182 | −371.0672184969338 | true |

The default and explicit `0.975` agreed on the full scheduling object
apart from elapsed time. The first four settings agreed on scores, model,
search, budgets, outputs and DTLX initialization. My preliminary audit
also expected the same `eta_estimated` under `off`. The
[implementation](../../src/cli/analysis.cpp#L1572) retains the legacy
true value with the schedule disabled. With active nonbinding targets
no joint fit started and the flag was false. A full repeat checked this
specific difference. The forced local stop completed 16 η trials and
one profile verification before main search. The ten records contained
74 warning occurrences. No command wrote an error to stderr.

The [prior handoff study](dtlx-boundary-share-adoption-20261225.md#diagnostic-issues-and-proposed-corrections)
describes partial η updates and seed deadlines that can leave an earlier
stop reason. Read `reached` and the stage ledger together. In the
[earlier Linux study](refine-linux-20261225.md), five of six cases reached
the 3,510 s target at a 3,600 s ceiling. All five profiles completed
without starting a joint fit. Across six cases likelihood improved,
tied or fell in 4/1/1 and RF improved, tied or worsened in 2/2/2.
Those observations concern a different version and workload.

## Standing five-method comparison

Session `20261225T155330-5bf80755` ran 15:53:30.072–15:57:34.629 JST in 244.56 s.
All five methods finished all 112 inputs in one cyclic repetition. All 560 processes
returned zero before their deadlines. Missing, unavailable, failed,
partial, timed out, late, censored, output error, cache error, resource
fallback, imported and reused rows were each **0/560**. Censoring counts
a timeout, late output or unfinished process once. No historical timing
entered these estimates.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2609 | 11.3021 | 12.22 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.2670 | 11.3517 | 12.38 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.3139 | 7.6907 | 12.12 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.3061 | 7.9639 | 12.30 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.7152 | 9.8539 | 15.30 | 42,007–272,374 |

| Method | Mean quartet error | Correct root fraction | Mean CPU s | Max wall s |
|---|---:|---:|---:|---:|
| GeneRax DL | 0.0628 | 0.5188 | 0.1990 | 1.1292 |
| GeneRax DTL | 0.0466 | 0.5250 | 0.2082 | 1.1610 |
| aioi DL | 0.0667 | 0.5188 | 0.2704 | 1.8876 |
| aioi DTL | 0.0510 | 0.5250 | 0.2519 | 2.4029 |
| aioi DTLX | 0.0426 | 0.5188 | 0.6360 | 5.1270 |

RF is normalized unrooted Robinson–Foulds distance to truth. Means
average within each family before giving all 20 families equal weight.
The all-five eligible and all-five successful subsets coincide. Ranges
and maxima describe individual fits. CPU is user plus system time.
Peak RSS is the process maximum from macOS `time -l`, in bytes divided
by 1,048,576.

The relocated suite matched the [registration](../../benchmarks/generax/fair_suite.json)
apart from two directories. Selection included all 104 inside-reuse
cases (32 pure X1, 64 DTLX and eight MSC) and both sequence prefixes of
the first four archived DL families (eight cases). Inputs span 6–20 genes,
8 or 16 species and 100 or 500 sites. No outcome determined inclusion.

Within each case, all methods shared a JC DNA alignment, species tree,
mapping and NJ start with branch lengths. They used one worker, seed 0,
nominal SPR radius five and initial D = 0.1, L = 0.2, T = 0.1 (zero in DL).
GeneRax 2.1.3 used native stopping and omitted post-search history
reconstruction while retaining reconciliation likelihood and rate fitting.
aioi used ML, all roots, root support off, 100 rounds and K = 24.
Its 500,000 total cap allowed 499,971 search evaluations, up to 28
diagnostics and one final verification. All 336 native fits ended at
`no-improving-tested-move`. GeneRax has no
equivalent evaluation counter. Cross-tool likelihoods are incomparable.

### Deadline and output audit

The [runner](../../benchmarks/generax/fair_compare.py) passed a monotonic
60 s process deadline to its macOS collector on all 560 fits. I checked
the budget in each execution identity and the actual argument arrays.
All 336 aioi commands omitted both `--max-wall-seconds` and
`--dtlx-boundary-wall-fraction`. All 112 DTLX commands used `--x-rate auto`.
No native record contained `wall_budget` or `dtlx_boundary_wall`.
No handoff stage or trace action appeared. The longest fit took 5.1270 s.
The ceiling permits different wall time and evaluation counts. The
protocol collected no synchronized progress series.

The independent verifier ran 15:57:34.695–15:58:01.633 JST in 26.94 s.
It checked 560 complete inventories, 560 commands, 560 process peaks,
224 GeneRax model and rate contracts, 336 native schema, budget and
trace records, 1,120 rooted and unrooted RF distances and five family
means. I also matched the five reports to their session copies and
rehashed 13,440 files under 560 distinct keys. Each GeneRax inventory
held 48 files and each aioi inventory eight, excluding the cache entry.
All 336 native records matched stdout. They and all 5,210 trace
entries identified 0.1.62-dev. All 336 objectives exactly equalled
the sum of sequence and reconciliation log likelihoods with zero log
parameter prior.

GeneRax reported its non-MPI build 224 times. The 336 native records
contained 5,626 warning occurrences, counting each record once. Of
these, 3,936 concerned excluded undetected copies. The rest concerned
local search limits, optional history output, conditional diagnostics,
complete detection, unused species branch lengths and η at its upper
bound. Counts matched the prior receipt. η reached 1 in 10/112 DTLX fits,
eight on DTLX and two on MSC inputs. Family-weighted mean absolute η
error was 0.1716 over 104 inputs in 16 families. The eight MSC inputs
have no η truth.

## Comparison with the previous Release

The [prior report](refine-final-20261225.md) and [receipt](refine-final-20261225.json)
cover `32e48f84`, 0.1.61-dev, at 14:10:54–14:13:56 JST on December 25.
The platform, CPU, recorded thread settings, suite, manifests, inference
inputs, truth, normalized commands, runner, analysis scripts, verifier
and GeneRax executable matched. AppleClang changed from 21.0.0.21000334
to 21.0.0.21000503 and the SDK from 27.0 to 27.3. Five files in the
prior provenance list changed, covering CMake, the analysis header,
CLI analysis and parsing, and the analysis contract.

I reconstructed the prior inventory, tree and cache entry aggregates,
paired all 560 rows by dataset and method in repetition zero, and
recomputed both sets of family means.

* All 560 final tree hashes, rooted and unrooted RF distances, normalized
  unrooted RF values, quartet errors and root correctness results matched.
* All 336 native evaluation counts, stops, sequence and reconciliation
  log likelihoods and joint scores agreed exactly. All 112 η estimates
  and 104 defined absolute errors agreed.
* Indexing current file hashes by the paired prior keys reproduced
  2/8 aioi and 23/48 GeneRax per-filename aggregates. Hashing the
  336 parsed model objects the same way reproduced the prior digest.
  The raw trace aggregate differed. Replacing only the `software_version`
  value in all 5,210 trace entries with `0.1.61-dev` in memory
  reproduced the prior trace digest. Measured outputs stayed intact.

The installed aioi, BEAGLE shared library and CPU plugin hashes changed.
All 336 aioi keys changed. GeneRax retained 224/224 keys. All 560
complete inventory and cache entry hashes changed. The cache began
empty. Paths and timings can change full inventories even when
fitted results agree.

| Method | Prior wall s | Wall change | Prior mean peak MiB | Peak change | Prior CPU s | CPU change |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 0.1826 | +42.93% | 11.2784 | +0.21% | 0.1582 | +25.80% |
| GeneRax DTL | 0.1904 | +40.25% | 11.3243 | +0.24% | 0.1661 | +25.37% |
| aioi DL | 0.2535 | +23.82% | 7.6256 | +0.85% | 0.2373 | +13.96% |
| aioi DTL | 0.2377 | +28.80% | 7.8474 | +1.48% | 0.2212 | +13.87% |
| aioi DTLX | 0.5863 | +21.97% | 9.6172 | +2.46% | 0.5671 | +12.16% |

Percentages use the previous family means as denominators. I sampled
the one-minute load average every five seconds.
The median was 51.95 (49 samples, range 22.32–99.19), versus
10.59 (7.46–22.98) in the prior session. Mean wall times rose by
21.97–28.80% for aioi and by 40.25–42.93% for the unchanged GeneRax
controls. No build, test or audit from this check overlapped
measurement. Other activity and thermal conditions were uncontrolled.
One repetition without a separate warm-up cannot isolate a speed or
memory effect. This small JC regression leaves Linux, leak checks,
10,000-tip ML convergence and global optimality open. See the separate
[Linux study of ranked DNA](clade-linux-next-20261224.md) for its scope.

## Hashes and reproduction

Each inventory maps relative filenames to SHA-256 values. The receipt
includes per-fit digests and per-filename aggregates. Aggregate hashes
use compact sorted-key JSON mapping execution keys to digests.

| Evidence | SHA-256 |
|---|---|
| Production sources | `239bd25ef4076a31af499bddf3ceb20c84e57fbf831410d491d2d16dede1d49f` |
| Built Release | `e4938fe047b045b464ef6c3fe29b24b29e5384b6971640fc64d8522f92908109` |
| Installed aioi | `610cebaebcf135272980dac3d2c82545c2728ce3342db03323b2d4f962ed560e` |
| GeneRax 2.1.3 | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |
| Relocated suite | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Specification manifest | `08cfe1fd80278e79652e7382d6fa82f73a723119967c8521fc0ab654725c00fa` |
| Protocol | `af287e8ae4d3899b7a103b9f977fb7c91232e2c4e9e3ec32e3e3701237857110` |
| Original verifier JSON | `13342b04ed778edf3c211cc611492b3880f1b19ae70c7ed8e0d6cb25e192e31d` |
| Combined inventories | `33cec2331d8ed5311de2690c6ac00ad50f99237376d39518f691a1ca4dc896e7` |
| Trees by execution key | `d43eb4129a8b7f3d537db20d6d7da694b95a01c38ac2a6b95a26ceb42aad5e3c` |
| Cache entries by execution key | `db027119e58c13b89ecbe2b8b827b8675651f385091f4d73c8241a0a8e5faccb` |
| Prior receipt | `b7c161ab3ebc69bf74a09d8bf98b2e47766bbb9f1bb30ea93e9c995b177acc1a` |
| Sanitized receipt | `f1ebd4dec50d47abca9c39420bed8c88cac5c3b82049c2fc87bb5e17dcda533a` |

Use a new private directory `S` outside the supplied copy `P`. Set
`TOOL` to the CMake bin directory, `BEAGLE` to the pinned source, `PY`
to the Python interpreter, `GR` to optimized GeneRax 2.1.3 and `SUITE` to
`fair-current-relocated-suite.json`. Set `INPUTS` to the parent of the
two frozen cohort directories. Put the supplied `dtlx-python` and
`python` development directories on PYTHONPATH in that order. Keep
Python assertions enabled. The commands below run the configurations
sequentially for reproduction.

```sh
set -eu
umask 077
cd "$S"
mkdir home modules
export PATH="$TOOL:$PATH" TZ=Asia/Tokyo TMPDIR="$S" HOME="$S/home"
export CLANG_MODULE_CACHE_PATH="$S/modules" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1
cmake -S "$P" -B release -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY" \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build release -j6
cmake --install release
"$S/release/aioi" --version
"$S/install/bin/aioi" --version
"$S/install/bin/aioi" resources
cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.62-dev \
  -P "$P/tests/integration/version_contract.cmake"
cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_SOURCE_DIR="$P" \
  -P "$P/tests/integration/cli_contract.cmake"
cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_SOURCE_DIR="$P" \
  -DAIOI_POINTER_BYTES=8 -P "$P/tests/integration/analysis_contract.cmake"
run_full_suite() {
  ctest --test-dir "$1" -j7 --no-tests=error --output-on-failure \
    --test-output-size-passed 100000000 --test-output-size-failed 100000000 \
    --output-junit "$S/$1.xml"
}
run_full_suite release
cmake -S "$P" -B debug -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DCMAKE_BUILD_TYPE=Debug \
  -DCMAKE_CXX_FLAGS_DEBUG="-g0 -O1" -DAIOI_ENABLE_SANITIZERS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build debug -j6
(
  export ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1
  run_full_suite debug
)
d="$P/tests/fixtures/seed_eta"
for exe in "$S/release/aioi" "$S/install/bin/aioi"
do
  for fraction in default 0.975 0.7 off 1e-15
  do
    set --
    if test "$fraction" != default
    then
      set -- --dtlx-boundary-wall-fraction "$fraction"
    fi
    rc=0
    "$exe" infer --species-tree "$d/species.nwk" --gene-tree "$d/start.nwk" \
      --mapping "$d/mapping.tsv" --alignment "$d/gain.fa" --datatype dna --model JC \
      --reconciliation DTLX --parameter-mode ml --x-rate auto --max-evaluations 200 \
      --max-rounds 1 --max-wall-seconds 60 --max-cpu-seconds 60 --root-support off \
      --sequence-seed off --terminal-nni on "$@" || rc=$?
    test "$rc" = 6
  done
done
```

The sandbox denied the CPU identity query during preflight. Authorized
local execution read the CPU identity and allowed the unchanged runner to
perform its own check. No preliminary fits entered the cache. A private
wrapper recorded JST windows, monotonic durations and one-minute load
samples from `os.getloadavg()[0]`. Finish all local checks before
measurement. The scratch runner uses byte-identical sources and two
read-only cohort links to resolve archived filenames.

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
  --generax "$GR" --suite "$SUITE" --directory "$S/standing" --cache "$S/cache" --no-import
"$PY" -B "$P/benchmarks/generax/fair_compare_verify.py" --directory "$S/standing" \
  --cache "$S/cache" --output "$S/verify.json"
```
