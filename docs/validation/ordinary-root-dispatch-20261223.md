# Ordinary DTLX root dispatch · 23 December 2026

**Ordered results matched byte for byte on all four fixtures.**
Across 56,010 measured row
pairs, the maximum absolute difference in any finite score or η was zero.
Both builds chose edge 2 on each X1 tree and edge 424 on each OG42 tree.
All 44 processes, including warm-ups, completed every root. Adaptive
screening reduced root-pass time on both 10,000-tip trees. On the
502-tip controls, median time and peak memory increased.

The first table applies to both builds. Paired figures give `196bed8d`
(baseline) then `df8d76bd` (candidate). For OG42 they are medians.

| Fixture | Sites | Workers | Roots | Skips | Finite | Charged | Edge | Fitted η | Joint score |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| X1 B DNA | 1,536 | 8 | 19,997 | 19,986 | 11 | 739,977 | 2 | 0.473483091 | -7098533.872800 |
| X1 A protein | 768 | 8 | 19,997 | 19,988 | 9 | 739,970 | 2 | 0.532915913 | -4390034.931707 |
| OG42 DNA | 1,503 | 4 | 1,001 | 2 | 999 | 23,687 | 424 | 0.301749507 | -168839.409952 |
| OG42 protein | 501 | 4 | 1,001 | 0 | 1,001 | 23,499 | 424 | 0.301750199 | -83201.259337 |

| Fixture | Bound scores | Root pass (s) | Wall change | Peak RSS (MiB) |
|---|---:|---:|---:|---:|
| X1 B DNA | 739,889 / 326,098 | 103.183 / 69.231 | -32.9% | 4,950.2 / 4,928.2 |
| X1 A protein | 739,889 / 320,211 | 115.514 / 75.817 | -34.4% | 8,152.2 / 7,936.1 |
| OG42 DNA | 9,009 / 9,009 | 5.786 / 6.122 | +5.8% | 363.5 / 384.9 |
| OG42 protein | 9,009 / 9,009 | 5.611 / 5.918 | +5.5% | 451.9 / 501.6 |

The physical `root_eta_bound_scores` count includes five starts per X1 root.
Adaptive sampling reduced grid scores from 639,904 to 226,113 for DNA
and 220,226 for protein. It preserved charges of 32 plus five starts
for skips or 32 plus actual profile trials for survivors. Screen time
fell from 83.674 to 48.568 s and from 91.732 to 52.437 s, respectively.
Each X1 comparison is a single observation subject to order and host load.

**OG42 was slower on the candidate** in 6/8 DNA and 8/8 protein pairs.
Median peak RSS rose 5.9% and 11.0%, respectively. Median screening time
rose only 1.3 ms and 0.8 ms. Subtracting screening from each pass left
median times of 5.714 / 6.047 s for DNA and 5.538 / 5.843 s for protein.
The cause of the additional time and memory remains unresolved.

## Measurement

Separate processes ran serially without CPU binding. X1 had no warm-up,
baseline first on DNA and candidate first on protein. OG42 had two blocks
per datatype, each with one excluded warm-up pair and four measured pairs
in alternating order. The first block used the X1 order for pair 1.
The second reversed fixture and starting order to check the first block’s
protein slowdown. OG42 figures use all eight measured pairs per datatype,
taking each arm’s median wall time and median process peak RSS.

Root-pass time includes cursor, cache and pool setup, screening, fitting,
ordered collection and teardown. It excludes input, initial scoring and
writing buffered results. Peak RSS covers the whole process (Darwin
`wait4` bytes divided by 2²⁰). The JSON also gives maximum measured peaks.

## Inputs and dispatch

* X1 B DNA and X1 A protein are 10,000-tip simulations with 1,000 species.
  All four inputs per case matched the [inventory](ordered-dtlx-roots-inputs-20261220.json).
  The 502-tip controls use real Triphyophyllum/Ancistrocladus OG0000042
  data from 24 species. Both arms and datatypes used the archived positive
  start, with 145 branches floored to `1e-5` and SHA-256
  `a86c1ac6070569b8e4045407694f4c59c5c5266a93984b2493b31267d81e7c1b`.
  The [raw DNA probe](positive-transfer-probes-20261223.md) found 24 zero-length
  branches. Tip state masks had empty intersections in two zero-length
  components across three sites, giving sequence log likelihood −∞ despite
  finite reconciliation.
* DTLX used D = T = 0.1, L = 0.2, detection 1 and free root η. DNA used
  GTR+R4 starting at 0.35 and protein LG+R4 at 0.45. Each pass requested
  eight workers, all roots and 2,000,000 trials, with default caches,
  no MAD and no application CPU, memory or wall limit.
* A temporary driver derived from
  [root_eta_profile.cpp](../../benchmarks/streamed_spr/root_eta_profile.cpp)
  accepted both sizes. It included each arm’s unchanged `src/search/nni.cpp`
  and kept the ordered `RootProfileWorkers::take` loop and scalar fallback.
  No gates changed. Every row came from the worker pool. X1 used eight
  workers on 19,999 gene nodes. OG42 used the ordinary small-tree path on 1,003
  gene nodes and 47 species nodes, with four workers and nine bound scores
  per root in both arms. The small-tree screen used no adaptive refinement.

## Audit

The [JSON audit](ordinary-root-dispatch-20261223.json) gives full-precision results,
input hashes and process records in order (pair 0 denotes warm-up).
`checked_rows` counts rows per pair. `measured_row_pairs` includes repeats.
`*_rows_sha256` hashes headerless TSV with LF and 17 significant digits
in this order — one-based edge ordinal, charge, completion, η, sequence,
reconciliation, prior, ascertainment correction, MAD weight and joint score.
`*_scores_sha256` hashes the last column alone including LF and `-inf` skips.

Checks covered contiguous order, completion, charges, skips and recomputed
finite objectives. Skips kept incumbent fields with objective −∞.
Replaying improvements greater than 1e−8 from the initial
objective also selected the maximum finite score in every pass. The same
ordinal on identical gene-tree inputs with unchanged
[root traversal](../../src/search/root_candidates.cpp) implies identical
rooted clades, hence rooted Robinson–Foulds (RF) distance zero between arms.
Skipped optima remain untested. These fixed-tree passes establish neither
end-to-end ML speed nor RF recovery against truth.

## Build and provenance

The baseline archive `source.tar.gz` had PAX commit
`196bed8da86502f1a5f58cf23ff9bf8222dc4dbc`. Its SHA-256 matched
`36006515b958a3f0cba2b51b7e135aab5e2c809a8c26db96c2c9d04205ec0133`
before extraction into private scratch. The project copy lacks Git
metadata. The candidate identifier `df8d76bd` comes from the task. Both compile
as 0.1.60-dev.

macOS 27.0.1 arm64, AppleClang 21.0.0, CMake 3.31.8, Python 3.12.16
(`-B`) and BEAGLE source `615c85312953c7febffc0d79b213d060e5302412`.
For each build, a temporary `probe.cmake` added the diagnostic target
`ordinary` after project setup, linked it to `aioi_core` and applied
the core and NNI compile settings.
Compiler flags matched across arms, including `-O3 -DNDEBUG -std=c++20`
and `AIOI_ORDERED_APPLE_TRANSITION=1` for the driver.

```sh
cmake -S "$src" -B "$build" -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_BEAGLE_SOURCE_DIR="$beagle" -DCMAKE_PROJECT_aioi_INCLUDE="$scratch/probe.cmake" \
  -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
cmake --build "$build" --target ordinary -j6
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
"$build/ordinary" "$data/$fixture" "$datatype" 8 2000000
```

The source hashes cover `CMakeLists.txt` and all files under `cmake`, `include`
and `src`, sorted by relative path. Hash each file and then the concatenated
lines of lowercase SHA-256, two spaces, path and LF.

| SHA-256 | Baseline | Candidate |
|---|---|---|
| Sources | `9b577effd005b9143986ace241ecb79d68d0b07a6b02493b59d136b0fc32b5f6` | `c0204476d1acdb3b51385bc767dd6c6c3cc0b3fc7d7afe0f06e62034d29f708c` |
| Diagnostic binary | `8ad67f7a33148804bf33304bfcfaa21dfe8d6bd95d6ce1b41081e685b8642c99` | `83bd03e2a736aa124093b5347859cba41993dfc84df6e39ff68f1d08aad22d7b` |

The shared diagnostic source had SHA-256
`ad27d03e8e7c72453d075c8dd519cbd6cf5f31cfd6f50240ce938a760f49880c`.
