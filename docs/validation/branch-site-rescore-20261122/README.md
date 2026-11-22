# Site-pattern parallelism after a branch-length change

This experiment builds on the [native tree-level parallel prototype](../thread-scaling-r4-20261122/README.md)
at commit `6c7b5bf6`. The new macOS arm64 binary parallelizes native
pruning along the invalidated path when rescoring an individual branch-length
change. It uses the existing CLI branch optimizer and its independent final
verification. The production CLI at that commit accepts one worker.

[Incremental patch](site-bands.patch) ·
[Fixed-work driver](../../../benchmarks/cpu_budget_r4/branch_site_scaling.py) ·
[Threshold and race-check driver](check_boundaries.py) ·
[Raw observations, commands and checksums](measurements.json.gz)

## Whole-process results

All times are seconds. The one-worker column is one observation of the new
prototype in serial mode. Each four-worker column is the median of two fresh
processes on the same input. The two four-worker methods ran in both orders
for each model. Workloads ran one at a time on a shared Apple M2 Max
(8 performance cores, 4 efficiency cores, 64 GiB). The Release builds used
Apple Clang 21. Other jobs shared the machine. The archive records timestamps,
load averages, executable/input hashes, process CPU and peak resident memory.

| Gene tips | Model | New 1T s | Previous 4T s | New 4T s | 1T / new 4T | Previous 4T / new 4T |
|---|---|---|---|---|---|---|
| 1,000 | GTR+R4 | 11.29 | 6.08 | 5.15 | 2.19× | 1.18× |
| 1,000 | LG+R4 | 19.31 | 13.23 | 9.19 | 2.10× | 1.44× |
| 10,000 | GTR+R4 | 84.46 | 64.24 | 51.28 | 1.65× | 1.25× |
| 10,000 | LG+R4 | 159.44 | 139.82 | 78.58 | 2.03× | 1.78× |

At 10,000 tips, the new four-worker observations were 50.44 and 52.12 s
for GTR+R4, and 77.01 and 80.16 s for LG+R4. Total process CPU grew by
3.3% and 5.4%, respectively, compared with the previous four-worker prototype.

| Gene tips | Model | Rescore 1T s | Rescore previous 4T s | Rescore new 4T s | Rescore speedup at 4T | Previous CPU s | New CPU s | Previous GiB | New GiB |
|---|---|---|---|---|---|---|---|---|---|
| 1,000 | GTR+R4 | 1.66 | 1.67 | 0.76 | 2.19× | 11.57 | 11.87 | 0.56 | 0.56 |
| 1,000 | LG+R4 | 6.50 | 6.49 | 2.38 | 2.73× | 19.39 | 20.32 | 0.78 | 0.78 |
| 10,000 | GTR+R4 | 23.18 | 22.93 | 10.13 | 2.26× | 85.14 | 87.98 | 5.76 | 5.88 |
| 10,000 | LG+R4 | 90.61 | 90.89 | 29.03 | 3.13× | 160.19 | 168.83 | 7.96 | 8.02 |

Branch-rescore time is the inclusive wall time inside
`branch_coordinate_verify`. The whole process also reads the input, optimizes
the model and branches, evaluates DTL and performs final verification. CPU
seconds sum across the process's threads. RSS is the whole-process high-water
mark. The previous four-worker binary also parallelized whole-tree model
updates. Its serial path for individual branch edits is the control for the
additional effect of site-pattern parallelism.

## Likelihood and search-path verification

A single synthetic family has 768 DNA or 256 protein sites, with 250 species
at 1,000 gene tips or 1,000 species at 10,000 tips. Each paired trial uses
identical generated files, seed 422, the same supplied tree, undated DTL,
all-edge root search, support off, and a fixed evaluation ceiling. The
ceilings include initial branch optimization and a prefix of model fitting.
All 24 fits (4 small controls, 10 medium, 10 large) returned feasible,
independently verified partials at the evaluation limit. Zero fits failed,
were missing, or exceeded the separate 600-second wall limit. Time to
convergence and likelihood at a fixed process-CPU allowance were not
measured here.

| Gene tips | Model | Evaluations | Branch-rescore events per trace | Sequence log L | Joint log L |
|---|---|---|---|---|---|
| 1,000 | GTR+R4 | 51,000 | 3,990 | -521045.5061188602 | -524827.5841828543 |
| 1,000 | LG+R4 | 46,000 | 3,996 | -292263.2384785569 | -296045.3165425509 |
| 10,000 | GTR+R4 | 544,616 | 39,965 | -5204401.0877947770 | -5247734.8032353343 |
| 10,000 | LG+R4 | 504,122 | 39,934 | -2913422.4497451480 | -2956756.1651857053 |

On every fit we compared the complete score object, parameter estimates,
substitution matrix, search counters, budget, reconciliation state, final
Newick and ordinary search trace with the archived production control on
identical inputs. All 24 matched. A binary trace additionally records each
completed branch rescore on the new binary, including proposals subsequently
rejected. Each record has the node identifier and the exact 64-bit values
of the proposed length, sequence log likelihood and joint objective.
For each model and size the new four-worker traces matched their one-worker
control byte for byte. The new timed arms include the cost of writing this
trace. The previous binary ignores the trace switch. This comparison covers the complete paths through the
specified evaluation ceilings. Additional calculations at the final state
retain their existing numerical tolerances.

## Scheduling and numerical checks

The coordinator prepares matrices, dependency tokens and the sorted dirty
path. One dispatch covers the whole path. Each worker owns a contiguous band
of alignment patterns and evaluates that band from the deepest changed node
to the root. A site with a representative inside its worker's band can copy
the existing result. If its representative belongs to another band, the
worker recomputes it locally from the corresponding child values. All
workers finish before the coordinator certifies the rows. Root summation
retains the original per-site arithmetic and order. Whole-tree model
updates continue using independent nodes at a common tree level.

The added path runs for a certified branch rescore in the shared native
FreeRate engine, at least 128 compressed patterns and two or more requested
workers. The 128-pattern cutoff is an experimental scheduling choice. The
benchmark uses the four-state DNA and twenty-state protein kernels on macOS
arm64. One-worker runs, the 128-tip controls, and runs
with a memory limit use the existing branch path.

The boundary tests used 1,000 tips and 127, 128 or 129 distinct patterns,
17 repeated columns, ambiguous and gap masks, and a zero-rate category.
They also ran a 129-pattern case with a 4 GiB memory limit. In 16/16 fits
the activation counter matched the expected path, final states passed
independent verification, and serial and four-worker trace bytes agreed.
ThreadSanitizer exercised the added path on both models with four workers.
The ten targeted Release CTests and the registered 560-fit single-worker
[five-method control](standing.json) also passed. The earlier 10,000-tip
GTR fixed-parameter backend discrepancy is documented in the
[preceding study](../thread-scaling-r4-20261122/README.md#six-fixed-tree-model-updates).

## Reproduction

Build the [preceding prototype](../thread-scaling-r4-20261122/README.md#reproduction)
from the base commit in a scratch tree. Build a second copy with both patches
applied, using the same BEAGLE dependency and Release settings. The new
patch is relative to the previous prototype. Run from a worktree containing
the benchmark drivers and the archived production observations.

```sh
(cd "$site_source" && git apply "$repo/docs/validation/thread-scaling-r4-20261122/native-levels.patch" &&
  git apply "$repo/docs/validation/branch-site-rescore-20261122/site-bands.patch")
cmake -S "$site_source" -B "$site_build" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$beagle"
cmake --build "$site_build" --target aioi --parallel 4
python3 benchmarks/cpu_budget_r4/branch_site_scaling.py --previous "$previous_build/aioi" \
  --prototype "$site_build/aioi" --directory "$results/fixed"
python3 docs/validation/branch-site-rescore-20261122/check_boundaries.py \
  --prototype "$site_build/aioi" --directory "$results/boundaries"
```

Use `--sizes 1000` for the shorter whole-fit comparison. For the race check,
compile both C and C++ with `-fsanitize=thread -fno-omit-frame-pointer`
and run the boundary driver with `--sanitizer` and a fresh results directory.
