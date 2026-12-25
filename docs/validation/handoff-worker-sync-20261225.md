# Synchronizing the positive-transfer η workers

25 December 2026 JST · aioi 0.1.62-dev · M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§6, 8, 12–13, 15–16 · RQ-04–06, RQ-09–12, RQ-16–18, RQ-20

**The focused Mac ThreadSanitizer checks passed with explicit C++20 synchronization.**
The same six-trial regression produced 694 data-race reports on the supplied
build and zero in four runs with the [patch](../../benchmarks/streamed_spr/handoff_worker_sync.patch).
All 70 ordered trials on four 10,000-tip trees matched, including cache
accounting. The 32 matched pairs showed no consistent slowdown. Median
paired changes were −0.69% for wall time and −0.43% for CPU time.

A is the supplied `1f448f68` snapshot with [transfer_handoff_eta](transfer-handoff-eta-20261225.md)
already applied. All 28 earlier hunks matched across eight files.
B changes only coordination in `TransferHandoff::Workspace::score` and
extends `dtlx_cache_failure`. Both arms already share work in parallel.
Earlier scalar comparisons and [Linux wall schedules](refine-linux-20261225.md)
are separate experiments.

## What the warnings mean

Apple libc++ dispatches barrier arrivals through an external function.
`nm -u` on the instrumented `undated.cpp` objects showed a reference to
`__arrive_barrier_algorithm_base` in A only. B showed TSan hooks for the
32-bit arrival increment and reset and 64-bit loads and stores.
The old phase publication alone cannot show the sanitizer how all
the other lanes synchronized with the completing lane.

For a control, eight threads each wrote a distinct integer, synchronized
once and checked all eight. All values matched. Three `std::barrier` runs
reported 5, 4 and 4 races (exit 134). Three `std::latch` runs passed cleanly.

The first A run stalled after 143 race reports and 10,923 symbolizer
warnings. A stack sample located a blocked write in the TSan `atos`
reporter. I closed that process (exit 143) after a full rerun of the
same binary with offline symbolization.
The rerun passed the numerical assertions and exited 134. Of the 694
decoded reports, 693 involved `join_into` or `add_term_views`, including
reads after writes in `evaluate`. One involved the worker exception slot
and barrier completion. B passed three times with default reporting and
once with the same offline setting as A. No reports were suppressed.

A scratch audit checked each active level before worker launch. It found
no duplicate destinations, reads of current destinations, wrong producers,
dependencies on unfinished rows or premature slot reuse. It covered
**62 parallel trials, 5,322 levels, 4,089,610 dependency reads and
1,190,618 slot reuses**. All four outputs matched the ordinary replay.
This supports a gap in the sanitizer's visibility of the barrier.
I found no separate race in the tested schedules.

## Ordering and failure handling

* Seven helpers and the caller keep private solvers. At every nonempty
  level the eight acquire-release increments of `arrived` form a
  happens-before chain.
  The last lane has acquired every row write. It resets the four-row
  work cursor and arrival count, then publishes the new generation with
  release ordering and wakes the team. Other lanes acquire that generation
  before reading results or recycling storage. The cursor can stay relaxed.
* A failed or unlaunched lane never arrives. No last arrival can therefore
  overwrite the terminal generation stored on cancellation. Current waiters
  wake and late arrivals see the same terminal value. Nobody has to arrive
  again. Generations start anew per trial, skip empty levels and are
  bounded by graph depth, far below the sentinel.
* Partial launch waits for all valid futures before rethrowing. After
  launch, lanes record exceptions in private slots. The caller collects
  every future before inspecting errors or publishing the shadow LRU.
  Allocation and system failures discard the workspace and retry the
  same charged value serially. Other errors propagate. There is no extra
  per-level allocation or sanitizer-specific path.

### Dispatch and the adoption note

In the CLI only `dtlx_handoff_eta` uses this team. The timed automatic DTLX ML
boundary must hand off a committed rooted tree with root profiling on,
conversion search off, no seed profile to install and global time left.
The CLI passes the requested thread count only for constant undated
scoring with default root limits. The team needs at least eight threads,
8,191–32,767 gene nodes and 512–2,047 species-tree nodes (4,096–16,384
tips and 257–1,024 species for binary trees). It requires positive transfer,
optimized inside reuse, tree elimination with a solver, hidden bound below
0.95, positive recipient exceptions, ready scalar reference policy,
round-to-nearest, default inside and root cache sizes, no active root
reuse and no CPU or memory cap. A wall limit alone is compatible.

The initial zero trial primes the physical plan. A fresh trial at `0 < η ≤ 1`
can enter with an active LRU, matching plan size and empty raw cache.
Warm positive keys and zero stay scalar. The plan is abandoned above
depth 256 or beyond the 896 MiB graph allowance. No trial is speculative.
The caller still polls the deadline before each charge and improvement check.
Work already in flight may finish past the wall limit.

A correction to [Worker safety](transfer-handoff-eta-adoption-20261225.md#worker-safety)
concerns the word “independently”. A complete positive gain over 1e−8
requires a separately charged `score_tree` check within 1e−7 that also
improves by over 1e−8. That call uses the current sequence and
reconciliation backends and may hit the same cache. The CLI constructs
fresh independent backends later for final verification. The replay
harness checks the gain using the current backends. The zero-loss X1-B
case also reproduced the documented infeasible result.

## Focused verification

The new regression maps 4,096 tips of a balanced tree repeatedly onto
256 of 257 species. It compares η = 0, 0.2, 0.55, a warm 0.2, a worker fault
at 0.37 and the following 0.73 against scalar evaluations. It resets the
reported width for each call and checks unconditional likelihood,
ascertainment, final likelihood, join work, cache bytes, entries, hits
and evictions. The original test still faults the first positive trial.

macOS 27.3.1 arm64 · AppleClang 21.0.0 · libc++ · CMake 3.31.8 Release
· C++20 · CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`

| Candidate check | Result |
| --- | --- |
| [Focused native Release group](transfer-handoff-eta-20261225.md#repeat-the-checks) | 30/30 in 110.81 s |
| ASan and UBSan Release | 2/2 in 338.66 s, `dtlx_cache_failure` and `inside_reuse_correctness` |
| TSan `dtlx_cache_failure` | 1/1 in 115.77 s, 1,131/1,131 recoveries plus fresh and warm worker faults |
| New six-trial check alone | 100/100 Release and 4/4 TSan, each identical to scalar on scores and LRU |
| TSan `profile_handoff_eta` | 3/3 runs, each with two charged trials at the cap and 17 in a completed profile |
| TSan injected failures | 11/11 cases passed through the real profile entry point |

The candidate emitted no sanitizer diagnostics. CTest skipped no tests.
Both inside-reuse runs passed 92,602 checks including deadline, budget,
memory and cache controls. TSan was confined to the focused cases.
All six CMake builds had the same 100 compiler warning messages, mainly conversions
and shadowing. All 21 specification manifest entries matched.

The separate [five development references](transfer-handoff-eta-20261225.md#repeat-the-checks)
returned CTest exit 8 with Python 3.12.16 and NumPy 2.3.5. Model transfer
and exact X1 through six leaves passed. FreeRate lacked `jsonschema` and
both MSC tests lacked SciPy. Those three stopped at import. DendroPy is
also absent. The full integration run needs those packages. The supplied
GCC 13 Linux TSan attempt could not initialize its allocator under scheduler
limits. Independent Linux race coverage, Linux comparisons, the full suite,
the five-method refresh and implementation status remain with integration.

## Fixed-work replay

The [replay harness](../../tests/unit/transfer_handoff_replay.cpp) scores
the archived starting tree, with 10,000 genes in 1,000 species, complete
detection, uniform origin and at-least-one ascertainment. DNA uses GTR+R4
at 1,536 sites and AA uses LG+R4 at 768. Both use the initial substitution
model and D/T/L from each case's 0.975 etahour receipt. Only the rates
come from the hour run. The profile starts at zero without a penalty or
hint and allows 99 evaluations. Both binaries require eight lanes.

Two blocks each started with one excluded warm-up per case and arm.
Each then ran four sequential pairs of fresh processes per case. Block 1
used AB, BA, AB, BA on Mosaic and the reverse on Skew. For confirmation,
block 2 reversed the initial arm for every case. All **32 measured pairs
and eight warm-up pairs** completed with zero failures, timeouts or
partial profiles. The Mac was shared and unpinned. These measurements ran
separately from all builds, other benchmarks and sanitizer jobs.

Wall and process CPU (user plus system) cover the profile call from setup
through teardown. Peak RSS covers the process through the charged check.
Each row gives the arm medians in seconds, median paired change
`100 × (B/A − 1)` and maximum process RSS in GiB over eight pairs.
Positive time changes mean slower.

| Case | Wall s A / B | Δ wall | CPU s A / B | Δ CPU | Peak GiB A / B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 2.552 / 2.514 | -1.15% | 16.215 / 15.999 | -1.12% | 3.289 / 3.307 |
| Skew AA | 2.471 / 2.445 | -0.55% | 15.790 / 15.772 | -0.37% | 5.911 / 5.932 |
| Skew DNA | 2.464 / 2.445 | -0.16% | 15.836 / 15.689 | -0.23% | 3.238 / 3.238 |
| Mosaic AA | 2.537 / 2.534 | -0.84% | 16.256 / 16.228 | +0.06% | 6.013 / 6.027 |

Block 1 gave median paired changes of −0.69% wall and −0.01% CPU.
Its wall change depended on order (−1.035% AB and +0.601% BA). Block 2
gave −0.98% wall and −0.69% CPU, with both orders lower on wall time.
Across all pairs B used less wall time in 22/32 and less CPU in 20/32.
The median paired peak RSS change was −0.09%. Maximum RSS rose from
6.013 to 6.027 GiB.

The single arrival counter can cause contention. Individual wall changes
ranged from −4.96% to +5.12% for identical work. Both extremes occurred
on Mosaic AA. The small median changes and order effects give no reliable
speedup estimate or prediction for Linux.

Every replay matched its case warm-up. Concatenating the four stdout
records in table order reproduced the original
[arm64 fingerprint](transfer-handoff-eta-20261225.md#replay-fingerprints).
Every gain passed one charged full-tree check with the exact profile
objective. Mosaic used 17 trials, 374,372 raw
joins, 228,617 projections and 376,293 structured solves per profile.
Skew used 18, 367,521, 223,211 and 369,348 respectively. There were no
tree-solver fallbacks. The scratch audit counted 15 parallel trials per
Mosaic profile and 16 per Skew profile. Zero occurred twice per profile.
Both visits to η = 1 used the team. No matching key remained in the LRU
when the second visit began.

In four additional pairs excluded from timing, the
[trial trace](transfer-handoff-eta-20261225.md#patch-and-test-audit)
and cache counters agreed line by line. After each hexadecimal score
line, record `LRU` followed by the charge, subtree hits, raw hits, joins,
entries, bytes, evictions, topology builds, topology reuses and clears
as space-separated decimal integers. SHA-256 of the 140 lines with LF
in table order was `98c8c76450ea3351dbd0cd0f539f1f8738fa4c010baa11e21a22a94918afd042`
in each arm. This includes 59,143 and 56,149 cumulative evictions by
the last trial for Mosaic and Skew respectively.

## CLI checks

The [etahour command](refine-linux-20261225.md#build-and-run) used the
explicit policy in the supplied plan with 200 evaluations, eight threads,
`--dtlx-boundary-wall-fraction 1e-15` and 300 s. Each pair used fresh
outputs on `start.nwk`. Run JSON matched after excluding arguments,
runtime, wall timing and boundary elapsed seconds. The trace, Newick and
quality table matched byte for byte. Each of the ten CLI processes
reported 1,005 warnings, including 1,000 species detection notices.

| Pair | Boundary + trials + check + main | Exit | Final verified objective |
| --- | --- | ---: | ---: |
| Mosaic DNA, default D/T/L 0.1/0.1/0.2 | 1 + 19 + 1 + 179 | 6 | −6623347.564940075 |
| X1-A AA, zero transfer | 1 + 13 + 1 + 185 | 6 | −4377672.286603986 |
| X1-B DNA, zero transfer and loss | 1 + 4 + 0 + 194 | 4 | Infeasible |
| X1-B DNA, transfer 0 and loss 0.2 | 1 + 12 + 1 + 186 | 6 | −7085735.78824638 |

The X1 controls used `--dtl-parameters` with just duplication, transfer and
loss from the respective 0.975 receipts, changing only the last row's loss.
The zero-loss start failed in both arms at 199 charges. The feasible
pairs stopped on evaluations. The Mosaic runs accepted η = 0.043887121176445644.
Both recorded one profile, 20 backend setups and 1,474,899 recipient calls.
Overall thread count alone cannot identify dispatch.

Two more Mosaic B runs stopped on wall time with no main stage. At 2.5 s
the search charged one boundary score and six trials. The partial best
η = 0.2 triggered no check and the returned η stayed zero at
−6624688.201724502. At 4.5 s the same 19 trials and one check as the
complete pair had finished. The accepted score was −6624083.88007971.
Search took 2.551 and 6.336 s respectively, before independent verification.
All eight feasible CLI results had absolute final reconciliation differences
below 1.46 × 10⁻¹¹. These forced stops depend on scheduling. Their timings
are excluded from the fixed-work comparison.

## Reproduce in private scratch

Use two fresh copies `A` and `B` of the supplied snapshot. Set `CM` to CMake
3.31.8, `CT` to its CTest, `BG` to the pinned CPU BEAGLE source, `PY` to the
supplied Python, `PATCH` to the absolute patch path and `ARCHIVE` to the
approved input archive. Run the shell blocks with POSIX sh in a private
scratch directory outside the project.

| SHA-256 | File |
| --- | --- |
| `2156a7c786b77b6b116f6b01102fd981ed4e4db5597d6615dc1b9a66656e4fb8` | A `src/reconciliation/undated.cpp` |
| `4ce3a9a6deadde122d062f242f47d7483ec6efcc821783ad5b0593af9751c414` | A `tests/unit/dtlx_cache_failure_tests.cpp` |
| `08fcc61ebf18fbc6d19ac7c4f6a9a544e72a4926b8ac54337914453fa1381347` | Patch, 10 hunks, 67 added and 17 removed lines |
| `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` | `inputs.tar.gz` |
| `cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6` | `paired/etahour/plan.json` |

All hunks applied without offsets or fuzz and reproduced the tested files
byte for byte. The archive hash was checked before extraction. All 30
regular file hashes matched the [inventory](refine-linux-20261225.json).

```sh
set -eu
umask 077
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
(cd B && patch -p1 -F0 < "$PATCH")
configure_build() {
  source_dir=$1
  build_dir=$2
  shift 2
  "$CM" -S "$source_dir" -B "$build_dir" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DAIOI_BEAGLE_SOURCE_DIR="$BG" "$@"
}
tsflags='-fsanitize=thread -gline-tables-only -fno-omit-frame-pointer'
for arm in A B
do
  configure_build "$arm" "rel$arm"
  if test "$arm" = A
  then
    "$CM" --build relA --parallel 4 --target aioi aioi_dtlx_cache_failure_tests aioi_inside_reuse_tests
  else
    "$CM" --build relB --parallel 4
  fi
  c++ -O3 -DNDEBUG -std=c++20 -I"$arm/include" \
    "$arm/tests/unit/transfer_handoff_replay.cpp" "rel$arm/libaioi_core.a" \
    -L"rel$arm/lib" -lhmsbeagle -Wl,-rpath,"$PWD/rel$arm/lib" -o "probe$arm"
  configure_build "$arm" "ts$arm" "-DCMAKE_CXX_FLAGS=$tsflags"
  "$CM" --build "ts$arm" --parallel 4 --target aioi_core
done
"$CM" --build tsB --parallel 4 --target aioi_dtlx_cache_failure_tests
"$CT" --test-dir tsB --no-tests=error --output-on-failure -R '^dtlx_cache_failure$'
configure_build B asB -DAIOI_ENABLE_SANITIZERS=ON
"$CM" --build asB --parallel 4 --target aioi_dtlx_cache_failure_tests aioi_inside_reuse_tests
ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 \
  "$CT" --test-dir asB --no-tests=error --output-on-failure \
  -R '^(dtlx_cache_failure|inside_reuse_correctness)$'
```

Use the [30 native and five reference expressions](transfer-handoff-eta-20261225.md#repeat-the-checks)
with `relB` and a separate B build enabling references and setting
`Python3_EXECUTABLE="$PY"`. For the focused comparison compile the new
test against both libraries. The ordinary CTest executable still
runs every allocation check.

```sh
sed '/^int main()/,$d' B/tests/unit/dtlx_cache_failure_tests.cpp > focus.cpp
echo 'int main() { check_handoff_levels(); }' >> focus.cpp
for arm in A B
do
  c++ -O3 -DNDEBUG -std=c++20 $tsflags -I"$arm/include" focus.cpp \
    "ts$arm/libaioi_core.a" -L"ts$arm/lib" -lhmsbeagle \
    -Wl,-rpath,"$PWD/ts$arm/lib" -o "focus$arm"
done
for i in 1 2 3
do
  ./focusB > "B$i.out" 2> "B$i.err"
done
TSAN_OPTIONS=symbolize=0 ./focusB > B4.out 2> B4.err
# A emits race reports. Decode its recorded image offsets with atos -o focusA.
TSAN_OPTIONS=symbolize=0 ./focusA > A.out 2> A.err
```

Run this block separately with `BLOCK=1`, then `BLOCK=2`. Use the same
binaries throughout. Leave `AIOI_HANDOFF_BASELINE` undefined in both arms.
Stderr line one gives wall seconds, CPU seconds, maximum width, joins,
recipient calls, solves and fallbacks. Line two gives peak bytes.

```sh
set -eu
umask 077
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
"$PY" - "$ARCHIVE" "$BLOCK" <<'PY'
import hashlib, json, pathlib, subprocess, sys, tarfile
Path = pathlib.Path
archive, block = Path(sys.argv[1]), int(sys.argv[2])
assert block in (1, 2)
dest = Path(f"block{block}")
dest.mkdir()
assert hashlib.sha256(archive.read_bytes()).hexdigest() == (
    "fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0")
receipt = json.loads(Path("A/docs/validation/refine-linux-20261225.json").read_bytes())
files = {f"{c}/{n}": h for c, r in receipt["inputs"].items()
         for n, h in r["inventory"].items()}
with tarfile.open(archive, "r:gz") as tf:
    members = tf.getmembers()
    assert len(members) == len(files) == 30
    assert {m.name for m in members} == set(files)
    for m in members:
        path = pathlib.PurePosixPath(m.name)
        assert m.isfile() and not path.is_absolute() and ".." not in path.parts
    tf.extractall(dest, filter="data")
for name, digest in files.items():
    assert hashlib.sha256((dest / name).read_bytes()).hexdigest() == digest
cases = ["mosaic-dna", "skew-aa", "skew-dna", "mosaic-aa"]
def run(c, arm, i):
    rates = receipt["schedules"]["etahour"]["cases"][c]["policies"]["0.975"]["rates"]
    args = [str(rates[k]) for k in ("duplication", "transfer", "loss")]
    cmd = ["./probe"+arm, str(dest/c), c.split("-")[1], *args]
    f = dest / f"{c}-{i}-{arm}"
    with f.with_suffix(".out").open("wb") as out, f.with_suffix(".err").open("wb") as err:
        rc = subprocess.run(cmd, stdout=out, stderr=err).returncode
    f.with_suffix(".rc").write_text(str(rc))
    if rc:
        raise SystemExit(rc)
    counts = f.with_suffix(".err").read_text().splitlines()[0].split()[2:]
    expected = [374372, 228617, 376293] if c.startswith("mosaic") else [367521, 223211, 369348]
    assert list(map(int, counts)) == [8, *expected, 0]
    return f.with_suffix(".out").read_bytes()
warm = {}
for c in cases:
    warm[c] = run(c, "A", 0)
    result = run(c, "B", 0)
    assert result == warm[c]
for c in cases:
    first = "AB" if c.startswith("mosaic") == (block == 1) else "BA"
    for i, pair in enumerate([first, first[::-1]] * 2, 1):
        for arm in pair:
            result = run(c, arm, i)
            assert result == warm[c]
assert hashlib.sha256(b"".join(warm.values())).hexdigest() == (
    "971a0cbf61d7dfdecddf9cdb1fd7afa9e0ed391275d5c5a5c04a9eadaf4a50ca")
PY
```

### Additional scratch checks

* The TSan profile probe used the fixture in `check_transfer_handoff`
  with the mapped index changed to `(j*37)%128` to keep the graph small.
  With timing enabled and three prior evaluations, compare scalar and
  handoff at caps 5 and 99 with the fixture's hint, penalty, prior and
  MAD term. The fits matched exactly on objective, reconciliation, correction,
  prior, η, completeness, charges and LRU. The eight-lane profiles used 1,336
  and 7,745 joins respectively versus 1,374 and 17,429 scalar, with
  zero solver fallbacks.
* The TSan failure probe used the new test fixture with `i%64`, fresh
  models, a fixed sequence term of −350, no MAD and the same penalty,
  precision, center and hint.
  In a scratch translation unit throw `std::system_error`
  with `resource_unavailable_try_again` immediately before launching
  helper 1 through 7 in separate runs. In three more runs throw
  `std::bad_alloc` before `finish_level` at zero-based phase 4 on lane 0,
  lane 4 or lanes 2 and 5 together. All ten matched scalar profiles from
  charge 3 through cap 6, cache accounting and the next score at η = 0.31.
  A `runtime_error` on lane 3 at phase 4 propagated on charge 5, leaving
  only the zero trial in the cache. The next score still matched.
