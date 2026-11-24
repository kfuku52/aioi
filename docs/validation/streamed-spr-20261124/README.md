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
