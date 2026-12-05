# Compact fully missing observations in the Kew4471 176-pattern LG banks

The eligible native x86 176-pattern LG+R4 fixed-branch fitter uses private missing-state columns in two independent 88-pattern AVX20 banks. The matrix publishers use node IDs and retain even/odd summation order. This extends the existing two-uninterned-bank layout when it already meets its ordinary admission rule.

The empirical alignment uses Kew4471 columns 149–324 and the original 10,000-tip tree and mapping. It exercises a different distribution of fully missing tips across the two workers from TL17 and shares the locus and input tree of the earlier 472-pattern Kew check.

## Native fixed-work measurement

Both Aioi 0.1.47-dev builds used GCC 13.2 and eight matched physical Xeon 6966P-C cores in a single NUMA node per pair. All four runs used the signed model start, a fixed tree and branches and exactly 100 evaluations.

| Order | GNU wall, s | Fit interval, s | Process CPU, s | GNU peak RSS, KiB | Sampled fit peak PSS, KiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary first, 134484039 | 39.92 → 30.40 | 37.018 → 27.378 | 88.23 → 77.86 | 1,531,584 → 1,485,504 | 1,532,537 → 1,484,813 |
| Compact first, 134484513 | 39.74 → 29.60 | 36.865 → 26.707 | 88.02 → 77.38 | 1,531,584 → 1,485,504 | 1,532,541 → 1,484,817 |

Whole elapsed fell 23.85% and 25.52%. GNU peak RSS fell 45.00 MiB in both orders. Peak PSS sampled at 1 Hz during fitting fell 46.61 MiB. Competing activity was 3.90% → 8.78% and 0.56% → 0.50%. The first candidate-first pair was omitted before timing when the allocation exceeded the preview admission requirement. The one registered replacement reused identical sealed runtime files and qualified.

Model, Q, sequence objective, tree, ordered trace, quality outputs and work matched the original product. The fresh independent verifier returned −221,982.29151906469 in all arms. Exactly 100 evaluations used zero root candidates, topology proposals and branch updates.

## Exactness and native controls

The paired direct replay job 134483343 checked every ordered site and scale value across five actual optimizer proposals and the restored state. It also matched each charged proposal's 39,996 matrix updates and 19,998 partial updates. Weighted ambiguity and restored model tests matched. A late upload failure joined the ordinary two-bank recovery. The next changed proposal remained exact. The signed 255-pattern control used the ordinary owner and matched all site values. An earlier science-only run stopped on the scratch check for that owner's layout before any timed arm.

The tested build passed 78 native CTests. The source-identical supplemental state-kernel test including width 88 matched 655,808 values. [Earlier Kew176 fit layout](lg-narrow-uninterned-fit-site-bands-20261205.md) · [Machine-readable evidence](lg-kew176-two-fit-row-padding-20261206.json.gz)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](lg-kew176-two-fit-row-padding-20261206.json.gz)
