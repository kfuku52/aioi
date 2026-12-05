# Four interned site bands in the Kew LG fit

The fixed-branch LG+R4 fitter can divide 472 patterns at 10,000 taxa into four 118-pattern CPU-AVX20 double BEAGLE bands with eight requested workers. Each band uses two numerical workers for matrix preparation. On a certified immutable tree, private bands share a transition-matrix index across edges of identical binary64 length. Matrix preparation and uploads use the first edge with that length in the original postorder. Pruning order, tip and scale IDs, and the original global site fold determine the scientific result. The capacity gate compares actual compact-tip eligibility and exact-length matrix counts for the available two- and four-band layouts.

## Native equal-work Kew inference

The empirical Kew 4471 D2HGDH protein alignment has 10,000 sequences, 472 columns and 472 distinct patterns. Each pair used the same branch lengths, fixed root, sequence-only LG+R4 model setup and eight pinned physical Intel cores. Both source arms report Aioi 0.1.47-dev.

| Job and order | Whole wall s | Fit wall s | Process CPU s | GNU peak RSS change MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| 134413106, two bands first | 87.24 → 54.54 | 79.991 → 47.129 | 174.10 → 187.54 | +18.00 | 1.02% → 9.19% |
| 134413225, four bands first | 87.35 → 54.38 | 80.198 → 47.025 | 173.60 → 188.59 | +16.50 | 9.97% → 1.88% |

Values read from two to four bands within each pair. Both orders met the activity gates. Sampled fit PSS rose by 22.08 and 18.13 MiB. The original candidate-first and baseline-last processes exhausted their quiet previews before launching. The second job ran a fresh reverse-order comparison with the same verified executables and a newly selected fixed core set.

All four completed processes stopped at 100 logical evaluations with exit 6 and returned identical fitted model and Q, tree, trace and fresh independent score of −590,825.2029493616. Each used eight effective fit workers. The new layout reduced matrix uploads per lane while adding two lanes, so total BEAGLE matrix uploads rose from 4,139,586 to 5,494,698. Pruning operations rose from 2,069,793 to 4,049,595 on narrower site bands.

## Exact fit and ordinary-owner controls

Direct replay checked the ordinary two-band route, two interned bands and four interned bands against fresh independent scores at five changed model states. All 472 site bits and the original ordered score matched. The prototype used 13,421 distinct exact-length matrices per band from 19,998 nonroot edges. Joined fallback and ordinary-owner recreation preserved exact results across allocation and late worker-start failures and subsequent NNI or rollback.

The composed source built with the four-band GTR offsets and passed 78/78 native CTests. Direct native controls activated GTR at 768 and 1,414 patterns and LG at 472. The real-data compactability-negative and nine-request controls selected two bands. The composed 12-evaluation LG CLI matched the archived fitted and freshly verified likelihood of −590,986.2238092945. The integrated Release/reference executable passed 111/111 tests, and all 560 fresh standing fits matched the preceding scientific panel with independent peak RSS, RF, inventory and native search-contract verification. [Machine-readable receipt](lg-four-interned-bands-kew-fit-20261205.json.gz)
