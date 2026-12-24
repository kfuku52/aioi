# Guarded SPR intervals on X1 B

24 December 2026 JST · experimental patch for 12df4859 · production a75a1723
· aioi 0.1.61-dev · M4/M6 · RQ-04, 05, 08–12, 16–18, 20

**Recommended for a Linux trial.** On the saved fit, median paired
CLI wall time fell by **31.99%** over 3.2 million SPR placements and
**9.76%** over 660,003. The 1,601,024-position ranked replay saved
23.34%. Results matched throughout. The branch-enabled comparison
showed no search wall improvement and two deep windows had no early
rejection. Keep production unchanged pending the integration trial.

## Mechanism and scope

In a preliminary instrumented fixed search on the saved fit, all 320,000
positions reached the first block. Including ancestors, panel one still
visited 58,465 edges at block 16 and 8,414 at block 96. Panel four took
1.35392 s inside the filter, including 0.41555 s in source scale preparation
and 0.91837 s in the scoring pass's placement work. This diagnostic used
a scratch translation unit with wall timers around worker dispatches,
the high_rate joint driver at 1,280,000 and overlapping tests. The probe
used a separately compiled scorer without the CMake Apple transition
definition. These costs motivated screening before building the
downward traversal. The diagnostic is excluded from the paired measurements.

* [The patch](../../benchmarks/streamed_spr/spr_interval.patch) uses the
  [production admission checks](high-rate-clade-20261224.md) and narrows
  this path to guarded positive DNA above rate 100, at least 150,000
  positions in this panel and at most 8,192 patterns. Two byte tables
  together must fit 128 MiB. The native projection budget stays unchanged.
  LG, isolated zeros, ordinary rates, short tails, CPU limits and explicit
  memory plans retain their previous paths. No state crosses scans or refits.
* The private lookahead jumps over consecutive legal targets in source
  postorder. Breaks cover the cut subtree, parent, sister, root and all
  adjacent NNI exceptions, including the grandparent. Exceptions still
  use the exact added-clade set. The same jumps advance the real cursor
  through rejected runs in chunks of at most 1,024. Only that cursor
  charges generation, evaluations and progress.
* Each complete disjoint eligible subtree has the same suppression
  context throughout. Any forbidden neighbor inside would force the root
  itself to be adjacent to the cut or to contain it. Use the conditioned summed reconciliation envelope up to 1,023
  edges. Split around fitted and exploratory ordinals. Seed the real
  heaps first. If the ranked sequence cutoff is binding a tighter R bound
  cannot help. Otherwise descend to the small groups and refine open
  floors. The existing incumbent, prior, all three cutoffs and strict
  recheck margins still govern rejection.
* For each pattern choose one rate by largest weighted source root mass.
  This choice only affects tightness. Apply the existing
  [two-sister conditional test](conditional-spr-bounds-20261220.md) to
  this rate alone. Its minimum over outside states bounds the midpoint
  mass on one state for any nonnegative outside message. For a whole
  clade require the same state at its stem and both child groups and take
  the smallest downward-rounded level. A disagreement contributes zero.
  Reject changed sister contexts, including any fused edge in that chain.
* Let W be the native residual likelihood times the stem peak summed
  across classes. Subtract no more than the chosen class’s
  certified mass times the residual class weight times the gap between
  peak and stem value at that state. Apply the native downward-rounded
  log reductions. Reductions never overlap across classes or groups.
  A partial nonnegative sum suffices. Charge all source reversal slacks,
  the largest split slack, an extra 1e−10 and both fused slacks before
  applying the usual summation and comparison padding.
* The actual full, half and fused matrix tests, path slack below 0.5
  and **every** site scale test precede any drop. Uncertainty opens
  the cut. Only unresolved targets and their ancestors enter the native
  block scorer. Return finite hits in original ordinal order. A nonfinite
  hit discards the speculative panel and restores ordinary scoring.
  The numerical assumptions are those of the native guards. The checks
  below provide empirical evidence under binary64.

## Matched measurements

A is the supplied Release and B is the patched Release. CLI SHA-256
prefixes are `96c0c6674ddc02e4` and `5db9ce55ece1dcf5`. Compiler flags
matched. Each series in the table excluded a BA warm-up and ran AB, BA, AB
serially, in fresh processes after tests. The host was shared and
unbound. Entries show A / B seconds. Change is the median paired B/A
minus one. CPU columns give arm medians.

ML uses line two of the saved round entry, all 1,536 DNA sites,
10,000 labelled tips and 1,000 species. R4 reaches 5197.900692518969
at weight 0.0000882292805626613. D/L are 1.8469665432908 and
1.168193297651436. Mix uses the same saved tree and R4 with the
positive control's other GTR parameters and D/L 1.84687 and 1.1681.
This keeps the saved lengths in both arms. The Linux mix in the
[prior study](matrix-linux-20261224.md) used a different fitted tree.
All comparisons use complete detection and T = η = 0.

The fixed DTLX CLI used eight workers, fixed branches and root, no
batching or staging, one unrestricted round and a 2,400 s ceiling.
Process wall covers invocation through exit using Python perf_counter_ns.
CPU is the child user and system time difference. Exactly 680,000
charges include initialization, 19,996 NNIs and 660,003 SPR moves.
The long CLI uses the same ML command with 3,219,997 evaluations for ten full panels
and 3,200,000 SPR charges.

The replay measures the native generation, filter, survivor readout,
reconciliation and ranking loop after workspace construction. Both arms
link the patched core, calling the retained hierarchy or interval route
on 1,601,024 placements including seed. The base arm converts its dense
result to hits for the common readout. Replay wall and CPU come from
the driver's monotonic and process clocks. Timings for the table ran
12:10–12:19 JST. All 15 measured pairs favored B by wall time.

| Case | AB | BA | AB | CPU | Wall change |
|---|---:|---:|---:|---:|---:|
| CLI ML | 10.600032625 / 9.458122000 | 10.027474292 / 9.049046958 | 10.000145000 / 9.253499667 | 34.679539 / 34.738778 | -9.76% |
| CLI Mix | 9.878053042 / 9.557762167 | 10.676665000 / 9.204620042 | 11.284178375 / 10.071192250 | 34.789660 / 33.839969 | -10.75% |
| CLI long | 16.413292084 / 11.162642250 | 16.477541417 / 11.531878875 | 17.938372042 / 11.263628875 | 71.574817 / 50.573402 | -31.99% |
| Replay ML | 10.496064917 / 9.683361167 | 12.258343792 / 9.397798375 | 10.733677125 / 7.547332209 | 47.679022 / 41.700780 | -23.34% |
| Replay Mix | 9.572680166 / 7.516160125 | 10.322927208 / 8.345436250 | 10.231737542 / 8.486325375 | 48.767621 / 40.845359 | -19.16% |

Native timing sidecars supply inclusive generation, midpoint and search
times. Replay columns instead show panel generation **including floors**,
sequence filter and survivor readout. Values are arm medians in seconds.
Peak is the largest measured process RSS in MiB.

| Case | Generation | Midpoint or filter | Search or readout | Peak | Drops |
|---|---:|---:|---:|---:|---:|
| CLI ML | 0.006983 / 0.001147 | 5.431342 / 5.045256 | 7.321222 / 6.431803 | 11150.33 / 10953.36 | 642,654 / 658,301 |
| CLI Mix | 0.007894 / 0.001100 | 5.616527 / 5.497917 | 7.418835 / 6.774604 | 11155.80 / 10953.25 | 642,654 / 658,301 |
| CLI long | 0.027457 / 0.001615 | 10.367946 / 7.137093 | 13.898628 / 8.508747 | 11169.86 / 10958.17 | 3,115,930 / 3,193,797 |
| Replay ML | 0.103084 / 0.093632 | 10.497165 / 9.239594 | 0.133406 / 0.060245 | 11293.22 / 11137.02 | 1,589,028 / 1,596,860 |
| Replay Mix | 0.102327 / 0.093235 | 9.994283 / 8.196162 | 0.129612 / 0.056409 | 11294.22 / 11140.77 | 1,589,027 / 1,596,859 |

In replay, wide counts R intervals above 255 edges. Early counts all
rejections before the first exact block and grouped counts the subset
in complete clades of at least three edges. First and last three give
median filter seconds for panel one and panels three through five summed.
Rank hashes matched in every pair.

| Case | Wide | Early | Grouped | Largest group | First | Last three | Rank hash |
|---|---:|---:|---:|---:|---:|---:|---|
| Replay ML | 1,525 | 1,516,382 | 1,208,330 | 27 | 3.104847 / 3.807013 | 3.180171 / 1.796456 | 2d52e143f104b96c |
| Replay Mix | 1,443 | 1,508,322 | 1,193,576 | 27 | 2.366156 / 3.238057 | 3.102207 / 1.122942 | cd3f80c12a8557ed |

All fixed CLI runs stopped at max-evaluations with expected exit 6.
Model, Q, scores, search record, reconciliation state, gene tree,
quality table and ordered history matched within each case. Final
progress counts and stop reasons agreed. Only paths, timing, memory,
solver work and cache counters differed.
Each run carried the same 1,005 warnings about heuristic inference,
traceback, refinement, complete detection including 1,000 species and
unused species lengths. The fixed DNA prefixes retained tree
`e3ea829c3a4f4491` without an accept. SHA-256 values here are prefixes.

| Case | Joint | Sequence | Summed R | History |
|---|---:|---:|---:|---|
| ML | −6648076.696051468 | −6623093.918368693 | −24982.777682774744 | 4c49bc3cf3f5e90a |
| Mix | −6710307.602604658 | −6685324.8249223335 | −24982.77768232489 | da1652f8852be83b |

The saved-fit replay spent more time on panel one, including construction
of the source tables. Median filter time on panels three through five
fell from 3.180171 to 1.796456 s. Even with 1,525 R ranges wider than
255 edges, the largest clade rejected by one sequence test contained
27 edges. A broader range often needs smaller certificates.

### Branch fitting and LG controls

In a separate branch-enabled ML search, one AB pair took
28.226668917 / 27.865985250 s for the commands. Search wall was
27.073817917 / 27.272183875 s, CPU 74.522282 / 63.964242 s,
branch wall 15.197828750 / 14.938422166 s and SPR wall
10.245068375 / 10.382524250 s. This search uses 32/8/8 shortlist limits. The trial filtered 1,595,504
versus 1,587,864 of 1,601,024 charged SPR placements. Both returned
the same search digest `861776d35afa9281`, joint −6648076.6959917853,
214 branch updates, 1,857,824 evaluations and 1,621,021 proposals
including the uncharged stop. Its digest covers the search result,
without exposing the unfinished heaps. Search wall and SPR wall rose slightly
despite lower CPU. This single comparison cannot establish a speedup.

LG+R4 on resume-large-x1-a-aa used all 768 sites, four isolated zero
edges and the same 680,000 ceiling. This inactive control matched joint
−4221994.839689287, tree `431221180a879c0a`, history `2b1b00c36325be8d`,
one NNI accept, all solver counters and 640,538 drops in four calls.
The AB check overlapped tests. Wall was 59.913477875 / 43.669269916 s,
peak 7,262 / 15,183 MiB. The BA repeat after tests took
28.410773333 / 35.169694833 s, peak 15,192 / 12,197 MiB, still
reported A / B. Both differences reversed. Host variability limits
attribution even with identical work.

## Against the unfiltered stream

The [reproducer](../../benchmarks/streamed_spr/spr_interval.cpp) used a
fresh 1,024-placement seed per window and 320,000 positions per following
panel. Each audit reconstructed every legal endpoint with the ordinary
cursor, scored every midpoint and reconciliation, checked the strict
drop tests and compared surviving scores bitwise. The three ordered
8/4/4 heaps, deduplicated union and flagged trace matched the all-score
oracle in every row. Hashes are joint ranking transcript SHA-256 prefixes.

| Case and SPR offset | Checked | All drops | Before blocks | In whole groups | Full rechecks sampled | Rank hash |
|---|---:|---:|---:|---:|---:|---|
| ML 0 | 641,024 | 638,669 | 563,118 | 410,196 | 156 | 9852e961838560ba |
| Mix 0 | 321,024 | 319,280 | 239,245 | 135,497 | 78 | 3bc5be0e62484673 |
| ML 20,900,000 | 321,024 | 148,358 | 0 | 0 | 36 | 12b116bd21efc938 |
| ML 199,710,000 | 321,024 | 141,398 | 0 | 0 | 33 | 01e0bd932e3ae78f |

Zero violations in 1,604,096 positions and 1,247,705 drops. The largest
absolute midpoint difference in 303 additional full sequence evaluations
was 2.4214386940002441e−8. All 15 forced first, middle and final positions
and the actual exploratory position in the last window survived. No
ordinary contender required rechecking in these windows. The regression
test separately exercises three generations with fitted lengths, nonzero
prior, six protected positions and a binding R tie against successive
stable sorts. A failed fused matrix opens the cut. A nonfinite last site
forces fallback. The two deep windows had **no** pre-block rejection.
Their local seeds differ from the accumulated ranks of a full scan.

## Checks

| Check | Result | Seconds |
|---|---|---:|
| Baseline native Release | 86/86 | 56.72 |
| Applied patch native Release with benchmark targets | 91/91 | 95.85 |
| Same patched build with references enabled | 116/116 | 66.60 |
| Applied patch ASan + UBSan | 3/3 | 253.81 |

Sanitizers used a separate Release build with
`-DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DAIOI_ENABLE_SANITIZERS=ON`,
references off. Build targets aioi_spr_boundary_tests,
aioi_sequence_candidate_tests and aioi_parallel_spr_reconciliation_tests
with `--parallel 4`. Run `ctest -j3 --output-on-failure -R
'^(spr_boundary|sequence_candidate_correctness|parallel_spr_reconciliation)$'`
in that build with ASAN_OPTIONS and UBSAN_OPTIONS both set to halt_on_error=1.
The installed version contract passed. Interval, high_rate and clade_hierarchy
self-tests passed including 106 cursor positions and 6,007 hierarchy cases.
All 21 preserved bundle hashes matched. Some checks overlapped.

A preliminary build failed on private traversal invalidation and the first
driver build attempted a private model accessor. Routing through the
iterator implementation and passing the saved model explicitly fixed
both. Fresh builds had 102 compiler warnings each, also seen on the
baseline. CMake emitted existing CMP0054 warnings. The Python suite
reported one platform skip for Linux GNU time integration on macOS.

## Reproduction

Tests used shared macOS 27.0.1 arm64 with AppleClang 21.0.0.21000334, CMake
3.31.8, CPU BEAGLE 615c85312953c7febffc0d79b213d060e5302412 and
Python 3.12.16 for development only. The sandbox denied the CPU brand
query. Use private scratch S, the project P, the pinned BEAGLE source
BG and Python PY. Keep TMPDIR and CLANG_MODULE_CACHE_PATH under S.
Use the supplied development modules for the reference build and set
PYTHONDONTWRITEBYTECODE=1. A and B name build directories under S.

```sh
cp -R "$P" "$S/plain"
cp -R "$S/plain" "$S/patched"
(cd "$S/patched" && patch -p1 -F0 < "$P/benchmarks/streamed_spr/spr_interval.patch")
cmake -S "$S/plain" -B "$A" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake -S "$S/patched" -B "$B" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG" \
  -DAIOI_BUILD_BENCHMARKS=ON -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build "$A" --parallel 4
ctest --test-dir "$A" -j4 --output-on-failure
cmake --build "$B" --parallel 4
ctest --test-dir "$B" -j4 --output-on-failure
cmake --install "$B"
cmake -S "$S/patched" -B "$B" -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
cmake --build "$B" --parallel 4
ctest --test-dir "$B" -j4 --output-on-failure
cd "$S/patched"
c++ -std=c++20 -O3 -DNDEBUG -Iinclude -Isrc/search -Isrc/sequence \
  "$P/benchmarks/streamed_spr/spr_interval.cpp" "$B/libaioi_core.a" \
  -L"$B/lib" -Wl,-rpath,"$B/lib" -lhmsbeagle -o "$S/replay"
"$S/replay" --self-test
"$S/replay" "$X" "$STATE" ml audit 0 2
"$S/replay" "$X" "$STATE" mix audit 0 1
"$S/replay" "$X" "$STATE" ml audit 20900000 1
"$S/replay" "$X" "$STATE" ml audit 199710000 1
"$S/replay" "$X" "$STATE" "$CASE" "$ARM" 0 5
```

Use the approved inputs.tar.gz with SHA-256
`32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8`.
After verification, extract only files and directories with Python
tarfile's data filter under S. X is large-x1-b-dna. STATE is the supplied
previous.state with SHA-256
`edd4b2fe0ad1aadeff56171f62c9f5385e7e1b7fdcbdbdc67972ce78e634f56b`.
The supplied comparison.json matched 6b730589b997c63f and linux.json
hashed to d08d36db23b7f044. Keep all labels. CASE is ml or mix, ARM
is base or range. The replay uses the original normalized Q check
from [high_rate.cpp](../../benchmarks/streamed_spr/high_rate.cpp).

For the actual CLI use `examples["cli/one"]` from the
[matrix receipt](matrix-linux-20261224.json). Substitute the executable
and unique result directory. Populate ml-x1-b-dna from X with line two
of STATE as start.nwk. Write duplication, transfer and loss in dna-ml.json
using the receipt's D, T and L. For Mix retain this same tree and R4
and take only exchangeabilities, frequencies and the DTL file from
`linux.json` → cli_plan_examples → large-x1-b-dna. Use the corresponding
resume-large-x1-a-aa entry for LG and the
[control DTL files](clade-linux-20261224.md#reproduction-and-timing).

For the branch-enabled check, compile the receipt's
`examples["ranked_driver_source"]` in scratch for each core using the
same flags plus `-Ibenchmarks/streamed_spr`. From the fixture directory
run each driver with `ml-x1-b-dna dna 1601024`. This uses a synthetic
wall stop on the next proposal, with 500,000,000 evaluations available.
The search digest covers scores, budgets, model-independent tree fields,
lengths and trace. The installed version check used
`cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" -DAIOI_EXPECTED_VERSION=0.1.61-dev
-P "$S/patched/tests/integration/version_contract.cmake"`.

## Integration limits

The patch leaves production untouched. These are fixed-source windows
and deliberately bounded searches on one shared machine. They do not
establish speed across all 399,526,802 positions, convergence, Linux
behavior or benefit with a binding clock. Short searches may lose time
to table construction. The two source tables use about 58.59 MiB here.
No refit reuse experiment was combined with this patch. The parent
integration trial owns Linux, the standing five-method comparison on
the integrated binary and the implementation status update.
