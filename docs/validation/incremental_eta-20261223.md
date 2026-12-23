# Incremental positive-transfer η columns, 23 December 2026

This is a component trial on main `196bed8d`, aioi 0.1.60-dev. The
[standalone driver](../../benchmarks/streamed_spr/incremental_eta.cpp)
uses the existing Release library. There is no source patch. It extends
the [single-η experiment](ordered-dtlx-roots-20261220.md#reuse-after-nni)
to the common knots of the large-tree root screen.

On a 320-tip gene tree, streaming 32 knots over six topologies saved
12.5% of the raw joins. Median elapsed time fell by 17.6–19.9% in two
sessions. Every ordered likelihood matched. At 10,000 tips the gain
depends strongly on which edits leave mapped subtrees unchanged. The
measurements below separate the initial table from subsequent edits.

## What is reusable

The unit of work is one **complete conditional reconciliation log likelihood
column**, in native `RootCandidates` edge order. The input tree and five
independent NNI neighbors are known before any scoring. The neighbors are
moves 1, 60, 119, 178 and 237 in the input's one-based `NniCandidates`
order. The small self-test uses stride 19 instead of 59. All six unrooted
topology keys must differ. Each tree has its own immutable edge list.

* Cold calls `search_positive_root_likelihoods` for every topology and η,
  just as `RootProfileWorkers::prepare_screen` does for positive knots.
  Each call rebuilds the numerical workspace.
* Hot constructs a `positive_nni_worker` for each active column, including
  its cost at tree 0. It calls `candidate_root_likelihoods` for trees 0–5
  on that worker. The directional window persists through those six calls.
  All workers in the group are destroyed before the next group of knots.
  Both arms use one join lane per column, the same column groups and a
  barrier after each topology in a group. A short last group is allowed.
* No cache crosses a call to the grid runner. Each worker has one immutable
  model generation and one exact η. Changing D, T, L, observations,
  species tree, mapping, origin, conditioning or solver requires new
  workers. All tip sets must match the mapping exactly. Within a worker,
  the native window interns mapped species and **ordered** pairs of child
  tokens. It resolves key collisions by equality. A changed path or
  orientation must match that full recursive key before reuse. An unsaved
  child gets token zero and prevents reuse above it. Gene edge lengths
  do not enter this undated reconciliation. The root join, X1 mixture,
  probability and ascertainment correction run for every edge.

The driver visits every requested cell, without screening out any root,
changing the optimization starts or ranking candidates. For `n` tips a
fresh positive-η table uses `2n − 3` root and `3(n − 2)` directional base
joins. A nonterminal operand adds four reverse raw joins. There are
`3(n − 2)` such root operands and `4(n − 3)` such uses in other directions,
giving `33n − 81` joins. The self-test checks that count with
`TimingCounter::dtl_joins`. This check caught an early overcount of
consumers on edges ending at a leaf. Hot counts use native per-worker
differences in `joins` and `subtree_hits`. Hits can include repeated mapped subtrees
on the first tree. Logical root × knot charges are identical in both arms.

## Guards and limits

The driver accepts a positive T, fixed D = 0.1, L = 0.2, uniform origin,
unit detection and the native optimized positive-transfer solver. It
requires the screen's contraction bound below 0.8 and round-to-nearest.
A null, short or nonfinite column fails the batch. Workers and unpublished
results go out of scope even on interruption. The guard rejects active
CPU, wall and memory plans before starting threads. This standalone run
has no search deadline. Admission reserves the existing full-screen
allowance of 64 trials per root on **each** tree, even for a sampled
subset. The CLI uses an unlimited allowance. The self-test checks the
exact boundary and one trial below. The production dispatch guards stay unchanged.

The preflight reserves 512 MiB shared plus 2,176 MiB per active column.
The latter comprises the native 1,536 MiB directional ceiling, the 384 MiB
ordered-row target and a 256 MiB allowance for observations, backend
and overhead. The largest two complete score arrays together use under
59 MiB. A worker reporting more than 640 MiB retained, or a phase reaching
the process peak limit, fails. Two lanes reserve 4.75 GiB under the 6 GiB
Mac limit. Eight reserve 17.5 GiB under the 18 GiB Linux limit. These
checks estimate admission and observe RSS. The probe installs no
OS cap. Allocator retention and the rest of an inference process would
require separate accounting.

## Reproduction

Use a disposable copy with the normal audited local BEAGLE dependency.
Set `BEAGLE` to its source directory and `DATA` to the directory containing
the two fixtures in the [input inventory](ordered-dtlx-roots-inputs-20261220.json).
Only `species.nwk`, `start.nwk` and `mapping.tsv` are read. Their six SHA-256
values matched the inventory. No alignment or sequence likelihood is used.

```sh
cat >> CMakeLists.txt <<'CMAKE'

add_executable(probe benchmarks/streamed_spr/incremental_eta.cpp)
target_link_libraries(probe PRIVATE aioi_core)
CMAKE
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build build --target probe aioi_inside_reuse_tests aioi_directional_root_tests -j3
ctest --test-dir build --output-on-failure -R '^(inside_reuse_correctness|directional_root_correctness)$'
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
build/probe --self-test
```

The positional arguments are `DATA_OR_scaled T columns workers mode repeats warmups`.
Columns range from 1 to 32. Workers must fit both the column count and
the memory limit (1–2 on Mac, 1–8 on Linux). All 32 columns use the
original clamped cosine grid from 0.00001 to 0.99999. Smaller samples
round equally spaced indices from 0 to 31 to the nearest integer,
rounding halves up. A single column
uses index 15. Repeats 1–100 are measured. Optional warm-up work is set
with the final argument 0–100 and has nonpositive repetition numbers.
`cold-hot` and `hot-cold` name the first measured order. Paired repetitions
alternate. Every subsequent arm is compared byte for byte with the first
complete score array, including warm-ups. A mismatch exits nonzero.

For a Linux comparison with eight available cores, run these arms on the
same host and CPU allocation. Reduce the column and worker counts together
for a shorter pilot. Change the second argument to test another positive T.

```sh
for name in large-x1-b-dna large-x1-a-aa
do
    build/probe "$DATA/$name" .1 32 8 cold-hot 2 0 > "$name.paired.tsv"
done
```

Separate modes allow independent peak RSS measurements and a score-only diff.

```sh
for mode in cold hot
do
    build/probe "$DATA/large-x1-b-dna" .1 8 8 "$mode" 1 0 > "$mode.tsv"
    awk -F '\t' '$1=="table"' "$mode.tsv" | cut -f4-10 > "$mode.scores"
done
diff -u cold.scores hot.scores
```

Require exit 0, a final `PASS` and six tables per column per arm. TSV fields
after each record tag are listed below.

| Tag | Fields in order |
| --- | --- |
| setup | gene tips, species, T, columns, workers, contraction bound, shared setup wall s |
| table | repeat, mode, column, η, tree, roots, SHA-256 of all ordered little-endian binary64 scores, first maximizing root (1-based), maximum, call wall s, hits, joins, retained worker bytes |
| summary | repeat, mode, score count, hits, joins, total wall s, process CPU s, cumulative process peak RSS bytes, six wall times for trees 0–5 |

Column and tree indices start at zero. Each tree phase sums group wall times,
including dispatch and completion checks. Individual column call times
overlap. Total wall includes releasing the windows. It excludes common
setup, cross-arm comparison, hashing and output. Cold retains no window.

## Local validation

Tests ran on macOS 27.0.1 arm64, AppleClang 21.0.0, CMake 3.31.8,
Release `-O3 -DNDEBUG`, with the audited BEAGLE source. The two targeted
native CTests passed (38.21 s and 4.62 s respectively). A separate
C++20 driver syntax check with warnings enabled was clean. The self-test
ran in 1.95 s. A clean Release build from a second disposable copy passed
in 2.46 s of self-test time with identical hashes, maxima, hits and joins.
For 64 gene tips, 256 species, 125 roots, six trees and three
knots it compared all 2,250 scores with fresh tables, using both serial
and two-lane reuse. Every edited tree had hits, fewer joins and a changed
score vector. The two-lane totals were 36,558 versus 32,226 joins. The
self-test is a correctness check. Its short wall times changed order
between builds. The full test suite and Python oracles were outside
this driver-only trial.

The self-test also checks reversed child order, swapped labels, an unknown
taxon, an SPR edit, a one-ULP η change, η = 1 and a return to the original η.
It rebuilds and tests one change at a time to D, T, L, detection and mapping.
A simulated timeout after positive join work produced no table. A new worker
then matched a fresh complete column. Other controls cover a memory plan,
an insufficient byte allowance, the trial boundary and downward rounding.
Separate CLI checks rejected T = 0, 33 knots, excess lanes and an eight-lane
Mac request on the A fixture before scoring. Unknown options and modes
exited 3.

### Matched runs

```sh
build/probe scaled .1 32 2 cold-hot 4 1 > scaled.tsv
build/probe "$DATA/large-x1-b-dna" .1 2 2 cold-hot 1 0 > dna.tsv
build/probe scaled .1 32 2 hot-cold 4 1 > final.tsv
build/probe scaled .001 6 1 cold-hot 4 1 > small.tsv
build/probe "$DATA/large-x1-a-aa" .1 2 2 hot-cold 1 0 > aa.tsv
```

`scaled` generates balanced trees on 320 genes and 256 species. Gene
`i` maps to species `(37i + 13 floor(i / 256)) mod 256`. This exercises
the real 511-node directional solver and the large-screen knot formula
at reduced gene size. It bypasses the CLI's large-tree dispatch threshold.
There were 637 roots per tree. Each scaled session excluded one warm-up
pair from the times. Medians below are computed separately for each
column over four measured pairs. Percentages use the ratio of medians.
The first full-grid session preceded extra self-test and argument
checks. The later session repeated the same scoring code starting hot.

| Scaled session | Arm | Wall s (range) | CPU s | Tree 0 wall s | Trees 1–5 wall s | Scores per arm |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| T = .1, 32 columns, cold first | cold | 13.288 (12.100–14.161) | 23.791 | 2.202 | 11.085 | 122,304 |
| | hot | 10.640 (10.321–11.110) | 20.648 | 2.045 | 8.570 | 122,304 |
| T = .1, 32 columns, hot first | cold | 16.712 (12.774–21.104) | 25.835 | 2.841 | 13.871 | 122,304 |
| | hot | 13.771 (11.684–15.635) | 21.972 | 2.712 | 11.019 | 122,304 |
| T = .001, 6 columns, one worker | cold | 4.016 (3.972–4.309) | 4.006 | 0.668 | 3.349 | 22,932 |
| | hot | 3.459 (3.420–3.629) | 3.437 | 0.663 | 2.792 | 22,932 |

In the two full-grid sessions, median wall fell by **19.9% and 17.6%**,
and CPU by **13.2% and 15.0%**. Each hot arm saved 252,256 raw joins
(2,011,968 → 1,759,712, down 12.5%). There were 480 hits on the input
tree and 10,112 on each subsequent tree across all 32 knots. All 192
ordered score hashes were distinct within an arm and matched across arms.
Peak process RSS reached 62.9 MiB and 57.3 MiB in the two sessions.
The largest retained worker used 21.91 MiB.

Hot took less total wall time in 8/8 full-grid measured pairs, but tree 0
took longer in two pairs. Wall reductions varied from 8.2% to 31.8%.
During the second session's warm-up, hot took 24.60 s versus cold 18.88 s, despite
using 22.84 versus 26.36 CPU seconds. The host was shared and the runs
were unpinned. Scheduling variation limits the precision of wall ratios.
With one worker and T = .001, hot saved 13.9% wall and 14.2% CPU in the
medians, with 377,244 → 329,946 joins and a 31.3 MiB process peak.
That comparison held T fixed within each pair.

A separate process per mode with `scaled .1 3 2 MODE 1 0` tested a final
one-column group. The score-only diff was empty for all 11,466 scores per
mode. Peak RSS rose from 17.0 to 54.6 MiB. Peak readings in paired
processes are cumulative and cannot isolate the second arm's memory.

### Two knots at 10,000 tips

Each arm processed 12 complete tables, or 239,964 scores, with two
workers at η = 0.00001 and 0.99999. There was a single pair per fixture,
without warm-up. The input labels identify gene trees and mappings.
No GTR or LG fit ran.

| Tree and order | Arm | Wall s | CPU s | Tree 0 wall s | Trees 1–5 wall s | Raw joins |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| X1 B DNA, cold first | cold | 102.908 | 182.891 | 15.318 | 87.590 | 3,959,028 |
| | hot | 89.946 | 134.451 | 15.199 | 74.703 | 2,757,560 |
| X1 A protein, hot first | cold | 127.222 | 194.245 | 34.870 | 92.352 | 3,959,028 |
| | hot | 90.782 | 154.167 | 17.134 | 73.582 | 3,223,298 |

The B pair saved 12.6% wall and 26.5% CPU with 198,068 hits. Its
process peak was 972.9 MiB. The largest retained worker reported
402.6 MiB, including the backend and observations. An independent check
of the exchanged subtrees in native NNI order found that moves 1, 60
and 237 swapped tips mapped to the same species. These three labeled
topologies reproduced both input score vectors. They had 26,234 hits
per column versus 340 on the input. Moves 119 and 178 changed the
mapped subtrees and scores. They had 9,996 hits per column. Together
those two stages took 45.13 s hot versus 40.99 s cold, even though
the hot arm used about 15% fewer joins there. Edits that all change
the mapped tree could therefore see a smaller benefit.

The A pair saved 28.6% wall and 20.6% CPU with 133,306 hits.
Peak RSS reached 973.4 MiB. Only move 1 exchanged same-species tips.
The other four edits changed both score vectors. Those stages took
65.70 s hot versus 73.34 s cold. Here the input tree alone accounts
for 17.74 s of the 36.44 s total difference despite only 2,038 fewer
joins out of 659,838 on that tree. That difference is too large to
attribute to reuse. The single-pair wall changes on both fixtures are
descriptive. Raw join counts fell 30.3% on B and 18.6% on A. For each
edit that changed the mapped tree, they fell by about 15% on either
fixture.

### Score evidence

Every paired arm completed. All ordered scores matched bit for bit in
each comparison, including warm-ups. A separate TSV check verified
the column × topology inventories and work totals and compared table
sizes, digests, maximizing indices and maxima across arms. Each fingerprint
is the SHA-256 of one arm's concatenated 32-byte table digests, in column
then tree order.
They are specific to this build and platform.

| Input | Tables | Fingerprint |
| --- | ---: | --- |
| Self-test | 18 | `b395ad3c9bc7a53bac19176d6e385740084c194ca5dcd90ed92146d8ee6d39e9` |
| Scaled .1, either full-grid session | 192 | `7edb2884b73b7a0749de429ae39179c50220361e156a65193ec7ad00a968436b` |
| Scaled .001 | 36 | `da6141a3ab8bbb4d3a0e50a33d31c586ea1c458685b69becd4e9fa4545d1b771` |
| X1 B DNA | 12 | `774fb421da1c36363555b7d261999f59be37978d3cf2562ffda2e6688d4af9c6` |
| X1 A protein | 12 | `1895637ecfd3b3a22a360e9f4fc3240267ce21e88cdf368a992b8c695f51516a` |

## Interpretation and next run

This can help when several **already required**, independent root tables
share one model generation and their exact η knots. In a sequential search,
the next accepted topology and its rates may depend on the preceding fit.
Speculative work would affect the budget. A new D/T/L fit starts over,
the current η and hint can move, and Brent's individual trial points
depend on the data. No timing here includes the extra starting columns,
the envelope test, survivor fitting, a sequence
term, topology acceptance, trace output or end-to-end ML. The benchmark
leaves pruning, logical evaluation counts, ties, root consumption order
and model selection untouched.

The next measurement is the Linux paired command above, with both
full grids and isolated mode peaks. Record the worker allocation and
repeat order. Check how often real search passes have six known proposals
at fixed rates before considering integration. Any adoption needs the
original dispatch and budget checks, comparison of full traces, regression
tests and the same-binary five-method suite. This trial changes no
production path. Linux timing, integration and that suite remain separate.

## Reuse in 10k all-root ML at `196bed8d`

**Static audit.** The CLI never batches known topologies for free-η
screening or carries grid windows between scans. Under the
[ML settings](ordered-dtlx-roots-20261220.md#reproduction),
`src/cli/analysis.cpp:990–1070` disables profiling in `dtlx_eta0_boundary`.
`dtlx_main` can profile even from η = 0. The optional restart restores
initial D/T/L and sets η = .2. T = 0 bypasses the positive grid.

* Only the incumbent and a conditional rescan of that same tree after
  a stall, fit and rescoring construct `RootProfileWorkers`
  (`src/search/nni.cpp:1340–1384,2663–2785`). Each pool dies with its
  scan. The winner determines the next tree, so six grids ahead would
  be speculative.
* `prepare_screen` batches columns on one tree (303–397,530–662).
  The large positive-T screen requires eight workers, ≥1,279,808 trials
  left (64 per edge), ≥900 s left or no deadline, a finite incumbent,
  nearest rounding and a contraction bound below .8. It builds all 32
  knots plus 4–5 distinct starts (current η, 0, .2, .5, 1 here).
  Each positive column gets a fresh backend. The nine `small_knots`
  serve small trees only. No adaptive nine-knot start runs at 10k here.
* An accepted NNI/SPR batch can bypass refinement. When reached with
  ≥8 ranked entries, the default shortlist selects 8–20 indices after
  deduplication (8 joint, 4 each sequence, reconciliation and exploration).
  `candidate_root_refinement` uses `profile=false` (2582–2661). For m
  successful tables at one positive η, the local `proposal_roots` worker
  already spans m−1 transitions. If current η is positive, retaining
  only its start window from the incumbent scan could add one transition.

**Between rounds.** ML activates profiling at a stall fit or by round 6
(1146–1150,1248–1257,1290–1311). Suppose each of the first nine
`radius4-adaptive` rounds accepts a move without stalling. Warm-up
leaves `rounds_since_fit=5`. Activation does not clear it, so round 6
refits after the move. Rounds 7–9 have two transitions without a fit.
If all three screen, that gives 64 repeated grid columns, or 18 if an
adaptive screen starts with nine common knots. Later knots count only
where exact values recur. Nonadaptive active moves refit every time.
Stalls can add fits. A fit replaces the backend only if D/T/L change
(`src/search/parameters.cpp:415–421`). Changing current η alone can
change starts while preserving common knots.

**How to count.** In `--profile-timing`, let S = `counters.root_eta_bound_scores`
divided by 19,997 and C = `phases.root_eta_bound.calls`. Successful positive
grids contribute 36 or 37 to S, published lossless screens one and abandoned
bounds zero. Thus the positive grid count G satisfies `36G ≤ S ≤ 36G + C`.
`--progress-log` samples incumbent and candidate phases by search and
round. Neither proves overlap. The [0.1.58-dev ML runs](zero-transfer-roots-20261223.md#motivation)
recorded no bound samples and ended at T = 0.

**Defer persistent grid windows.** At 402.6 MiB per retained worker,
nine imply 3.54 GiB and 32 imply 12.58 GiB before transient and ML memory.
First log successive screens by search, exact model and η. Count hits
on ordered mapped child pairs from prior trees separately from local
hits. The ordinary `RootInsideReuse` directions end with each scan.
Changing η resets the separate proposal window. Rerooting can reorder
operands, so node IDs and unrooted keys cannot certify reuse
(`src/search/root_candidates.cpp:7–32`, `src/reconciliation/undated.cpp:2397–2417,2492–2549,2747–2796`).
For identical ordered layouts, 32 score vectors cost only 4.88 MiB.
For edits, test a bounded subset in `search_joint` only if overlap
warrants it. Recompute cutoffs, preserve order and charges, and discard
incomplete or uncertain work. Actual repeat frequency, saved joins and
ML speedup remain unknown.
