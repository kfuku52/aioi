# Streamed SPR on 502 empirical gene copies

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
