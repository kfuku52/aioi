# Streamed SPR on 502 empirical gene copies

[Full OG0000042 comparison and 10,000-tip elapsed-time and topology checks](empirical-and-10k.md)

A sample of the original LG+R4 joint search found BEAGLE's two-child partial likelihood update at the top of 1,204 of 1,549 active-thread samples. The Apple arm64 Release kernel evaluates the same even and odd state sums in two SIMD lanes. The existing identity-category path and the generic fallback for aliased destinations still apply.

| Workload | Baseline elapsed s | Arm64 kernel elapsed s | Verified result |
|---|---:|---:|---|
| Apple LG+R4, first 2,048 SPR proposals | 18.982 | 11.852 | All double scores identical |
| Apple GTR+R4, same proposals | 2.046 | 2.044 | All double scores identical |
| GNU/Linux LG+R4, first 512 proposals | 3.667 | 2.478 | All double scores identical |
| Apple LG+R4 sequence-only infer, 70,000 evaluation ceiling | 281.43 | 190.07 | Same verified tree, model, scores, counts and stop |

The Apple prefix times are medians of three runs per arm in alternating order. The GNU timings are means of two runs per arm on a local AArch64 VM with GCC 13.3. All runs used a single worker on a shared host. The native search row is one matched pair and includes initialization and final verification. Both processes returned verified partials at the work limit after 12,118 topology candidates and one accepted move. The input contained 502 tips from 24 species with 501 protein and 1,503 coding DNA columns. No private sequence or gene identifiers are included. [Per-run measurements and five-method audit](arm64-kernel.json)

The prefix driver takes a FASTA, datatype, rooted Newick, proposal count and binary score output. It times the unrestricted SPR prefix after the initial scoring pass. The output contains the initial score followed by one native double per proposal. To reproduce with two Release directories, compile and run the following once per build, then compare the two score files with `cmp`.

```sh
c++ -O3 -DNDEBUG -std=c++20 -Iinclude benchmarks/streamed_spr/score_prefix.cpp \
  "$build_dir/libaioi_core.a" -L"$build_dir/lib" -lhmsbeagle \
  -Wl,-rpath,"$build_dir/lib" -o "$build_dir/score_prefix"
"$build_dir/score_prefix" "$alignment" aa "$rooted_tree" 2048 "$build_dir/scores.bin"
```

The Apple release passed all 97 configured CTests, including the mathematical references. The pinned BEAGLE arithmetic test performed 9,432,000 bit comparisons on Apple and also passed on GNU/Linux. The five-method suite verified 560 fresh execution inventories at the standard 60-second wall ceiling. Each method completed all 112 inputs. [Five-method readout](../../five_method_comparison.md)

## Reconciliation on 16–31 species

The optimized DTL backend now uses its residual-checked tree factorization for repeated hidden-lineage solves starting at 16 species. The original eligibility for calculating the subcriticality certificate is preserved. Tests include 15, 16, 24, 32 and 64 species, both ladder and balanced trees, positive transfer, zero transfer, and rate changes.

On the 24-species empirical family, the first 2,048 unrestricted SPR candidates required 40,469 solves. At duplication/transfer/loss propensities (0.1, 0.1, 0.2) and (0.15, 0.1, 0.4), median elapsed time on Apple fell from 0.333 to 0.186 seconds and from 0.397 to 0.171 seconds. Means on the GCC 13.3 AArch64 VM fell from 3.52 to 1.45 seconds and 4.45 to 1.45 seconds. Candidate log likelihoods differed by at most 1.37e-12 across implementations, and the structured Apple scores were within 4.55e-13 of a dense reference on the first 32 candidates per rate set.

The whole joint searches include sequence scoring and model fitting. At 70,000 evaluations the two DNA pairs took about 52 seconds per arm. The first protein pair took 274.62 seconds before and 290.23 seconds after the change. At 200,000 DNA evaluations the first pair took 222.75 and 218.39 seconds. These pairs produced identical verified scores, splits, branch lengths and work counts. The stage-level speedup alone gives little information about time to convergence. [Raw timings, scientific differences and standing audit](medium-species-solves.json)

## Comparing optional starting topologies

For unique tip names, placing the root on the pendant edge of the lexicographically smallest name gives a stable representation of the unrooted tree. The same representation of the primary tree is reused for the optional start and its short search. The native duplicate-label case retains exhaustive canonicalization.

On Apple arm64, medians of three single-key measurements were 40.72 and 0.499 milliseconds on the 502-tip input, and 13.2065 and 0.00413 seconds on a balanced 10,000-tip input, for exhaustive and anchored generation respectively. These times cover one topology key. The test checks equality under rerooting, sibling order and differing branch lengths, as well as inequality for different splits. [Timings and standing audit](topology-key.json)

## Sharing protein matrices across patterns

The arm64 20-state double kernel loads two child-state coefficients from each transition matrix once for eight consecutive site patterns. Each pattern preserves its original multiplication and summation order. The scalar-width tail handles the last one to seven patterns.

On the empirical LG+R4 alignment, 2,048 unrestricted SPR proposals took 23.31 and 13.12 seconds at the median of three runs per arm on a concurrently loaded Apple M2 Max. On GCC 13.3 AArch64, means over two runs per arm for 512 proposals were 3.045 and 2.034 seconds. All proposal scores, including the initial tree, matched byte-for-byte on each platform. The first complete-command Apple pair at 70,000 evaluations took 245.75 and 214.72 seconds with identical final tree, branch lengths, model, score and work. Its stop condition was the work ceiling. [Per-arm timings, hashes and standard suite](protein-tiles.json)

## Updating only changed reconciliation subtrees

For families with at least 64 gene copies and 16 species the optimized evaluator retains cached subtree rows under the existing LRU budget and updates dependencies from the nodes touched by the previous candidate. An unrelated tree, a skipped revision or a changed evaluator still checks its full dependency layout.

On the 502-copy family, 2,048 DTL candidates at eta zero took 0.234 → 0.112 seconds and 0.213 → 0.101 seconds at the two registered rate sets, using means of reversed pairs. Maximum score difference was zero. At eta 0.3 (DTLX) the corresponding times were 0.935 → 0.589 and 0.957 → 0.588 seconds, with maximum absolute log likelihood difference 9.10e-13. One whole GTR+R4/DTL pair at 200,000 evaluations took 267.30 → 219.87 seconds and reproduced the final tree, branch lengths, score components and 142,264 topology candidates. Each arm accepted one topology move. The host carried concurrent workloads. [Candidate times and verified joint-search results](medium-family-frontier.json)

In the separate solver-only reversal, the 70,000-evaluation protein command took 330.49 → 384.94 elapsed seconds (313.15 → 310.10 CPU seconds). At 200,000 DNA evaluations the reversal took 280.66 → 301.47 elapsed seconds (267.13 → 233.59 CPU seconds). Both reproduced the forward pair's scientific output. [Complete solver pairs](medium-species-solves.json)

## Enumerating unique rooted SPR neighbors

Remove the cut subtree and suppress its parent. In the resulting tree, the old and new attachment positions are edges. Two different cuts can yield the same neighbor only if the second cut makes those positions identical. Removing a disjoint subtree contracts edges incident to its parent. A strict subclade of the first cut leaves at least one of its tips at a different position. A larger clade containing both attachment positions has changed internally, so it cannot be the intact subtree of a second move. Thus distinct, nonadjacent attachment edges identify a unique move.

Adjacent edges produce a rooted NNI. It removes one clade and introduces one other clade, formed by joining two original subtrees. In a binary tree with unique tip labels their two node IDs identify that new clade exactly. aioi records these pairs and excludes reattachments to the original sibling. Trees with repeated labels or a degree-three root use the original exact subtree-interning path. The scan still emits candidates in their original order. During inference a ranked candidate owns a full tree only when it needs its own branch lengths or root.

| Generator workload | Emitted moves | Parent elapsed s | Revised elapsed s | Parent peak MiB | Revised peak MiB |
|---|---:|---:|---:|---:|---:|
| 502 copies, unrestricted complete | 977,526 | 9.821 | 1.236 | 1417.984 | 2.695 |
| 502 copies, radius 4 complete | 11,118 | 0.035 | 0.009 | 19.859 | 2.711 |
| 10,000 tips, unrestricted prefix | 200,000 | 1.187 | 0.093 | 209.961 | 10.242 |
| 10,000 tips, radius 4 complete | 259,420 | 2.181 | 0.121 | 282.164 | 12.789 |

Elapsed times cover move generation and writing the ordered node pairs. Peak RSS covers the complete benchmark process. Each value is the mean of two reversed-order runs per build. Every emitted pair matched byte-for-byte. Additional checks compared all 135,135 rooted labelled eight-tip trees over 12,588,660 unrestricted moves, all 10,395 seven-tip trees at three radii and 180 randomized or ladder comparisons with forced hash collisions. The Release build passed 97/97 CTests.

A complete one-round GTR+R4 sequence search on 502 copies used the first four variable DNA columns plus three columns needed to retain an observation in every sequence. With seven columns, fixed parameters, fixed branch lengths, unrestricted SPR and one worker, both builds scored 978,526 NNI and SPR candidates, accepted the same move, and returned identical verified scores, tree and work counts. Peak RSS fell from 1,744.3 to 177.4 MiB. Mean wall time fell from 29.00 to 18.16 seconds. The original empirical CDS alignment has 1,503 columns. This short alignment isolates neighborhood storage. [Elapsed time, resident memory, exact ordered output hashes and standing audit](spr-neighborhood.json)

The move-generation driver takes a rooted Newick, radius, maximum number of emitted moves and binary output path. A zero radius is unrestricted and zero moves requests exhaustion. Compile it with the same flags as the score driver above, replacing the source with `benchmarks/streamed_spr/move_prefix.cpp`. Its output is two native-endian 64-bit node IDs per accepted descriptor.

## Exact unrestricted neighborhood size and partial scans

For a uniquely labelled rooted binary tree, postorder gives each cut subtree a contiguous interval. Two rooted NNI neighbors per internal edge account for adjacent reattachments. For each eligible cut, add the number of distant source edges outside the cut subtree, excluding the root, the suppressed parent, the original sibling, its children and the other adjacent graft edges. This counts the same ordered search space without materializing trees. If the remaining evaluation ceiling cannot reach the end of that space, aioi still scores all affordable moves and retains each improving incumbent. It can omit the candidate list used after a complete scan.

The empirical 502-copy tree has 977,526 distinct unrestricted SPR neighbors. The balanced 10,000-tip control has 399,535,616. Counts matched the enumerated totals on all 135,135 rooted eight-tip trees. Radius-restricted scans and trees with ambiguous tip identity use the ordinary ranking path.

| 502-copy GTR+R4 control | Parent wall s | Revised wall s | Parent peak MiB | Revised peak MiB |
|---|---:|---:|---:|---:|
| 7 columns, 200,000 evaluations | 5.21 | 5.09 | 46.45 | 7.73 |
| 7 columns, 510,000 evaluations | 10.45 | 10.85 | 94.55 | 7.80 |
| 1,503 columns, 100,000 evaluations | 141.72 | 146.28 | 286.23 | 352.66 |

These one-worker Apple arm64 runs used fixed branches and parameters. Means cover two observations per build with order reversal on a shared host. The tree, scores, fitted or fixed parameters and counted work agreed exactly within each case. Whole-process RSS and time on the full alignment varied across repeats. The prior generator change alone also had mixed results at 200,000 evaluations on full-length GTR+R4 with DTL and ML fitting. The two elapsed pairs were 250.85 to 273.79 and 265.15 to 265.23 seconds, both with identical trees, branch lengths and scores. On GNU/Linux arm64 the previous generator passed the public and streamed SPR regressions and reproduced the Apple checksum for all 977,526 moves. [Per-run measurements, output comparisons and standing suite](spr-count.json)

## Completing searches with fixed branches and model parameters

A fixed objective gives each unchanged candidate the same score on a second pass. When both branch optimization and model fitting are off, aioi now completes the neighborhood once and returns the best checked tree. The NNI runs started on the previous naturally completed OG0000042 sequence-only trees with their fitted branch lengths and R4 parameters frozen. The SPR4 control used the same starting trees; each one-round search accepted an improvement.

| Full-length 502-copy alignment and neighborhood | Parent wall s | Revised wall s | Evaluations, parent / revised |
|---|---:|---:|---:|
| GTR+R4, 1,503 columns, NNI | 3.95 | 2.36 | 2,001 / 1,001 |
| LG+R4, 501 columns, NNI | 14.14 | 6.89 | 2,001 / 1,001 |
| GTR+R4, 1,503 columns, SPR | 16.45 | 15.01 | 12,317 / 12,317 |
| LG+R4, 501 columns, SPR | 45.58 | 42.07 | 12,233 / 12,233 |

Each value is the mean of two one-worker observations on a shared M2 Max, with build order reversed. Within each case both builds agreed on the tree, independently verified score, distinct search work, accepted moves and stopping reason. The NNI runs stopped for lack of an improving move. SPR4 reached the one-round limit. Continuous ML fitting still performs its post-fit checks when enabled. [Per-run timing, score and search diagnostics](fixed-plateau.json)

## Arm64 compact protein tips

At an internal node with one compact protein tip, the tip selects a transition-matrix element and its sibling contributes an ordered twenty-state projection. The double CPU kernel now shares these matrix coefficients across eight independent patterns. Aliased destinations retain the original path. Each projected value agreed bit-for-bit with the ordered reference across 295,200 tests on each of Apple arm64 and GNU/Linux arm64, including unaligned partitions, missing states and aliased destinations.

| LG+R4 input | Columns | Compact tips / total | SPR proposals | Parent scan s | Revised scan s |
|---|---:|---:|---:|---:|---:|
| Full empirical OG | 501 | 0 / 502 | 512 | 1.968 | 1.822 |
| Empirical high-coverage columns | 129 | 227 / 502 | 4,096 | 5.406 | 4.591 |
| Masked simulation | 256 | 0 / 10,000 | 256 | 0.666 | 0.613 |
| Same simulation before masking | 256 | 10,000 / 10,000 | 1,024 | 2.997 | 2.448 |

Apple wall times are two-run means with reversed order. All emitted scores were byte-identical. We selected the 128 empirical columns with greatest amino-acid coverage, then added columns needed to represent every tip. The complete empirical alignment and masked simulation had zero compact tip rows, so their timing differences measure run variability. The Linux 1,024-proposal high-coverage control also produced identical scores. A 70,000-evaluation full ML search on the empirical high-coverage subset took 49.39 and 51.61 seconds on average. The inferred tree, parameters and likelihood were identical. [Individual runs, GNU results and verified five-method comparison](compact-arm-protein.json)

## Grouping improving NNIs before an SPR scan

These trials used a build where `--nni-batching on` was opt-in. Batching takes improving NNIs from the ordinary single-move scan. It selects disjoint five-node neighborhoods in decreasing objective order and verifies the combined topology on the current full sequence or joint model. If the combined move fails to beat the best preceding proposal, it tries the higher-scoring half and resumes ordinary SPR when necessary. Branch and parameter optimization follow acceptance. [Current default and opt-out](../../file_formats.md#numerical-search-controls-partial-implementation)

| Orthogroup, gene copies | Model and objective | Evaluation ceiling | Ordinary elapsed s | Grouped elapsed s | Final objective gain |
|---|---|---:|---:|---:|---:|
| OG0000042, 502 | LG+R4 SEQUENCE | 90,000 | 255.70 | 193.68 | +134.93 |
| OG0000042, 502 | GTR+R4 SEQUENCE | 200,000 | 150.33 | 98.51 | +451.44 |
| OG0000042, 502 | LG+R4 DTL | 90,000 | 434.20 | 176.96 | +211.14 |
| OG0000042, 502 | GTR+R4 DTL | 200,000 | 261.87 | 131.84 | +965.02 |
| OG0000041, 505 | LG+R4 SEQUENCE | 90,000 | 375.43 | 304.32 | +46.98 |
| OG0000041, 505 | LG+R4 DTL | 90,000 | 538.55 | 286.78 | +137.10 |
| OG0000043, 493 | LG+R4 SEQUENCE | 90,000 | 257.79 | 179.60 | +5.62 |
| OG0000043, 493 | LG+R4 DTL | 90,000 | 459.98 | 217.26 | +63.33 |

The primary OG contains 1,503 DNA or 501 protein columns. The additional OGs have 502 and 523 protein columns and were registered by distance to 500 copies before scoring. Each table entry is one one-worker process per algorithm on a shared Apple machine. The ceilings are common within pairs. Some searches reserved their last evaluation for verification. Search order changes the mix of branch, model, root and topology evaluations. The rows are finite-budget endpoints.

On these sixteen returned states, independently fixing the exact fitted branch lengths and model in IQ-TREE reproduced the sequence score to within 0.000045 log units. For the primary OG the unrooted RF distance to the naturally completed IQ-TREE tree fell from 730 to 680 for DNA sequence-only, from 726 to 668 for DNA DTL, from 676 to 660 for protein sequence-only and from 682 to 658 for protein DTL. These distances describe agreement with another inferred tree.

All eight smaller pre-existing sequence controls completed naturally in both prototype arms. Four use Gamma and follow the same sequence under the original research guard. The four FreeRate controls also completed with the shipped flag at both settings; final score differences were below 0.001 log units. The full default five-method audit covered 560 rows. On the four-worker, 10,000-tip simulation, 500,000 GTR+R4 evaluations bought zero topology candidates and 481,325 LG+R4 evaluations bought nine. Neither configuration reached the batched NNI scan, and both returned identical models and scores within datatype. [All endpoints, workload, independent fixed scores and standing suite](nni-batching.json)

The later default-enabled build reproduced all four earlier explicit-on OG0000042 runs under the same evaluation ceilings, including output branch lengths and accepted batch sizes. [Default-enabled build and audit](nni-batching-default.json)

## Four-category partial-likelihood scaling on arm64

Each site shares its largest partial across the four rate categories. The CPU backend now finds that maximum two states at a time, scales the row using the same reciprocal as the scalar implementation, and records the log scale. A unit scale avoids extra work. The tested paths cover four DNA states and twenty protein states with double precision, four categories and log scaling. The scalar reference checked signed zeros, all-zero rows, unit rows, padded patterns, multiple magnitudes and cumulative log factors.

| Alignment | Model | SPR scores | Parent mean s | Revised mean s |
|---|---|---:|---:|---:|
| 502-copy empirical | GTR+R4 | 4,096 | 5.866 | 4.484 |
| 502-copy empirical | LG+R4 | 2,048 | 9.728 | 7.633 |
| 10,000-tip masked simulation | GTR+R4 | 512 | 2.288 | 2.209 |
| 10,000-tip masked simulation | LG+R4 | 512 | 1.583 | 1.297 |

The one-worker Apple means cover two processes per build in reversed order. The table times the streamed BEAGLE scoring benchmark. Full 10,000-tip inference also uses a separate native pruning backend. GNU arm64 independently reproduced all 1,024 empirical scores for both datatypes. A full-length OG0000042 GTR+R4/DTL inference at 200,000 evaluations and 142,264 topology candidates took 258.23 s with the previous build and 182.53 s with the revised one. That is a single matched pair on the shared Apple host. Its verified score, model, tree and counted work agreed exactly. [Per-run elapsed time, CPU, RSS, independent checks and five-method suite](arm-log-scaling.json)

## A wall-clock search allowance

`infer --max-wall-seconds N` checks elapsed monotonic time at the same cooperative boundaries as the process CPU allowance. Initialization counts toward the search. If both clocks are supplied, aioi reports each independently. The wall clock takes priority if the same poll first sees both exhausted. The best scored partial still receives final verification. Setup before a feasible score can instead produce a no-scored-state receipt.

| Input | Model | Requested threads | Wall limit s | Search wall s | Whole elapsed s | Evaluations | Verified |
|---|---|---:|---:|---:|---:|---:|---:|
| OG502 | GTR+R4 | 1 | 4 | 4.002 | 4.53 | 9,859 | 1 |
| OG502 | LG+R4 | 4 | 4 | 4.000 | 4.27 | 3,819 | 1 |
| 10k | LG+R4 | 4 | 30 | 30.016 | 45.12 | 118,147 | 1 |
| 10k | GTR+R4 | 4 | 30 | 30.001 | 39.58 | 287,123 | 1 |
| 10k | GTR+R4 | 1 | 30 | 30.008 | 50.01 | 264,319 | 1 |
| 10k | LG+R4 | 1 | 30 | 30.001 | 58.36 | 128,311 | 1 |

All six DTL runs returned the wall-limit stopping reason and retained an independently verified tree. The 10,000-tip runs used the 30-second search allowance on a shared machine. Whole elapsed time includes final sequence and reconciliation verification and report output. These short runs measure budget enforcement. They do not demonstrate search convergence or isolate the parallel speedup. [Receipts, clock readings, complete outputs and standing audit](wall-budget.json)
