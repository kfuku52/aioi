# Packed three-tip rows at shorter LG+R4 widths

The native branch scorer also admits three-tip partial packing at 184 and 195 compressed patterns when the estimated net partial and class-map reduction reaches 128 MiB. This uses the existing GNU x86, 10,000-taxon, eight-request, shared-root LG+R4 admission checks. The 472-pattern cutoff stays at 256 MiB. Other widths keep their existing scan and layout.

## Empirical native branch sweeps

TL17 locus 4691 contains 10,000 protein sequences and 184 columns and patterns. The separately sampled Kew4757 locus has 10,000 sequences and 195 columns and patterns. A native baseline-only calibration froze the first Kew4757 branch-sweep milestone at 443,281 evaluations before candidate timing. TL17 used its registered first-sweep cap of 437,641 evaluations. Each order used one common eight-physical-core allocation for its two processes. Both builds passed 78 native CTests. A shared trace hook recorded completed branch proposals in both timed binaries.

| Dataset and execution order | Whole wall s | GNU CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: |
| TL17 134428635, original first | 33.42 → 32.95 | 51.07 → 50.10 | 1239.324 → 1123.977 | 0.65% → 9.79% |
| TL17 134429208, packed first | 33.05 → 33.31 | 49.94 → 50.84 | 1237.828 → 1123.953 | 10.81% → 4.35% |
| Kew4757 134428636, original first | 39.02 → 39.13 | 87.88 → 87.95 | 1319.848 → 1188.215 | 10.33% → 15.82% |
| Kew4757 134429210, packed first | 40.47 → 40.55 | 90.66 → 90.76 | 1319.852 → 1188.215 | 9.47% → 1.88% |

Arrows compare the previous and extended layouts. Peak RSS fell by 113.875–115.348 MiB on TL17 and 131.633–131.637 MiB on Kew4757. Whole elapsed changes were within the registered 3% limit. All completed arms matched the frozen scientific work and byte-level branch records at their respective caps, 19,988 for TL17 and 19,989 for Kew4757. The matched current-source pairs reproduced the full model, Q, tree, search trace, work counters and independent verification. The receipts preserve earlier quiet-preview omissions and excluded timing pairs.

## Compatibility and full-round checks

Native job 134428594 covered exact branch rows with two actual TL17 workers and three Kew4757 workers, serial fallback, rejected workers, cache-failure recovery, weighted sites and topology candidates. The packed counts increased from 3,100 to 4,562 on TL17 and 2,961 to 4,306 on Kew4757. The original 472-pattern and Simulation A 256-pattern layouts retained their previous allocation. Two branch-off Kew4757 product runs also matched.

The uninstrumented TL17 product guard, 134429463, passed all 78 native CTests and completed the registered 1,025,241-evaluation topology round with 39,731 branch updates and 260,086 topology proposals. The fitted model, scores, Q, search trace, tree and used-species output matched the historical full-round result. Its independently computed sequence log likelihood was −201,242.08524295109. The historical source predates candidate-frontier reuse and shows different physical candidate and checked-row counters. The current-source sweep pairs matched those counters exactly within each order.

The native comparison used the exact short-width patch on `b6e97ea4`. The integrated source applies the same patch after the three-band transition change, whose admission requires the separate 256-pattern fixed-branch route. The triplet layout is gated to GNU x86-64 with the native AVX20 resource. The macOS Release/reference source rebuilt with an executable hash identical to its predecessor and runs the standing suite independently of the GNU measurements above.

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and reproduced the report for 560 checksum-verified standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](lg-short-three-tip-packed-clv-20261205.json.gz)
