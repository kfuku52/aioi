# Large-family R4 pruning and branch rescoring on Apple arm64

These timings use one synthetic family per process. The target has 1,000 species and 10,000 gene tips. The smaller fit has 250 species and 1,000 gene tips. GTR+R4 uses 768 alignment columns and LG+R4 uses 256. All fits include undated DTL, root search set to all, root support off, and the same deterministic evaluation ceiling within each model and size. The bound covers the initial branch sweeps and part of model fitting. It makes the amount of work and the returned objective directly comparable.

## Standard single-worker build

The regular optimized Apple Clang 21 arm64 build uses an ordered 20-state protein kernel for large FreeRate families. It transposes the two transition matrices once per node and category and computes independent parent states in parallel SIMD lanes. Each parent state's first 16 products round before addition and the last four use fused multiply-add. This matches the instruction order of the preceding arm64 Release reduction. The combined ASan/UBSan build instruments the old inner loop and uses fused multiply-add throughout. The same-build byte comparison detected that difference; its optimized kernel reproduces that build’s scalar rounding as well. The ordinary Release executable hash was identical before and after this sanitizer-specific correction. The two-observed-tip shortcut continues to handle cherries. The kernel uses the existing shared workspace and starts at the existing 1,000-tip threshold. The generic path handles explicit memory budgets.

| Gene tips | Runs per build | Previous wall s | New wall s | Speedup | Process CPU s | Peak GiB |
|---|---|---|---|---|---|---|
| 1,000 | 2 | 19.34 | 13.00 | 1.49× | 19.25 → 12.96 | 0.77 → 0.78 |
| 10,000 | 1 | 160.28 | 107.46 | 1.49× | 160.10 → 107.35 | 7.99 → 8.01 |

The standard CLI comparison used the base Release binary and a fresh normal Release build. The 1,000-tip pairs ran in both orders. The target has one observation per build. A single additional pair exercised the standard GTR+R4 path at 1,000 tips. All eight fits matched their archived serial controls exactly on likelihoods, model estimates, returned tree, search trace, budget and reconciliation state. The stock regression test compares the root score, edge coefficients and inside messages as raw bytes against the generic native implementation and also checks a fresh BEAGLE evaluation.

## Four-worker prototype

The previous executable is the [preceding parallel R4 build](../parallel-r4-efficiency-20261122/README.md). The candidate additionally projects each child independently. An unambiguous tip selects one transition-matrix column. Ambiguous tips use the same ordered dot product as internal children. Independent parent states vectorize for four-state DNA and 20-state proteins. Each worker retains its own site range, including duplicate-site copies, so local reads are confined to completed sites. A zero category rate uses the identity transition. The reference DTL solver specializes the four complete forward-substitution rows and handles the final one to three rows separately.

| Gene tips | Model | Previous 1T s | Previous 4T s | New 1T s | New 4T s | Improvement at 4T | New 1T / 4T | 4T efficiency |
|---|---|---|---|---|---|---|---|---|
| 1,000 | GTR+R4 | 10.64 | 4.43 | 9.48 | 4.61 | 0.96× | 2.06× | 60.0% → 51.4% |
| 1,000 | LG+R4 | 19.05 | 6.67 | 13.65 | 5.51 | 1.21× | 2.48× | 71.4% → 61.9% |
| 10,000 | GTR+R4 | 81.74 | 37.85 | 75.50 | 37.30 | 1.01× | 2.02× | 54.0% → 50.6% |
| 10,000 | LG+R4 | 162.20 | 61.27 | 110.08 | 47.43 | 1.29× | 2.32× | 66.2% → 58.0% |

The four-worker entries are medians of two fresh runs per executable with reversed ordering. The one-worker entries use one run per executable. Protein reverses the order within each pair. The same shared Apple M2 Max (8 performance and 4 efficiency cores, 64 GiB) ran each measurement sequentially. Four-worker efficiency uses the serial time of the same executable divided by four times its four-worker time. The archive includes timestamps, input and binary hashes, commands, load averages and individual results.

| Gene tips | Model | Branch optimization s | Model fitting s | Final verification s | Dense solves s | Process CPU s | Peak GiB |
|---|---|---|---|---|---|---|---|
| 1,000 | GTR+R4 | 1.83 → 1.82 | 2.28 → 2.46 | 0.10 → 0.11 | 0.03 → 0.04 | 11.54 → 11.66 | 0.59 → 0.59 |
| 1,000 | LG+R4 | 3.35 → 2.52 | 2.86 → 2.55 | 0.22 → 0.22 | 0.03 → 0.03 | 20.24 → 15.15 | 0.78 → 0.78 |
| 10,000 | GTR+R4 | 21.23 → 21.31 | 6.58 → 6.33 | 6.11 → 5.62 | 3.91 → 3.40 | 87.76 → 85.46 | 5.82 → 5.85 |
| 10,000 | LG+R4 | 41.37 → 29.68 | 8.69 → 7.23 | 7.32 → 6.69 | 3.92 → 3.30 | 170.97 → 121.32 | 7.98 → 8.00 |

Process CPU includes all workers. RSS is the process high-water mark. Phase times are inclusive. The serial LU phase times at 10,000 gene tips were

| Model | Serial forward s | Serial backward s | Serial residual s |
|---|---|---|---|
| GTR+R4 | 4.40 → 1.97 | 6.26 → 6.26 | 3.95 → 3.99 |
| LG+R4 | 4.43 → 1.97 | 6.31 → 6.26 | 4.05 → 3.97 |

A trial that also specialized the four-row residual pass increased one-worker residual time from 3.99 to 16.69 s on GTR+R4. The candidate retains the original residual traversal and its per-column tolerance. A deterministic 1,999-row dense solve with 32 right-hand sides reproduced the regression and verified its removal. The archived exploratory series includes ten completed fits and one interrupted protein serial fit. Two preliminary protein arithmetic variants (all products fused or all separately rounded) produced different raw edge coefficients and were excluded.

## Eight-worker target check

One additional 4T/8T pair per model used the same candidate on 10,000 gene tips. Each pair matched the archived scientific results and per-branch trace. These four observations are separate from the primary four-worker medians.

| Model | 4T wall s | 8T wall s | Speedup | 4T CPU s | 8T CPU s |
|---|---|---|---|---|---|
| GTR+R4 | 36.70 | 34.85 | 1.05× | 83.54 | 96.01 |
| LG+R4 | 47.55 | 41.80 | 1.14× | 120.98 | 131.91 |

## Scientific and execution checks

| Gene tips | Model | Evaluations | Branch events per fit | Sequence log L | Joint log L |
|---|---|---|---|---|---|
| 1,000 | GTR+R4 | 51,000 | 3,990 | -521045.5061188602 | -524827.5841828543 |
| 1,000 | LG+R4 | 46,000 | 3,996 | -292263.2384785569 | -296045.3165425509 |
| 10,000 | GTR+R4 | 544,616 | 39,965 | -5204401.0877947770 | -5247734.8032353343 |
| 10,000 | LG+R4 | 504,122 | 39,934 | -2913422.4497451480 | -2956756.1651857053 |

All 28 matched-work CLI runs (24 large or medium fits and four 128-tip controls) produced independently verified partial fits at the evaluation limit and passed the per-model artifact and per-branch trace equality checks. Missing, failed and timed-out counts were zero. Trace comparison includes rejected branch changes. The numerical oracle also exercises ambiguous states, zero rates, rate changes, tip relabels, explicit replacement of site blocks, DTLX at multiple eta values, pivot swaps, extreme right-hand sides and incomplete LU tiles. The Release and ThreadSanitizer libraries reproduce the historical oracle digest. Sixteen boundary and memory-limit cases, two ThreadSanitizer CLI fits and 13 targeted CTests cover the threaded binary. The standing suite uses JC with one worker and serves as a separate regression control. [Standing audits and accuracy](standing.json)

## Search depth at 10,000 tips

Both timed aioi fits reached the evaluation ceiling in round zero, with zero topology candidates and zero root candidates. Each exported tree retained every unrooted split of its supplied starting tree. An earlier aioi run with a 300-search-CPU-second ceiling used the same four input file hashes for each model. It also stopped before proposing any topology and returned a higher joint log likelihood. The reconciliation contribution was identical across these fits, so the gain came from the sequence component.

We supplied each timed aioi tree to IQ-TREE 3.1.4 on the identical alignment. With `-te`, IQ-TREE refitted continuous parameters on that topology. With `-t` and `-n 1`, it ran one search iteration starting from that tree. Both used four threads, seed 7 and `--keep-ident`. The DNA model used `GTR+FO+R4` to estimate nucleotide frequencies and the protein model used `LG+R4`. Gains are in natural-log units relative to the timed aioi fit. RF is the unrooted symmetric split difference from its returned tree.

| Model | IQ-TREE fixed topology, sequence gain | IQ-TREE one iteration, sequence gain | One-iteration RF | Aioi 300 CPU s, joint gain |
|---|---:|---:|---:|---:|
| GTR+R4 | +0.56 | +9.74 | 10 | +1,064.12 |
| LG+R4 | +1.24 | +1,217.10 | 44 | +3,945.92 |

IQ-TREE also rescored the exported short-budget and 300-second aioi states with lengths and model parameters fixed. Absolute sequence log-likelihood differences were below 0.00001 for DNA and 0.010 for protein. The four diagnostic refits/searches and four fixed-state evaluations completed. Default-stop IQ-TREE and GeneRax searches on these two inputs remain unmeasured. The standing 560-fit control uses other alignments and a JC model. [Scores, input fingerprints and fixed-state model arguments](search-depth.json) · [Original 300 CPU-second fits](../cpu-budget-r4-20261122/README.md)

## Reproduction

Build the standard CLI from the current worktree in Release mode. For the parallel experiment, apply the [standalone patch](parallel-r4.patch) to a fresh copy of `6c7b5bf68dfb4654decaabf76aab45118d1f692b`. For the control build apply the [preceding standalone patch](../parallel-r4-efficiency-20261122/parallel-r4.patch) to a second copy of that same commit. Use identical CMake flags and BEAGLE sources. Run the commands from the worktree containing the benchmark drivers.

```sh
cmake -S "$candidate_src" -B "$candidate_build" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$beagle"
cmake --build "$candidate_build" --target aioi --parallel 4
python3 docs/validation/parallel-r4-efficiency-20261122/compare.py --previous "$previous_build/aioi" --candidate "$candidate_build/aioi" --directory "$results/threaded"
python3 docs/validation/r4-pruning-kernels-20261122/compare_stock.py --previous "$stock_before/aioi" --candidate "$stock_after/aioi" --directory "$results/stock"
```

Both drivers accept `--sizes 1000` for a shorter run. To reproduce the stock oracle digest with the shared C++ test, omit its experimental `study_threads.hpp` include and the assignment to `aioi::detail::study_threads`, then link against the normal Release library. Both passes in that build use its single worker. The normal build passed all 78 native Release CTests and the combined ASan/UBSan large-workspace regression. The [raw measurements](measurements.json.gz) include source and executable fingerprints, oracle digests, sanitizer results, CTest output and excluded exploratory runs. The [numerical oracle](../parallel-r4-efficiency-20261122/oracle.cpp) and [boundary checks](../branch-site-rescore-20261122/check_boundaries.py) are shared with the earlier study.

### Intermediate result from the full IQ-TREE LG+R4 search

At 08:55 JST on November 23, the still-running four-thread IQ-TREE 3.1.4 search had recorded iteration 8 and a best candidate sequence log likelihood of −2,912,205.35041 on the registered 10,000-tip protein alignment. The checkpoint marked the search unfinished. The candidate had unrooted RF 44 from the supplied starting tree. Its branch lengths and topology matched the labeled IQ-TREE tree file to within 0.000000000050 per edge.

On the identical alignment, the previously archived aioi evaluation-limited fit had sequence log likelihood −2,913,422.44975 (1,217.10 below that intermediate IQ-TREE score). The aioi fit at 300 search CPU seconds had sequence log likelihood −2,909,476.53137 (2,728.82 above it). Those aioi runs used a joint objective. These differences compare only their sequence components, at different amounts of search work. The terminal default IQ-TREE likelihood and runtime are still open.

IQ-TREE independently replayed the checkpoint’s printed model and branch lengths within 0.000011 of its recorded score. Aioi requires a binary root. Splitting the pendant edge to g00000 preserved all 19,997 unrooted edge lengths exactly. Aioi's built-in full-precision LG frequencies differed from the checkpoint's rounded frequencies by at most 0.00000000460, and the resulting likelihoods differed by 0.00991. Supplying the complete aioi model to IQ-TREE reduced the cross-engine difference to 0.000014. [Frozen checkpoint, tree, executable and input hashes, and all replays](iqtree-lg-live.json.gz)

A separate one-thread default search on the identical alignment, starting tree, model, binary and seed reported the same improving tree at iteration 1. Its iteration-1 checkpoint and the four-thread iteration-8 checkpoint contained identical rank-0 candidate strings, including every branch length, identical printed model parameters and byte-identical labeled tree files. Both logs reported the candidate at iteration 1. The fixed scores above therefore apply to both retained states. Both searches were unfinished when sampled. [One-thread checkpoint, exact equality checks and four-thread replay reference](iqtree-lg-worker-replay.json.gz)

## How much of the intermediate protein score carries over at common branch lengths?

The supplied tree and the iteration-8 IQ-TREE checkpoint differed by 44 unrooted splits (RF distance). Both contained the original 5,000/5,000 root split. Each topology was scored twice on all 10,000 sequences, once with its own branch lengths and once with every unrooted branch set to 0.08, the median supplied length. Both serializations preserved their 19,997 intended edge lengths exactly. LG+R4 parameters were fixed at the same full-precision values across all four cells. Both engines independently scored every sequence likelihood within 0.0001. Aioi also scored undated DTL under the same root and fixed duplication, transfer and loss parameters of 0.1, 0.1 and 0.2.

| Branch lengths | Δ sequence log likelihood | Δ DTL log likelihood | Δ joint score |
|---|---:|---:|---:|
| Each tree’s own lengths | +18,009.41 | +16.25 | +18,025.66 |
| All unrooted edges at 0.08 | +2,156.64 | +16.25 | +2,172.89 |

Differences compare the IQ-TREE checkpoint with the supplied starting tree. Even with a common branch length, the checkpoint topology scored higher on both components. Equalizing lengths reduced its sequence advantage substantially. The four fixed scores do not determine the final fit obtainable after optimizing each topology’s branch lengths. [All trees, model values, rooting checks, scores and execution inventories](iqtree-lg-length-crossover.json.gz)
