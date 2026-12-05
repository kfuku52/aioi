# Compact fully missing observations in the two interned Kew4757 LG banks

The GNU x86 LG+R4 fixed-branch optimizer can use private missing-state padding in its eligible 97- and 98-pattern synchronous AVX20 bands. Fully missing tips are encoded as one compact state per pattern. The uploader preserves the ordinary dense even- and odd-index reduction order. Each band marks the shared transition IDs that need the additional missing-state column. An internal edge can publish that column for a shared ID. The existing exact length interning and model score order continue to apply.

## Paired normal CLI

Kew4757 is an empirical 10,000-tip alignment with 195 distinct protein patterns. The comparison used the signed starting tree and parameters, fixed root and branches, and 100 sequence-fit evaluations. Both Aioi 0.1.47-dev builds used eight pinned Xeon 6966P-C physical cores on HC014 and GCC 13.2 Release.

| Order | GNU wall, s | Fit interval, s | Process CPU, s | GNU peak RSS, KiB |
| --- | ---: | ---: | ---: | ---: |
| Ordinary first, 134480330 | 40.70 → 29.37 | 37.369 → 25.845 | 86.37 → 68.22 | 1,744,404 → 1,613,840 |
| Compact first, 134479740 | 40.04 → 28.95 | 36.695 → 25.356 | 86.27 → 68.48 | 1,744,400 → 1,613,844 |

The qualified orders reduced elapsed time by 27.84% and 27.70% and GNU peak RSS by 127.50 MiB. Sampled peak PSS during fitting dropped 127.10 and 127.16 MiB before final verification. The original ordinary-first pair in 134479740 recorded 40.66 → 28.82 seconds. Its competing-activity gap of 7.218 points exceeded the five-point gate. The separately registered replacement used the identical sealed products and admitted both arms.

Every CLI process reached the requested 100-evaluation cap. The fitted model, Q, tree with lengths, ordered trace, quality outputs and independently verified score of −226,636.50145085077 matched. Each process recorded 2,826,846 matrix publications and 2,029,797 partial updates.

## Exactness and setup controls

A signed 134479547 direct replay matched all 195 site scores and cumulative scales for five real optimizer proposals and a restored state. It included an internal first publisher for a marked shared ID and a late private upload refusal. After outstanding work joined, the original two banks reproduced the rejected proposal exactly. The two quiet whole-lifecycle direct replays saved 117.50 and 127.68 ms per charged or restored model. Their GNU peak RSS changed by less than 0.01 MiB. One earlier setup ended while compiling a scratch report logger.

The tested product and plugin passed 78 GNU native CTests. The supplemental test reproduced 641,408 exact state and partial values, including new widths 97 and 98. Its verified test source is the integrated native regression. The actual product source and its measured probability plugins match the recorded hashes. [Earlier Kew4757 fit layout](lg-kew4757-195-interned-fit-site-bands-20261205.md) · [Machine-readable evidence](lg-kew4757-two-fit-row-padding-20261206.json.gz)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](lg-kew4757-two-fit-row-padding-20261206.json.gz)

[Scalar row validation cost screen](lg-row-pad-validation-cost-20261206.md)
