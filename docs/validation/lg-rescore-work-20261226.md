# LG+R4 sequence bounds for lossless X1 SPR

26 December 2026 JST · aioi 0.1.62-dev · supplied snapshot `9ca24a28` · M4/M6
· AIOI_SPEC v0.3.0 §§6–8, 12–13, 15–16 · RQ-04/05, 08–12, 16–18, 20

[Standalone patch](../../benchmarks/streamed_spr/lg_rescore_work.patch) ·
[Linux endpoints](handoff-endpoints-20261226.md) ·
[Earlier trials](handoff-linux-20261225.md#wide-spr-certificates)

The final tree has three isolated zero edges. Together with the
lossless ranking path, they disabled the LG target bounds and subtree
cache. The patch protects incident edges and restores both optimizations
for the other placements. The original local Release trial recorded
**36.54% less wall time on 1.6 million placements** and **55.64% less
on 4 million** by median paired comparison. Its first 1.6 million
decisions passed an unfiltered audit on both builds. The fresh
[280,000-placement check](#independent-checks-on-the-supplied-copy)
also found zero violations. These are fixed-endpoint results. Linux
speed, full-search behavior and [two independent Python checks](#outstanding-reference-checks)
remain open.

## Why the final passes are expensive

The [archived production result](handoff-endpoints-20261226.json)
comes from `0e412dae`. The local comparison starts at `9ca24a28`.
X1-A has 10,000 genes, 1,000 species, 768
distinct patterns, complete detection and no internal wall ceiling.
SPR midpoint work used 18,728.30 of 21,112.66 s on Linux. The archived
fit gives D = 0.8182634200606472, **T = L = 0, η = 0.5456547078172163**.
The returned tree has three isolated zero edges, two internal and one
terminal. Thirteen edges touch their endpoints. Positive lengths run
from 0.00003324413507474906 to 0.7536948945173312. The largest FreeRate
rate is 28.947515060559027.

The [search loop](../../src/search/nni.cpp) has different cursors for
the two stages. Here are the unrestricted passes in the 2,229-record
progress log. Counts exclude the 19,996 NNI positions in each rescore.
Samples are periodic ten-second observations in the named phase, so
they locate expensive work without measuring its exact duration.

| Stage and rounds | Passes | SPR per pass | Samples | Panel pattern |
| --- | ---: | ---: | ---: | --- |
| η = 0 boundary 9, 12, 15 and 15 rescore | 4 | 399,516,058 | 89, 82, 79, 83 | 1,024 then 320,000 |
| Main 4 | 1 | 399,516,068 | 541 | 160,000 then 480,000 |
| Main 7 and 7 rescore | 2 | 399,516,060 | 509, 486 | 160,000 then 480,000 |

After removing the NNI offset on rescoring, 1,527 of 1,536 main-pass
samples have `(completed − 160000) mod 480000 ≤ 1024`. The analogous
count for `(completed − 1024) mod 320000 ≤ 1024` on the boundary is
321 of 333. The 480,000 width requires finite joint, sequence and
reconciliation heaps in `check_sequence`. This identifies the lossless
rank path. Its [eligibility test](../../src/reconciliation/undated.cpp)
requires the optimized zero-transfer solve, inside reuse, L = 0,
complete detection and zero observed extinction. It allows η from
zero through one. Only the final state records exact rates and branch
lengths. The log cannot establish each earlier η or the number and
placement of earlier zero branches.

**The apparent 1.2 billion survivors include duplicate visits.**
`spr_candidates` counts [cursor operations](../../src/search/spr_candidates.cpp).
For the observed dispatch the three main passes add 1,198,548,188
lookahead visits. Their deferred append and next calls count candidates,
while the clade lookahead suppresses that counter. The seven broad
passes total 2,796,612,420 logical placements. Together these account
for 3,995,160,608 of the 4,000,732,568 visits. The remaining 5,571,960
visits include shorter traversals. Assigning the 2,793,392,972 global
dominated readouts to the broad passes leaves 3,219,448 other positions,
including seeds and protected work. This is an accounting estimate.
The archive lacks per-pass rejection counters.
The separate 1,581,135,804 early LG targets can overlap dominated
positions. Subtracting them again would double count. The search ledger
records 2,816,357,933 evaluations across all phases.

* Boundary clade screening needs zero transfer and η, positive loss and
  its own eligibility checks. It already handles isolated identities.
  The [fixed controls](handoff-linux-20261225.md#wide-spr-certificates)
  and the [earlier fitted rates](handoff-linux-20261225.json) with
  L = 1.5640282652347484 describe a different state. The one-hour
  plan starts ML from `start.nwk` with automatic η.
* At positive η, T = 0 with L > 0 fails both the lossless and boundary
  gates. Positive transfer uses separate graft eligibility. Neither
  case explains the observed 480,000-wide panels. Root profiling
  need not be disabled to use `check_sequence`. The cheaper joint-only
  sparse scan cannot supply sequence-only nominations.
* At the endpoint the native lossless gate passes, as does
  `SprClade::supported`. The long scan requests LG certificates.
  In the starting [sequence scorer](../../src/sequence/spr_likelihood.cpp)
  there is no shared boundary activity on this path. The additional
  `!has_zero_edge` check therefore prevents region reuse and the
  one-rate conditional table. With 768 patterns the 8 GiB cache holds
  only 41 of 96 full and half projection blocks, precluding the older
  all-block penalty route. The ordinary block ceiling still works, but
  most cuts pay for repeated projection and scoring.

## Change and safeguards

The clade and independent rank paths now share the incident-edge mask.
On an admitted tree with zero edges, the independent LG filter checks
the stored full and half matrices on every positive edge and allocates
the path-scale guard. It requests an ordinary score for every masked
cut or target. This protects the stem, suppressed parent, surviving
sister and both sides of a target split. An identity
at the root, adjacent identities or zero sisters fail the existing
admission test. Short or unsupported searches retain their old dispatch.

In production the new path requires an unrestricted full-pattern LG+R4
scan, 8,192–10,000 tips, at least 128 patterns in search, eight workers,
no CPU or explicit memory limit, at least 960,000 evaluations left at
entry and a panel of at least 120,000 moves to start reuse. A ranked
first pass must fund the whole neighborhood. The table retains its
8,192-pattern and 128 MiB ceilings. Disjoint saved regions use up to
256 MiB. Both belong to one immutable tree and model. Refit and
rescore create fresh workspaces.

The [existing bound](wide-spr-certificates-20261225.md#why-a-target-can-be-rejected)
uses the residual tree and the maximum stem conditional in each class.
A lower bound on the mass of one state at an unchanged target reduces
one class's ceiling. All four classes remain in the likelihood.
Unusable entries contribute zero reduction. Rounded-down penalties,
matrix reversal and split slack, and the original score margins stay
in force. Each cut recomputes its fused edge, path and mixture.
[Scale checks](clade-zero-20261224.md#sequence-arithmetic-before-any-rejection)
apply to every pattern before rejection. A failed scale test opens the
whole cut. A failed source matrix check or missing mask or scale storage
opens all floors for that panel. Storage for Arm penalty sums now
includes lane padding before worker dispatch. A failed optional hint
allocation retains ordinary ceilings.

The summed X1 recurrence stays intact. Even a join with zero
reconciliation probability can still win on sequence. Exploration,
fitted replacements, stable ties, ordered block sums, contender
rechecks and verified incumbents remain with the
original search. Deadline polling continues at site blocks and readout
runs of at most 1,024 positions, with extra polls during matrix checks.
Only canonical readout charges the budget. This reuses the tested
floating-point safeguards without claiming a universal roundoff proof.
It avoids the [protein hierarchy regression](lg-survivors-20261224.md#what-changes)
and [cross-refit cache misses](clade-rank-reuse-20261224.md).

## Endpoint replay

I checked both compressed archives before opening their members, then
copied bounded regular files into new private scratch directories, rejecting
links, duplicate destinations and paths outside the destination. All 30
input digests matched the Linux inventory, all five X1-A originals
matched the supplied family directory, and all ten output digests
matched the companion. The SHA-256 values were

* Inputs `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`
* Production AA result `e77717acf19ed2fb119c6e1195d86585031d2fea6fbb3ca07e25661f8bd2ddb9`

A is the clean snapshot. B adds only this patch. The standalone replay
loads the **returned tree and fitted mixture**, fixes the root and
branches, scores the source and walks the first 1,600,000 legal
unrestricted placements. It uses the native lossless support test,
sequence workspace, eight workers, 8/4/4 heaps, a 19,996-position
exploration offset, the 160,000 seed and three 480,000 panels.
The harness visits both cursors one move at a time. Production can
advance over runs. There is no branch or parameter refit, replacement
tree or exploratory SPR position in this window. No contender reached
the ordinary recheck band. This isolates the scan from ML fitting.

The source J was −4,208,431.1803884832 with S = −4,184,356.0251965215
and R = −24,075.155191961287. Against the archived Linux binary64
values the absolute differences were 9.31 × 10⁻¹⁰ for J, 1.40 × 10⁻⁹
for S and zero for R.
Only 1,130 placements had finite summed reconciliation. An independent
process opened every floor, saving all 1,600,000 ordinary all-site
midpoints in order. Each build then checked **every** retained midpoint
bitwise and **every** rejection strictly below its own frozen floor.
All three processes exited 0. All retained the same 12 distinct
nominations and no improvements. The rankings and ordered trace with
score components had SHA-256 prefixes `63ef5262325c002a` and
`687922fbc8b14731` respectively. The raw binary64 reference had prefix
`2aca3a5fb2d98ce3`.

| Prefix work | A | B |
| --- | ---: | ---: |
| Logical placements | 1,600,000 | 1,600,000 |
| Early LG targets | 0 | 1,404,786 |
| All drops | 1,439,974 | 1,439,038 |
| Returned midpoints | 160,026 | 160,962 |
| Drop or survivor violations | 0 | 0 |

B returned 936 more scores because it protects incident edges. The
benefit comes from rejecting most other targets before the outside
scoring pass and reusing projections. A new tree still pays for
the dense table build. A near deadline or short panel can lose.

### Process measurements

Release C++20, macOS arm64, AppleClang 21, CMake 3.31.8 and the pinned
CPU BEAGLE source `615c85312953c7febffc0d79b213d060e5302412`.
Fresh sequential eight-thread processes, no affinity, OpenMP and
OpenBLAS each limited to one. Python 3.12.16 used monotonic wall time
from fork through wait4, child user + system CPU and Darwin peak RSS
bytes divided by 2³⁰. Midpoint is inclusive `spr_midpoint_scoring`
wall time. The last column measures the part of midpoint time after
640,000 placements, excluding both the seed and first filtered panel.
These columns overlap. Timing excludes audit I/O. A preliminary
dispatch probe omitted ordinary zero-support rechecks and is excluded.
The final protocol used one warm-up and three measured pairs per prefix.
Savings are 100 × (1 − median of the three within-pair B/A ratios).

| Prefix and order | Wall s A / B | CPU s A / B | Peak GiB A / B | Midpoint s A / B | After 640k s A / B |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.6M warm BA | 80.837 / 31.581 | 140.067 / 88.139 | 14.492 / 6.762 | 74.100 / 25.953 | 30.388 / 3.428 |
| 1.6M 1 AB | 81.680 / 51.835 | 138.359 / 84.954 | 14.718 / 6.762 | 76.834 / 45.148 | 29.137 / 4.623 |
| 1.6M 2 BA | 69.184 / 44.035 | 137.778 / 85.122 | 14.725 / 6.770 | 63.568 / 37.473 | 24.062 / 4.605 |
| 1.6M 3 AB | 55.744 / 32.704 | 137.863 / 86.233 | 14.736 / 6.769 | 49.006 / 26.789 | 14.148 / 3.130 |
| 4.0M warm AB | 93.916 / 59.969 | 258.260 / 99.296 | 14.770 / 6.787 | 89.845 / 53.971 | 67.516 / 17.075 |
| 4.0M 1 BA | 117.961 / 58.834 | 260.143 / 97.964 | 14.775 / 6.790 | 113.262 / 51.354 | 80.696 / 13.670 |
| 4.0M 2 AB | 127.246 / 37.090 | 264.399 / 100.724 | 9.169 / 6.793 | 120.190 / 32.688 | 81.876 / 9.622 |
| 4.0M 3 BA | 70.673 / 31.348 | 264.772 / 99.623 | 14.776 / 6.790 | 66.809 / 27.269 | 41.874 / 6.998 |

| Prefix | Wall wins | Wall saved | CPU saved | Midpoint saved | After 640k saved |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1.6M | 3/3 | 36.54% | 38.22% | 41.24% | 80.86% |
| 4.0M | 3/3 | 55.64% | 62.34% | 59.18% | 83.29% |

All 16 timed processes including warm-ups exited 0. The 4M replay
extends the same ordered prefix to eight full filtered panels. It had
3,222 finite reconciliations, 3,839,957 / 3,837,461 drops and
3,763,203 early B targets. The two builds matched on the ordered ranks
and trace within each prefix in every pair. The 4M hash prefixes were
`772f66c67e370b29` and `f0348ab623a482bb`. Positions beyond
1.6M have paired ranking evidence only. Shared load varied. The
second measured 4M baseline peaked at 9.169 GiB versus about 14.77 GiB
on the other two runs, with similar CPU and identical results. This
observation remains in the table. The last column excludes substantial
setup. None of these ratios predicts the 18,728 s Linux aggregate.

### Native branch search and stop

A separate `search_nni` call per build started from the same endpoint.
Both optimized branches, visited 19,996 NNIs and entered the ranked
unrestricted SPR path with a 500,000,000 evaluation cap and the
unstaged 32/8/8 limits. A test wall clock expired above 3,200,000
SPR cursor visits. This funds the real dispatch and interrupts the next
fetch after the requested prefix. Reducing the evaluation allowance
itself to 1.6 million would disable full-neighborhood ranking.

| Build | Wall s | CPU s | Peak GiB | Midpoint s | Dominated | Early LG |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| A | 228.118 | 185.186 | 13.651 | 135.399 | 1,439,907 | 0 |
| B | 216.402 | 136.725 | 6.511 | 67.794 | 1,438,971 | 1,388,994 |

These two correctness runs overlapped other work with different load
and had no warm-up. No speed ratio is inferred. Both drivers exited 0
with an intentional partial search, `max-wall-seconds`, eight workers,
1,971,932 evaluations, 1,619,997 topology proposals, 3,200,001 cursor
visits, 78 branch updates, three zero edges and no accepted move.
The ordered trace and branch-labelled tree matched (SHA-256 prefixes
`5959a963c7ffd138` and `0653a7a1fd8fd7ba`). Both returned J =
−4,208,431.1803874532, matching a separate uncached sequence and
whole-tree reconciliation check. This exercises the interrupted
incumbent, while the standalone audit checks the lists.

## Verification and limits

### Independent checks on the supplied copy

The handoff check used fresh scratch copies of the snapshot and the
unchanged patch. It reverified both archives, the inventories, the
endpoint parameters, all seven progress groups and the timing arithmetic.
Recomputing the three measured B/A ratios per column from the rounded
rows reproduced all eight reported savings to two decimal places.
The million-placement runs, branch-search stops and scratch fault
injections are prior trial records. This check used the recorded rows
for those results and did not repeat the long measurements.

Both embedded drivers built for A and B. The initial 4,096 placements
matched bitwise with every floor open. A separate untimed check used
the first **280,000** placements of the actual endpoint, enough for
the full seed and a 120,000-position final panel. The latter is the
minimum width for first use of the LG cache. All three processes
exited 0. The unfiltered file began with the same 4,096 values.

| Check | Unfiltered A | A | B |
| --- | ---: | ---: | ---: |
| Finite reconciliations | 252 | 252 | 252 |
| Early LG targets | 0 | 0 | 119,674 |
| Drops | 0 | 119,998 | 119,920 |
| Returned midpoints | 280,000 | 160,002 | 160,080 |
| Distinct nominations | 11 | 11 | 11 |
| Rechecks or improvements | 0 | 0 | 0 |

For each filtered build the driver compared every returned score
bitwise with the unfiltered file and checked every rejection against
the applicable floor with strict inequality. No violation occurred.
Source scores, ordered ranks and flagged trace entries matched across
all three processes. The rank and trace SHA-256 prefixes were
`912ab366e8ab2c09` and `15734bbe0b9b5acc`. The 2,240,000-byte native
binary64 reference had SHA-256
`2adff443009627b35028af78f5c23b62058ed7c960f1086a68865240aae7969a`.
Compare within each platform. The test covers first use on this
endpoint. The two-panel synthetic test also exercises reuse.

### Patch and tests

The patch changes four files in 12 unified hunks. SHA-256 is
`f4b09be59a3015738b49bb4ad5e60f326fcc5cd225e35dc41013ef46d16843a0`.
Forward and reverse application with `patch -p1 -F0` used no offsets.
Independent reconstruction at the declared line numbers matched the
patched files. Reversal restored all 229 files in `src`, `include`
and `tests` byte for byte. The two fresh patched builds with reference
tests disabled and enabled produced identical bytes for all 49 core
objects. The clean core, CLI and boundary test build and the full patched
native build each emitted the same 100 compiler warning diagnostics,
mostly conversions and shadowing, with zero new diagnostics.

Local configuration used the Release options below with default Apple
compiler flags. The fresh patched native build passed **37/37** focused
CTest cases in 152.83 s with zero skips. The development build with
reference tests enabled also passed all 37 in 108.57 s. These checks
overlapped other work. The clean build passed its original
`spr_boundary` test. Reproduce the focused selection with

```sh
ctest --test-dir "$BUILD" --parallel 2 --no-tests=error --output-on-failure \
  -R 'spr|candidate|sequence|memory_budget|cpu_budget|streaming_allocation|progress|timing|aa_correctness|model_correctness|dtl_graft|reconciliation_reuse|tree_workspace|inside_reuse|root_stream|native_workspace|shared_root|optimizer_workspace|native_leaf_projection|recipient_nni'
```

* The new regression compares 240,000 legal SPR moves on a synthetic
  8,192-tip tree over two panels with an unfiltered sequence workspace.
  It uses positive η at T = L = 0,
  ambiguity, 19 patterns with a short final block, open positions,
  exact and adjacent floating-point ties, retries after cancellation,
  root identity exclusion and a last-pattern scale conflict. The dispatch
  assertion failed against the old core with
  `Inactive lossless zero-edge LG screen` and passed with the change.
  The full `spr_boundary` executable also passed with the projection
  source separately compiled at `-O3 -DNDEBUG -ffp-contract=off` without
  the Arm specialization. That exercises scalar penalty accumulation.
* Original scratch checks covered eight incident or root-adjacent moves, an
  impossible join caused only by the final observation, deadline expiry
  during matrix validation and an unsafe tiny positive transition.
  All returned the expected scores after retry, including true −∞.
* Four original single-allocation faults targeted the mask, scale guard, hint table
  and padded sums. Each failure and retry checked 120,000 placements.
  Missing mask or scales gave zero drops and a normal retry. Missing hints
  or sums gave 118,784 ordinary drops on both calls with no early activity.
  Retained scores matched bitwise and every drop was below its floor. An initial size-only
  injection hit unrelated scratch space and propagated `bad_alloc`.
  There were eight same-size allocations before the hint table. Arming
  the fault after that table isolated the padded reserve. Mandatory
  storage can still throw. No fault injection ships in the patch.

### Outstanding reference checks

In the development configuration the supplied Python 3.12.16 with
NumPy 2.3.5 again passed `model_transfer_reference` and
`x1_exact_reference`. CTest returned 8 with **2/4 passed, 2 failed,
0 skipped**. Both `aa_cli_independent_reference` and
`free_rate_independent_reference` raised `ModuleNotFoundError` at
the `jsonschema` import before invoking aioi. SciPy is also absent
and required by the shared AA oracle. These checks remain unverified.
Use a separate scratch build with the patched source B, pinned BEAGLE
source BG and an offline interpreter PY containing NumPy, SciPy and
jsonschema to rerun all four.

```sh
set -eu
cmake -S "$B" -B "$REF_BUILD" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DPython3_EXECUTABLE="$PY" -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$REF_BUILD" --parallel 4
ctest --test-dir "$REF_BUILD" --no-tests=error --output-on-failure \
  -R '^(model_transfer_reference|x1_exact_reference|aa_cli_independent_reference|free_rate_independent_reference)$'
```

This trial did not measure target Linux performance, complete ML,
convergence or changes in RF. The integrating run owns Linux comparisons,
full suites, the standing five-method comparison and implementation
status. I did not run long sanitizers.

## Reproduction on Linux

Use `inputs.tar.gz` and `137205737.2.tar.gz` with the SHA-256 values
above. Check the result archive against `137205737.2.json` before
extraction. In private scratch reject absolute paths, traversal,
links, special files and duplicate destinations. Copy only regular
files to new files. Check the 30 [input hashes](handoff-linux-20261225.json)
and every result digest in the companion inventory. Set DIR to the extracted `large-x1-a-aa`
directory and TREE to the extracted `ml/aioi.gene_tree.nwk`. Its SHA-256
is `0dd3af4f2bab6186a2636f788b639672b397629606811df55b8ec5e9c9bee2a9`.

Use two fresh snapshot copies A and B, an empty scratch working directory,
and BG pointing to the pinned BEAGLE source. Set DOC and PATCH to this
note and its patch. Use absolute paths throughout. Run GCC 13.2 Release
on eight pinned physical cores in one allocation. The extra compiler access flag applies
only to the standalone reader of the internal support table. Product
sources, build flags and benchmark scaffolding need no instrumentation.

```sh
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
export CXX=g++ CXXFLAGS=-I/usr/local/include
(cd "$B" && patch -p1 -F0 < "$PATCH")
python3 - "$DOC" <<'PY'
import pathlib, sys
text = pathlib.Path(sys.argv[1]).read_text()
prefix, tail = [part.split('\n```', 1)[0] + '\n'
                for part in text.split('\n```cpp\n')[1:]]
pathlib.Path('prefix.cpp').write_text(prefix)
native = prefix.split('    const auto initial=')[0]
native = native[:native.index('    const bool exact=')] + \
         '    const bool exact=argc>4;\n' + native[native.index('    SubstitutionParameters p;'):]
pathlib.Path('native.cpp').write_text(native.replace('#include <fstream>\n', '') + tail)
PY
for arm in A B; do
  if [ "$arm" = A ]; then src=$A; else src=$B; fi
  build="$PWD/build-$arm"
  cmake -S "$src" -B "$build" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DAIOI_BEAGLE_SOURCE_DIR="$BG"
  cmake --build "$build" --parallel 4
  ctest --test-dir "$build" --output-on-failure --no-tests=error -R '^spr_boundary$'
  for name in prefix native; do
    extra=
    if [ "$name" = prefix ]; then extra=-fno-access-control; fi
    g++ -std=c++20 -O3 -DNDEBUG -ffp-contract=off $extra \
      -I"$src/include" -I"$src/src/search" -I"$src/benchmarks/streamed_spr" \
      "$name.cpp" "$build/libaioi_core.a" -L"$build/lib" -lhmsbeagle \
      -Wl,-rpath,"$build/lib" -ldl -pthread -o "$name-$arm"
  done
done
```

For the short independent check use the following commands after both
drivers build. The reader checks every midpoint or drop. Compare the
source and final ranking lines separately from the changing counters.

```sh
set -eu
(
  mkdir short
  cd short
  ../prefix-A "$DIR" "$TREE" 280000 write > exact.log
  for arm in A B; do
    "../prefix-$arm" "$DIR" "$TREE" 280000 read > "$arm.log"
  done
  python3 -I - <<'PY'
from pathlib import Path
from hashlib import sha256
data = Path('midpoints.bin').read_bytes()
assert len(data) == 280000 * 8
print('midpoints', sha256(data).hexdigest())
results = []
for name in ('exact', 'A', 'B'):
    source, seed, last, ranks = Path(name + '.log').read_text().splitlines()
    assert seed.startswith('160000 dropped 0 ') and last.startswith('280000 dropped ')
    fields = last.split()
    assert fields[1:8:2] == ['dropped', 'finite', 'early', 'midpoint']
    dropped, finite, early = map(int, fields[2:7:2])
    assert (dropped == 0) == (name == 'exact')
    assert (early > 0) == (name == 'B')
    results.append((source, finite, ranks))
    print(name, last)
assert len(set(results)) == 1
print(results[0][0], results[0][2], sep='\n')
PY
)
```

For the original longer protocol use the same build and a fresh
midpoint file in the driver directory. Key 0 is the warm-up.

```sh
set -eu
./prefix-A "$DIR" "$TREE" 1600000 write > exact.log
for arm in A B; do
  "./prefix-$arm" "$DIR" "$TREE" 1600000 read > "audit-$arm.log"
  "./native-$arm" "$DIR" "$TREE" 1600000 > "native-$arm.log"
done
for n in 1600000 4000000; do
  keys="0B 0A 1A 1B 2B 2A 3A 3B"
  if [ "$n" = 4000000 ]; then keys="0A 0B 1B 1A 2A 2B 3B 3A"; fi
  for key in $keys; do
    arm=${key#?}
    /usr/bin/time -f '%e %U %S %M' -o "$n-$key.time" \
      "./prefix-$arm" "$DIR" "$TREE" "$n" > "$n-$key.log"
  done
done
```

Check every exit and every exact audit assertion. Within each prefix
require identical source scores, ordered ranks and trace. For the native
pair require identical charges, stop, cold result and hashes. Check for
positive early activity on filtered B runs.
Compare wall, user + system CPU, peak KiB and inclusive midpoint seconds
only within the timed pairs. Keep scheduling noise and the fixed setup
cost visible. For the separate end-to-end test use the [original ML
command](handoff-endpoints-20261226.md#lineage-and-command) from
`start.nwk` on both builds with fresh output directories. Compare search,
model, scores, reconciliation state, final check, raw trace, trees with
lengths and RF before interpreting timings.

<details>
<summary>Fixed-source replay in prefix.cpp</summary>

```cpp
#include "spr_clade.hpp"
#include "aioi/detail/dtl_graft.hpp"
#include "aioi/timing.hpp"
#include "clade_joint.hpp"
#include <iostream>
#include <iomanip>
#include <fstream>
using namespace joint_probe;
using namespace aioi::detail;
int main(int argc,char** argv) {
    const std::filesystem::path dir=argv[1];
    const auto tree=parse_newick(read_text(argv[2]),false);
    const auto species=parse_newick(read_text(dir/"species.nwk"),true);
    const auto mapping=parse_mapping(read_text(dir/"mapping.tsv"));
    const auto data=parse_fasta(read_text(dir/"alignment.fa"),"aa");
    const auto total=std::stoull(argv[3]);
    const bool exact=argc>4 && std::string_view(argv[4])=="write";
    std::ofstream save;
    std::ifstream oracle;
    if(exact) save.open("midpoints.bin",std::ios::binary);
    else if(argc>4) oracle.open("midpoints.bin",std::ios::binary);
    check(argc==4 || save.is_open() || oracle.is_open(),"oracle file");
    SubstitutionParameters p;
    p.free_rate_rates={.18314059872289637,.5059400191210598,1.0599076142098276,28.947515060559027};
    p.free_rate_weights={.39441050869352123,.33552957804508604,.2531430434756837,.01691686978570902};
    const auto model=make_substitution(parse_model("LG+R4",Datatype::aa),Datatype::aa,p);
    constexpr double eta=.5456547078172163;
    QualityResult quality;
    for(const auto& label:species.leaf_labels()) quality.species[label].detection=1.;
    UndatedDtl dtl(species,quality,mapping,{.8182634200606472,0.,0.});
    SequenceLikelihood seq(data,model,true,true,0,nullptr,8);
    seq.set_model_fit_workers(8);
    const auto initial=score_tree(tree,seq,&dtl,eta);
    const auto support=dtl.lossless_spr_ancestors(tree);
    const auto mask=SprClade::protected_edges(tree);
    SprCandidates ahead(tree),cursor(tree);
    const auto legal=ahead.unrestricted_size().value(),nni=NniCandidates(tree).size().value();
    check(SprClade::supported(tree,model,legal) && dtl.can_screen_lossless_spr(tree,eta) &&
          total<=legal && seq.pattern_count()==768 && seq.site_block_patterns()==768 &&
          std::abs(initial.objective+4208431.180388484)<1e-5,"source");
    TimingSession timing(true);
    std::cout<<std::setprecision(17)<<"J "<<initial.objective<<" S "<<initial.sequence
             <<" R "<<initial.reconciliation<<" legal "<<legal<<" nni "<<nni
             <<" protected "<<std::ranges::count(mask,1)<<std::endl;
    Ranking ranks(initial,false);
    LosslessSprScore lossless(dtl,eta);
    SprSequenceLikelihood batch(tree,seq.compressed_patterns(),model,0,8);
    batch.enable_lg_certificates();
    size_t dropped=0,finite=0;
    for(size_t offset=0;offset<total;) {
        const auto frozen=ranks.snapshot();
        const bool ready=frozen.ready();
        const size_t n=std::min<size_t>(total-offset,ready?480000:160000);
        std::vector<SprMove> moves;
        moves.reserve(n);
        std::vector<double> floors(n,-INFINITY),rec(n,-INFINITY);
        for(size_t j=0;j<n;++j) {
            check(ahead.next_deferred(),"short stream");
            const auto m=ahead.move();
            moves.push_back(m);
            bool overlap=false;
            for(auto a:support[m.pruned]) for(auto b:support[m.target]) overlap|=a==b;
            if(overlap) rec[j]=lossless.score(ahead.view()).value().log_likelihood;
            finite+=std::isfinite(rec[j]);
            if(!ready || exact || explore(nni+offset+j,nni+legal)) continue;
            if(rec[j]==-INFINITY) floors[j]=frozen.seq-margin;
            else if(rec[j]<frozen.rec-near_band)
                floors[j]=std::min(frozen.seq,frozen.joint-rec[j])-margin;
        }
        const auto scores=batch.filter(moves,floors).value();
        check(scores.size()==n,"short filter");
        for(size_t j=0;j<n;++j) {
            check(cursor.next_deferred()&&same(cursor.move(),moves[j]),"replay");
            if(exact) {
                const double value=scores[j].value();
                check(bool(save.write(reinterpret_cast<const char*>(&value),sizeof value)),"write");
            } else if(oracle.is_open()) {
                double value;
                check(bool(oracle.read(reinterpret_cast<char*>(&value),sizeof value)),"read");
                check(scores[j]?same(*scores[j],value):value<floors[j],"invalid drop or score drift");
            }
            if(!scores[j]) {
                check(std::isfinite(floors[j]),"lost protection");
                ++dropped;
                continue;
            }
            Entry e{offset+j,moves[j],{*scores[j],rec[j]}};
            auto& s=e.score;
            if(!std::isfinite(s.reconciliation)) {
                const auto r=dtl.evaluate(cursor.view(),eta);
                check(r.log_likelihood==-INFINITY,"incorrect zero");
                s.ascertainment_correction=r.log_ascertainment_correction;
            }
            check(std::isfinite(s.sequence),"nonfinite sequence");
            s.update_objective();
            if(s.objective>=initial.objective-near_band) {
                s.reconciliation=dtl.evaluate(cursor.view(),eta).log_likelihood;
                s.sequence=seq.evaluate(cursor.view());
                s.update_objective();
                e.flags|=rechecked;
            }
            if(explore(nni+e.ordinal,nni+legal)) e.flags|=exploration;
            ranks.add(e,*scores[j],rec[j]);
        }
        offset+=n;
        std::cout<<offset<<" dropped "<<dropped<<" finite "<<finite<<" early "
                 <<timing.counters()[size_t(TimingCounter::spr_lg_early_targets)]<<" midpoint "
                 <<timing.phases()[size_t(TimingPhase::spr_midpoint_scoring)].inclusive_ns*1e-9<<std::endl;
    }
    if(exact) {save.close();check(bool(save),"flush");}
    if(oracle.is_open()) check(oracle.peek()==EOF,"long oracle file");
    Digest digest;
    const auto keep=ranks.finish(digest);
    std::cout<<"kept "<<keep.size()<<" rechecks "<<ranks.rechecks<<" improved "<<ranks.improvements
             <<" best "<<ranks.best<<" ranking "<<digest.finish()<<" trace "<<ranks.trace.finish()<<std::endl;
}
```

</details>

<details>
<summary>Native search tail after sequence initialization</summary>

```cpp
    TimingSession timing(true);
    static size_t limit=2*total;
    const auto now=[]() ->double {
        const auto n=TimingSession::current()->counters()[size_t(TimingCounter::spr_candidates)];
        return n>limit ? 601. : 0.;
    };
    CpuBudget timer({},process_cpu_seconds,600.,now);
    SearchOptions o;
    o.max_evaluations=500000000;
    o.max_rounds=1;
    o.topology_moves="spr";
    o.spr_scoring_workers=8;
    o.spr_batching=true;
    const auto result=search_nni(tree,seq,&dtl,eta,o);
    timer.finish_search();
    Digest digest;
    std::string trace;
    for(auto &line:result.trace) trace+=line+"\n";
    const auto& counts=timing.counters();
    std::cout<<std::setprecision(17)<<"eval "<<result.evaluations<<" top "<<result.topology_candidates
        <<" accepted "<<result.accepted_moves<<" branch "<<result.branch_updates<<" stop "<<result.stop_reason
        <<" workers "<<result.spr_scoring_workers_used<<" zeros "<<std::ranges::count_if(result.tree.nodes,[](auto& v){return v.parent&&v.length==0.;})
        <<" spr "<<counts[size_t(TimingCounter::spr_candidates)]<<" drops "<<counts[size_t(TimingCounter::spr_dominated_bounds)]
        <<" early "<<counts[size_t(TimingCounter::spr_lg_early_targets)]<<" midpoint "
        <<timing.phases()[size_t(TimingPhase::spr_midpoint_scoring)].inclusive_ns*1e-9<<std::endl;
    SequenceLikelihood independent(data,model,false);
    const auto cold=score_tree(result.tree,independent,&dtl,eta);
    std::cout<<"score "<<result.score.sequence<<" "<<result.score.reconciliation<<" "<<result.score.objective
        <<" cold "<<cold.objective<<" tree "<<sha256(canonical_newick(result.tree,true))<<" trace "<<sha256(trace)<<std::endl;
    check(std::abs(result.score.objective-cold.objective)<1e-6 && result.spr_scoring_workers_used==8 &&
        result.budget_exhausted && result.stop_reason=="max-wall-seconds" &&
        result.topology_candidates==19996+total+1 && counts[size_t(TimingCounter::spr_candidates)]==limit+1,"wrong prefix");
}
```

</details>
