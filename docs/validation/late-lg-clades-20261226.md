# Reusing nested LG subtrees in the positive-loss SPR boundary

26 December 2026 JST · supplied snapshot `8d396cdd` · aioi 0.1.62-dev · M4/M6
· [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§3, 7–8, 12–13, 15–16 · RQ-04–05, 08–12, 16–18, 20

[Independent patch](../../benchmarks/streamed_spr/late_lg_clades.patch) ·
[Fixed controls](wide-spr-certificates-20261225.md) ·
[Linux comparisons](handoff-linux-20261225.md#wide-spr-certificates) ·
[Full ML endpoints](handoff-endpoints-20261226.md)

**One complete fixed X1-A round took 1,177.17 s on A and 497.91 s on B.**
Both charged 399,533,855 evaluations and matched on the tree, likelihood,
trace, ledger and every timing counter. Peak RSS rose 46.25 MiB.
In the separate ranked replay of 6,401,024 placements, median paired wall
time fell 43.01% and CPU fell 28.12%. The last 19 panels used 56.38% less
filter time. The first dense panel was slower in two of three pairs.
These are local Apple arm64 Release results. Xeon GCC 13.2 and full ML
effects remain open.

## Which part of the endpoint this tests

The production Linux AA endpoint at `0e412dae` took 21,112.66 s including
18,728.30 s in SPR midpoint scoring across phases. It returned J
−4208431.180388484 after 22 rounds and 2,816,357,933 evaluations.
The [progress analysis](lg-rescore-work-20261226.md#why-the-final-passes-are-expensive)
found four η = 0 boundary traversals at rounds 9, 12, 15 and the round 15
rescore. Each had 399,516,058 placements. Their 89, 82, 79 and 83 samples
at ten-second intervals suggest roughly 800 s each. The log lacks exact
per-pass times, entry branches and fitted rates. The returned state
has zero loss and positive η. The three later lossless traversals and
[their isolated-zero work](lg-rescore-integrated-20261226.md) are separate.

Here A is the supplied snapshot, already including wide SPR certificates.
B adds only this patch. Both use the original ungapped X1-A start,
10,000 tips, 1,000 species, 768 sites and 768 patterns, fixed LG+R4,
complete detection, D = 2.20077, L = 1.564 and T = η = 0. Its unrestricted
stream contains 399,513,858 moves. The original hour plan uses ML, all
roots, adaptive staging, batching and automatic η. No ratios below compare
those schedules, endpoint times or different host types.

## Source work and guards

[Search dispatch](../../src/search/nni.cpp) still requires an unrestricted
full-pattern scan, 8,192–10,000 tips, at least 128 patterns, LG FreeRate
with four classes and eight scoring workers. The
[boundary](../../src/search/spr_boundary.hpp) needs the undated
zero-transfer backend, η = 0, positive biological extinction, default cache
limits and no CPU or memory limit. A wall limit is allowed. Clade admission
adds positive D and L, complete observation, unit exposures, uniform origin,
ascertainment, finite incumbent and midpoint checks, no competing graft
scorer or root η profiling, and either no ranks or compact ranking.
[SPR checks](../../src/search/spr_clade.hpp) cover source lengths, isolated
identities, rate and weight ranges, maximum rate 100, nearest rounding
and gradual underflow. At least 960,000 remaining evaluations enable
LG certificates. The scorer identifies this path by the unrestricted
protein workspace, a certificate request and shared scoring activity.
The first filtered panel needs at least 120,000 placements, a finite
floor and no existing site cache to begin region reuse. Later panels
can be shorter. Independent lossless ranking has no such
activity. Local radius-four and medium scorers keep their dispatch.

* **Seed.** The ranked scan opens all floors for 1,024 positions. When the
  requested unfiltered batch has just one cut and no row cache yet,
  use the existing dense postorder partition for source preparation.
  Each lane owns whole nodes, with eight adjacent patterns per ordinary
  block. A node spanning lanes and every dependent ancestor wait for the
  barrier. Prepare all full rows and just the half rows on selected
  paths. Suppression still projects its own changed rows. Scoring and
  accumulation remain in the original order. A shorter worker team or
  a failed partition allocation leaves an exact preparation path.
* **Nested roots.** Previously the flat bank skipped disjoint 15–63-node
  subtrees. In a scratch profile, measurement of the panel starting at
  zero-based ordinal 641,024 still visited 79,872 internal nodes counted
  across blocks, including the root. The new walk visited 4,896.
  Use disjoint 15–79-node regions for dense worker ownership. Allowing
  40 tips per region frees slots for enclosing roots of 80–511 and
  512–4,095 nodes, collected in that order while space remains. The
  existing 256 MiB cap covers full rows and scale storage together.
  Order intervals by increasing start and decreasing end. Subtrees in
  postorder are nested or disjoint. A wholly inactive interval can supply
  its saved full root row, including its exponent and, when required,
  the original path scale. Advance past its interior while retaining
  the correct bank offset for every nested entry. A live interval still
  permits reuse of its inactive descendants. The dense partition itself
  never contains overlapping work.
* **First scoring block.** At the transition from measurement, count
  already rejected targets out of the density estimate once. The original
  sparse threshold is half the node count. Mark both children of every
  suppressed parent and all remaining targets, including open floors.
  An ancestor used only to propagate an outside message contains a live
  descendant, so it cannot be skipped. It reads no midpoint of its own.
  A dead path with no such descendant disappears in the ordinary backward
  walk before scoring. Every fused edge, stem, changed ancestor and
  residual weight still belongs to its own cut.
* **Scalar penalty lookup.** On the non-NEON path used by GCC 13.2 x86,
  test the original padded inequality every 64 patterns as in DNA.
  Each conditional code contributes a nonnegative downward-rounded
  integer. Even 8,192 times 65,535 fits in 32 bits. A prefix sum is at
  most the complete penalty, so subtracting it gives a ceiling at least
  as high as the previous ceiling. Only a strict loss can stop the
  lookup. Survivors finish the sum and remove each exact block once.
  The Arm byte-table kernel keeps its dense lookup. The 8,192-pattern
  and 128 MiB hint limits still apply.

Target penalties are applied only after measuring all blocks for a cut.
Nonfinite total ceilings disable early rejection. On guarded zero-edge
trees the existing incident mask, positive source and fused matrix checks,
path scale test at **every** site and whole-cut reopening on any uncertain
block still precede sparse scoring. A failed optional bank leaves ordinary
preparation. Only a complete pass publishes reusable rows or hints.
Failed speculation restarts at the canonical move. All caches belong to
one immutable source, pattern set and model. The patch changes no clade
or stem reconciliation bound, padding, 10⁻⁶ tie band, frozen cutoff,
ordered recheck, fitted replacement, exploration, deadline poll, cursor
charge or incumbent verification. J still sums log sequence likelihood
and log summed reconciliation likelihood with zero prior contribution.

## Matched work on the supplied start

Darwin 27 arm64, macOS 27.3.1, AppleClang 21.0.0, CMake 3.31.8,
C++20 Release, eight workers, no affinity, shared host. OpenMP and
OpenBLAS each used one thread. Processes ran serially, with no other
builds or checks from this trial during the timed comparisons. Each
repeated series used a BA warm-up then AB, BA, AB. All warm-ups
participated in parity checks. Wall seconds span process launch through
`wait4` using `monotonic_ns`. CPU is child user plus system seconds.
Peak GiB is Darwin `ru_maxrss` bytes divided by 2³⁰. Savings are
100 × (1 − median of within-pair B/A), excluding the warm-up.
All paired columns are A / B. Phase measurements are inclusive and
should not be added to process times.

### Ranked replay

Fresh 8/4/4 joint, sequence and reconciliation heaps started on the
original tree. Each process scored the open 1,024-move seed, then
20 consecutive 320,000-position panels with fixed clade grouping,
individual LG stem checks, survivor reconciliation and ordinary
contender rechecks. This tests the adaptive shortlist sizes without an
earlier branch fit or NNI. Filter is the sum of calls and result checks,
excluding grouping and canonical readout. Reuse covers panels 2–20.

| Order | Wall s | CPU s | Peak GiB | Filter s | Seed s | Panel 1 s | Reuse s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BA warm | 21.497 / 13.618 | 59.436 / 44.695 | 6.867 / 6.870 | 18.291 / 10.150 | 5.339 / 1.128 | 4.417 / 4.376 | 8.535 / 4.646 |
| AB | 21.743 / 16.013 | 58.437 / 47.293 | 6.869 / 6.869 | 18.533 / 12.291 | 5.378 / 1.416 | 4.327 / 5.780 | 8.827 / 5.095 |
| BA | 24.688 / 12.460 | 63.384 / 43.334 | 6.879 / 6.869 | 21.454 / 9.273 | 5.396 / 0.948 | 4.214 / 3.922 | 11.844 / 4.403 |
| AB | 26.202 / 14.931 | 63.818 / 45.872 | 6.886 / 6.868 | 22.877 / 11.664 | 5.621 / 1.182 | 4.612 / 4.967 | 12.644 / 5.516 |

All 8/8 runs returned 0. All retained 5,193 positions, dropped 6,395,831,
rechecked 11 and recorded 11 improvements. The ordered transcript digest
was `34a939e50cf3912b90cbefad232ad42e890500fe3d545a87206ae142f7cdaa40`.
It covers the winner, all three ordered heaps, the deduplicated list,
ordinals, flags and before/after scores of traced contenders. This prefix
has no exploratory or fitted placements. The separate audit below forces
both protections. Filter time fell 49.01% and seed time fell 78.98%.
Panel 1 rose 7.69% by paired median. The bank on this start contains
410, 67 and 7 roots at successive levels, 484 overall versus 486
previously. Full rows occupy 229.71 versus 230.66 MiB. Timings include
setup and shared load, so these data cannot attribute the first-panel
difference solely to the partition.

### Fixed CLI

The positive-loss control uses one round, fixed parameters, lengths and
root, radius zero, no staging or batching. At 1,619,997 evaluations the
1,600,000 charged SPR placements follow initialization and 19,996 NNIs.
An extra lookahead explains the 1,600,001 candidate counter. There is
no ranked seed in this control. Midpoint is `spr_midpoint_scoring`.

| Order | Wall s | CPU s | Peak GiB | Midpoint s |
| --- | ---: | ---: | ---: | ---: |
| BA warm | 18.726 / 17.267 | 52.308 / 48.397 | 6.729 / 6.741 | 7.969 / 6.790 |
| AB | 19.400 / 18.963 | 51.698 / 51.035 | 6.736 / 6.745 | 8.762 / 7.971 |
| BA | 14.926 / 13.303 | 49.255 / 44.304 | 6.742 / 6.733 | 6.098 / 4.618 |
| AB | 17.576 / 17.694 | 53.090 / 48.845 | 6.731 / 6.740 | 8.107 / 6.709 |

Paired savings were 17.24% midpoint, 8.00% CPU and 2.25% wall. The
process wall medians were 17.576 / 17.694 s. The small mixed wall
difference provides weak evidence by itself. All 8/8 processes returned
feasible exit 6 on `max-evaluations` with zero verification difference,
one accepted move, zero SPR accepts and J −4368839.401830725.
All had 1,599,090 dominated and 1,561,463 early targets. Early and
dominated counts overlap. Neither reduces the ledger.

Stdout matched each run record. A and B matched the complete search,
budget, scores, model, numerical reconciliation, final difference,
all 78 timing counters, tree with lengths, ordered search JSONL and
quality table. The tree and trace SHA-256 prefixes were `8b3100197ba8deae`
and `97c0057017ed2d60`. Each process emitted the same 1,005 warnings
about bounded search, traceback, refinement, assumed complete detection
and unused species lengths.

### One complete fixed round

A separate BA pair used the same fixed CLI and start with ceilings of
410,000,000 evaluations and 10,000 s. There was no dedicated warm-up.
Both processes finished **399,513,858 of 399,513,858** legal SPR
placements and stopped at `max-rounds` with feasible exit 6 after
399,533,855 evaluations. Both retained the same single accepted move,
zero SPR accepts, J −4368839.401830725 and zero final reconciliation
difference. All 78 counters matched, including 399,247,519 dominated
and 392,363,936 early targets. The same scientific fields, warnings
and file checks as in the short run matched within the pair.
The full trace hash starts with `de6739771d87c98b`. Independent
DendroPy 5.0.8 checks with one taxon namespace and forced unrooted
parsing gave raw RF 120 to truth and 2 to the start for both the short
and full outputs. Start-to-truth RF was 122.

| Arm | Wall s | CPU s | Peak GiB | Midpoint s |
| --- | ---: | ---: | ---: | ---: |
| A | 1177.172 | 2164.347 | 6.813 | 1105.462 |
| B | 497.912 | 922.569 | 6.858 | 438.827 |

B used 57.70% less wall time, 57.37% less CPU and 60.30% less
midpoint time in this pair. This control has no seed, so the saving
persists outside ranked initialization. The processes shared a host
with varying load and averaged 1.84 / 1.85 CPU seconds per
wall second. One pair cannot establish a typical ratio. Across all
18 timed processes there were no missing results, errors or timeouts.
The ten CLI returns are budget-limited, including the two completed
rounds. No convergence claim follows.

## Correctness and recovery

* **Unfiltered ranking.** On 1,601,024 placements I collected the
  ordinary unfiltered midpoint and independently evaluated summed
  reconciliation for each legal cursor position. I checked all three
  heaps against successive stable sorts, verified the protected band
  for each dropped row, and compared surviving midpoints, score
  components, flags and ordinals bitwise. The filtered replay dropped
  1,598,743, retained 2,281 and preserved six ordinary rechecks.
  The minimum rejection gap across the three cutoffs was
  0.000933999766858. The oracle and filtered transcript SHA-256 was
  `b52cf85a9e966fe0861ddd77d3c5afecadd1fc377d2c168a1ff746d03b3f7dfe`.
* **Last cuts.** Starting at zero-based ordinal 398,872,834, I reset
  the heaps and repeated the oracle check on the last 641,024 moves.
  A, B and unfiltered scoring matched on digest
  `d53bc125622fd0c413bb1df5e48eb3f7f0da4b76608392dae176b32f464b20ab`.
  Both filters dropped 624,802, retained 16,222 and rechecked six.
  The minimum rejection gap was 0.0396176377872. This separate window
  tests changed cuts without inheriting the earlier heap contents.
* **Generic lookup.** I also compiled each scorer without the Arm kernel
  and linked it before its own core archive. Both produced that same
  five-panel digest and counts. In a separate instrumented B run I
  recomputed the complete integer sum for every eligible target and
  required identical padded decisions and identical survivor penalties.
  Of 1,596,065 lookups, 1,197,661 stopped after a nonempty prefix,
  398,404 used every pattern and none stopped at zero. The prefixes
  avoided 373,528,064 of 1,225,777,920 table contributions before the
  audit recomputation. This is a lookup count, with no evaluation or
  timing credit. The generic run used the local compiler and CPU.
* **Independent survivor checks.** The [LG audit](../../benchmarks/streamed_spr/lg_survivors.cpp)
  checked every inherited midpoint and reconciliation in 150,000
  placements, stem ceilings, stable ranking, fitted and exploration
  protection, interruption and a replay reopening every 97th floor.
  X1-A kept 1,272 and checked 4,026 extra stems. Its early count was
  42,541. The 8,192-tip, 129-pattern ambiguity and isolated-zero
  self-test kept 1,350, checked 2,281 stems and protected all 30
  incident moves. Both ordered and generic self-tests reported 148,401
  early targets. Zero violations.
* **Regression.** The patched boundary test linked with A failed as
  expected at `Serial or incomplete LG seed`. B matched every open
  seed score, then checked 240,000 placements on changed cuts, exact
  and one-ULP ties, unknown residues, incident masks and interrupted
  table construction. It reopened a 4,096-position tail with a different
  live set. A conflicting ninth pattern protected the entire probe cut
  on a 120,000-position dense pass and after an interrupted sparse
  retry. The same test passed with the generic scorer.
* **Allocation faults.** A scratch-only owner-thread allocator denied
  one request per trial on the 8,192-tip, 19-pattern fixture. Denying
  the 16,383-byte live mask gave an exact serial seed and an exact
  eight-worker retry. Denying the 4,096 or 8,192-byte nested directory
  allocation, the 44,384-byte scale bank or the 3,595,104-byte full
  bank gave zero early targets on failure and 117,783 on retry.
  Denying the 311,296-byte hint table left early screening disabled
  on both calls, since sparse source rows cannot build that table.
  Each of these ten panel returns dropped 118,319 of 120,000 and passed
  every ordinary-score, open-floor and one-ULP comparison. No allocation
  hooks or instrumentation ship.

### Builds

The [patch](../../benchmarks/streamed_spr/late_lg_clades.patch) has
14 hunks and SHA-256
`4271313fd36ea892312d0b2dabdddf327a63740a6685e028e7728d3c580598e9`.
Clean application, independent reconstruction at the stated lines and
reverse application with zero fuzz were byte-exact. Only
`src/sequence/spr_likelihood.cpp` and `tests/unit/spr_boundary_tests.cpp`
changed among 229 files in src, include and tests. A comment was
adjusted after timing for patch compatibility. All 49 core objects and
the CLI main object from the fresh application matched measured B.
Applying [lg_rescore_integrated.patch](../../benchmarks/streamed_spr/lg_rescore_integrated.patch)
first or second reproduced identical sources with zero fuzz. Offset
applications produced scratch backup files. All 21 preserved specification
hashes matched.

| Release check | Passed | Wall s |
| --- | ---: | ---: |
| A original boundary | 1/1 | 32.64 |
| Fresh B native selection | 41/41 | 194.69 |
| Combined boundary | 1/1 | 56.29 |
| Combined reference selection | 4/4 | 11.69 |

No failures or skipped tests in these selections. Verification jobs
overlapped each other and supplied no performance comparison. The four
builds each emitted the same 100 compiler warnings, including 51 signed
conversions and 23 shadowed names. CTest reported no warnings. Reference
checks used Python 3.12.16, NumPy 2.5.4, SciPy 1.18.1 and jsonschema
4.26.0. Exact X1 covered 4,280 topology and parameter combinations.
The largest independent error in 15 fixed FreeRate cases was
1.88 × 10⁻⁹. Two exploratory `time -l` wrappers returned 1 after a
denied kernel statistics query despite successful drivers. All timing
comparisons used fresh `wait4` runs.

## Reproduction

Verify `inputs.tar.gz` SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`
before extraction. Use an empty private DATA directory, reject absolute
paths, parent traversal and nonregular members, and extract with Python
3.12 tarfile's data filter. All 30 files matched `input_inventory` in
[the Linux receipt](handoff-linux-20261225.json). The read-only hour
plan matched SHA-256 `cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6`.

Run from the supplied snapshot. A, B and C are fresh scratch copies,
OUT is empty, CM is the CMake 3.31.8 bin directory and BG is the pinned
CPU BEAGLE source at `615c85312953c7febffc0d79b213d060e5302412`.
Use the supplied development interpreter as PY. For Linux replication
use GCC 13.2 with eight assigned physical Xeon cores and the
[Linux build settings](handoff-linux-20261225.md#builds-and-reproduction).

```sh
set -e
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
trial=benchmarks/streamed_spr
patch -d "$B" -p1 -F0 < "$trial/late_lg_clades.patch"
patch -d "$C" -p1 -F0 < "$trial/lg_rescore_integrated.patch"
patch -d "$C" -p1 -F0 < "$trial/late_lg_clades.patch"
build_trial() {
    source_dir=$1
    build_dir=$OUT/$2
    references=$3
    shift 3
    "$CM/cmake" -S "$source_dir" -B "$build_dir" -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_TESTING=ON -DAIOI_BEAGLE_SOURCE_DIR="$BG" \
        -DAIOI_ENABLE_REFERENCE_TESTS="$references" "$@"
}
build_trial "$A" A OFF
build_trial "$B" B OFF
build_trial "$C" C ON -DPython3_EXECUTABLE="$PY"
for arm in A C
do
    "$CM/cmake" --build "$OUT/$arm" --parallel 4 --target aioi aioi_spr_boundary_tests
done
"$CM/cmake" --build "$OUT/B" --parallel 4
native='spr|candidate|sequence|memory_budget|cpu_budget|streaming_allocation|progress|timing|aa_correctness|model_correctness|dtl_graft|reconciliation_reuse|tree_workspace|inside_reuse|root_stream|native_workspace|shared_root|optimizer_workspace|native_leaf_projection|recipient_nni|budget_|ml_bounds|analysis_contract|x1_scope|rate_reuse'
refs='^(model_transfer_reference|x1_exact_reference|aa_cli_independent_reference|free_rate_independent_reference)$'
run_selection() {
    "$CM/ctest" --test-dir "$OUT/$1" --parallel 2 --output-on-failure --no-tests=error -R "$2"
}
run_selection A '^spr_boundary$'
run_selection B "$native"
run_selection C '^spr_boundary$'
run_selection C "$refs"
```

Generate the two readers in scratch using the
[existing replay protocol](wide-spr-certificates-20261225.md#ranked-fixed-source-replay).
The driver's `base` argument selects fixed grouping on **both** arms.
No benchmark source in the project changes.

```sh
"$PY" - "$trial" "$OUT" <<'PY'
from pathlib import Path
import sys
src, out = map(Path, sys.argv[1:])
s = (src / 'clade_hierarchy.cpp').read_text()
ctor = 'SprSequenceLikelihood batch(x.gene,seq.compressed_patterns(),x.model,0,workers);'
s = s.replace(ctor, 'SprScoringActivity activity; ' + ctor[:-2] +
              ',&activity); batch.enable_lg_certificates();')
s = s.replace('frozen.floors(*bound,panel,floors)',
              'frozen.floors(*bound,panel,floors,{},true)')
s = s.replace('r.filter+=monotonic_seconds()-filter_start;',
              'const auto delta=monotonic_seconds()-filter_start; r.filter+=delta; '
              'std::cerr<<std::setprecision(12)<<first<<" "<<delta<<"\\n";')
(out / 'rank.cpp').write_text(s)
s = (src / 'lg_survivors.cpp').read_text()
s = s.replace('const auto ready=monotonic_seconds();',
              'batch.enable_lg_certificates(); const auto ready=monotonic_seconds();')
s = s.replace('const auto done=monotonic_seconds();',
              'const auto done=monotonic_seconds(); auto early=timing.counters()['
              'static_cast<size_t>(TimingCounter::spr_lg_early_targets)]; '
              'std::cout<<"early="<<early<<" "; if(audit)check(early>0,"no early LG drops");')
(out / 'audit.cpp').write_text(s)
PY
link_reader() {
    "${CXX:-c++}" -std=c++20 -O3 -DNDEBUG -I"$1/include" -I"$1/src/search" \
        -I"$1/src/sequence" -I"$trial" "$OUT/$3.cpp" "$OUT/$2/libaioi_core.a" \
        -L"$OUT/$2/lib" -lhmsbeagle -Wl,-rpath,"$OUT/$2/lib" -pthread -o "$OUT/$2-$3"
}
link_reader "$A" A rank
link_reader "$B" B rank
link_reader "$B" B audit
"$OUT/B-audit" --self-test
"$OUT/B-audit" "$DATA/large-x1-a-aa" 150000 audit
```

For the unfiltered audit include `rank.cpp` in a scratch main with its
original main renamed. Use the following body for DIR in `argv[1]`.
The existing `scan` checks each row, each skipped run and the stable
sorts whenever it receives the row vector. Repeat with `398872834,641024`
in place of `0,1601024` for the last cuts and compare with
`"$OUT/A-rank" "$DATA/large-x1-a-aa" aa 398872834 641024 base 8`.
For the generic kernel check, compile `src/sequence/spr_likelihood.cpp`
separately with `-std=c++20 -O3 -DNDEBUG -DAIOI_NATIVE_AVX20_ENABLED=0`
and the same include paths, without the ordered Arm definition. Link
this object before the core library and replay `aa 0 1601024 base 8`.

```cpp
const auto x=load(argv[1],"aa");
Window w(x.gene,0,1601024);
std::vector<Row> rows;
const auto exact=scan(x,w,Arm::exact,&rows);
check(rows.size()==w.count,"Short oracle");
const auto filtered=scan(x,w,Arm::base,&rows);
check(filtered.digest==exact.digest,"Science digest mismatch");
```

Use absolute OUT and DATA paths. Each timed process gets a fresh output
directory. The CLI arguments come from the same fixed positive control
as the earlier Linux trial. On Linux convert peak KiB to GiB with 2²⁰.

```sh
"$PY" - "$OUT" "$DATA" <<'PY'
from pathlib import Path
import json, os, sys, time
out, data = map(Path, sys.argv[1:])
plan = json.loads(Path('docs/validation/clade-linux-20261224.json').read_text())
case = 'large-x1-a-aa'
os.chdir(data)
for kind, orders in [('rank', ['BA','AB','BA','AB']),
                     ('cli', ['BA','AB','BA','AB']), ('full', ['BA'])]:
    ref = None
    for i, order in enumerate(orders):
        for arm in order:
            dest = out / (kind + str(i) + arm)
            dest.mkdir()
            if kind == 'rank':
                cmd = [str(out / (arm+'-rank')), str(data / case), 'aa',
                       '0', '6401024', 'base', '8']
            else:
                cmd = plan['cli_plan_examples'][case].copy()
                cmd[0] = str(out / arm / 'aioi')
                def opt(key, value):
                    cmd[cmd.index('--'+key)+1] = str(value)
                for k in ['prefix','progress-log','profile-timing']:
                    opt(k, dest / Path(cmd[cmd.index('--'+k)+1]).name)
                par = dest / 'dtl.json'
                par.write_text(json.dumps(dict(duplication=2.20077,loss=1.564,transfer=0.0)))
                opt('dtl-parameters', par)
                opt('max-evaluations', 1619997 if kind == 'cli' else 410000000)
                opt('max-wall-seconds', 2400 if kind == 'cli' else 10000)
            with (dest/'out').open('wb') as f, (dest/'err').open('wb') as g:
                start = time.monotonic_ns()
                pid = os.posix_spawn(cmd[0], cmd, os.environ, file_actions=[
                    (os.POSIX_SPAWN_DUP2, f.fileno(), 1),
                    (os.POSIX_SPAWN_DUP2, g.fileno(), 2)])
                _, status, u = os.wait4(pid, 0)
                wall = (time.monotonic_ns()-start)*1e-9
            rc = os.waitstatus_to_exitcode(status)
            print(dest.name, rc, wall, u.ru_utime+u.ru_stime, u.ru_maxrss, flush=True)
            if kind == 'rank':
                row = dict(x.split('=') for x in (dest/'out').read_text().split())
                assert rc == 0 and row['tested']=='6401024' and row['violations']=='0'
                obs = [row[k] for k in ['digest','dropped','survivors','finite','rechecks']]
            else:
                def file(s):
                    return next(dest.glob('*.'+s))
                j = json.loads(file('run.json').read_text())
                t = json.loads((dest/'timing0.json').read_text())
                assert j == json.loads((dest/'out').read_text())
                assert j['exit_code'] == rc == 6 and j['scores']['feasible']
                assert abs(j['final_reconciliation_log_difference']) < 1e-6
                assert j['search']['evaluations'] == (1619997 if kind=='cli' else 399533855)
                assert j['search']['stop_reason'] == ('max-evaluations' if kind=='cli' else 'max-rounds')
                obs = [j[k] for k in ['model','scores','search','search_budget','warnings',
                       'numerical_reconciliation','final_reconciliation_log_difference']]
                obs += [file(s).read_bytes() for s in
                        ['gene_tree.nwk','search.jsonl','species_quality.used.tsv']]
                obs.append(t['counters'])
                print(t['phases']['spr_midpoint_scoring']['inclusive_seconds'])
            if ref is None:
                ref = obs
            assert obs == ref
PY
```

### Focused sanitizer check

The first scratch harness linked an instrumented test and scorer
against an ordinary core. ASan reported a container overflow while
growing the postorder vector during fixture setup, before the SPR
workspace existed. A minimal control using the unmodified A sources
and just fixture construction, tree copy and `postorder` reproduced
the same report. Both mixed binaries aborted with exit 134. Their logs
included 90 and 87 symbolizer warnings respectively. Mixing libc++
vector annotations across translation units makes these runs unreliable.

The consistent build used ASan and UBSan throughout the core and BEAGLE.
The focused driver and ordered scorer used the same instrumentation
without suppressions. Both LG checks passed in a single process with
exit 0, no runtime warnings and no findings. The core build repeated
the 100 existing compiler warnings. The following commands reproduce
the focused check on Apple arm64 after the Release builds.

```sh
"$CM/cmake" -S "$B" -B "$OUT/san" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
    -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_SANITIZERS=ON
"$CM/cmake" --build "$OUT/san" --parallel 4 --target aioi_core
cat > "$OUT/focused.cpp" <<'CPP'
#define main boundary_main
#include "spr_boundary_tests.cpp"
#undef main
int main() {
    Fixture x(8192);
    lg_certificates(x);
    lg_scale_retry(x);
    std::cout<<"LG seed, blocked scores, reopened targets and uncertain scale passed\n";
}
CPP
c++ -std=c++20 -O3 -DNDEBUG -DAIOI_ORDERED_APPLE_TRANSITION=1 \
    -DAIOI_NATIVE_AVX20_ENABLED=0 -fsanitize=address,undefined \
    -fno-sanitize-recover=all -fno-omit-frame-pointer -I"$B/include" \
    -I"$B/src/search" -I"$B/tests/unit" "$OUT/focused.cpp" \
    "$B/src/sequence/spr_likelihood.cpp" "$OUT/san/libaioi_core.a" \
    -L"$OUT/san/lib" -lhmsbeagle -Wl,-rpath,"$OUT/san/lib" -pthread -o "$OUT/focused"
"$OUT/focused"
```

## Limits and next run

Measure paired GCC 13.2 Release runs on the same eight physical Xeon
cores with identical inputs and funding. Include the first dense panel,
reused panels and total time. Check within-host parity before comparing
times. The generic arithmetic check supplies no AVX performance
measurement. Fitted boundary states were unavailable here. The full ML
schedule, Linux comparisons, full suite, standing five-method comparison
and implementation status remain with the integrating run. No long
sanitizer runs were performed.
