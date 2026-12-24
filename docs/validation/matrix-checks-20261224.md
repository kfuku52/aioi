# Release verification for matrix screening above rate 100

24 December 2026 JST · aioi 0.1.61-dev · M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**All 116 Release CTests passed.** The fresh five-method comparison
completed 560/560 fits. All 560 final tree hashes and all 336 aioi evaluation
counts matched the [preceding release check](clade-followup-checks-20261224.json).
The boundary tests exercised the high-rate path directly.

## Build and verification

The supplied revision is `a75a1723fcdd510184a664f77ecc40ac6c8813c3`.
This copy has no Git metadata. The installed CLI reported
`aioi 0.1.61-dev commit=unversioned`, an adaptive double-precision CPU
backend and a double-precision BEAGLE CPU verifier. The installed version
contract passed.
The `resources` command reported CPU likelihood support and BEAGLE
`4.1.0 (PRE-RELEASE)`.

| Item | SHA-256 |
|---|---|
| [Production source digest](ordinary-root-dispatch-20261223.md#build-and-provenance) · 130 files | `f0c006d80e8570c8f1fa806e5b69ddd4536f979edeb6baee879b89f9f08b02ac` |
| Installed `bin/aioi` | `fb7ed96660da28c99cf80b097caf779329d7d19afa3a32fa433f8242a767a771` |
| GeneRax 2.1.3 | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |
| Relocated suite descriptor | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Preserved specification manifest | `08cfe1fd80278e79652e7382d6fa82f73a723119967c8521fc0ab654725c00fa` |
| [Sanitized receipt](matrix-checks-20261224.json) | `0315ad697408bf56dd344a38c0b5df0a9d59eab57933baf32b2cc465539967cb` |

The shared Apple M2 Max ran macOS 27.0.1 arm64. The offline build used
CMake 3.31.8, AppleClang 21.0.0.21000334, C++20 and CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Development checks used
Python 3.12.16, DendroPy 5.0.8 and jsonschema 4.26.0. Release configuration
through installation ran 10:55:31–10:57:25 JST. Both ordinary builds
enabled benchmarks and used `-O3 -DNDEBUG`. Each of the three builds
emitted 102 compiler warnings. The direct version contract emitted
the CMake CMP0054 developer warning.

| Check | JST | Passed | Elapsed s |
|---|---|---:|---:|
| Release with references | 10:57:26–10:59:20 | 116/116 | 114.17 |
| Release without references | 10:59:51–11:01:18 | 91/91 | 87.22 |
| ASan and UBSan CTests | 10:57:57–11:02:07 | 3/3 | 250.52 |
| Instrumented hierarchy self-test | 11:02:07–11:02:09 | 1/1 | 2.13 |
| High-rate probe self-test | 10:56:55.458–10:56:55.853 | 1/1 | 0.39 |

Both ordinary builds ran the same 91 native CTests. The reference build
also ran all 25 development CTests. The Python suite skipped one
Linux-only GNU time collector subtest on macOS.
All 21 specification files matched their manifest before and after the
checks. The manifest itself was unchanged.

Both sanitizers used `halt_on_error=1` with `-O1 -DNDEBUG`.
`spr_boundary`, `sequence_candidate_correctness` and
`parallel_spr_reconciliation` passed. The instrumented hierarchy self-test
covered 6,007 placements, including 2,784 sparse moves. It reported
4,884 drops and zero violations across 11,722 overlapping checks.
Some builds and tests overlapped. They finished before timed inference.

## Matrix screening and scope

The [production gate](../../src/search/spr_clade.hpp) retains ordinary
screening through rate 100. Above 100 it requires a DNA tree with positive
branch lengths and a matching [scoring workspace](../../src/sequence/spr_likelihood.cpp)
that validates the matrices. The [high-rate study](high-rate-clade-20261224.md)
covers the fitted source. This run checked the integrated code through
the existing [SPR boundary tests](../../tests/unit/spr_boundary_tests.cpp).

* The tests exercised 100, its next representable successor and the
  fitted rate 5197.9006925189688. They checked a mismatched workspace,
  invalid mixtures, a zero edge, unsafe full, half and fused transitions
  and a final site that forces a score of −∞.
* On 8,192 tips, the tests compared a charged prefix of 150,000 SPR
  placements with seven workers using ordinary scoring and eight workers
  using the screen. They checked cancellation, fallback and ordered
  shortlists against exact scores. The separate [high-rate self-test](../../benchmarks/streamed_spr/high_rate.cpp)
  checked two generator entries, transition row sums at four lengths
  and a tied floor.
* The native and reference suites also exercised gene mapping, duplication,
  transfer, loss, history output and replay, DNA, amino acid and codon
  likelihoods, FreeRate and the exact small-tree X1 oracle. The joint
  objective uses the log of the likelihood summed over reconciliation
  histories. The CLI reports a representative history separately.

The standing comparison uses small JC alignments and one worker. It
cannot measure the eight-worker screen. The extension excludes protein
models and DNA trees with zero-length edges. These checks leave full-search
convergence at 10,000 tips and the [previous protein discrepancies](clade-linux-next-20261224.md#decisions-tradeoffs-and-limits)
open. This run covered macOS only and did not include a separate leak
study or ThreadSanitizer.

## Standing five-method comparison

The [registered suite](../../benchmarks/generax/README.md#reusable-five-method-report)
ran 11:02:26–11:05:27 JST (181.65 s), session
`20261224T110226-d1da3691`. At 11:02:19 the sandbox denied
`sysctl -n machdep.cpu.brand_string`. No fit ran and no cache or session
directory existed after that attempt. Authorized local execution let
the unchanged runner read the CPU identity. The cache started empty
and imports were disabled. The runner checked the input hashes before
and after measurement. A separate wrapper timed the full run with
Python’s `time.perf_counter()` and sampled `os.getloadavg()[0]` every
five seconds while the runner was active.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.1844 | 11.2745 | 12.23 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.1923 | 11.3312 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2550 | 7.5840 | 12.33 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2385 | 7.8164 | 12.09 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.5921 | 9.8571 | 15.36 | 42,007–272,374 |

All 112 cases qualified for both common-output and all-success analyses.
Missing, unavailable, failed, partial, timed out, late, output error,
cache error, resource fallback, imported and reused counts were each
0/560. Each row uses 112 observations. Each mean gives all 20 families
equal weight after averaging within each family. RF measures normalized
unrooted Robinson–Foulds distance to truth. Peak RSS uses process bytes
from `time -l` divided by 1,048,576. Maxima and evaluation ranges use
individual fits.

The descriptor matches [fair_suite.json](../../benchmarks/generax/fair_suite.json)
after relocating the two directories. The 104 inside-reuse cases include
32 pure X1, 64 DTLX and eight MSC cases. Eight cases cover both sequence
prefixes of the first four archived DL families. Inputs had
6–20 genes, 8 or 16 species and 100 or 500 sites.

The runner rotated the order of the five methods across inputs. Each
method ran once per input without a separate warm-up. All five used the
same JC DNA alignment, mapping, species tree and NJ start with branch lengths.
The shared settings were seed 0, nominal SPR radius five, one worker,
initial D = 0.1, L = 0.2 and T = 0.1 (zero in DL), and a 60 s end-to-end
limit. GeneRax used its native stopping rules and omitted post-search
history traceback. aioi used ML, all roots, support off, up to 100 rounds
and K = 24. The 500,000 evaluation cap allowed 499,971 for search, 28 for
diagnostics and one for final verification.

The longest fit took 2.535 s. All 560 processes exited with code 0 before
their deadlines. All 336 aioi fits stopped at `no-improving-tested-move`.
Elapsed time and work differed. GeneRax has no comparable evaluation
counter.

The host's one-minute load average ranged from 7.74 to 25.86
across 37 samples about five seconds apart. Other work could run
concurrently. The shared ceiling and single repetition support an
endpoint regression check only. They cannot establish a speed change
or compare progress at equal elapsed time.

## Independent verification and inventories

The [independent verifier](../../benchmarks/generax/fair_compare_verify.py)
ran 11:05:32–11:05:55 JST (23.23 s) after timing ended.
It verified 560 complete inventories, 560 process peaks,
560 commands, 224 GeneRax model and rate contracts,
336 aioi schema, budget and trace records, 1,120 rooted and
unrooted RF distances and five family-weighted means.

All 560 execution keys were distinct. The protocol identified the
installed binary and libraries. All 336 native records and
5,210 trace lines reported 0.1.61-dev. In all 336 native results the
log parameter prior was zero. Adding the reported log sequence and
log reconciliation terms reproduced the joint objective exactly.

A separate pass checked the five report files against their session
copies, rehashed 13,440 output files and recomputed the family means.
Matching by dataset and method gave the same normalized unrooted RF in
560/560 fits as the 08:27:58–08:31:03 JST run. All timings in the table
come from the new session.

The [JSON receipt](matrix-checks-20261224.json) preserves all top-level
verifier fields. Its per-fit rows
record the seal time in JST, execution key, file count, inventory and
tree hashes, metrics and resource use. Each GeneRax inventory contains
48 files and each aioi inventory contains eight. The raw run files
remain in temporary scratch. The runner's `digest` hashes compact
sorted-key JSON with SHA-256. For each inventory, hash the map from
run-relative file names to lowercase SHA-256, excluding `cache-entry.json`.
For the combined inventory and tree digests, hash the maps from execution
keys to the corresponding hashes. Paths and timestamps can change raw
file digests across runs.

| Evidence | SHA-256 |
|---|---|
| Original verifier JSON | `c06867f9a7e9ec5f85ee012593086e45bc1d1bcc7cd5355b930209435f585f03` |
| Combined output inventories | `e1cc5f356893d66880b1e73078221d59320f94efa49512e1d224edbdbbd63b90` |
| Final tree hashes by execution key | `ca044895176e6473f01ee10d69c34fbfc10af51307779bf75cd1d72d010a4b0e` |

## Reproduction

Use the supplied copy as `P` and a new private temporary directory outside
it as `S`. Put the CMake bin directory on `PATH`. Set `BEAGLE` to the pinned
source tree, `PY` to the development interpreter and `PYTHONPATH` to the
supplied `dtlx-python` and `python` directories in that order. Use the
optimized GeneRax binary as `GX`, `fair-current-relocated-suite.json` as
`SUITE` and the parent of the two frozen cohort directories as `RESULTS`.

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
ctest --test-dir release -j4 --output-on-failure
c++ -std=c++20 -O3 -DNDEBUG -I"$P/src/search" -I"$P/include" \
  "$P/benchmarks/streamed_spr/high_rate.cpp" "$S/release/libaioi_core.a" \
  -L"$S/release/lib" -Wl,-rpath,"$S/release/lib" -lhmsbeagle -pthread -o high_rate
./high_rate --self-test
(
  unset PYTHONPATH
  cmake -S "$P" -B native -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
  cmake --build native -j2
  ctest --test-dir native -j4 --output-on-failure --output-junit "$S/native_tests.xml"
)
```

The temporary CMake file links the existing [hierarchy driver](../../benchmarks/streamed_spr/clade_hierarchy.cpp)
to the instrumented core. It leaves the project's targets and registered
tests unchanged in both ordinary builds.

```sh
cat > hierarchy.cmake <<'CMAKE'
function(add_probe)
  add_executable(clade_hierarchy benchmarks/streamed_spr/clade_hierarchy.cpp)
  target_link_libraries(clade_hierarchy PRIVATE aioi_core)
  set_target_properties(clade_hierarchy PROPERTIES CXX_EXTENSIONS OFF)
  target_compile_options(clade_hierarchy PRIVATE -Wall -Wextra -Wpedantic -Wshadow)
endfunction()
cmake_language(DEFER CALL add_probe)
CMAKE
(
  unset PYTHONPATH
  cmake -S "$P" -B sanitize -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DAIOI_ENABLE_SANITIZERS=ON \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
    -DCMAKE_PROJECT_aioi_INCLUDE="$S/hierarchy.cmake"
  cmake --build sanitize -j4 --target aioi_spr_boundary_tests \
    aioi_sequence_candidate_tests aioi_parallel_spr_reconciliation_tests clade_hierarchy
  export ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1
  ctest --test-dir sanitize -j3 --output-on-failure \
    -R '^(spr_boundary|sequence_candidate_correctness|parallel_spr_reconciliation)$' \
    --output-junit "$S/san_tests.xml"
  ./sanitize/clade_hierarchy --self-test
)
```

Use a host that allows the runner to read the CPU identity. Start timing
after builds and tests finish. The scratch links let archived paths
resolve to the original read-only inputs. The verifier uses the project
copy and its run schema with Python assertions enabled.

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
