# Reusing measured paths in wide LG+R4 SPR scans

26 December 2026 JST · 0.1.62-dev · snapshot `8b63e57c` · M4/M6 ·
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16 ·
RQ-08–12, RQ-16–18, RQ-20

**The fitted lossless replay benefited most.** On this Mac the 19
repeated panels took 50.10% less wall time across two paired repeats.
The whole 9.76 million-position replay used 17.73% less CPU and 16.28%
less wall time with a 0.156 GiB increase in median peak RSS. The wall
result varied substantially by run order.

**There is no demonstrated full-scan wall gain.** The complete positive-loss
round used 9.73% less CPU but took 14.64% longer under varying host load.
The short positive-loss ranking repeats also showed no wall advantage.
Treat this patch as a candidate for controlled Linux evaluation. Prioritize
the fitted path and test the value of retaining the changed rows separately
on the positive-loss path before adopting both.

The [standalone patch](../../benchmarks/streamed_spr/wide_lg_stream_reuse.patch)
changes only `src/sequence/spr_likelihood.cpp` and
`tests/unit/spr_boundary_tests.cpp`. A is the supplied snapshot. B applies
only this patch. The patch applied with `patch -p1 -F0` in fresh scratch,
reversed to both original files byte for byte, and reapplied without
offsets, fuzz or rejects. All reported B timings used this scorer. After the
suite I moved a comment beside its original test and reran the boundary
test. The executable statements stayed identical.
Patch SHA-256 is `acc1a49afb1e13355e1e5a2e5595fd0d686b21dcc20f8c111c3ff03778f8bbd0`.

## What the profiles show

A already includes the work from `b83bdcee`, `4001ccfb` and `f7490b23`.
The [original endpoints](handoff-endpoints-20261226.md) predate the
[isolated-zero guard](lg-rescore-integrated-20261226.md) and
[nested clades](late-lg-clades-20261226.md). The supplied newer Linux
profiles for X1-A on eight Xeon 6966P-C cores show the following distinct
workloads. Values within each row follow the order of the named records.
All times are inclusive seconds. The phases overlap.

| Linux evidence, newer arm | Process wall | SPR midpoint |
| --- | ---: | ---: |
| `both/clg-summary`, fixed start, full0 through full2 | 397.42, 384.57, 383.30 | 309.91, 299.81, 298.48 |
| `joined-summary`, fitted tree, 500M, AB then BA | 567.41, 618.57 | 500.06, 547.02 |
| `both/clg-summary`, default ML, BA then AB | 6023.16, 5567.73 | 3552.11, 3209.20 |

These runs motivated the choice of kernels. They supply no B timings.
The final tree has three isolated identities and 13 incident edges.
The [prior round replay investigation](spr-round-replay-20261226.md)
also found a change in the LG mixture between passes. A repeated ordinal
alone cannot identify a sequence score. All reuse here stays within a single
immutable source tree, branch assignment, pattern set and substitution
model. A cut's changed rows have an even shorter lifetime of one panel.

In scratch copies of A, I timed preparation and worker dispatch inside
each site block. On the fitted endpoint, original inside rows and scales
took 9.486 and 4.377 of 18.021 s of measurement in panels 2–20,
excluding the seed. Inside preparation took 14.309 of 25.278 s of
the subsequent exact passes. On the positive-loss ranked start the
same panel numbers spent 9.041 of 15.452 s in exact cut dispatch.
These single instrumented profiles include waits. They locate the
work and are excluded from timing comparisons. The positive-loss
profile ran 30 filtered panels, with the first 20 used here.

I also counted visits and projections in scratch copies of A and B.
In the fitted replay, source traversal dominated measurement. After
the unfiltered 160,000 seed and first filtered 480,000 panel, A rebuilt the flat
region frontier on every measurement. The cut sites and residuals changed
but almost all those original subtrees were identical. In the positive-loss
scan A already used nested regions. Here many changed ancestors were
themselves scored targets. Sharing only the outside rows for propagation
left most of that cost in place. A trial retaining 64 MiB of ordinary
source rows also showed little CPU separation on the ranked start, so
the patch leaves it out.

| Scratch count, units of eight adjacent sites | A | B | Reduction |
| --- | ---: | ---: | ---: |
| Fitted, measurement, internal source visits in 19 reused panels | 1,561,920 | 110,784 | 92.91% |
| Fixed start, exact, changed ancestors and outside projections in 20 panels | 2,940,928 | 1,875,715 | 36.22% |
| Fixed start, exact, original internal full and half projections in 20 panels | 1,179,745 | 1,152,662 | 2.30% |
| Fixed start, sum of 20 per-panel maxima of individual cut outside projections | 955,951 | 913,923 | 4.40% |

The fitted row counts internal nodes including the root in the measuring
postorder, before dividing it among workers. It excludes the first dense
table build. The fixed rows use the CLI below with 6,419,997 evaluations.
Both builds returned feasible exit 6 at the evaluation ceiling with the
same 6,400,001 proposal count including lookahead, 6,396,199 dominated
placements and 6,283,582 early targets. All 78 timing counters, scientific
outputs and trace agreed. The changed-path count excludes the fused sibling
inside. Count full and half separately on the ancestor walk, one full for a
propagation edge, one half per ordinary scored edge and one additional
full per scored internal edge. A shared outside step costs two projections
once per block, with no new projection for a consumer. The original
internal count excludes the root and tips. Counts omit products, sums,
memory traffic, readout and waits. They are measures of work and give
no whole-process speed ratio. Timings below use uninstrumented builds.

For the last row, sum each cut's ordinary outside projections across
blocks, take the maximum over cuts within that panel and sum the
maxima. Exclude shared preparation and changed inside rows. The
largest cut per panel still accounted for 62.23% of B's individual
outside projections in aggregate, up from 44.07% in A. This count
does not measure idle time. It explains why total arithmetic alone
is a poor predictor for a team that assigns each cut to one worker
per block. Next, record the longest lane and barrier waits per block.
If one cut dominates, split its independent target subtrees at a
prepared outside row while preserving per-target site and sum order.

## Dispatch and correctness

* The two [search callers](../../src/search/nni.cpp) are the clade boundary
  and independent lossless sequence shortlist. The former has shared
  scoring activity, T = η = 0 and positive extinction. The latter can
  have positive η, with T = L = 0 and complete detection. It still ranks
  impossible reconciliations by sequence. Production requests LG certificates with
  at least 960,000 remaining charges, finite preceding midpoints and the
  existing clade or supported lossless checks. The initial lossless
  ranking must fund the full neighborhood. Both keep the existing full-pattern,
  unrestricted, large-tree and LG+R4 gates. The
  [source checks](../../src/search/spr_clade.hpp) include a rooted
  tree, round-to-nearest, gradual underflow, rate and weight limits,
  positive branch bounds and isolated zero edges away from the root.
* The workspace requires at least 8,192 tips, eight requested workers after
  scratch sizing, a filtered panel, no ordinary projection cache, no explicit
  CPU or memory cap, and a scale guard on sources containing zero edges.
  The first filtered panel needs at least 120,000 selected moves to
  start region reuse. Short tails can reuse the bank. The new path
  additionally needs certificates, a complete traversal, at most 8,192 patterns
  fitting the existing 128 MiB code limit and only singleton masks. The
  one-time mask check polls every 64 patterns. Ambiguity or gaps retain
  the original dispatch after this check. Radius four, DNA, medium trees and unrestricted
  unfiltered seeds retain their scoring paths.
* The independent scan now uses the boundary's nested postorder regions
  under the existing 256 MiB cap. A skipped interval restores the complete
  original projected root row and its scale when needed. Dense ownership
  still uses disjoint intervals. On sparse measurement, each lane walks
  all dependencies for its sites and computes their scales before the same
  barrier. The non-NEON conditional penalty loop can stop every 64
  patterns once the strict padded comparison loses. All contributions
  are nonnegative downward-rounded integers. A prefix gives a weaker
  reduction than the complete sum. Arm retains its byte lookup.
* Every changed full projection already computed in measurement belongs
  to one fused sibling or one ancestor below the root. For eight active
  cut workers with region reuse, assign complete cuts disjoint slices of
  a 160 MiB optional bank. Offset each block by its original pattern
  index times the cut's row count. Reserve padding for the last partial
  block. The exact pass may visit blocks in another order or assign a cut
  to another worker. Only a completed measuring pass can supply its rows.
  Cut views disappear on cancellation or replacement. Cuts that do not fit,
  or a failed allocation, use ordinary worker scratch. Midpoint rows on
  this path still use the changed children and the actual half matrix.
* Above the suppressed parent the outside conditional depends only on
  the parent's outside and the opposite, unchanged sister. Compute the
  union of those paths parent first once per exact block, including
  full and half projections and exponents. Each worker copies the full
  outside for propagation and uses the half row only for a scored edge.
  The fused sibling is excluded. The two buffers each hold at most
  4 MiB of rows. Use the individual walk if paths do not overlap, the union
  is too deep or an allocation fails. Shared paths keep both children of each
  original cut parent live even if that cut just finished.
* The sparse walk marks surviving midpoint edges even when their total
  multiplicity across cuts is large. A propagation-only ancestor has a
  live descendant. Its own midpoint is unnecessary. The original
  incident mask, matrix checks, every-site scale tests, whole-cut
  reopening, ordered block addition, stable ties, exploration, refitted
  proposals, deadline polls and ordered charging still apply. No
  screening decision changes the selection policy. Final acceptance
  still uses the sequence log likelihood and log summed reconciliation
  likelihood with the same model. No new likelihood approximation,
  worker pool, public option or timing counter is introduced.

## Matched results on macOS arm64

AppleClang 21.0.0, Darwin 27.3.0, CMake and CTest 3.31.8, C++20
Release and CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`.
Eight scoring workers, no affinity, shared host, one OpenMP and one
OpenBLAS thread. All X1-A runs use 10,000 genes in 1,000 species and
768 distinct patterns from the 768 ungapped sites. Fresh processes
were timed from launch through `wait4` with a monotonic clock. CPU
is child user plus system seconds. Peak is Darwin `ru_maxrss` bytes
divided by 2³⁰. Setup, readout and exit are included in process times.

### Complete positive-loss round

One AB pair, no dedicated warm-up. The commands were consecutive across
builds, with separate diagnostic and build work overlapping parts of each
run on this shared machine. The CPU-to-wall ratios show the limited
concurrency achieved here. These are descriptive process measurements.
Use the serial repetitions below for paired estimates.

| Build | Wall s | CPU s | Peak GiB | SPR midpoint s | CPU / wall |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 976.955 | 1009.709 | 6.682 | 860.755 | 1.034 |
| B | 1120.020 | 911.509 | 6.801 | 966.576 | 0.814 |

B used 98.200 s less CPU (9.73%) but took 143.065 s longer
(14.64%). Midpoint wall increased 105.821 s (12.29%). Peak RSS
rose 0.119 GiB. The measurements do not establish a full-scan wall
gain. Lower effective CPU occupancy during B does not by itself
distinguish host load from memory traffic or worker waits.

Both processed **399,513,858 of 399,513,858** legal placements.
They charged 399,533,855 evaluations and completed one round with
one accepted move and zero SPR accepts. Both were feasible partial
returns at `max-rounds` (exit 6). There were no failed, missing or
timed-out processes. The common sequence score was −4343776.212014248,
log summed reconciliation −25063.189816477836, prior zero and
J −4368839.401830725. Final reconciliation difference was zero.
DendroPy with a shared taxon namespace and forced unrooted parsing
gave raw RF 120 to truth and 2 to start in both builds, versus 122
from start to truth.

Each stdout JSON matched its run file. Model, scores, search, search
budget, numerical reconciliation, all 1,005 warnings and all 78 timing
counters matched across builds, including 399,247,519 dominated and
392,363,936 early targets. The warnings include complete detection
for each of 1,000 species and the heuristic search limitation. The tree
with lengths, raw trace and used quality file matched byte for byte
(SHA-256 prefixes `8b3100197ba8deae`, `de6739771d87c98b` and
`1e75b6f215d73e31`).

### Repeated prefixes

The two ranking readers time prefixes of fully funded enumerations with the actual 8/4/4
heaps, panel cutoffs, lookahead, reconciliation of survivors and ordered
readout. They do not include a branch refit or the preceding NNI search.
Every process ran serially with no other build, test or measurement
from this trial. A / B columns keep the build order fixed. Order gives
execution order. Warm pairs participate in correctness checks only.
Saved is 100 × (1 − median of the two within-pair B/A ratios).
Negative values mean B used more. Peak and time medians are separate.
Midpoint in the first ranking table is the reader's filter interval, including
call checks. The other tables use the inclusive timing counter. Reuse
excludes the open seed and first filtered panel. Compare within rows.

#### Positive loss on the original start

| Order | Wall s | CPU s | Peak GiB | Midpoint s | Seed s | First filtered s | Reused panels s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BA warm | 22.900 / 25.429 | 46.428 / 45.967 | 6.876 / 6.998 | 18.275 / 20.326 | 1.718 / 1.822 | 7.173 / 7.936 | 9.384 / 10.568 |
| AB | 19.249 / 19.490 | 47.724 / 46.626 | 6.872 / 6.995 | 15.279 / 15.397 | 1.333 / 1.387 | 6.222 / 6.383 | 7.724 / 7.627 |
| BA | 17.878 / 18.467 | 45.576 / 46.388 | 6.867 / 6.992 | 14.212 / 14.674 | 1.360 / 1.308 | 5.754 / 5.809 | 7.098 / 7.558 |
| Median | 18.564 / 18.978 | 46.650 / 46.507 | 6.870 / 6.994 | 14.746 / 15.036 | 1.347 / 1.347 | 5.988 / 6.096 | 7.411 / 7.593 |
| Saved | -2.27% | +0.26% | -1.81% | -2.01% | -0.10% | -1.77% | -2.61% |
| B lower | 0/2 | 1/2 | 0/2 | 0/2 | 1/2 | 0/2 | 1/2 |

The reader opened 1,024 positions and ranked 20 panels of 320,000,
for 6,401,024 of 399,513,858 legal positions. All six runs agreed on
6,395,831 drops, 5,193 survivors, 11 improving rechecks, no exploration
or branch fitting and digest
`34a939e50cf3912b90cbefad232ad42e890500fe3d545a87206ae142f7cdaa40`.
The ordered digest and counts check parity across builds. The separate
unfiltered check below verifies individual scores on a shorter prefix.
B took more wall time in both measured pairs. CPU and repeated panel
wall times moved in opposite directions between pairs.

#### Lossless on the fitted endpoint

| Order | Wall s | CPU s | Peak GiB | Midpoint s | Seed s | First filtered s | Reused panels s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AB warm | 56.920 / 34.460 | 123.176 / 100.814 | 6.795 / 6.943 | 52.136 / 30.010 | 19.238 / 13.350 | 9.902 / 7.270 | 22.996 / 9.390 |
| BA | 39.673 / 38.955 | 123.014 / 101.475 | 6.793 / 6.946 | 34.603 / 32.799 | 15.349 / 17.416 | 6.288 / 7.316 | 12.966 / 8.068 |
| AB | 53.448 / 37.016 | 126.054 / 103.429 | 6.793 / 6.952 | 47.353 / 32.007 | 15.270 / 16.428 | 9.329 / 7.027 | 22.754 / 8.553 |
| Median | 46.561 / 37.985 | 124.534 / 102.452 | 6.793 / 6.949 | 40.978 / 32.403 | 15.309 / 16.922 | 7.808 / 7.171 | 17.860 / 8.310 |
| Saved | +16.28% | +17.73% | -2.29% | +18.81% | -10.52% | +4.16% | +50.10% |
| B lower | 2/2 | 2/2 | 0/2 | 2/2 | 0/2 | 1/2 | 2/2 |

The reader opened 160,000 positions then ranked 20 panels of 480,000,
for 9,760,000 of 399,516,060 legal positions. Across all six runs, each panel matched on
counts. In total there were 9,593,703 drops, 166,297 survivors including
the seed, 9,461,755 early targets and 7,536 finite reconciliations.
All runs retained 12 entries, with no rechecks or improvements at
J −4208431.1803884832. The ranking hash was
`2219acacd94d2b1784e686ed7316815e7e836f62b89f3c4c9d0ead984bc5ebb2`
and the trace hash was
`c69b6d263f71ca389db55d0d445d2b359a0bfb003a20b4d9db05115ded4f639a`.

Repeated panels saved 37.78% and 62.41% wall time in BA and AB.
Process CPU savings were close at 17.51% and 17.95%. Whole-process
wall savings ranged from 1.81% to 30.74%. The unchanged open seed
was slower in B in both pairs. The first filtered panel had mixed
results. There were 12/12 successful reader processes across the
two streams, including warm-ups, with no missing, failed, partial or
timed-out runs.

#### Fixed positive-loss CLI prefix

| Order | Wall s | CPU s | Peak GiB | Midpoint s |
| --- | ---: | ---: | ---: | ---: |
| BA warm | 22.529 / 32.430 | 54.015 / 56.046 | 6.756 / 6.756 | 10.809 / 16.267 |
| AB | 20.093 / 22.908 | 56.622 / 56.187 | 6.755 / 6.760 | 9.997 / 11.234 |
| BA | 28.564 / 27.161 | 57.789 / 58.479 | 6.764 / 6.760 | 15.312 / 13.866 |
| Median | 24.329 / 25.034 | 57.205 / 57.333 | 6.760 / 6.760 | 12.654 / 12.550 |
| Saved | -4.55% | -0.21% | -0.01% | -1.47% |
| B lower | 1/2 | 1/2 | 1/2 | 1/2 |

Change only `--max-evaluations` in the complete scan command to
`6419997` and use fresh output directories. This exercises 20 filtered
panels from the CLI, including the preceding NNI work in process time.
Each of the six runs stopped at exactly 6,419,997 charges with a feasible
partial result and exit 6 at `max-evaluations`. All matched the counting
run on objective, tree, trace, quality file, 1,005 warnings, 78 counters
and the other fields checked for the full scan. This includes 6,400,001
SPR candidates with lookahead and 6,396,199 dominated placements.
There were no missing, failed or timed-out processes. Both CPU and
midpoint wall changed direction with order. This prefix provides no
evidence of a reliable speedup on the positive-loss path.

## Checks and limits

* Release builds succeeded. The native baseline passed `spr_boundary`
  and B passed 41/41 selected native tests without skips.
  B passed 4/4 selected development oracles
  covering model transfer, exact X1, independent AA and FreeRate.
  The development environment supplied Python 3.12.16, NumPy 2.5.4,
  SciPy 1.18.1 and jsonschema 4.26.0. A, B and the reference build
  each produced the same 100 compiler warnings by message, including
  existing conversions and shadowing. CTest logged no warnings. All 21 preserved
  specification files matched their SHA-256 manifest.
* The added native regression compares 120,000 placements on 8,192
  tips against unfiltered scores for both clade activity and independent
  ranking. It exercises an isolated identity, five blocks including
  three final sites, exact ties, reopening distant and ancestral targets,
  interruption while scoring and retry. Existing gappy fixtures retain
  their dispatch. An initial scratch test reused a static fake-clock
  counter across its two cases. Resetting it before each budget restored
  the intended interruption in both cases.
* The positive-loss reader independently scored 641,024 unfiltered
  rows on B. All 1,722 survivors and 639,302 rejections passed the
  row checks, stable ranks and digest comparison (`93715ccba50ab483`
  prefix). The open seed comprised 1,024 of those survivors. No
  contender needed a recheck in this prefix.
* The fitted reader wrote 1,120,000 unfiltered doubles from A. B matched
  each retained value bitwise and each rejection lay strictly below
  its own floor. It rejected 959,363 positions and retained 160,637,
  including the open seed. The reader found 791 finite reconciliations
  and 950,872 early eliminations. The final 11 entries, ordered ranking
  and trace matched. Both processes exited 0.
* A separate native endpoint search funded 500 million evaluations
  and used a synthetic wall clock that expired after 2,240,000
  `spr_candidates` events. Lookahead and ordered readout both count
  here. Both saw 2,240,001 events, 1,139,997 topology candidates
  including NNI, 1,491,932 evaluations, 78 branch updates and zero
  accepted topology moves. Both eight-worker runs reported
  959,312 dominated decisions, 937,366 early targets, three identities,
  identical tree and trace digests and `max-wall-seconds`. The independent cold
  objective was −4208431.1803874532 in each case with zero printed
  difference. Both diagnostic programs exited 0. This verifies a
  counted stop and incumbent, without estimating wall-clock overshoot.
* The unchanged-path Mosaic AA control has 275,518 gaps in 7,680,000
  cells. Using the same fixed positive-loss reader over 641,024 positions,
  both processes returned 0 with 4,582 survivors and identical digest
  `3dc1660b1517b5d24e130cce18927857b398ae1e66250809a5a4f12cb7258fdd`.
  Wall was 40.915 / 35.221 s, CPU 37.025 / 37.632 s and peak
  6.802 / 6.808 GiB. This single check under varying load supports
  parity only.
* Three scratch fault modes exercised the allocation paths.
  All 18 injected failures were handled, six per site, with the native
  score and deadline assertions intact. A separate scalar build passed
  the same LG test. The 120,000-position scalar resource control retained
  917 bitwise-identical scores under defaults, an explicit CPU budget
  and an explicit memory plan. Early counts were 118,733 / 0 / 0 and
  worker counts were 8 / 8 / 4. All drops passed the unfiltered check.

The comparison isolates fixed LG midpoints. It does not time a complete
all-root ML search or infer a new endpoint, accuracy gain or convergence.
The historical 22-round fitted trajectory has no per-scan entry states
here. In particular the fitted diagnostic starts from the returned tree.
The fixed positive control starts from the original input. Never combine
their ratios or extrapolate a total from overlapping phases.

On Linux, repeat both fixed workloads on the same eight physical cores
with matching GCC 13.2 flags and pinning. Check complete inventories,
survivor and rejection parity, total CPU, midpoint wall and maximum RSS.
Measure the open seed separately from measurement and later blocks. In
particular test the 160 MiB path bank against recomputation under shared
memory pressure. A long cut can still determine a block's completion
time. Short scans can pay setup costs without amortizing them.
Linux AVX performance, full suites, the standing five-method comparison
and implementation status remain with the integrating run. No sanitizer
runs were performed in this bounded trial.

## Reproduction

Use private, separate scratch directories and the supplied project copy.
The input archive SHA-256 was
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`.
All 30 files matched the [Linux inventory](handoff-linux-20261225.json),
ordered digest `2120d1def46b6a8b52377736a9bd2e0bfd1da9be22c1fef72b44f9c368ebc538`.
The hour plan matched `cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6`.
The replay archive SHA-256 was
`071bc2f564739299aa3508928ba8094896da5ca1cbaea7d18133c355c434f311`.
I checked the compressed input digest before extraction and verified all
24 replay members in memory against `replay.sha256` before writing any.
Reject absolute paths, parent traversal, duplicates, links and special
members. Write regular files exclusively into separate empty directories
and recheck the bytes. The endpoint tree digest starts `0dd3af4f2bab`.
The supplied final model agreed with the replay D/T/L, η, rates and
weights used by the endpoint reader.

Use clean A and B source directories, an empty OUT, the CMake bin
directory CM, pinned BEAGLE source BG, the supplied Python 3.12.16
interpreter PY and its approved dependency paths. DIR and END are the
respective extracted `large-x1-a-aa` input and replay directories.
Use absolute paths. Python is used only for development checks and
measurement.

```sh
set -eu
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$DTLX_PY:$COMMON_PY"
patch -d "$B" -p1 -F0 < "$A/benchmarks/streamed_spr/wide_lg_stream_reuse.patch"
build_arm() {
    "$CM/cmake" -S "$1" -B "$OUT/$2" -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
        -DAIOI_BEAGLE_SOURCE_DIR="$BG"
    "$CM/cmake" --build "$OUT/$2" --parallel 4
}
build_arm "$A" base
build_arm "$B" final
native='spr|candidate|sequence|memory_budget|cpu_budget|streaming_allocation|progress|timing|aa_correctness|model_correctness|dtl_graft|reconciliation_reuse|tree_workspace|inside_reuse|root_stream|native_workspace|shared_root|optimizer_workspace|native_leaf_projection|recipient_nni|budget_|ml_bounds|analysis_contract|x1_scope|rate_reuse'
"$CM/ctest" --test-dir "$OUT/base" --output-on-failure --parallel 2 --no-tests=error -R '^spr_boundary$'
"$CM/ctest" --test-dir "$OUT/final" --output-on-failure --parallel 2 --no-tests=error -R "$native"
"$CM/cmake" -S "$B" -B "$OUT/ref" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
    -DPython3_EXECUTABLE="$PY" -DAIOI_BEAGLE_SOURCE_DIR="$BG"
"$CM/cmake" --build "$OUT/ref" --parallel 4 --target aioi
"$CM/ctest" --test-dir "$OUT/ref" --parallel 2 --output-on-failure --no-tests=error \
    -R '^(model_transfer_reference|x1_exact_reference|aa_cli_independent_reference|free_rate_independent_reference)$'
```

### Complete fixed scan

Run these blocks in one shell. The measurement helper appends the
executable, exit status, wall seconds, CPU seconds and peak GiB
in launch order. Use one fresh directory per process. The command follows the supplied
`large-x1-a-aa-base-full0` plan. The 10,000 s internal wall ceiling
allows a complete fixed round. The evaluation ceiling is 410 million.
An exit of 6 is expected only with a feasible `max-rounds` result.

```sh
export METRICS="$OUT/measurements.txt"
measure() {
    "$PY" -c '
import os, sys, time
start = time.monotonic()
pid = os.fork()
if not pid:
    os.execv(sys.argv[1], sys.argv[1:])
_, status, usage = os.wait4(pid, 0)
elapsed = time.monotonic() - start
code = os.waitstatus_to_exitcode(status)
with open(os.environ["METRICS"], "a") as log:
    print(sys.argv[1], code, elapsed, usage.ru_utime + usage.ru_stime,
          usage.ru_maxrss / 2**30, file=log)
sys.exit(code if code >= 0 else 128 - code)
' "$@"
}
for arm in base final
do
    mkdir "$OUT/full-$arm"
    (
        cd "$OUT/full-$arm"
        printf '%s\n' '{"duplication": 2.20077, "transfer": 0.0, "loss": 1.564}' > rates.json
        rc=0
        measure "$OUT/$arm/aioi" infer --species-tree "$DIR/species.nwk" \
            --gene-tree "$DIR/start.nwk" --alignment "$DIR/alignment.fa" \
            --mapping "$DIR/mapping.tsv" --datatype aa --model LG+R4 \
            --reconciliation DTLX --parameter-mode fixed --threads 8 --seed 0 \
            --root-search fixed --root-support off --traceback-mode off \
            --topology-moves spr --spr-radius 0 --spr-staging off --spr-batching off \
            --nni-batching off --max-evaluations 410000000 --max-rounds 1 \
            --max-wall-seconds 10000 --profile-timing timing.json --prefix aioi \
            --progress-log progress.jsonl --progress-interval 30 --x-rate fixed:0 \
            --dtl-parameters rates.json --branch-optimization off \
            --free-rate-rates 0.13731480773498894,0.4126574221144735,1.207917253961966,3.277176902050291 \
            --free-rate-weights 0.3182108545679704,0.31347442231623485,0.18368169164140388,0.18463303147439086 \
            > stdout.json 2> stderr.log || rc=$?
        test "$rc" -eq 6
    )
done
```

### Ranked and fitted readers

Generate the three scratch translation units with the existing
[positive-loss recipe](late-lg-clades-20261226.md#reproduction) for
`rank.cpp` and the [fitted reader recipe](lg-rescore-integrated-20261226.md#reproduction)
for `prefix.cpp` and `native.cpp`. Use the sources in A for both builds.
Keep the timing print per panel in the rank reader. The word `base` in
its arguments selects fixed grouping in both arms. No benchmark source
in the project changes. Each reader invocation is a fresh process.
Use the orders in the tables with fresh output names. Time only the
individual process, with the same method as for the complete scan.

```sh
cd "$OUT"
for arm in base final
do
    for reader in rank prefix native
    do
        set --
        if test "$reader" != rank
        then
            set -- -ffp-contract=off
        fi
        if test "$reader" = prefix
        then
            set -- "$@" -fno-access-control
        fi
        clang++ -std=c++20 -O3 -DNDEBUG "$@" -I"$A/include" -I"$A/src/search" \
            -I"$A/src/sequence" -I"$A/benchmarks/streamed_spr" "$reader.cpp" \
            "$OUT/$arm/libaioi_core.a" -L"$OUT/$arm/lib" -lhmsbeagle \
            -Wl,-rpath,"$OUT/$arm/lib" -pthread -o "$arm-$reader"
    done
done
# Set arm to base or final for each reader invocation.
arm=base
measure "$OUT/$arm-rank" "$DIR" aa 0 6401024 base 8
measure "$OUT/$arm-prefix" "$DIR" "$END/final.nwk" 9760000
measure "$OUT/$arm-native" "$DIR" "$END/final.nwk" 1120000
mkdir "$OUT/oracle"
cd "$OUT/oracle"
measure "$OUT/base-prefix" "$DIR" "$END/final.nwk" 1120000 write
measure "$OUT/final-prefix" "$DIR" "$END/final.nwk" 1120000 read
```

For the positive-loss exhaustive check use the
[unfiltered audit body](late-lg-clades-20261226.md#reproduction) in a
scratch main including the generated rank reader with its main renamed.
Set `Window w(x.gene,0,641024)`. For the gap control replace DIR in the
rank command with the extracted `mosaic-aa` directory and use count
641024. Neither diagnostic establishes a fitted ML result.

To repeat the fallback checks, include the patched boundary test with
its main renamed in a scratch executable calling
`wide_lg_stream(Fixture(8192))`. In private scorer copies throw
`std::bad_alloc` immediately before allocating `measured_paths`, at
entry to `plan_shared_path` and before resizing `opposite_half` in that
function, one location per run. Link each scorer object before the
Release core library. Use `-std=c++20 -O3 -DNDEBUG`,
`-DAIOI_NATIVE_AVX20_ENABLED=0` and the Apple Release definition
`-DAIOI_ORDERED_APPLE_TRANSITION=1`. For scalar coverage omit the Apple
definition, use `-ffp-contract=off` and remove the injected failures.
The resource control uses the same balanced fixture without identities,
11 sites with masks `1u << ((i/16+j)%20)` for gene i and site j, and
the first 120,000 moves. Use zero floors with every 131st open. Compare
each survivor and drop with `score_selected`, first with default resources,
then a 600 s CPU budget, then a `MemoryBudget` with the largest size
limit. This checks explicit budget dispatch. It does not measure the
smallest usable resident set.
