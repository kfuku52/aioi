# Release verification for SPR intervals, LG survivors and DTLX root/η sharing

24 December 2026 JST · aioi 0.1.61-dev · M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**Both Release builds passed every CTest.** The installed binary and
GeneRax completed 560/560 fresh fits. Every final tree hash and RF
distance matched the [matrix release](matrix-checks-20261224.md).
All 336 aioi fits also reproduced their evaluation counts, log sequence
and log reconciliation terms and joint objectives exactly. The large-tree
paths have direct coverage in the native tests. The small standing suite
measures regression on ordinary inputs.

## Release identity and checks

The supplied revision is `6d79583603e91b5d5dac9684b6fd6b78435aaf85`.
This copy lacks Git metadata. The installed `aioi --version` reported
`aioi 0.1.61-dev commit=unversioned`, adaptive double-precision CPU scoring
and a double-precision BEAGLE CPU verifier. The installed version contract
passed and `aioi resources` confirmed CPU likelihood support with BEAGLE
`4.1.0 (PRE-RELEASE)`.

I checked the three patch hashes and the successive production digests
recorded for [intervals](interval-adoption-20261224.md),
[LG survivors](lg-survivors-adoption-20261224.md) and
[positive-transfer root/η sharing](root-eta-adoption-20261224.md).
The measured digest of this copy matches the last of those records.
All 21 preserved specification files matched their manifest before and
after testing. The manifest itself was unchanged.

| Evidence | SHA-256 |
|---|---|
| [Production sources, 130 files](ordinary-root-dispatch-20261223.md#build-and-provenance) | `5bd9cee15175a95959cb63885a9b7778ab70e11238da297c724dc1634a3c85c7` |
| Installed `bin/aioi` | `d5f4d552f2ee5ca4dd93e6b3e2c81c2bae31a6fec2f461a35e166151444f7459` |
| GeneRax 2.1.3 | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |
| Relocated suite | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Specification manifest | `08cfe1fd80278e79652e7382d6fa82f73a723119967c8521fc0ab654725c00fa` |
| [Sanitized receipt](interval-checks-20261224.json) | `9ff73ad1a28db0066a8e672f0bc2da70842860ddb3d31a064949c40f24d31321` |

The shared Apple M2 Max ran macOS 27.0.1 (26A434) arm64. Both offline
builds used CMake 3.31.8, AppleClang 21.0.0.21000334, C++20,
`-O3 -DNDEBUG`, benchmarks enabled and CPU BEAGLE source
`615c85312953c7febffc0d79b213d060e5302412`. Development checks used
Python 3.12.16, DendroPy 5.0.8 and jsonschema 4.26.0.

| Check | JST | Passed | CTest elapsed s |
|---|---|---:|---:|
| Release with references | 14:25:59–14:27:14 | 116/116 | 75.00 |
| Separate native Release without references | 14:27:31–14:28:29 | 91/91 | 57.94 |

Configuration through installation ran 14:24:57–14:25:58. The second
build ran 14:26:23–14:27:31 and overlapped the first suite. Both
suites ran the same 91 native CTests. All 25 development CTests also
passed. Within one of those tests Python skipped the Linux-only GNU time
collector subtest on macOS. Neither CTest run skipped a test.

Each build emitted 102 compiler warnings, matching the matrix release
count. CMake reported CMP0054 developer warnings in the version and
MSC unknown contracts and in the direct installed version check.
The [receipt](interval-checks-20261224.json) records warning counts by
category, test names, elapsed times, log hashes and installed file hashes.

## What the checks cover

* On 8,192 tips the [SPR boundary test](../../tests/unit/spr_boundary_tests.cpp)
  compared seven-worker ordinary scoring with eight-worker screening
  for 150,000 positions, including the fitted high rate 5197.9006925189688.
  It checked the 149,999-position exclusion, cancellation and unsafe
  transitions. Interval replay checked cursor order, protected moves,
  scores and ranks over three generations of 18,323 placements.
* The same test checked LG admission, WAG and high-rate LG exclusion,
  the stem bound against an exact graft, unchanged child floors and
  retention of a near tie. The [LG adoption study](lg-survivors-adoption-20261224.md#local-checks)
  supplies the larger survivor and isolated-zero comparisons.
* The [inside reuse test](../../tests/unit/inside_reuse_tests.cpp)
  compared all 8,191 positive-η root scores on a 4,097-tip, 256-species
  fixture with a CPU-capped reference. It also checked four-worker masked
  evaluation, memory exclusion and η scheduling. Each build reported
  92,439 inside reuse, 60,336 directional root and 728,160 root stream checks.
* The native and reference suites also covered multiple genes per species,
  duplication, transfer and loss, DNA, amino acid and codon likelihoods,
  FreeRate, the small exact X1 oracle and representative history replay.
  Within each aioi fit the parameter log prior was zero and the objective
  equalled log sequence likelihood plus log summed reconciliation
  likelihood. Representative traceback is optional and separate from
  that sum.

## Standing five-method comparison

Session `20261224T142847-dc46ecc7` ran **14:28:47.700–14:31:51.566 JST**
(183.87 s). The sandbox denied `sysctl -n machdep.cpu.brand_string` at
14:28:40 before any fit, cache or session directory existed. Authorized
local execution let the unchanged runner read the host identity.
The cache started empty and imports were disabled. The runner verified
inputs, executables and libraries before and after measurement.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1868 | 11.2821 | 12.25 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1938 | 11.3291 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2571 | 7.6496 | 12.34 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2413 | 7.8609 | 12.11 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5977 | 9.8230 | 15.34 | 42,007–272,374 |

All 112 cases had usable output and success across all five methods.
Missing, unavailable, failed, partial, timed out, late, output error,
cache error, resource fallback, imported and reused counts were each
0/560. All 560 processes exited 0 before the deadline. The longest fit
took 2.521 s. All 336 aioi fits stopped at `no-improving-tested-move`.

RF is normalized unrooted Robinson–Foulds distance to truth. For each
method the means average within each of 20 families and then weight
families equally. Maxima and evaluation ranges use individual fits.
Peak RSS is the process peak from macOS `time -l` in bytes divided by
1,048,576. The DTLX mean absolute η error was 0.1716 over 104 cases in
16 families with known η. The eight MSC cases lack η truth.

The [registered protocol](../../benchmarks/generax/README.md#reusable-five-method-report)
used the [standing suite](../../benchmarks/generax/fair_suite.json)
with only its two directory locations changed. It includes 104
inside-reuse inputs (32 pure X1, 64 DTLX, eight MSC) and both prefixes
of the first four archived DL families. Inputs had 6–20 genes, 8 or 16
species and 100 or 500 sites. The runner rotated all five methods across
successive inputs with one observation per method and case and no
separate warm-up.

Every method used the same JC DNA alignment, species tree, gene mapping
and NJ start with branch lengths for each input. All used seed 0,
nominal SPR radius five, one worker, initial D = 0.1, L = 0.2 and
T = 0.1 (zero in DL) and a 60 s end-to-end ceiling. GeneRax used native
stopping and omitted post-search traceback while retaining likelihood
and rate fitting. aioi used ML, all roots, support off, up to 100 rounds
and K = 24. Its 500,000 evaluations allowed 499,971 for search, up to
28 for diagnostics and one for final verification. Consumed time and
work varied. GeneRax has no equivalent evaluation counter.

GeneRax reported its non-MPI build in 224/224 fits. The 336 aioi records
contained 5,626 warning entries, including per-species complete detection
assumptions, unused species lengths, heuristic search and interpretation
limits. **η reached its upper bound in 10/112 DTLX fits**, eight on
DTLX inputs and two on MSC inputs. Treat these estimates as boundary
fits. The corresponding estimates matched the prior run.

The one-minute load average ranged from 10.27 to 20.66 (median 11.77)
over 37 samples about five seconds apart. A wrapper used
`time.perf_counter()` for elapsed time and `os.getloadavg()[0]` for load.
Mean wall times were 0.77%–1.30% higher across the five methods than in
the [matrix session](matrix-checks-20261224.json) at 11:02:26–11:05:27
JST on the same recorded host. All table timings are fresh. A single
repetition under variable shared load cannot establish a speed change
or measure progress at matched consumed time.

## Independent verification and inventories

The [independent verifier](../../benchmarks/generax/fair_compare_verify.py)
ran 14:31:56.155–14:32:19.669 JST (23.51 s). It checked 560 full
inventories, commands and process peaks, 224 GeneRax model and rate
contracts, 336 aioi schema, budget and trace records, 1,120 rooted and
unrooted RF distances and five family-weighted means.

A second pass matched all five report files with their session copies,
recomputed the means and rehashed 13,440 output files. Each of the 224
GeneRax inventories contained 48 files and each of the 336 aioi
inventories contained eight. The session had 560 distinct execution
keys. The 224 GeneRax keys also matched the matrix session, but every
fit ran again. All 336 aioi keys changed. The installed executable and
CPU plugin hashes differed from the prior build. All 336 run records
and 5,210 trace lines reported version 0.1.61-dev.

The [JSON receipt](interval-checks-20261224.json) retains every verifier
field at top level. Its fit rows include the seal time in JST, execution
key, metrics, resource counts and hashes for the inventory, cache entry
and tree. Each inventory hashes the map of run-relative file names to
SHA-256 values excluding `cache-entry.json`. Each combined digest hashes
the map of execution keys to the respective hashes. Use SHA-256 over
compact, sorted-key JSON. Paths and timestamps can affect raw hashes.
Compare endpoints across builds by dataset and method.

| Evidence | SHA-256 |
|---|---|
| Original verifier JSON | `e4cc35e0105c85fd2fb5982fa201eb9b060ae2a7fc0614a42f4cf2a0cec0c384` |
| Combined inventories | `fa78d14e729ce149cfef5d31d4b43f4d50ad92f89d286b1f791176fea43fa5bc` |
| Final trees by execution key | `092c8b6ec0075ba7c0a037d122cf5d976fe064c14b3400aac46560a30d1c72a9` |

## Limits

One-worker JC inputs cannot exercise high-rate DNA intervals, LG
survivor screening or large positive-transfer root/η sharing. The
[earlier Linux windows](clade-linux-next-20261224.md#decisions-tradeoffs-and-limits)
and component checks leave full 10,000-tip ML convergence, binding
wall limits and peak memory across tree shapes open. This run covers
macOS only. The three adoption reports above record the component
ASan and UBSan results. To conserve shared space I omitted a redundant
sanitizer build, removed the two build trees after saving their receipts
and retained hashes of the verified outputs.

## Reproduction

Use the supplied copy as `P` and an empty private temporary directory
outside it as `S`. Put CMake on `PATH` and set `BEAGLE` to the pinned
source and `PY` to the development interpreter. For development checks
put the supplied `dtlx-python` and `python` directories on `PYTHONPATH`
in that order. Use the optimized GeneRax as `GX`, the frozen
`fair-current-relocated-suite.json` as `SUITE` and the parent of both
input directories as `RESULTS`.

```sh
set -e
cd "$S"
mkdir home
export HOME="$S/home" TMPDIR="$S" CLANG_MODULE_CACHE_PATH="$S/modules"
export TZ=Asia/Tokyo PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1
cmake -S "$P" -B release -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DPython3_EXECUTABLE="$PY" \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build release -j4
cmake --install release
"$S/install/bin/aioi" --version
"$S/install/bin/aioi" resources
cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.61-dev \
  -P "$P/tests/integration/version_contract.cmake"
ctest --test-dir release -j4 --output-on-failure --output-junit "$S/release.xml"
(
  unset PYTHONPATH
  cmake -S "$P" -B native -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
  cmake --build native -j4
  ctest --test-dir native -j4 --output-on-failure --output-junit "$S/native.xml"
)
```

The runner resolves historical input names relative to its source tree.
Use identical scripts in scratch and link only the two frozen input
directories there. Run on a Mac that permits the CPU identity query.
Finish builds and tests before timing. Run verification afterward with
Python assertions enabled and the project copy's schema.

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
env -i HOME="$HOME" TMPDIR="$S" TZ=Asia/Tokyo PATH=/usr/bin:/bin:/usr/sbin:/sbin \
  PYTHONDONTWRITEBYTECODE=1 PYTHONNOUSERSITE=1 \
  "$PY" -B runner/benchmarks/generax/fair_compare.py --aioi "$S/install/bin/aioi" \
  --generax "$GX" --suite "$SUITE" --directory "$S/standing" --cache "$S/cache" --no-import
"$PY" -B "$P/benchmarks/generax/fair_compare_verify.py" --directory "$S/standing" \
  --cache "$S/cache" --output "$S/verify.json"
```
