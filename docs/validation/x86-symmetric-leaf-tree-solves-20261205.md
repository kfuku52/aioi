# Exact sister-leaf reuse in native x86 structured DTL solves

On the existing GNU x86-64 Release path for large trees in the normal floating-point environment, the upward solver can reuse two repeated extended-precision quotients when sibling leaves have identical finite input bits and identical diagonal and recipient coefficients. The decision keeps zero signs distinct. The parent still uses its two original couplings in their original order. Forward materialization and the independently computed residual use the same tolerance and output layout.

## Native direct comparison

GCC 13.2 job 134422673 compared the complete nominal-residual solver on one pinned Intel Xeon 6966P-C physical core in both orders. Each timed process scored 127,500 complete solves from the systematic capture cohort. The original 102 right-hand sides had 36,617 bit-identical finite pairs among 36,720 structurally eligible pairs. All 110 archived right-hand sides reproduced the exact returned binary64 solution.

| Cohort and execution order | Original μs per solve | Shared sister results μs per solve |
| --- | ---: | ---: |
| Systematic, original first | 34.023 | 31.339 |
| Systematic, shared first | 34.062 | 31.392 |
| Mixed one-ULP controls, original first | 34.299 | 32.536 |
| Mixed one-ULP controls, shared first | 34.305 | 32.573 |

Whole GNU peak was 7,680 KiB for each direct process. Native job 134422477 independently checked nonfinite input, rejected-input rollback, signed zero, subnormal values, asymmetric couplings, reused/transposed factors, adjacent residual decisions, floating-point modes, and exception flags. The first direct registration completed the original-first pair and omitted the reverse baseline at its quiet preview. The table uses the fresh qualified orders.

## Current product at 128 evaluations

Native job 134428610 used the actual integrated source with the sister-leaf change and two builds with 78 passing CTests. Simulation A has 10,000 gene copies from 1,000 species with 768 DNA columns and patterns. Both fresh processes used eight pinned physical Intel cores, the same sealed BEAGLE images, supplied GTR+R4 and DTL parameters, fixed eta of 0.5, a fixed root and branches, and unprofiled NNI scoring.

| Qualified original-first order | Original | Shared sister results |
| --- | ---: | ---: |
| Whole wall (s) | 224.30 | 213.63 |
| Process CPU (s) | 234.44 | 224.06 |
| GNU peak RSS (MiB) | 2167.33 | 2167.33 |
| Other selected-core activity | 18.08% | 26.17% |

Both returned the same model, Q, tree, search trace, reconciliation report, and independently verified objective of −2,787,683.5912901093 at the 128-evaluation cap. Linear-solve work and all registered scientific outputs matched. The candidate-first enrollment supplied one exact candidate and omitted its baseline after the quiet preview. The qualified whole-process result is the original-first pair.

The separate positive-eta GTR+R4 512-evaluation runs established exact output and solve work wherever both source arms completed. Jobs 134423292 and 134427241 omitted their baselines after prospective quiet checks. Job 134424736 completed both arms with a candidate co-load of 40.97%, above the registered 40% limit. The archive retains these cases and the 40-evaluation GTR and LG checks. The qualified performance scope uses the repeated direct comparison and the 128-evaluation process pair.

An initial local standing run stopped when the working volume ran out of space. The verified panel started all fits again with the same hashed binary after reclaiming space from completed cache copies. The prior science was checked against its verified archived output inventories.

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](x86-symmetric-leaf-tree-solves-20261205.json.gz)
