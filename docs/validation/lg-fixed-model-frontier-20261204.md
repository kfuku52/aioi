# Parallel fixed-tree LG+R4 fitting with a full pattern layout

The eight-worker native LG+R4 fitter can divide each rate category at one balanced subtree. Both tasks read the same compressed class table and own their numeric slots and transition caches. The secondary task publishes its retained root row before the primary task processes dependent ancestors. Each category keeps the existing arithmetic and the final mixture sums patterns in the original site order. Without a suitable cut, the fitter retains the existing two half-pattern bands and eight workers.

## Fixed-tree fits and resource use

On simulation A, the two half bands generated 3,359,168 transition matrices in 21 evaluations. A single full layout generated 1,679,584. The half bands also computed 29.4% more projected rows, 14.6% more projected products and 38.9% more direct rows. These counts come from an instrumented diagnostic. The timing results below use uninstrumented binaries.

On two eight-core Shirokane allocations, four paired 21-evaluation fits per host had median elapsed reductions of 29.7% and 29.9%. Process peak RSS increased by 1.05–1.54 MiB on these fits, whose total peak RSS was about 3.4 GiB. A separate 610-evaluation fit converged with identical fitted parameters and likelihood, with elapsed time 98.98 → 69.36 seconds and process CPU 545.90 → 361.01 seconds. Peak RSS rose by 988 KiB.

The intentionally imbalanced 10,000-tip tree retained eight workers. All eight paired controls reproduced their scores, parameters and evaluation counts. Median elapsed changes on its two allocations were 2.2% slower and 3.0% faster. Median CPU differences stayed within 0.22%, and peak RSS changes ranged from −492 to +356 KiB. One-, four- and eight-worker scores and model fits matched at fixed work. The positive subnormal and zero-branch control retained the original likelihood and fitted model.

Separate worker instrumentation on the qualifying prototype measured 17.805 → 12.567 summed pruning-worker CPU seconds. The 84 latch waits together used 0.083 milliseconds of CPU and 7.35 milliseconds of wall time.

## Native searches

The selected isolated build was compared on two eight-core Shirokane allocations running simulation A, a 10,000-copy, 1,000-species alignment with 256 amino-acid patterns. Both arms ran 705,000 evaluations under a 900-second ceiling. One allocation ran the candidate first. Every pair reproduced the scores, fitted model, branch lengths, reconciliation state and accepted-search trace.

| Host | Process wall s | Sequence fitting s | Process CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| node-18bd0 | 211.60 → 191.00 | 83.56 → 64.09 | 718.93 → 566.90 | 3161.64 → 3157.69 |
| node-732cd | 212.07 → 198.30 | 82.17 → 59.29 | 719.28 → 570.73 | 3159.31 → 3160.69 |

The median paired elapsed reduction was 8.11%. Three earlier prototype pairs returned the same scientific results with a 7.5% median elapsed reduction. Those pairs used the earlier binary identity recorded in the receipt.

The Kew 4471 empirical control uses 10,000 single-copy tips and 472 amino-acid patterns. Both arms used the same fixed root and finished the first sequence-only topology round at 1,181,013 evaluations. The likelihood, fitted model, branches and accepted moves matched. On node-0205f, total wall time was 528.45 → 524.38 seconds, sequence fitting was 61.49 → 57.76 seconds, and process CPU was 942.69 → 834.44 seconds. Peak RSS was 4329.96 → 4331.28 MiB, an increase of 1.32 MiB. The elapsed change was 0.77%. The earlier prototype crossover on node-a17f2 put the candidate first and returned the same work and scientific outputs at 528.26 → 507.73 seconds.

## Verification

The actual candidate built on `1869d278` passed 111 Release/reference CTests. The eight-core Linux smoke on the same base reproduced the scientific outputs and work on two balanced fits and two unsuitable-layout fits. Every fit used eight workers, and the unsuitable-layout peak RSS changed by −92 and +72 KiB. The earlier combined `552dfb9f` candidate passed 87 ASan/UBSan CTests. The selected isolated Linux build passed five focused GCC CTests.

The standing five-method comparison ran on December 4 JST against the actual combined Release executable with SHA-256 `f390e7a3daf21385b1f165ba5d9c1142aa766a9886ac669561fed98b0d444945`. Its 112 inputs covered 20 families under a shared one-worker, 60-second process ceiling. All 560 fresh fits reproduced the preceding scientific records, and the independent audit verified all 560 inventories and recalculated 1,120 RF values. [Five-method comparison](../five_method_comparison.md)

[Machine-readable run receipts, source patch, binary hashes and timing records](lg-fixed-model-frontier-20261204.json.gz)
