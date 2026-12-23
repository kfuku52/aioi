# Raw reconciliation parity at SPR ordinal 288144

December 23–24, 2026 JST · supplied snapshot `0dacff59`, 0.1.61-dev ·
M4/M6 diagnostic, RQ-08–10, RQ-12, RQ-17 · specification §§3.2–3.3,
8.3, 8.5, 12–13 and 15.3. The supplied copy has no Git metadata.

**On arm64 macOS the original strict verifier and the independent
[parity probe](../../benchmarks/streamed_spr/clade_parity.cpp) passed
all four arms over the same 319,000 legal moves.** The reported Linux
failure precedes any clade test. I found a cache-history-dependent
rounding difference inside that candidate with FP contraction off.
On this Mac the difference vanishes before the root. Linux root bits,
the Linux failure count and Linux scientific classification remain open.

## Where the histories diverge

Zero-based ordinal 288144 is `(pruned=27, target=8297)`. Joining those tips
disturbs a subtree of copies of species s0878. In the original source
node 8294 has mapped children `(tip, pair)`, node 8302 has `(pair, tip)`
and node 8307 has `(tip, pair)`. Each pair contains two tips from that
same species. The graft changes 8294. It leaves both 8302 and 8307 intact.

* [UndatedDtl](../../src/reconciliation/undated.cpp) interns mapped
  children by **sorted** shape token in both `prepare_inside` and
  `update_inside_plan`. At η = 0 the compact F cache uses this shape and
  zero η bits. A hit can serve either orientation. Actual joins use the
  tree's **ordered** children. For the duplication term in
  `join_ancestors`, rounding `(2 * pd * u) * v` can differ from rounding
  `(2 * pd * v) * u`. The two shapes are mathematically equivalent.
* A scratch observer inspected the compact entries before this move
  using the unmodified reconciliation translation unit with compiler
  access checks disabled for the observer only. The owner was retaining
  large clades after cache turnover. Its three-copy row came from
  ordinal 287979 (target 8126). Lane 3 had different cache admission and
  renewed the row at 288143 (target 8295), when 8294 was already disrupted.
  Starting both backends cold at 280274 did **not** reproduce this pair
  of cache histories. The delivered probe needs no private cache access.
* The x86 GNU build requests `-ffp-contract=off` in
  [CMake](../../CMakeLists.txt) via [Beagle.cmake](../../cmake/Beagle.cmake).
  With this option applied to the Mac reconciliation translation unit,
  the owner's compact row matched tip first and the lane's matched pair
  first, component by component. Independent dense joins of 8307 and
  8302 differed in 12 states by up to 3 ULP. Joining each to 8293
  produced log scales −112.47144749252097 and −112.47144749252095 at
  8292, a difference of 1.4210854715202004e−14 (1 ULP). The scales
  coincided again at 8291. With default Apple contraction the paired
  rows already matched. These are within-build comparisons.

The portable `ORDER` test forces each orientation at both surviving
copies, separately, with inside-cache admission disabled. This preserves
the mapped unordered tree. On Linux, `split_explains=yes` means these
two recomputations reproduce the owner and BASE root values bit for bit.
`no_split` means the two live roots agree. A `no` with distinct roots
would leave additional work to isolate their origin. The evidence here
supports a rounding mechanism and gives no indication of corrupt depth
indices, wrong species or a stale move. It cannot establish the Linux
cause without the Linux rerun.

## Matched Mac results

The full oracle scored 319,000 of 399,513,858 legal positions over 16
cuts on `large-x1-a-aa` (10,000 tips, 1,000 species, 768 sites and
patterns). This is a fixed-source prefix. The driver uses LG+R4,
D = 2.20077, T = 0, L = 1.564, η = 0, detection 1, uniform origin and
at-least-one ascertainment. It retains inherited branch lengths. No fitting
or tree commit occurs. The DNA option inherits GTR+R4, D = 1.84687,
T = 0 and L = 1.1681.

| Arm | Positions | R compared | Group drops | Sequence drops after R | Both scored | Strict raw differences |
|---|---:|---:|---:|---:|---:|---:|
| BASE | 319,000 | 319,000 | 0 | 0 | 319,000 | 0 |
| GROUP | 319,000 | 14,355 | 304,645 | 0 | 14,355 | 0 |
| FILTER | 319,000 | 319,000 | 0 | 314,810 | 4,190 | 0 |
| HYBRID | 319,000 | 14,355 | 304,645 | 10,165 | 4,190 | 0 |

All 666,710 live raw R/correction comparisons had zero absolute and ULP
difference. Both clade arms audited 8,808 groups covering 310,176 positions
each, zero abstentions. Minimum R and S slack were 5.69816620554775e−8
and 103.44212058186531. No upper violation or false drop occurred.
All 8/4/4 heaps, stable tie order, 13 distinct retained entries, 46
insertion-band events, one exploratory entry and the ordered trace agreed.
No recheck, improvement or winner change occurred. The incumbent won
at −4378039.9670601431. Ranking and trace digests in that order were

```text
4129021b7c3776f292bb883ea8d71a298059d496d7c3e3d630930e510a1163ec
71271b4ea4ec80381d3d5321002e4d96babdb75043c45e668218704cc9e4bd56
```

At 288144 the owner, BASE lane 3, FILTER lane 6, cold, uncached compact,
ordinary optimized dense and production boundary evaluations gave
R = −25262.948579508626 (`c0d8abbcb586d3cd`), correction =
0.57480936585508624 (`3fe264d69c7906eb`). S = −4355414.7350471299.
The joint score trailed the incumbent by 2637.7165664955974. One R ULP
here is 3.637978807091713e−12. The move had no flags. FILTER skipped S,
and GROUP and HYBRID skipped the whole clade.
The R ceiling of clade 8291 exceeded the largest R observed for this
move by 85.063657547423645. Keep the screening thresholds unchanged.

### Replaying the caches

The [joint driver](../../benchmarks/streamed_spr/clade_joint.cpp) is
included with its entry point renamed. The probe calls its oracle
`execute`, `Team`, `Bounds::screen`, `selected`, `Readout`, `Ranking`,
`compare_position`, `verify_prefixes` and `compare`. A separate panel
loop observes failures after live ranking. The oracle walks `next()`
on the owner after scoring the source. Each arm starts fresh. BASE and
GROUP overlap four R clones with four S lanes. FILTER and HYBRID use
eight R clones then up to eight S lanes. The owner gets 64 MiB, each
clone 64 MiB divided by lane count, all with 4,096 entries maximum.
Clones persist through panels of 4,096, 160,000 and 154,904. Each
panel gets fresh cursor copies. Offsets start a new window.

The watched BASE lane's half-open ranges are [3072,4096),
[124096,164096) and [280274,319000). At the watch the probe also replays
the owner and this lane separately through 288143, applying the move
to a fresh source copy and scoring via `evaluate(Tree)` in place of the
view. Both reproduced their live results on the default Mac build.

| History before 288144 | Entries | Bytes | LRU evictions | Joins at 288144 |
|---|---:|---:|---:|---:|
| Owner | 2,703 | 67,076,345 | 3,162,075 | 23 |
| BASE lane 3 | 866 | 16,765,434 | 622,968 | 20 |

The probe separately drove the actual
[SprBoundary](../../src/search/spr_boundary.hpp) on this eligible source.
Its four contiguous ranges of 79,750 are different histories. All 319,000
R scores and corrections matched. [Production](../../src/search/nni.cpp)
can use these clones and rechecks possible winners on the owner. That
recheck alone does not guarantee bitwise component ties elsewhere.
This test covers the boundary's R stream, without a search or fitting.

## Reading the diagnostic

* Each `RAW` line counts actual comparisons. Exact endpoint IDs are
  checked through generation, lane evaluation and ordered readout.
  Every raw R or correction difference is a **strict failure**. The
  first ten per arm plus the watch are printed in stream order.
  The digest on failure covers every differing ordinal, both endpoints
  and the four binary64 words in oracle/arm order for R then correction.
  Deltas are relative to the oracle unless a local comparison is shown.
  ULP distances use monotone binary64 keys.
* For each difference and the scored watch, check the complete ordered
  candidate including branch bits against `apply_spr` on the source.
  The live-arm comparison reconstructs the lane's seek and skip history.
  Independently evaluate a fresh default backend, a compact backend
  with zero cache budget and the optimized dense `reuse_inside=false`
  path with zero budget. The latter otherwise still uses a string cache.
* For this diagnostic I chose a conservative scientific classification.
  Only unflagged, unretained drift can pass. Require finite R, at most
  one ULP and less than 1e−10 absolute difference between the two live
  values and between each and every control. Correction must agree
  bitwise. No oracle value repairs an arm. Even a tiny change to a
  traced score fails. Every computed S, every retained score, ordered
  prefix, tie, exploration, winner and trace must match exactly.
* All original raw and rechecked R, S and joint upper comparisons use
  `exact <= upper` with no tolerance. Recheck alternate higher R values
  against their corresponding clade ceiling. With identical S, monotone
  addition preserves the joint inequality. Every drop must pass the
  original strict gates against the unfiltered oracle, including the
  actual floor for a sequence drop. With R drift both sets of gates and
  floors must pass. No tolerance applies to false drops.
* Require exit zero and `scientific=PASS` in the final `SUMMARY`.
  `strict=FAIL` remains a failed equality test even on exit zero.
  `raw_failures` totals the four arms. The extra boundary count is
  separate. Failed guards can stop immediately with nonzero status.

## Reproduction and next run

In a fresh scratch directory, put the disposable project copy in
`src/` so `src/CMakeLists.txt` is the project's file. Set `BEAGLE` to
the local pinned CPU source
`615c85312953c7febffc0d79b213d060e5302412` and `DATA` to the supplied
fixture root. The original and parity probes can be built independently.
No patch is needed. This wrapper lives outside the project copy.

```sh
set -eu
cat > CMakeLists.txt <<'CMAKE'
cmake_minimum_required(VERSION 3.22)
project(parity LANGUAGES CXX)
enable_testing()
add_subdirectory(src)
add_executable(probe src/benchmarks/streamed_spr/clade_parity.cpp)
target_link_libraries(probe PRIVATE aioi_core)
target_compile_options(probe PRIVATE -Wall -Wextra -Wpedantic -Wshadow -Wconversion)
set_target_properties(probe PROPERTIES CXX_EXTENSIONS OFF)
add_executable(original src/benchmarks/streamed_spr/clade_joint.cpp)
target_link_libraries(original PRIVATE aioi_core)
if(PARITY_UNFUSED)
  set_property(SOURCE src/src/reconciliation/undated.cpp TARGET_DIRECTORY aioi_core
               APPEND PROPERTY COMPILE_OPTIONS -ffp-contract=off)
endif()
CMAKE
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build build --target probe original -j3
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
build/probe --self-test
build/probe "$DATA/large-x1-a-aa" aa 0 319000 verify 8
build/original "$DATA/large-x1-a-aa" aa 0 319000 verify 8
```

CLI `probe DIR dna|aa OFFSET COUNT verify 8`. Run the fail-fast original
separately if using a shell that stops on error. Use the same four files
on Linux, checked here by SHA-256.

```text
9ef41aa2b9d5fa03630139c4f4d1db41b9bc286ac55639e72efd4ec1ecf238fa  start.nwk
1b552933a276afcab5d5a549b9376fdd7b7dc0afa2b9c383dff8d7b0fb2c73e1  mapping.tsv
683c599acc1b1ecb5574f047375bbdec0ea1a98c58b7f1353468a3a873899eba  alignment.fa
85f0bd5c320747926865fa51be0e323b66ef0a035ef7e8575b05142c23faecd5  species.nwk
```

AppleClang 21.0.0.21000334, CMake 3.31.8, Release `-O3 -DNDEBUG`,
three build jobs. The original full audit and two parity scans agreed.
Allow substantial memory. The original process reported a peak of
14,759 MiB. This audit includes extra recomputation and makes no speed
claim. The probe built cleanly with `-Wall -Wextra -Wpedantic -Wshadow
-Wconversion`. Existing core warnings were present.

Generated 64-tip DNA and AA neighborhoods covered 14,620 positions each,
with actual drops, rechecks, exploration and winner 188. Both programs
passed. Detached test copies of an unflagged row exercised strict
failure at one ULP, scientific rejection at two ULP and rejection of
one ULP of correction drift. `floored-OG0000042-dna dna 238000 12289
verify 8` passed all four arms, winner 241842. Invalid mode, worker
count, negative offset, zero count and a window past the end exited
nonzero. Seven targeted native CTests passed (34.85 s).

```sh
cmake --build build --target aioi_sequence_candidate_tests \
  aioi_parallel_spr_reconciliation_tests aioi_spr_boundary_tests \
  aioi_spr_dtl_neighborhood_tests aioi_spr_stream_tests \
  aioi_spr_compatibility_tests aioi_candidate_selection_tests -j3
ctest --test-dir build --output-on-failure \
  -R '^(sequence_candidate_correctness|parallel_spr_reconciliation|spr_boundary|spr_dtl_neighborhood|spr_stream_correctness|spr_public_compatibility|candidate_selection_correctness)$'
```

For the FP control use the same wrapper with a separate build directory.

```sh
cmake -S . -B ordered -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DPARITY_UNFUSED=ON
cmake --build ordered --target probe -j3
ordered/probe --self-test
ordered/probe "$DATA/large-x1-a-aa" aa 0 319000 verify 8
```

At the watched move this Mac build produced −25262.948579508622
(`c0d8abbcb586d3cc`), one ULP above the default build. Both materialized
histories and both forced orders matched that build's root. All four arms
passed over 319,000 positions, with unchanged drop counts, zero strict
failures, zero false drops and zero upper violations. Minimum R slack
was 5.6978024076670408e−8. The production boundary matched 319,000/319,000.
The FP control isolates contraction in one file and leaves the Mac
compiler, ABI and math library in place. Compare ranking and trace
digests within the build. This control produced

```text
4cadb238e5ba20863f9d31714fb061945c66b9207870a3a70a61c68c60d780cd
123024f163a0c71f3f8617178e5a355156bcf338fa9006c7eb2c7c5e321965a9
```

### Linux handoff and possible repair

Rerun the default build on the reported GNU 13.2 x86-64 host. Save the
exit status, `EVENT`, `ORDER`, `HISTORY`, `RAW`, `WATCH` and `SUMMARY`
lines along with the rankings. In particular compare each full-tree
replay to its own view and look for the forced-order split. If those
checks explain the difference, a candidate fix for strict reproducibility
is to key numerical F reuse by **recursively ordered** mapped children
in both incremental and full plan construction. Keep unordered topology
deduplication independent. A single orientation bit at the parent can
still alias reversed descendants. Audit the legacy string cache too.
This may reduce cache hits. Retest the original strict verifier, both
budget histories, the production boundary, representative timings and
the integrated search before adoption. If materialized scoring disagrees,
first inspect the frontier and dependencies at the failing revision.

No production or existing benchmark checks changed. No Linux execution,
integrated search, standing five-method comparison, full CTest suite,
sanitizer run or reference suite is claimed here. The parent experiment
owns integration, common status and the production decision.
