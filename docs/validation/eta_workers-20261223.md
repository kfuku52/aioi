# Sharing workers across adaptive η columns

23 December 2026 JST · aioi 0.1.60-dev · supplied main snapshot `9faf7367`.
This is a disposable experiment on the fixed-tree positive-transfer DTLX
root pass. The [driver](../../benchmarks/streamed_spr/eta_workers.cpp) and
[patch](../../benchmarks/streamed_spr/eta_workers.patch) have no effect
on a normal build of the snapshot. The relevant requirements are the X1
recursion and η fit in AIOI_SPEC v0.3.0, shared CPU and memory budgets in
§12 and numerical reproducibility in §13.

**Keep this experimental pending a pinned Linux test.** In four measured
pairs at T = 0.1, sharing eight workers reduced the combined wall time
of d1 and d2 in every pair and raised their CPU cost. Median refinement
wall fell 12.9% on DNA and 28.0% on protein. CPU rose 45.5% and 22.5%.
Every measured pair agreed exactly across a combined 1,292,618 sampled
scores and 79,988 ordered edge rows, including 40 fitted survivors.
Maximum finite score and η differences were zero.

For the whole pass, DNA wall fell 9.4% in D1 but rose 1.1% in D2.
Protein fell 23.2% in A1 and 4.6% in A2. The unchanged d0 stage moved
by up to 11.7 s within a measured pair, larger than the savings from
the new schedule. The DNA pilot took 16.5% longer overall despite a
34.9% drop in refinement wall. These shared-host runs leave the whole-pass
benefit uncertain. They do not measure search accuracy or ML throughput.

Join batches accounted for 95.3–97.2% of the summed baseline column
time at d1 and d2. The serial remainder was small. The trial sent more
than 99.6% of refinement joins through parallel batches. Each batch can
launch fresh asynchronous helpers. Launch overhead, load and unequal work
are plausible costs, with no separate causal measurement. DNA d2 in D1
was 10.5% slower and protein d1 in A2 was 1.4% slower. Even tiny masks
require messages across the tree. The 242 protein d2 scores still cost
104,328 joins.

For the next run, prioritize repeatability on eight dedicated cores and
measure thread reuse across join batches. On protein d1, compare the
equal split with giving three lanes to each dense column and one to each
sparse column. Hold all other scheduling fixed. Recheck CPU cost before
adoption. The original one-log-unit screen remains empirical. No exhaustive
replay of the 10,000-tip skips was attempted. Integration and the standing
five-method comparison belong to the parent run.

All six pairs, including the pilot and warm-up, finished without retries,
timeouts, missing or partial arms. All 119,982 row pairs matched. Full
runs spanned 19:57:58 to 20:18:05 JST. Peak reported RSS was 3,421 MiB.

## Timing on the full trees

Seconds, **baseline/trial** regardless of execution order. The summary uses
the two measured pairs per input, taking separate medians of each arm.
Refinement is d1 + d2 within each pass. Percentage changes are trial
relative to baseline. The rows below the summary retain all individual
observations, including the excluded pilot and warm-up.

| Input | Phase | Wall s | Change | CPU s | Change |
|---|---|---:|---:|---:|---:|
| DNA | d0 | 58.772/63.342 | +7.8% | 232.192/230.719 | -0.6% |
| DNA | d1 | 19.067/16.633 | -12.8% | 40.250/59.181 | +47.0% |
| DNA | d2 | 3.333/2.879 | -13.6% | 8.104/11.174 | +37.9% |
| DNA | Refinement | 22.400/19.513 | -12.9% | 48.354/70.355 | +45.5% |
| DNA | Through screen | 81.244/82.942 | +2.1% | 280.615/301.143 | +7.3% |
| DNA | Tail | 39.087/32.315 | -17.3% | 125.323/122.147 | -2.5% |
| DNA | Full pass | 120.331/115.256 | -4.2% | 405.938/423.291 | +4.3% |
| AA | d0 | 42.945/36.446 | -15.1% | 225.995/223.533 | -1.1% |
| AA | d1 | 15.801/12.174 | -23.0% | 36.509/44.825 | +22.8% |
| AA | d2 | 2.494/1.004 | -59.7% | 4.923/5.926 | +20.4% |
| AA | Refinement | 18.295/13.178 | -28.0% | 41.431/50.751 | +22.5% |
| AA | Through screen | 61.302/49.682 | -19.0% | 267.486/274.342 | +2.6% |
| AA | Tail | 25.189/24.131 | -4.2% | 111.938/108.529 | -3.0% |
| AA | Full pass | 86.490/73.813 | -14.7% | 379.424/382.872 | +0.9% |

| Pair | First | d0 wall | d1 wall | d2 wall | Through screen | Tail | Full pass | Peak MiB |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| DNA pilot | baseline | 33.603/53.807 | 14.775/10.023 | 2.671/1.333 | 51.104/65.224 | 23.930/22.217 | 75.034/87.441 | 2612/2651 |
| AA warm-up | trial | 61.167/38.238 | 20.566/11.209 | 2.746/1.886 | 84.536/51.390 | 38.152/32.290 | 122.687/83.680 | 2898/2898 |
| D1 | trial | 59.004/56.450 | 19.416/16.924 | 3.155/3.485 | 81.639/76.957 | 40.355/33.630 | 121.994/110.587 | 2727/2544 |
| D2 | baseline | 58.541/70.233 | 18.719/16.343 | 3.510/2.273 | 80.850/88.926 | 37.818/30.999 | 118.669/119.926 | 2711/2739 |
| A1 | baseline | 48.672/37.744 | 16.291/8.821 | 2.584/0.962 | 67.612/47.585 | 25.565/23.937 | 93.177/71.522 | 2796/2796 |
| A2 | trial | 37.219/35.148 | 15.312/15.526 | 2.403/1.045 | 54.991/51.779 | 24.813/24.325 | 79.803/76.103 | 3421/3421 |

| Pair | First | d0 CPU | d1 CPU | d2 CPU | Through screen | Tail | Full pass |
|---|---|---:|---:|---:|---:|---:|---:|
| DNA pilot | baseline | 217.415/238.884 | 36.225/45.660 | 7.426/7.958 | 261.121/292.563 | 112.820/108.923 | 373.941/401.486 |
| AA warm-up | trial | 241.681/230.183 | 39.200/42.411 | 5.108/7.447 | 286.045/280.099 | 124.463/117.101 | 410.508/397.200 |
| D1 | trial | 228.599/232.175 | 39.477/61.308 | 8.012/12.372 | 276.148/305.926 | 124.185/125.734 | 400.333/431.661 |
| D2 | baseline | 235.785/229.262 | 41.023/57.054 | 8.197/9.977 | 285.082/296.360 | 126.461/118.561 | 411.543/414.921 |
| A1 | baseline | 228.675/225.293 | 37.698/37.824 | 5.052/5.688 | 271.487/268.862 | 112.458/108.163 | 383.945/377.025 |
| A2 | trial | 223.315/221.773 | 35.319/51.826 | 4.794/6.164 | 263.485/279.822 | 111.418/108.896 | 374.903/388.718 |

## Work and equivalence on the full trees

All full-tree timings use T = 0.1. Each d0 used eight then six column
callers with width one, and 279,958 scores including 99,985 starts. The two
refinements used one wave each. The table lists cells in column order.
Baseline columns always used one worker. Every measured trial column reached
the width shown. Joins include both directions and X1 rotation work.
The last column counts joins dispatched in parallel in the trial.

| Input | Level | Selected cells | Trial widths | Joins per arm | Parallel joins |
|---|---|---|---|---:|---:|
| Both | d0 | 14 × 19,997 | 14 × 1 | 4,338,938 | 0 |
| DNA | d1 | 5,903 / 19,996 / 19,968 | 2 / 3 / 3 | 797,018 | 796,824 |
| DNA | d2 | 34 / 207 / 32 | 3 / 3 / 2 | 154,829 | 154,635 |
| AA | d1 | 19 / 19,992 / 19,992 / 8 | 2 / 2 / 2 / 2 | 760,261 | 759,516 |
| AA | d2 | 114 / 128 | 4 / 4 | 104,328 | 103,946 |

Each pair compared 19,997 rows. Edge 2 won each pass. Counts and
scores below apply to both arms. The winners and charges agree with
the earlier ordinary dispatch figures to the precision reported there.

| X1 | Grid only | With starts | Skips | Fitted | Charged | Fitted η | Reconciliation | Joint |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B DNA | 226,113 | 326,098 | 19,986 | 11 | 739,977 | 0.47348309067933569 | −37053.886448105441 | −7098533.8728000289 |
| A AA | 220,226 | 320,211 | 19,988 | 9 | 739,970 | 0.53291591253345316 | −37058.179293302179 | −4390034.9317069519 |

| SHA-256 | Digest |
|---|---|
| DNA samples | `2a6a07a6b543b51f8ea142860a67f6732e846c1478250fc1b32fc89b87299b92` |
| DNA ordered rows | `88e035c1c904ab1c0ccb3662f289a32f58ea531072f43e3f3749121cbf1ea78f` |
| AA samples | `153ee7398daae6217ba881a3066cd6e76214c096fa3be14babe9d20fb9e7b381` |
| AA ordered rows | `f2b9c817807a465bd996b9ee0489bc4d4a0fbf61e605d2b85a14d547e5f8ac59` |

## What changes in the experiment

Both arms use the [adaptive screen](adaptive-root-screen-20261223.md)
and the actual ordered `RootProfileWorkers::take` loop. Every column goes
through `RootEtaScreen::sample`. The baseline uses one caller per column.
The trial distributes spare slots only when a whole refinement level
has 2–4 masked columns, fits in one wave and has no CPU or wall deadline.
The initial grid, prior calculations, distinct Brent starts and their
order stay unchanged. One unresolved column, too many columns, or no spare
capacity leaves the ordinary one-worker calls in place.

For cap *W* and *n* columns, start with floor(*W* / *n*) per column.
Award the remainder one at a time to the largest masks, with submission
order breaking size ties. Clamp each allocation to four. This ranking
only allocates threads. It never reorders columns or candidates. Each
caller computes lane zero of its own joins. The gatherer is the first
caller, so the wave uses at most *W* workers including all callers.
`positive_root_likelihoods` makes the usual private backend. Its existing
directional code uses independent backend copies for helper lanes, splits
batches of at least 16 terms and joins the futures before the next batch.
Every result retains its original index and summation order.

Both arms also reserve the ordered consumer for profile lane zero. It runs
the corresponding native lane step synchronously when that ordinal is due.
The other lanes retain their original groups of two survivors, private
cursors, caches and lookahead. This keeps the consumer inside the cap even
after screening. It can change overlap with cursor traversal versus
[ordinary dispatch](ordinary-root-dispatch-20261223.md). Compare arms
within this executable. The uninstrumented path does not use the probe.

Normal large runs use 10,000 tips, eight workers and the production
eligibility checks, including the optimized positive-transfer backend,
511–2,047 species nodes, contraction below 0.8, nearest rounding, free η,
default caches, no MAD, no resource limit and at least 64 trials per root.
The experiment also allows worker-count sweeps. Only the built-in scaled
test bypasses the large tree and masked helper size floors. A missing
parallel column gets one serial retry after all helpers have joined, unless
the deadline expired. An incomplete screen falls through to the original
unscreened fits. A real benchmark returns nonzero on a retry, unexpected
fallback, missing pool, incomplete fit, cap breach or unequal pair. Such
a run cannot qualify as a successful timing.

## Reading the measurements

* `d0` sums two waves at a cap of eight, with nine coarse knots and five
  distinct starts. `d1` and `d2` are successive bisections. Each phase
  measures gather wall and process CPU seconds across the complete waves,
  including launches, joins and the diagnostic score copy. Work between
  waves, such as mask decisions, is outside those clocks.
* `outer_max` is the largest concurrent column count. `slots_max` sums
  each column's maximum completed join width within a wave and takes the
  largest sum. This is an upper bound on simultaneous work. Triples in
  submission order are selected cells / allocated slots / maximum used.
  `joins` counts completed bilinear operations. `parallel` counts the
  subset in multithreaded batches. `column_s` sums column wall times,
  and `positive_join_s` sums time in positive-η join batches, including
  thread overhead. These sums overlap across columns.
* `through_screen` runs from cursor and pool setup through the full screen
  including bounds. `tail` includes survivor compaction, ordered publication,
  fitted profiles and teardown. Together they make the timed pass. Input,
  initial scoring, serialization, hashes and pair comparison are outside
  it. Peak MiB is the cumulative process high-water mark including setup
  and any earlier arm in the pair.
* Every pair compares all requested scores, mask bits, unused NaNs and η
  values in submission order, then every ordered edge row. The sample
  hash uses native double bytes with a depth byte and mask per column.
  The row hash covers headerless LF-terminated TSV at 17 significant digits
  in the ordinary dispatch order, from ordinal and charge through η,
  every score component and joint objective. Winner selection replays
  strict improvements greater than 1e−8 from the initial score.
  Skips cost 37 trials. Survivors cost 32 plus the ordinary Brent profile
  including starts. These charges differ from physical score counts.

## Build and reproduce

The source copy had no Git metadata. Its `CMakeLists.txt`, `cmake`,
`include` and `src` digest by the ordinary dispatch recipe was
`c0204476d1acdb3b51385bc767dd6c6c3cc0b3fc7d7afe0f06e62034d29f708c`.
The eight input file hashes matched the
[X1 inventory](ordered-dtlx-roots-inputs-20261220.json).
Only `alignment.fa`, `mapping.tsv`, `species.nwk` and `start.nwk` are used.
macOS 27.0.1 arm64, AppleClang 21.0.0, CMake 3.31.8, Python 3.12.16
for the timeout harness, BEAGLE source
`615c85312953c7febffc0d79b213d060e5302412`, Release, no affinity.
The host was shared with other work.

| Measured artifact | SHA-256 |
|---|---|
| Driver | `477431d753cb291fd55d6ee64b4b55580918aee2694ff0a9d14dcf0fad468d5d` |
| Patch | `8b71cfa5cd7b78972584e09257a4813625c9a1950ca35fa8c6b3d7a4c5e26760` |
| Release probe | `4a11ed7aa0377ed8623e3f3893a99c08a24ac9aeb0c69362bbdc1f816ae913b0` |

Set `CMAKE_BIN` to the CMake bin directory, `BEAGLE` to the source tree,
`PYTHON` to the interpreter, `DTLX_PY` and `BENCH_PY` to the two benchmark
module directories and `FIXTURES` to the parent of the fixture directories.
Start in the provided project copy.

```sh
export PATH="$CMAKE_BIN:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$DTLX_PY:$BENCH_PY"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
s=$(mktemp -d)
mkdir "$s/src"
cp -R CMakeLists.txt cmake include src tests benchmarks assets dependencies.lock.json "$s/src/"
(
  cd "$s/src" && git apply --whitespace=error benchmarks/streamed_spr/eta_workers.patch &&
  printf '\nadd_executable(probe benchmarks/streamed_spr/eta_workers.cpp)\ntarget_link_libraries(probe PRIVATE aioi_core)\n' >> CMakeLists.txt
)
cmake -S "$s/src" -B "$s/build" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$s/build" --target probe -j3
probe="$s/build/probe"
"$probe" --self-test
```

`probe DIR dna|aa T WORKERS baseline|trial|pair|reverse` accepts a positive
transfer propensity up to 0.3 and one to eight total workers. Use `pair`
for baseline first and `reverse` for trial first. Each process starts
from one shared initial score and creates new worker pools for both arms.
Single-arm modes support separate RSS measurements and cross-process hash
checks. The output ratio is first arm divided by second arm in execution
order. D = 0.1, L = 0.2 except L = 0.5 at T = 0.3 as in
[transfer-screen](transfer-screen-20261223.md). Detection is one, with
GTR+R4 at η = 0.35 for DNA or LG+R4 at η = 0.45 for protein, all original
sites and branch lengths, all 19,997 edges and a 2,000,000-trial cap.
Initial sequence scoring uses native 128-pattern blocks and releases the
workspace before the pass to bound resident memory. No model or tree fit
is done outside the root and η search.

The Mac runs used a separate process for each pair with a 360 s outer
timeout including setup. The timeout never enters the engine's budget.
Before this sequence the DNA pilot ran `run_pair "$b" dna 0.1 8 pair`
with an earlier build. It assigned remainder slots in submission order
and omitted the pre-wave mask-size count. It used 3/3/2 for both levels.
The pilot is excluded from medians. The measured DNA series used the
previously exercised fixtures and engine with no separate warm-up of
the revised DNA split.

```sh
b="$FIXTURES/large-x1-b-dna"
a="$FIXTURES/large-x1-a-aa"
run_pair() {
  "$PYTHON" -B -c 'import subprocess, sys
subprocess.run(sys.argv[1:], check=True, timeout=360)' "$probe" "$@"
}
run_pair "$a" aa 0.1 8 reverse  # excluded protein warm-up
run_pair "$b" dna 0.1 8 reverse
run_pair "$b" dna 0.1 8 pair
run_pair "$a" aa 0.1 8 pair
run_pair "$a" aa 0.1 8 reverse
```

For a Linux follow-up, use eight allocated physical cores and the same
build, inputs and thread limits. The following commands include the low
and high transfer cases, which were left for Linux.

```sh
for t in 0.1 0.0001 0.3; do
  for order in pair reverse pair reverse pair; do  # exclude the first pair
    "$probe" "$b" dna "$t" 8 "$order"
    "$probe" "$a" aa  "$t" 8 "$order"
  done
done
```

## Scaled correctness and adverse cases

`--self-test` uses 68 balanced tips with adjacent mapping swaps, 256
species, 12 DNA sites and positive D = T = 0.1, L = 0.2. It took 1.86 s
including startup. The eight-worker arms scored 1,862 + 8 + 4 cells.
At d1, two serial callers became two groups of four, with 752 of 788
joins in parallel batches. The single d2 column stayed serial. All
133 rows matched, with 128 skips, five survivors and 4,966 charged
trials. Edge 3 won at η = 0.40471892252550379 and joint
−2033.1807679308574. Caps 1, 3 and 7 produced the same samples and rows.

An injected `bad_alloc` in helper one of the second d1 column recovered
on exactly one serial retry. With a completed column deliberately
withheld, the screen was discarded. All 133 unscreened profiles ran
(1,853 trials). Every survivor matched in η, reconciliation, joint and
ordinary trial count. Every skipped fit was more than one log unit below
the running incumbent. These controls are excluded from the speed
comparison. The CLI also rejected extra self-test arguments, zero or NaN
transfer, worker counts 0 and 9, and an unknown mode.

## Native checks and limits

The Release build passed the three targeted CTests in 41.07 s. A second
copy with `git apply --whitespace=error` and the appended target matched
the benchmark build's source tree byte for byte. Scratch usage reached
77 MiB at the last check.

```sh
cmake --build "$s/build" --target aioi_inside_reuse_tests aioi_root_stream_tests aioi_directional_root_tests -j3
ctest --test-dir "$s/build" -R '^(inside_reuse|root_stream|directional_root)_correctness$' --output-on-failure
```

An early scratch sweep of synthetic tree sizes stopped at 202 tips on
an out-of-range adjacent mapping swap. It supplied no timing data. The
driver uses the fixed 68-tip repository case. A separate `time -l` wrapper
could not query the system clock rate after an early self-test. The
reported self-test elapsed time uses Python's monotonic clock around
the successful final executable with a 50 s timeout. The phase clocks
use the engine's wall and process CPU timers. The full CTest suite,
sanitizers, reference oracles and Linux measurements were outside this
prototype run.
