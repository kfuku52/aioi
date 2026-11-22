# Parallel efficiency for within-family R4 inference

The new macOS arm64 prototype extends the [previous branch-rescoring prototype](../branch-site-rescore-20261122/README.md).
Both run the same deterministic branch optimizer with DTL reconciliation.
This study measures one synthetic family at a time. The target has 1,000
species and 10,000 gene tips. The shorter case has 250 species and 1,000
gene tips. The supplied GTR+R4 and LG+R4 alignments have 768 and 256 columns
respectively. The fresh runs used a shared Apple M2 Max (8 performance cores,
4 efficiency cores, 64 GiB) and Apple Clang 21 Release builds.

[Complete experimental patch against 6c7b5bf6](parallel-r4.patch) ·
[Benchmark driver](compare.py) · [Numerical checks](oracle.cpp) ·
[Measurements, input and binary hashes](measurements.json.gz)

## Measured efficiency

The primary comparison used fresh processes, one at a time. The two
four-worker methods ran twice per model/size, in opposite orders. The
protein series reversed the DNA ordering. Each executable also ran once
at one worker per model/size. Entries are median wall seconds at each
width. Efficiency is that executable's own one-worker time divided by
four times its four-worker time. Individual observations, load averages,
timestamps, 600-second wall limits and commands are in the archive.

| Gene tips | Model | Previous 1T s | Previous 4T s | New 1T s | New 4T s | Improvement at 4T | New 1T / 4T | 4T efficiency |
|---|---|---|---|---|---|---|---|---|
| 1,000 | GTR+R4 | 11.51 | 5.79 | 10.76 | 4.85 | 1.19× | 2.22× | 49.7% → 55.4% |
| 1,000 | LG+R4 | 19.51 | 11.70 | 19.36 | 10.24 | 1.14× | 1.89× | 41.7% → 47.3% |
| 10,000 | GTR+R4 | 83.72 | 51.31 | 81.68 | 37.57 | 1.37× | 2.17× | 40.8% → 54.4% |
| 10,000 | LG+R4 | 173.24 | 77.57 | 166.22 | 61.29 | 1.27× | 2.71× | 55.8% → 67.8% |

The following table shows previous → new four-worker medians. Phase
times are inclusive, with dense solves inside final verification on these
fixtures. CPU seconds sum across all threads in the process. Peak RSS
is the process high-water mark.

| Gene tips | Model | Branch optimization s | Model fitting s | Final verification s | Dense solves s | Process CPU s | Peak GiB |
|---|---|---|---|---|---|---|---|
| 1,000 | GTR+R4 | 2.46 → 2.08 | 2.92 → 2.42 | 0.16 → 0.11 | 0.08 → 0.03 | 12.49 → 11.80 | 0.56 → 0.56 |
| 1,000 | LG+R4 | 5.85 → 4.59 | 5.28 → 5.14 | 0.28 → 0.25 | 0.08 → 0.05 | 23.46 → 24.25 | 0.78 → 0.75 |
| 10,000 | GTR+R4 | 24.59 → 20.98 | 8.13 → 6.51 | 14.70 → 6.10 | 12.48 → 3.91 | 88.10 → 88.08 | 5.88 → 5.83 |
| 10,000 | LG+R4 | 43.31 → 41.40 | 14.30 → 8.68 | 16.10 → 7.34 | 12.46 → 3.95 | 168.33 → 171.54 | 8.03 → 8.00 |

In the single-worker 10,000-tip runs the reference LU forward-substitution
phase took 4.4–4.8 s on the new build and 2.0–2.1 s on the preceding build.
The full four-worker verifier was faster on both models. The one-worker
denominators are single observations on a shared host; the paired four-worker
times measure the change directly.

## Scaling above four workers

An additional paired series reran four and eight workers using the new
binary. The 10,000-tip measurements are single observations per width and
model. The 1,000-tip series used both orders. Use the paired four-worker
time in this table for the incremental eight-worker comparison.

| Gene tips | Model | Runs per width | 4T wall s | 8T wall s | 4T / 8T | 4T CPU s | 8T CPU s |
|---|---|---|---|---|---|---|---|
| 1,000 | GTR+R4 | 2 | 4.44 | 3.75 | 1.18× | 11.62 | 12.73 |
| 1,000 | LG+R4 | 2 | 6.77 | 5.54 | 1.22× | 20.19 | 21.53 |
| 10,000 | GTR+R4 | 1 | 38.39 | 35.86 | 1.07× | 88.14 | 97.94 |
| 10,000 | LG+R4 | 1 | 61.48 | 50.90 | 1.21× | 171.60 | 185.25 |

## Implementation

- Each worker forms the root mixture for its own sites in the dispatch
  already rebuilding the branch-to-root path. The caller performs the
  weighted site summation in its original order. Independent site
  ranges also form the coefficients used to score a trial branch length.
- On large native FreeRate traversals, branches with bit-identical lengths
  share a transition matrix computation for each category. Workers first
  write disjoint owner slots. After a barrier, other branches receive
  copies in their existing slots. Model-wide changes reuse compact tip
  rows for the same taxon. A relabel, site-block replacement, layout rebuild or workspace release
  invalidates the corresponding reuse. Single-worker trials can also
  benefit from removing repeated matrix and tip work.
- The independent DTL verifier processes several original eight-column LU
  tiles concurrently. Each tile has private scratch. Workers share the
  read-only factorization and preserve each right-hand side's pivot order,
  coefficient order, residual test and output index. Systems with at least
  256 species-tree *nodes* are eligible. The memory-limited path retains
  its original chunk size, and the optimized search solver remains
  independent of this verifier. The parent timer covers the full parallel
  solve. Fine-grained forward, backward and residual timers cover serial
  tiles only.

The standalone patch includes the prerequisites from the preceding
experimental builds. The production CLI at the base commit exposes one
compute thread. The prototype retains the existing sequence activation
thresholds and public single-worker defaults.

## Likelihood and regression checks

All 28 primary fits and all 12 additional scaling fits returned feasible
partials at the registered evaluation ceilings. Every row matched
the archived production scores, tree, model, reconciliation state and
ordinary search trace. The binary trace also matched for every completed
branch rescore, including subsequently rejected changes. The final
independent reconciliation difference and solver diagnostics matched within
each group. No measured run failed, was missing or reached the wall timeout.
The small controls use 128 gene tips and a ceiling of 400 evaluations.

| Gene tips | Model | Evaluations | Branch events per fit | Sequence log L | Joint log L |
|---|---|---|---|---|---|
| 1,000 | GTR+R4 | 51,000 | 3,990 | -521045.5061188602 | -524827.5841828543 |
| 1,000 | LG+R4 | 46,000 | 3,996 | -292263.2384785569 | -296045.3165425509 |
| 10,000 | GTR+R4 | 544,616 | 39,965 | -5204401.0877947770 | -5247734.8032353343 |
| 10,000 | LG+R4 | 504,122 | 39,934 | -2913422.4497451480 | -2956756.1651857053 |

The measurement ends after the initial branch sweeps and a prefix of model
optimization. The results describe elapsed time and CPU cost for that fixed
amount of search in a single family.

The 16 threshold and memory-limit controls and the two four-worker
ThreadSanitizer fits from the preceding protocol were rerun. The
[additional numerical test](oracle.cpp) compares complete byte streams
at one and four workers for matrix dimensions 255, 256 and 257, partial
and multiple LU tiles, pivot swaps, zero and extreme-scale columns, and
independent DTLX scores at three eta values. It also checks root likelihood
and edge coefficients after changing tip labels, branch lengths and rates
and releasing the numeric workspace, with fresh BEAGLE rescoring. An explicit
32-pattern streaming case must match the unblocked score bit for bit through
two passes over the input. An earlier build failed this regression because
it retained the previous block's tip masks. The corrected executable was
rebuilt and the main measurements were restarted. Seven finished pre-fix
observations and one manually interrupted trial were excluded; the archive
keeps the exploratory observations separately. The
previous and new Release libraries and the new ThreadSanitizer library
returned the same digest. Thirteen targeted CTests and all 560 registered
single-worker GeneRax/aioi fits passed. [Standing audit](standing.json)

## Reproduction

Use a fresh source copy of `6c7b5bf6` for each binary. For the previous
executable, follow the [branch-rescoring build instructions](../branch-site-rescore-20261122/README.md#reproduction).
For the new executable apply the single cumulative patch to the base commit.
Use identical dependency, compiler and Release flags. From the worktree
containing the benchmark drivers, run

```sh
(cd "$new_source" && git apply "$repo/docs/validation/parallel-r4-efficiency-20261122/parallel-r4.patch")
cmake -S "$new_source" -B "$new_build" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$beagle"
cmake --build "$new_build" --target aioi --parallel 4
study=docs/validation/parallel-r4-efficiency-20261122
python3 "$study/compare.py" --previous "$previous_build/aioi" --candidate "$new_build/aioi" --directory "$results/primary"
python3 "$study/compare.py" --previous "$previous_build/aioi" --candidate "$new_build/aioi" --directory "$results/scaling" --eight --sizes 10000 1000
```

Use `--sizes 1000` for a shorter comparison. For the numerical test compile
`oracle.cpp` with C++20 and the matching source include directory, and link
the matching `libaioi_core.a` and BEAGLE library. The sanitizer build uses
`-fsanitize=thread -fno-omit-frame-pointer` for C, C++ and the test executable.
