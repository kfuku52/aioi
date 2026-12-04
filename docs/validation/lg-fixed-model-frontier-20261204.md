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

## 300-second LG+R4/DTL search

On December 4–5 JST, two paired eight-core Shirokane allocations compared the published projection-reuse build `73777a14` with the frontier build `cdbfbf97`. Both ran simulation A from the same registered start, alignment and mapping. Each pair used the same eight physical cores on one Intel Xeon 6966P-C host. The adaptive SPR and batching settings matched the fixed-work experiment, and both builds ran with root support off. All four runs reached the 300-second search ceiling and returned independently verified outputs with exit 6 and stop reason `max-wall-seconds`. The wall times below include final verification and reporting.

| Host | Order | Process wall s | Search wall s | Final verification s | Process CPU s | Evaluations | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| node-ec424 | 73777a14 first | 309.05 → 308.83 | 300.58 → 300.00 | 5.88 → 6.24 | 1005.54 → 891.74 | 1,771,967 → 1,959,292 | 3195.87 → 3195.96 |
| node-7d3d7 | cdbfbf97 first | 308.69 → 309.10 | 300.04 → 300.00 | 6.02 → 6.50 | 1027.43 → 888.93 | 1,805,841 → 1,961,714 | 3196.43 → 3196.44 |

Values are baseline → candidate in both tables.

| Host | Sequence log likelihood | Joint log likelihood | Unrooted RF to truth |
| --- | ---: | ---: | ---: |
| node-ec424 | -1285062.199214 → -1285008.301511 | -1310944.483535 → -1310890.529950 | 58 → 50 |
| node-7d3d7 | -1285062.199214 → -1285008.301386 | -1310944.483535 → -1310890.529825 | 58 → 50 |

The first nine trace records matched exactly in each pair. Both builds reached the first sequence-parameter checkpoint at evaluation 275,369 with identical objective values. That checkpoint arrived 14.80 seconds earlier on node-ec424 and 13.62 seconds earlier on node-7d3d7. By the wall limit, the candidate completed 10.57% and 8.63% more evaluations. The fitted endpoint improved by 53.95 joint log units and eight RF splits in each pair. These measurements cover this registered simulation and time ceiling. The fixed-evaluation study above measures an independent performance endpoint.

The GCC 13.2.0 Linux executable SHA-256 was `ded70b13b9f6063da3df4c2ae417ffb2dd7ceeb730874483e691e16cb89fb80e` for `73777a14` and `73435231eb965f6c48bf98028222826da9c46b368aa0c06b3c9f3393290f5b3f` for `cdbfbf97`. The [run receipts](lg-fixed-model-frontier-20261204.json.gz) include exact commands, source and input hashes, verified archives and independently calculated RF.

## Verification

The actual candidate built on `1869d278` passed 111 Release/reference CTests. The eight-core Linux smoke on the same base reproduced the scientific outputs and work on two balanced fits and two unsuitable-layout fits. Every fit used eight workers, and the unsuitable-layout peak RSS changed by −92 and +72 KiB. The earlier combined `552dfb9f` candidate passed 87 ASan/UBSan CTests. The selected isolated Linux build passed five focused GCC CTests.

The standing five-method comparison ran on December 4 JST against the actual combined Release executable with SHA-256 `f390e7a3daf21385b1f165ba5d9c1142aa766a9886ac669561fed98b0d444945`. Its 112 inputs covered 20 families under a shared one-worker, 60-second process ceiling. All 560 fresh fits reproduced the preceding scientific records, and the independent audit verified all 560 inventories and recalculated 1,120 RF values. [Five-method comparison](../five_method_comparison.md)

[Machine-readable run receipts, source patch, binary hashes and timing records](lg-fixed-model-frontier-20261204.json.gz)
