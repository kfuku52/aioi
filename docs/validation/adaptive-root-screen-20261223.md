# Adaptive eta screening for ordered DTLX roots

December 23, 2026 JST. Supplied main snapshot `196bed8d`, aioi 0.1.60-dev.
The copy has no Git metadata and the installed binary reports `unversioned`.
The experiment patch SHA-256 matched
`2e21e175c68b804b350e58dafcde59291233eeca61132018ff70a0c50718b5c1`.
All measurements below are new. The fixed baseline used the supplied
sources before the production edits.

## Scope and safety

Only the [existing large positive-transfer screen](ordered-dtlx-roots-20261220.md)
changes its sampling schedule. It still requires 8,192–16,384 tips, eight
workers, 511–2,047 species nodes, default caches, no explicit CPU or
memory limit, no MAD, nearest rounding, contraction below 0.8, at least
900 s remaining or no deadline, and 64 available trials per root.

Start with indices 0, 4, …, 28, 31 of the original arcsine grid and
all distinct Brent starts. With the same cherry-adjusted degree bound
*m*, subtracting *m* log(1−η) from log likelihood gives a convex
function of logit(η). A secant bounds its descendants, whose prior
maxima also cannot increase. Keep a root if a sampled endpoint with
its own prior fails the strict one-log-unit test. Bisect unresolved
spans at the lower midpoint until certified or adjacent. The exterior
tests and the cutoff from the incumbent and earlier starts are unchanged.
A nonfinite sample or bound keeps the profile. An unavailable table
discards the screen. The margin remains empirical and cannot verify
floating-point error or finiteness at unevaluated points.

Masked columns compute the dependency closure of both directions of
each requested edge, retaining grandchildren for X1 rotations. The
physical counter `root_eta_bound_scores` includes starts. Skips still
charge 32 plus the distinct starts. Survivors still charge 32 plus
their ordinary trials. The grid supplies no new Brent starts.

## Correctness checks

Apple M2 Max, macOS 27.0.1 arm64, AppleClang 21.0.0, CMake 3.31.8,
BEAGLE source `615c85312953c7febffc0d79b213d060e5302412`. The installed
version contract passed. All 21 files matched the v0.3.0 spec manifest.

```sh
cmake -S . -B "$s/build" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$beagle" \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DPython3_EXECUTABLE="$py" -DCMAKE_INSTALL_PREFIX="$s/install"
cmake --build "$s/build" -j6
cmake --install "$s/build"
ctest --test-dir "$s/build" -j5 --output-on-failure
```

Release passed 115/115 (90 native, 25 reference) in 63.16 s. The new
`inside_reuse_correctness` cases compare the production scheduler to
a separate fixed 32-knot calculation on 68 tips and 256 species.
At D=T=0.1, L=0.2, η=0.35 the grid used 1,197 + 8 + 4 scores plus
665 starts. All 128 skips among 133 roots cleared the margin on scalar
replay. Both screens kept edge 1 at penalty 1.19588988 and skipped it
at 1.19589008. Tests cover isolated, scattered and dense masks, exact
scores and unused NaNs, incomplete and nonfinite tables, failure on
main and worker lanes, and a constant likelihood requiring all 32 knots
exactly once. A separate native build with ASan and UBSan at -O1 passed
the adaptive test function and root stream and directional root CTests.

A temporary driver with **normal gates** checked the first profile on
8,192 balanced tips mapped to 256 species with adjacent swaps. An initial
expectation of nonzero pruning failed. Both implementations actually kept
all 16,381 roots, computing 606,097 fixed versus 315,350 adaptive scores
including starts. Both charged 47 at the 1,048,384-trial threshold and
matched scalar η 0.66763477215001166. One trial less, a wall limit of
899 s, and T=0 with positive loss each bypassed screening, charged 15
and matched the corresponding scalar profile. These checks stopped
after one published edge.

## Paired root passes

Both inputs matched the five-file [inventories](ordered-dtlx-roots-inputs-20261220.json).
For each 10,000-tip tree retain sorted gene labels at zero-based indices
floor(10000 i / n), i = 0 … n−1. Suppress unary nodes, set lengths to
0.075, subset mapping and alignment, and keep all 1,000 species with
detection one. D=T=0.1, L=0.2. DNA used GTR+R4, 1,536 sites, η=0.35.
Protein used LG+R4, 768 sites, η=0.45.

Temporary copies of the [component driver](../../benchmarks/streamed_spr/root_eta_profile.cpp)
used that induction, CPU and RSS reporting, timing counters and two extra
score columns. Both used C++20, -O3 and the Release core flags.
Each linked its matching Release core and included the
corresponding search code with just the node floor reduced from 16,383
to 131. The installed binary retained all original gates. Arguments after
the executable and fixture directory were `dna 8 1533 2000000` and
`aa 8 765 2000000`. Separate processes ran serially on the shared host
without affinity. OMP, OpenBLAS and vecLib were limited to one thread
each. The root pass includes cursor and pool construction, ordered
output and teardown. It excludes input and initial scoring. RSS covers
the whole process.

From 18:01:02 to 18:03:03, each fixture had one excluded warm-up
pair and four measured pairs. Order alternated, starting the measured
DNA pairs with fixed and protein with adaptive. All 20 processes
completed. Times are medians in seconds. Peak RSS uses MiB.

| Input | Grid | Wall s | CPU s | Median peak | Max peak | Grid scores | Skips / roots | Charged |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| B DNA | Fixed | 9.171 | 52.582 | 1008.7 | 1119.0 | 49,056 | 1,528 / 1,533 | 56,767 |
| B DNA | Adaptive | 5.405 | 23.191 | 1062.1 | 1099.6 | 13,801 | 1,528 / 1,533 | 56,767 |
| A protein | Fixed | 5.104 | 27.687 | 814.0 | 852.7 | 24,480 | 760 / 765 | 28,355 |
| A protein | Adaptive | 2.426 | 11.161 | 812.2 | 828.7 | 6,885 | 760 / 765 | 28,355 |

Median wall fell 41.1% and 52.5%, and CPU fell 55.9% and 59.7%. All pairs
favored adaptive. Fixed/adaptive wall seconds in measured order were
8.803/5.269, 9.191/5.120, 9.150/5.594, 10.588/5.540 for DNA and
5.308/2.498, 4.604/2.354, 4.901/2.330, 7.162/3.426 for protein.
Including five starts per edge, physical screen totals fell from
56,721 to 21,466 for DNA and 28,305 to 10,710 for protein.
DNA needed four extra scores beyond the coarse grid, protein none.

All 9,192 measured row pairs matched byte for byte at 17 significant
digits, including edge, charge, completion, η, sequence, reconciliation,
prior, ascertainment correction and objective. Edge 2 won both fixtures.

| Input | Fitted η | Reconciliation | Joint | Ordered TSV SHA-256 |
|---|---:|---:|---:|---|
| DNA | 0.24223320764594344 | −1464.6231431934682 | −1021717.9405403598 | `ac2c7df7a0604141b6551c2c09e3bf83b679169aeddacc3b7ad772e1ce4a5e20` |
| Protein | 0.29173397814834862 | −1341.8895858592375 | −392103.71318121749 | `f42103b24a2ac2d72811941a9a187e7542f8578bce81b6680f5039c51467f9ce` |

Median peak RSS increased 5.3% on DNA and decreased 0.2% on protein.
One extra pair per fixture recorded cumulative peak RSS with
`getrusage` and live heap with `malloc_zone_statistics`. All rows
matched. Fixed/adaptive peak MiB through screening were
1047/781 and 557/517, rising to 1112/1044 and 801/790 after profiling.
Live heap after screening differed by under 0.02 MiB per pair. These
observations leave the DNA median increase unresolved.

Sparse columns still need messages across the tree. Two refinement
levels can use all 32 knots in five worker waves including starts,
adding masks (at most 23 bytes per root) and scheduling overhead.
Gains may disappear with scattered targets or many survivors. No full
10,000-tip timing or end-to-end ML speedup was measured here.

## Standing regression

The installed Release ran serially from 17:57:38 to 18:00:39 JST
(181.28 s), followed by verification through 18:01:02. The first
invocation stopped before any fit because archived DL paths used an
old checkout name. Byte-identical copies of `fair_compare.py`,
`conditions_metrics.py` and `trees.py` in scratch used a
`benchmarks/results/generax-ml-heldout` link to the suite's read-only
cohort. All input checks passed. The verifier ran from the project copy.

```sh
"$py" -B benchmarks/generax/fair_compare.py --aioi "$s/install/bin/aioi" \
  --generax "$generax" --suite "$suite" --directory "$s/standing" --cache "$s/cache" --no-import
"$py" -B benchmarks/generax/fair_compare_verify.py --directory "$s/standing" \
  --cache "$s/cache" --output "$s/verified.json"
```

[Verification receipt](adaptive-root-screen-20261223.json) for session
`20261223T175738-c7587713`. The fresh cache produced 560/560 successes,
112/112 per method. No reuse, imports, missing, failed, partial, timed
out, late or invalid rows. The audit checked 560 inventories, commands
and peak RSS records, 1,120 RF distances, 224 GeneRax rate and model
contracts, 336 aioi schema, budget and trace records and five family means.

| SHA-256 identity | Digest |
|---|---|
| fair-current-relocated-suite.json | `0e9804ecd03d2ec15396983026164fdc891db01d84804094b530a9bfc251a750` |
| Protocol | `b0bc7c9a4aaf299ef6a17f0b75a0e7b6c07699d85c423c3b3751ef1c3a0bdaa9` |
| Installed aioi | `4269a41b205e003bf477f0681786c12d2d1a975e9a6d3bc815a587cc0235f8e7` |
| GeneRax 2.1.3 | `41253862cefa911e09a4f075521f3cfc5fbc982ec79fe32307ae8c35c099b4b7` |

The [five-method table](../five_method_comparison.md) weights 20 families
equally across 104 inside-reuse and eight DL cases. Normalized unrooted
RF means were 0.1300 and 0.0981 for GeneRax DL and DTL, and 0.1336,
0.1046 and 0.0866 for aioi DL, DTL and DTLX. All matched the prior
ordinary run to four decimals. Each case used one cyclic repetition,
JC DNA, NJ starts, seed 0, one worker, SPR radius five and 60 s per process.
GeneRax used native stopping. aioi used 100 rounds, K=24 and a 500,000
trial cap (499,971 search plus 29 reserved). Consumed time and work
differed. This one-worker comparison does not exercise the large screen.
