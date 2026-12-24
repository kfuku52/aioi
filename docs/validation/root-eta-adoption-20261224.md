# DTLX root and η sharing on step 3

24 December 2026 JST · aioi 0.1.61-dev · M4/M6 · AIOI_SPEC v0.3.0
RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

The complete 19,997-edge X1 B DNA profile reproduced the
[trial TSV digest](root-eta-share-20261224.md#ordered-results).
The ordinary 10k zero-transfer path stays unchanged. No concrete
adoption defect surfaced in this review.

## Identity and scope

The supplied 4d5dec01 copy matched [step 3](lg-survivors-adoption-20261224.md)
with [SPR intervals](interval-adoption-20261224.md). Applied
`patch -p1 -F0 < benchmarks/streamed_spr/root_eta_share.patch`.
Independent reconstruction at the specified offsets matched every byte
in all four files, with eight hunks, 78 additions and 23 deletions.
Reversing in scratch recovered the originals. Removing LG in scratch
recovered the trial's candidate digest and undoing root sharing then
recovered its baseline. Applying root sharing followed by LG reproduced
all 130 production files and the test. All 21 bundle hashes matched.

| SHA-256 | Digest |
|---|---|
| [Production inventory](ordinary-root-dispatch-20261223.md#build-and-provenance) before | `5e5f4049602b7714b87e79f84b51e90241bb569644baad9ff881371bc631450f` |
| Production after | `5bd9cee15175a95959cb63885a9b7778ab70e11238da297c724dc1634a3c85c7` |
| [Patch](../../benchmarks/streamed_spr/root_eta_share.patch) | `2a4e26f9d72443781d85b713fcbfdec7d87d91886dcb08bb3ecdfbf196eb305a` |

## Admission and invariants

* Directional reuse requires search, positive η, at least 8,191 edges,
  no window, no CPU ceiling and the optimized nontriangular backend with
  inside reuse, tree elimination, 511–2,047 species nodes, hidden bound
  below 0.95 and no memory plan. It also applies to eligible fixed-η
  tables. Wall time alone does not disable it. The existing workspace
  check covers live directions and working rows before subtraction.
  Each lane needs another 256 spare row slots. At 1,999 states this is
  4,093,952 bytes of doubles per lane plus metadata. The workspace
  allowance is per column. Simultaneous fits can increase process RSS.
* Each column owns fresh per-lane tables. A direction is published once.
  Its index plus one tags an immutable F, independent of its address and
  sibling. Direct and rotated inner pairs use the actual operand indices.
  Outer raw B values always use scratch on the left. A modulo-256 clash
  also sends the left operand to scratch. Only a completed join updates
  tags. An evicted direction misses and recomputes. Releasing a direction
  never recycles its index. No table survives a retry, topology, rate,
  mask or η change. Candidate windows retain their ordered child keys.
  X1 weights, summed histories, normalization and correction stay intact.
* Large free-η profiling requires a rooted tree with 16,383–32,767
  nodes, eight requested workers, default caches, no MAD, CPU ceiling
  or memory plan. CLI admission also requires constant undated DTLX
  FreeRate R4 without invariant sites. Positive screening requires
  contraction below 0.8, nearest rounding, a finite incumbent, funding
  for 64 evaluations per root and either no wall cap or at least 900 s
  left. Each masked wave rechecks time. Below 900 s it gets no helpers.
  For 1–7 columns each caller counts toward eight lanes, at most four
  per column. Spare lanes go to the largest (edges + 5 × selected)
  per worker, with earlier columns winning ties. Starts stay single-lane.
* Join ranges write disjoint output indices. Futures finish before
  masks or operands expire, including on exceptions. A failed shared
  column can retry once serially before expiry. An incomplete
  screen falls back. After sharing, the consumer runs lane zero. Fewer
  than 16 survivors on a completed large positive screen get singleton
  fits, otherwise pairs remain. The cursor still publishes in order,
  checks expiry and uses the strict 10⁻⁸ improvement rule. The grid,
  empirical one-log-unit margin, starts, Brent steps and charges remain.
* Both signs of T = 0 select the triangular backend. Positive loss
  also excludes the separate lossless support shortcut. Ordinary free
  η can still fit positive values starting at zero. Fixed T = η = 0
  keeps the [clade gates](clade-linux-20261224.md#implementation-decision-and-limits),
  LG survivor path and [saved high-rate DNA control](matrix-linux-20261224.md#linux-optimizer-trace).
  No changes to fitted parameters, CLI, score semantics or output formats.

## Equivalence checks

On the original X1 B start with labels and mapping retained, 10,000 tips,
1,000 species, 1,536 DNA sites, GTR+R4, complete detection, D = 0.1,
L = 0.2, eight workers and 2,000,000 evaluations, the ordered driver
reported zero violations. These are individual correctness runs on a
shared Mac. Wall and process CPU cover the root pass. Peak bytes include
initial scoring. The two prefixes overlapped Release tests.

| T, initial η | Wall cap s | Rows | Grid samples | Charges | Wall s | CPU s | Peak bytes |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0.1, 0.35 | 2400 | 19997 | 326098 | 739977 | 73.914665584 | 389.045951 | 2743746560 |
| 0, 0 | 2400 | 8 | 0 | 96 | 0.659364791121 | 3.622825 | 825475072 |
| 0, 0 | uncapped | 8 | 0 | 96 | 0.662220375147 | 3.725391 | 821297152 |

* All ordinals and completion flags checked. Recomputed finite objectives
  and replayed incumbent replacement. At positive T, 19,986 omissions
  cost 37 each and 11 fits cost 45 each. Finite ranks were 2, 3, 1,
  2139, 2138, 13341, 13340, 2140, 2141, 5, 4 with no ties.
  Edge 2 won at η 0.47348309067933569 and joint `-7098533.8728000289`.
  SHA-256 `88e035c1c904ab1c0ccb3662f289a32f58ea531072f43e3f3749121cbf1ea78f`.
* Both T = 0 tables matched byte for byte. Edge 2, η 0.47234838872041096,
  reconciliation `-35717.90714174688` and joint `-7097197.89349367`
  reproduce the [earlier control](root-eta-share-20261224.md#warm-ups-and-controls).
  SHA-256 `3c6ea0f9d34387a0e34b4129b2a06d50c0b34c64fadab27e07e973e014945f4f`.
  A positive-T pass with 0.1 s left rejected incomplete work with
  driver exit 1, `Partial pass` and zero TSV bytes.

### Cache and deadline controls

A scratch C++ check used the balanced 4,097-tip, 256-species fixture
in [check_batched_search_root_table](../../tests/unit/inside_reuse_tests.cpp),
detection 0.9 and mapping i modulo 256. Each row compares the
`RootEtaScreen` sampler with a one-worker 1,000 s CPU-capped column.
The first column used one worker and the rest four. Each retained
135,120 joins and matched all 8,191 double bit patterns. Each four-worker
mask selecting indices starting at the zero-based row number with stride
11 matched all 745 requested cells and left all others NaN.

| Input in order | D, T, L, η | Recipient calls uncached / shared |
|---|---|---:|
| Original | 0.4, 0.001, 0.2, 0.35 | 270284 / 126246 |
| First NNI candidate | same | 270284 / 132698 |
| Second NNI candidate | 0.1, 0.1, 0.2, 1 | 270284 / 132698 |
| Original again | 0.4, 0.001, 0.2, 0.35 | 270284 / 132413 |

The first two tables also matched one persistent four-worker candidate
window. The changed sibling altered the scores and the final replay
recovered the originals. At 4,096 tips and 8,189 edges both paths
made 270,218 calls and matched bitwise. A four-worker positive column
with a wall clock advancing 1 s per read and limit 15 s stopped after
320 joins with `max-wall-seconds` and returned no column.

Unit tests check uncapped, 1,000 s and 899 s waves, CPU and memory
exclusions, signed zero, lane allocation, retries, failure unwinding,
cache turnover and scalar replay. The driver self-test checked 141
roots against scalar fits with 132 omissions and 1,410 charges.

## Reproduction

Shared macOS 27.0.1 arm64, AppleClang 21.0.0, C++20, CMake and CTest
3.31.8, CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412` at
`$BE`. Run from the patched project with a private temporary directory
`$S`. Python 3.12.16 verified the [trial archive](root-eta-share-20261224.md#reproduction)
SHA-256 `32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8`.
Extract only the five regular `large-x1-b-dna` files under `$S/data`
using the tarfile data filter. All five matched the [inventory](spr-root-trials-20261223/inputs.sha256).

```sh
export TMPDIR="$S/" CLANG_MODULE_CACHE_PATH="$S/modules" PYTHONDONTWRITEBYTECODE=1
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
R="$S/release"
U="$S/san"
common=(-DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
        -DAIOI_BEAGLE_SOURCE_DIR="$BE" -DCMAKE_INSTALL_PREFIX="$S/install")
focus=(aioi_inside_reuse_tests aioi_directional_root_tests aioi_root_stream_tests)
cmake -S . -B "$R" "${common[@]}"
cmake --build "$R" --parallel 4 --target "${focus[@]}" aioi
cmake --build "$R" --parallel 4 --target \
  aioi_{cpu_budget,memory_budget,x1_scope,recipient_ranges,paired_recipients,positive_recipients}_tests \
  aioi_{root_output,mad_rooting,recipient_nni,spr_stream,timing,reconciliation_reuse,shared_root}_tests \
  aioi_{dtlx_cache_failure,parallel_spr_reconciliation,spr_boundary,spr_dtl_neighborhood}_tests
ctest --test-dir "$R" --output-on-failure --no-tests=error --parallel 4 \
  -R '^((cpu_budget|memory_budget|x1_scope|recipient_ranges|paired_recipients|positive_recipients|root_stream|root_output|mad_rooting|inside_reuse|directional_root|recipient_nni|spr_stream|timing|reconciliation_reuse|shared_root)_correctness|dtlx_cache_failure|parallel_spr_reconciliation|spr_boundary|spr_dtl_neighborhood|(memory_budget|dlx|timing|terminal_nni|mad_rooting)_contract)$'
c++ -O3 -DNDEBUG -std=c++20 -pthread -DAIOI_ORDERED_APPLE_TRANSITION=1 \
  -Iinclude -Isrc/search -Isrc/sequence benchmarks/streamed_spr/root_eta_share.cpp \
  "$R/libaioi_core.a" -L"$R/lib" -lhmsbeagle -Wl,-rpath,"$R/lib" -o "$R/pass"
X="$S/data/large-x1-b-dna"
"$R/pass" --self-test
"$R/pass" "$X" dna 2400 0 0 8 > "$S/zero.2400.tsv"
"$R/pass" "$X" dna 0 0 0 8 > "$S/zero.0.tsv"
cmp "$S/zero.2400.tsv" "$S/zero.0.tsv"
"$R/pass" "$X" dna 0.1 .1 .35 8 > "$S/deadline.tsv"  # expected exit 1
"$R/pass" "$X" dna 2400 > "$S/ordered.tsv"
shasum -a 256 "$S/ordered.tsv" "$S/zero.0.tsv"
```

The scratch cache check used the same driver compilation flags.
Removed the Release build before configuring sanitizers. Free space
at that point was 2,896,000 KiB.

```sh
cmake -S . -B "$U" "${common[@]}" -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" \
  -DAIOI_ENABLE_SANITIZERS=ON
cmake --build "$U" --parallel 4 --target "${focus[@]}"
export ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1
ctest --test-dir "$U" --output-on-failure --no-tests=error --parallel 3 \
  -R '^(inside_reuse_correctness|directional_root_correctness|root_stream_correctness)$'
```

## Checks and limits

Release passed 25/25 in 48.78 s. ASan and UBSan passed 3/3 in
302.31 s with no sanitizer reports. Neither selection had skips or
failures. Both runs completed 92,439 inside reuse checks, 60,336
directional root checks and 728,160 root stream checks. The two builds
emitted the same 102 compiler warnings each, all outside added lines.
The largest observed scratch inventory was about 180 MiB.

A scratch probe initially selected the standard library
`equal` overload. Renaming the probe helper fixed compilation. An extra
reverse dry run in scratch used a single target and lacked the test.
Repeating with all four paths verified both patch orders.

The supplied eight-core Linux comparison reported paired wall reductions
of 26.62% for GTR and 26.97% for LG with identical 19,997-edge tables.
This local run provides no new paired speed estimate. The zero-transfer
prefix does not establish full-scan timing. A binding wall cap can
change the completed prefix. No full LG replay, saved-round SPR scan,
ordinary ML convergence test or ThreadSanitizer run here. Integration
owns the full suite, Linux checks, standing five-method comparison on
the integrated binary and implementation status.
