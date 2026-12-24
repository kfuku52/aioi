# Guarded SPR interval adoption

24 December 2026 JST · aioi 0.1.61-dev · M4/M6 · AIOI_SPEC v0.3.0
· RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**The exact patch passed local verification.** No lost rank, tie,
protected position or evaluation was observed. All Release suites and
the three designated sanitizer tests passed.

## Identity and scope

The supplied copy is c09ec442. All six original hashes matched the
[matrix receipt](matrix-checks-20261224.json) and the
[SPR cursor receipt](clade-screen-production-20261223.json).
The [130-file production digest](ordinary-root-dispatch-20261223.md#build-and-provenance)
matched a75a1723. Applying the [trial patch](../../benchmarks/streamed_spr/spr_interval.patch)
with zero fuzz gave 42 hunks, 424 additions and 37 deletions. Reconstructing
the files at the recorded hunk offsets and separately applying the patch
in scratch both matched all six files byte for byte. Reversing the
scratch patch restored the originals.

| SHA-256 input | Digest |
|---|---|
| Production before | `f0c006d80e8570c8f1fa806e5b69ddd4536f979edeb6baee879b89f9f08b02ac` |
| Production after | `5857c7e3aedcfaf78a767a9dd69a9848bca7b38841c7484010c1fce003afaa3c` |
| Unchanged patch | `55d9fc70fed88c4f30e4b689036b527c9035598dd919305505ec40f94e8e20ab` |

For the [historical trial](spr-interval-20261224.md#reproduction), apply
`patch -p1 -F0 < benchmarks/streamed_spr/spr_interval.patch` once on its
12df4859 base. The adopted source already includes it. The driver and
trial files remain unchanged.

## Review

* Admission retains the [boundary](clade-linux-20261224.md#implementation-decision-and-limits)
  and [matrix](high-rate-clade-20261224.md) checks. Intervals require
  unrestricted positive DNA R4, maximum rate above 100, eight requested
  workers, 8,192–10,000 tips and at least 150,000 funded positions in
  this panel. Explicit memory or CPU limits exclude it. Ordinary rates,
  protein, codon, zero edges and short tails retain their paths. The
  [saved high rate](matrix-linux-20261224.md#linux-optimizer-trace) stays fitted.
* In ordered postorder the cut subtree is contiguous. The jump stops at
  its start, the sister, grandparent, both sets of children and the root.
  The grandparent's children include the suppressed parent. Legal adjacent
  placements still enter the exact added-clade set in order. Deferred
  moves expire views and preserve the last materialized rollback frontier.
  Lookahead is uncharged. The real cursor charges the first proposal plus
  at most 1,023 extra moves, stopping at a hit, fit or panel end.
* A complete eligible subtree is disjoint from the cut. An ancestor of a
  forbidden neighbor would contain the cut or be the excluded sister or
  adjacent edge. Splitting protects original fitted and NNI-adjusted
  exploration ordinals. The conditioned **summed** D/L bound retains copy
  and ascertainment corrections, complete detection, positive D and L,
  T = η = 0 and the uniform origin. It covers up to 1,023 edges. Each
  scan rebuilds it from the active generation.
* The three real heaps fill before ranked rejection. Their weakest scores
  can only rise. The reconciliation ceiling must clear the strict 10⁻⁶
  band below its cutoff. Sequence must clear both its cutoff and the
  joint threshold after subtracting prior and bound, with 10⁻⁵ margin
  and rounded comparisons. The lower incumbent protects ordinary rechecks.
  Sorted hits restore ordinal order for the existing stable tie breakers.
  The objective, CLI, fitted branches, evaluation rules and formats are unchanged.
* All reversal allowances are nonnegative. Their sum covers any source
  path. Add the largest split, 10⁻¹⁰, both fused allowances and the existing
  summation padding. Error at least 0.5, failed fused projection or any
  uncertain site opens the cut before pruning. A nonfinite hit discards
  speculation and resumes at the canonical move. Only one rate contributes
  a downward-rounded reduction per pattern. Both sister contexts must
  survive suppression. A group requires a common state and takes the
  weakest level. The maximum 8,192 × 65,535 fits uint32. The later block
  pass uses the original score summation order for survivors.
* Each of two byte tables is limited to 64 MiB by the node-pattern product
  (58.59 MiB combined here). Cut storage, worker scratch and the existing
  optional 8 GiB projection cache are additional. Workers prepare separate
  site slices before scoring separate cuts. Allocation or worker startup
  failure during speculative fetch can revert to ordinary scoring.

## Equivalence checks

The unchanged [audit driver](../../benchmarks/streamed_spr/spr_interval.cpp)
checked 10,000 labelled X1 B tips, 1,000 species and 1,536 DNA patterns.
D = 1.8469665432908, L = 1.168193297651436, T = η = 0. Rate
5197.900692518969 has weight 0.0000882292805626613. Both windows started
fresh with 1,024 exact seeds. Every midpoint and reconciliation was scored
on the unfiltered stream. All rejected positions cleared the incumbent
and all three rank margins. Retained midpoint bits, reconciliation and
correction bits, 8/4/4 heaps, deduplicated union, flagged trace and charge
counts matched. The best joint was −6648076.6960514681 in both.

| SPR offset | Positions | Drops | Before blocks | In groups | Protected | Full samples | Rank SHA-256 prefix |
|---:|---:|---:|---:|---:|---:|---:|---|
| 0 | 641,024 | 638,669 | 563,118 | 410,196 | 6 | 156 | `9852e961838560ba` |
| 399,205,778 | 321,024 | 244,930 | 0 | 0 | 3 | 58 | `8328f699f2116d02` |

Zero violations in 962,048 scored positions. The largest group dropped
together had 27 edges. Maximum absolute full sequence differences were
2.4214386940002441e−8 and 1.862645149230957e−8. Neither window had a
contender needing recheck. The final window reached the last legal move
and showed no early rejection. Process elapsed times were 99.410583 and
60.473286 s with peak RSS 9,078,013,952 and 3,870,588,928 bytes. Checks
overlapped other work. These are validation costs only.

Additional scratch checks linked the same core.

* With seed 197, use 1 + mt19937 output modulo 1,024 per chunk, clamped
  at the end. Expand every lookahead range against `next_deferred()`,
  and separately replay one step plus a skip. All **399,526,802**
  endpoints matched in 779,345 chunks. All 19,996 legal adjacent moves
  were singletons. The two real cursors charged exactly 799,053,604,
  lookahead zero. All 192 sampled materialized trees and exhaustion
  matched. This was a complete cursor check, with scoring limited above.
* Enumerate every ordered binary shape on 3–8 leaves, shuffle node IDs
  with mt19937 seed 197 and force hash collisions on the skip cursor.
  From each mixed ordinary, deferred and single-skip prefix, compare
  every nonempty contiguous skip and its next move to ordinary traversal.
  The 624 shapes had 49,904 positions including 6,912 adjacent moves.
  All 2,181,752 skips matched, including 1,544,101 spans mixing multiple
  adjacent moves with other moves. The skips charged 66,802,512 moves
  in total. All 147,840 protected offset checks passed.
* On the 8,192-tip high-rate boundary fixture, set finite run floors to
  each run's minimum exact midpoint, then one representable step higher.
  Both Release and ASan/UBSan preserved 150,000/150,000 scores bitwise
  each time. Setting those floors to zero dropped all 149,794 finite-floor
  moves, 149,491 in groups. The production test separately checks three
  generations of 18,323 placements with fitted lengths, six protections,
  nonzero prior and a binding reconciliation tie against stable sorts.
  A scratch copy printing the interval counters in `clade_replay(x,true)`
  confirmed 74 hits in each 17,299-position post-seed panel. Early
  rejections numbered 16,062 / 15,933 / 16,062, including 14,888 /
  14,834 / 14,888 in groups. The largest group had 15 edges.
* Seven-worker ordinary and eight-worker screened searches matched
  scores, tree, trace and counts across 469,999 positions (320,000 plus
  149,999), with 460,514 drops. A synthetic wall stop after the first
  dropped run matched the 11-position ordinary prefix with seven drops
  on the screened path. Direct checks rejected missing certification,
  upward rounding, CPU and memory plans and 4,097 patterns on 16,383
  nodes. The same certified single move dropped with default settings.
  Production tests exercise unsafe full, half and fused edges and a
  nonfinite final site.

## Reproduction and checks

Shared macOS 27.0.1 arm64, AppleClang 21.0.0.21000334, C++20,
CMake 3.31.8, CPU BEAGLE 615c85312953c7febffc0d79b213d060e5302412.
Use P for the adopted source, S for private temporary storage, BG for
the pinned dependency and PY for Python 3.12.16 with the supplied
development modules on PYTHONPATH. Run in S with TMPDIR and
CLANG_MODULE_CACHE_PATH below S and PYTHONDONTWRITEBYTECODE=1.

```sh
R="$S/release"
U="$S/san"
cmake -S "$P" -B "$R" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build "$R" --parallel 4
ctest --test-dir "$R" -j4 --output-on-failure
cmake --install "$R"
cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.61-dev \
  -P "$P/tests/integration/version_contract.cmake"
cmake -S "$P" -B "$R" -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
cmake --build "$R" --parallel 4
ctest --test-dir "$R" -j4 --output-on-failure
cmake -S "$P" -B "$U" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DAIOI_ENABLE_SANITIZERS=ON
cmake --build "$U" --parallel 4 --target aioi_spr_boundary_tests \
  aioi_sequence_candidate_tests aioi_parallel_spr_reconciliation_tests
ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 \
  ctest --test-dir "$U" -j3 --output-on-failure \
  -R '^(spr_boundary|sequence_candidate_correctness|parallel_spr_reconciliation)$'
```

Repeat the two Release configure, build and test steps with
`-DAIOI_BUILD_BENCHMARKS=ON` to include the extra correctness tests.
For X and STATE follow the [verified input recipe](spr-interval-20261224.md#reproduction).
Both SHA-256 values matched. Extract only the three regular X1 B DNA
inputs alignment.fa, species.nwk and mapping.tsv using the tar data
filter. Read previous.state in place.

```sh
for name in spr_interval high_rate clade_hierarchy
do
  c++ -std=c++20 -DNDEBUG -O3 -I"$P/include" -I"$P/src/search" -I"$P/src/sequence" \
    -I"$P/tests/unit" -I"$P/benchmarks/streamed_spr" \
    "$P/benchmarks/streamed_spr/$name.cpp" "$R/libaioi_core.a" \
    -L"$R/lib" -Wl,-rpath,"$R/lib" -lhmsbeagle -pthread -o "$S/$name"
  "$S/$name" --self-test
done
"$S/spr_interval" "$X" "$STATE" ml audit 0 2
"$S/spr_interval" "$X" "$STATE" ml audit 399205778 1
```

| CTest configuration | Passed | Elapsed s |
|---|---:|---:|
| Native Release | 86/86 | 137.86 |
| With references | 106/106 | 110.37 |
| Native with development targets | 91/91 | 73.71 |
| Development targets and references | 116/116 | 81.64 |
| Release ASan + UBSan, selected above | 3/3 | 271.62 |

The sanitizer cases took 213.49 s for SPR boundary, 271.61 s for sequence
candidates and 18.32 s for parallel reconciliation, with no diagnostics.
All three Release self-tests passed. Interval and hierarchy also passed
under both sanitizers (link the instrumented core with `-O1`,
`-fsanitize=address,undefined -fno-omit-frame-pointer` and the same halt
settings). These covered 106 interval positions and 6,007 hierarchy
placements. The installed 0.1.61-dev version contract passed. CPU BEAGLE
4.1.0 was available. All 21 specification hashes and the manifest matched.

The two fresh builds each emitted 102 compiler warnings, matching the
prior count. The version and MSC contracts emitted CMP0054 developer
warnings. Python automatically skipped the Linux GNU time collector
subtest on macOS. An initial timing wrapper failed to read kern.clockrate
after configuration. Reconfiguration and timing with the shell clock
succeeded. The first standalone version check wrote its temporary
directory under the source root. It was moved to scratch and the check
passed again there. No generated files remain in the copy.

## Limits and handoff

These checks found no concrete adoption defect. The two scoring windows
use local ranks. Full-scan rank evolution, convergence, Linux behavior,
binding wall deadlines and peak memory across tree shapes remain open.
No ThreadSanitizer or standalone leak study ran. The parent integration
run owns Linux, the standing five-method comparison on the integrated
binary and implementation status. No speed comparison was run here.
