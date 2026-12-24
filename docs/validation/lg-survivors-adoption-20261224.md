# LG survivor screening in unrestricted SPR

24 December 2026 JST · aioi 0.1.61-dev · M4/M6 · AIOI_SPEC v0.3.0
RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

## Production identity

Candidate 3 starts from the supplied cb00fee9 copy, production feaf16bb
with [SPR intervals](interval-adoption-20261224.md). The
[trial patch](../../benchmarks/streamed_spr/lg_survivors.patch) applied
with `patch -p1 -F0` in four files, 14 hunks, 162 additions and 18 deletions.
Independent reconstruction at the stated line numbers matched every byte.
Reverse application in scratch recovered all four originals. Both
[130-file inventories](ordinary-root-dispatch-20261223.md#build-and-provenance)
match the [Mac experiment](lg-survivors-20261224.md). All 21 specification
bundle hashes matched.

| SHA-256 | Digest |
|---|---|
| Before | `5857c7e3aedcfaf78a767a9dd69a9848bca7b38841c7484010c1fce003afaa3c` |
| After | `5e5f4049602b7714b87e79f84b51e90241bb569644baad9ff881371bc631450f` |
| Patch | `9483965d217a4e8291a7c9a7a21617e14f9911f6c8a7b2075c8d5cfeae2c4f71` |

## Safety review

* The combined [search gates](clade-linux-20261224.md#implementation-decision-and-limits)
  still require an unrestricted binary scan, 8,192–10,000 tips, eight
  workers, full R4 patterns, default caches, at least 150,000 funded moves
  on entry and no CPU or memory limit. LG requires at least 128 patterns
  and rates at most 100. Positive D and L, T = η = 0, complete detection,
  unit exposures, uniform origin including the stem, at-least-one
  conditioning and the triangular solver with inside reuse still apply.
* Only LG enables the new single placement query. Complete groups of at
  most 64 edges keep their existing bounds. For a larger or broken group
  the reverse walk consumes one edge. Both the cut and target must be
  unmasked and eligible. The isolated-zero mask covers both endpoints,
  their incident edges and the sister involved in suppression. A masked
  descendant can break a group without invalidating a distant stem.
* The stem uses the first join of the envelope, followed by the same
  reduced-tree ascent, summed reconciliation, copy and ascertainment
  corrections and upward rounding. Only that stem gets the bound. For
  frozen weakest ranks J, S, R, require U < R − 10⁻⁶. The floor is
  min(S, min(I, J) − prior − U) − 10⁻⁵ with I the lower incumbent.
  Without ranking it is I − prior − U − 10⁻⁵.
  Rounded joint and sequence comparisons must still miss the 10⁻⁶ band.
  Uncertain queries, ties, seed moves and fitted or exploratory positions
  stay open. Only the canonical cursor charges moves.
* With at least 120,000 selected moves, finite floors and no existing
  site cache, an eligible LG workspace can save disjoint 15–63 node
  subtrees. Postorder makes each region contiguous. The root is too large
  to enter a region. Dense workers write separate regions, join, then
  prepare the remaining ancestors in disjoint site slices. Only the visit
  ending at the root initializes outside rows. Scale preparation sees
  the entire dense order after that barrier.
* Each block stores region j at `begin * regions.size() + j * width`.
  Its last row ends exactly at the next block base, including a partial
  final block. Reordering reads by original site offset. The 256 MiB cap
  covers saved full rows and optional path scales. It excludes metadata,
  matrices, worker buffers and ordered score storage. A later ordinary
  site cache disables reuse. The saved allocation lives until destruction.
* A region containing either child of a suppressed parent remains live.
  This preserves the cut, the sibling's unprojected children and the
  changed path. Sparse scoring also marks propagation steps. Every read
  crossing into an omitted subtree needs only its restored full root row
  and, during measurement, its scale. Skips require fewer path steps than
  half the node count. Matrix, fused edge and site uncertainty still open
  moves before rejection.
* Only a complete measuring pass publishes rows. An interrupted score
  pass can reuse those immutable rows, never its partial scores. Dispatch
  joins before reusing buffers or spans. Cut assignment is a permutation
  with one writer per cut and per-worker scratch. Elapsed cost changes
  scheduling only. Survivors sum in original block order. Each scan owns
  its workspace and bound. Source tree, patterns and model must outlive
  it unchanged. A refit starts a new generation. Concurrent searches need
  separate workspaces. Speculation failure discards the panel before
  readout. DNA keeps its fixed, hierarchical and high-rate interval paths.

## Local checks

The new boundary tests cover missing targets, either masked endpoint,
an ineligible ancestor, a 127-edge clade with two complete children,
a near tie, LG versus WAG and the high-rate exclusion. The first
sanitizer run passed 2/3. A new assertion expected the stem bound to be
strictly tighter on a symmetric fixture where both bounds equalled
−11050.3722430028. Assigning one distant tip to the cut species
separated the bounds. The ordinary graft scored
−11082.83126243372, the stem bound −11082.83126242383 and the envelope
−11077.07128659175. The strict check remains.

The [driver](../../benchmarks/streamed_spr/lg_survivors.cpp) accepts
an optional zero-based SPR offset after the mode. It checks absolute
ordinals with the NNI prefix for exploration and SPR-only offsets for
fits. Negative and one-past-end windows failed as intended with exit 1.
Each audit seeds fresh 8/4/4 heaps on 1,024 positions within its window.
It scores every midpoint and summed reconciliation, checks every drop
against the incumbent and three ranks, compares stable sorts and survivor
bits, interrupts a fill and repeats with every 97th floor open. Fits test
ordinal protection only. These samples do not recreate preceding heaps.

| LG case | Offset | Audited | Masked moves | Newly finite stems | Kept |
|---|---:|---:|---:|---:|---:|
| Synthetic, Release and ASan/UBSan each | 0 | 150,000 | 30 | 2,281 | 1,350 |
| Positive start | 0 | 174,000 | 0 | 4,676 | 1,302 |
| Four isolated zeros | 199,683,029 | 150,000 | 129 | 3,629 | 39,295 |
| Positive through last move | 399,363,858 | 150,000 | 0 | 3,141 | 14,622 |

Zero violations. The 8,192-tip synthetic case used 129 patterns, including
a one-site tail. X1 A used 10,000 tips, 1,000 species, 768 patterns,
D/L 2.20077/1.564, T = η = 0 and the supplied LG+R4 parameters.

A scratch replay ran two independent eight-worker workspaces concurrently
in both builds. Start with the synthetic fixture before its zero edge,
shifting the tip masks as in `test_lg` but keeping g200 unambiguous.
In the second workspace change g200 and g311 lengths to 0 and 0.16,
make the final g300 observation ambiguous and use default LG+R4.
Compare against ordinary selected scores.
For 150,000 moves set floors to zero except every 997th open. Expire the
test wall clock after calls 32 and 38 to interrupt measurement and scoring
in turn. Both retries recovered. Keep the following 20,317 positions
with floors alternating between the exact score and one representable
step higher. All matched bitwise. Reopen every 541st position from
index 1 in the first window. Survivors rose from 151 to 428 and from
161 to 438 respectively. Both builds agreed, peak eight workers per
workspace. This exercises independent ownership and partial blocks.

The [saved X1 B DNA](matrix-linux-20261224.md#linux-optimizer-trace)
rates and weights matched job 137076894.1, including 5197.900692518969
with weight 0.0000882292805626613. D/L stayed 1.8469665432908/1.168193297651436
with T = η = 0. On 1,536 patterns the local starting joint was
−6648076.6960514681 versus −6648076.696051472 on Linux. Of 399,526,802
legal moves, the first 641,024 and last 321,024 reproduced 638,669
and 244,930 drops with six and three protections. Both rank and trace
checks passed. Maximum absolute differences against 156 and 58 full
evaluations were 2.4214386940002441e−8 and 1.862645149230957e−8.
The interval, high-rate and hierarchy Release self-tests also passed.

## Build verification

| CTest configuration | Passed | Elapsed seconds |
|---|---:|---:|
| Release | 86/86 | 276.54 |
| Release with references | 106/106 | 227.31 |
| Release with development targets | 91/91 | 130.05 |
| Release with both | 116/116 | 148.93 |
| Release ASan + UBSan, selected rerun | 3/3 | 422.10 |

The corrected sanitizer suite passed SPR boundary in 362.90 s,
sequence candidates in 422.07 s and parallel reconciliation in 36.01 s.
No sanitizer diagnostics appeared. CMake enables ordered Apple protein
projections only in the native Release build here. The sanitizer build
uses the scalar path. Both exercised unrestricted LG screening.

The installed 0.1.61-dev version contract passed. Each fresh build
emitted the same 102 compiler warnings. None pointed to added lines.
The version and MSC contracts emitted CMP0054 developer warnings.
In each reference configuration one Python subtest skipped the Linux-only
GNU time collector. The test durations include overlapping checks on a
shared host.

## Reproduction

Shared macOS 27.0.1 arm64, AppleClang 21.0.0, C++20, CMake 3.31.8,
CPU BEAGLE 4.1.0 at 615c85312953c7febffc0d79b213d060e5302412,
native AVX20 off. Use the supplied Python 3.12.16 with development
modules on PYTHONPATH. P is this source, BG the pinned dependency,
PY that interpreter and S private scratch. Set TMPDIR and
CLANG_MODULE_CACHE_PATH under S and PYTHONDONTWRITEBYTECODE=1.
Verify all four [fixture hashes](lg-survivors-20261224.md#reproduction-and-verification)
before use. Extract only regular files under X in S with tarfile's
data filter. Use alignment.fa, mapping.tsv and species.nwk from
large-x1-b-dna and both X1 A directories, plus start.nwk for the
latter two. STATE is the verified previous.state read in place.

```sh
cd "$S"
R="$S/release"
U="$S/san"
cmake -S "$P" -B "$R" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build "$R" --parallel 4
cmake --install "$R"
cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.61-dev \
  -P "$P/tests/integration/version_contract.cmake"
ctest --test-dir "$R" -j4 --output-on-failure
cmake -S "$P" -B "$U" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DCMAKE_INSTALL_PREFIX="$S/install" \
  -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DAIOI_ENABLE_SANITIZERS=ON
cmake --build "$U" --parallel 3 --target aioi_spr_boundary_tests \
  aioi_sequence_candidate_tests aioi_parallel_spr_reconciliation_tests
export ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1
ctest --test-dir "$U" -j3 --output-on-failure \
  -R '^(spr_boundary|sequence_candidate_correctness|parallel_spr_reconciliation)$'
for name in lg_survivors spr_interval high_rate clade_hierarchy
do
  c++ -std=c++20 -O3 -DNDEBUG -I"$P/include" -I"$P/src/search" -I"$P/src/sequence" \
    -I"$P/tests/unit" -I"$P/benchmarks/streamed_spr" "$P/benchmarks/streamed_spr/$name.cpp" \
    "$R/libaioi_core.a" -L"$R/lib" -Wl,-rpath,"$R/lib" -lhmsbeagle -pthread -o "$name"
  "./$name" --self-test
done
c++ -std=c++20 -O1 -DNDEBUG -fsanitize=address,undefined -fno-omit-frame-pointer \
  -I"$P/include" -I"$P/src/search" -I"$P/src/sequence" "$P/benchmarks/streamed_spr/lg_survivors.cpp" \
  "$U/libaioi_core.a" -L"$U/lib" -Wl,-rpath,"$U/lib" -lhmsbeagle -pthread -o lg-san
./lg-san --self-test
./lg_survivors "$X/large-x1-a-aa" 174000 audit
./lg_survivors "$X/resume-large-x1-a-aa" 150000 audit 199683029
./lg_survivors "$X/large-x1-a-aa" 150000 audit 399363858
./spr_interval "$X/large-x1-b-dna" "$STATE" ml audit 0 2
./spr_interval "$X/large-x1-b-dna" "$STATE" ml audit 399205778 1
```

Repeat Release configure, build and unfiltered CTest with
`-DPython3_EXECUTABLE="$PY"` and the ON/OFF, OFF/ON and ON/ON pairs
of AIOI_ENABLE_REFERENCE_TESTS and AIOI_BUILD_BENCHMARKS respectively.

## Prior timing and limits

No new timing comparison ran. The [24 December Mac CLI pairs](lg-survivors-20261224.md#release-cli)
used these exact production digests on a shared arm64 host with eight
threads, fixed parameters and 174,000 positions. After one BA warm-up
per case the order was AB, BA, AB. A is the interval baseline and B is
this patch. Recomputing medians of the within-pair wall ratios gives
−21.6117% for positive lengths and −21.6066% for four isolated zeros.

| Start | Wall seconds A / B, pair 1 | Pair 2 | Pair 3 |
|---|---:|---:|---:|
| Positive | 19.093952333 / 16.345497875 | 17.132247875 / 12.358564750 | 16.737031959 / 13.119872417 |
| Four zeros | 22.911188125 / 20.639502917 | 26.880162333 / 21.072261875 | 28.270556792 / 17.947618125 |

The prior trees and traces matched byte for byte with zero RF difference.
The single DNA control took 6.334428417 / 6.619494666 s and the ineligible
149,999-position LG control 32.742121834 / 34.965050833 s. These partial
searches reached the evaluation cap. Neither full-scan speed nor ML
convergence follows. Deadline-limited runs may cover different prefixes.
No ThreadSanitizer or Linux run here. Linux validation, integrated checks,
the standing five-method comparison and implementation status remain
with the parent.
