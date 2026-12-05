# Live internal partial slots for shorter GTR+R4 fits

The existing scalar fixed-root GTR+R4 plan also covers the 512–767-pattern banded-fit range when the actual live-slot geometry saves at least 512 MiB of internal partial payload. The calculation uses the number of retired rows, the compressed width and 128 bytes per pattern for four states in four rate categories. Stable scale and transition-matrix IDs are outside this calculation. Existing compact-tip admission still selects the ordinary fit or the appropriate two- or four-band fit. The 768- and 1,414-pattern routes retain their previous rules.

## Native empirical comparisons

Two Kew Tree of Life release 4.0 DNA loci supply separate 10,000-species trees. TL17 locus 4691 uses 552 columns and patterns and the existing four-band fit, with 42 live internal slots. The Kew4757 slice uses 584 columns and 583 patterns and the existing two-band fit, with 60 live slots. It retains the observed repeat of one selected pattern. The native Release builds share the sealed synchronous CPU-4State-Double BEAGLE runtime and each passed 78 CTests in job 134425259. Each paired order uses the same eight pinned physical cores.

| Dataset and order | Whole wall s | GNU CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: |
| TL17, 134425350, stable first | 7.52 → 6.39 | 22.75 → 18.78 | 1539.887 → 945.887 | 0.98% → 0.70% |
| TL17, 134425350, live first | 7.43 → 6.47 | 22.80 → 18.94 | 1539.887 → 945.887 | 0.94% → 0.69% |
| Kew4757, 134425462, stable first | 13.37 → 11.17 | 22.83 → 19.76 | 1609.832 → 945.316 | 1.06% → 1.13% |
| Kew4757, 134425462, live first | 13.15 → 11.40 | 22.85 → 19.75 | 1609.832 → 943.832 | 11.14% → 4.92% |

Arrows compare stable with live partial slots. GNU peak RSS fell by 594.00 MiB in both TL17 orders and 664.52–666.00 MiB on Kew4757. The sampled independent-verification PSS of about 944 MiB was higher than the sampled fitting PSS of about 907 MiB in the TL17 live layout. The maximum RSS comparison covers all process stages.

Every reported process reached the same 100-evaluation cap, with fixed branches and root, and returned exit 6 with verified output. Fitted models, Q, tree, trace, numerical work and independent scores matched exactly. TL17 retained 3,999,600 partial operations and 7,999,200 matrix updates and scored −698,390.9303544053. Kew4757 retained 2,019,798 partial operations and 4,039,596 matrix updates and scored −758,615.252742616. Both orders completed in the initial Kew enrollment, 134425351. Its reverse order exceeded the paired activity limit, and the qualified timing table uses both arms from the fresh retry.

## Compatibility controls

Native job 134425427 passed 59 linked controls. They covered weighted and scaled site likelihoods in both empirical cases, width boundaries at 511, 512, 767 and 769, the existing 768 and 1,414 layouts, and an all-dense ordinary owner. A 512-pattern tree with 3,013 live internal slots provided 436.625 MiB of removable partials and stayed on stable IDs. Allocation and active-worker failures exercised both the two- and four-band lifecycles. Cold and post-fit NNI, SPR and branch-length changes matched the stable owner after promotion.

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](gtr-narrow-fixed-root-partial-slots-20261205.json.gz)
