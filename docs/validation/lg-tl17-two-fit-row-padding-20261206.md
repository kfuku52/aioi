# Compact fully missing observations in the two independent TL17 LG bands

An eligible native x86 LG+R4 fixed-branch, 184-pattern fit can use private missing-state columns in its two existing synchronous 92-pattern AVX20 bands. Each band retains its own matrix producers and uses node IDs to mark missing-bearing terminals. The matrix uploader preserves the ordinary even- and odd-index sums before forming the missing-state column. The original two-bank admission rule still applies.

## Native fixed-work TL17

Job 134482003 measured the signed empirical 10,000-tip alignment at 100 fit evaluations with fixed root and branches. Both Aioi 0.1.47-dev builds used the same eight pinned HC010 physical Xeon cores in one NUMA node and GCC 13.2 Release.

| Order | GNU wall, s | Fit interval, s | Process CPU, s | GNU peak RSS, KiB | Competing activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Ordinary first | 41.26 → 31.13 | 38.231 → 27.982 | 90.28 → 78.38 | 1,540,216 → 1,543,296 | 4.23% → 1.90% |
| Compact first | 41.77 → 31.73 | 38.734 → 28.601 | 90.94 → 79.20 | 1,540,208 → 1,543,284 | 1.14% → 1.57% |

The elapsed savings were 24.55% and 24.04%. GNU peak RSS rose by 3.008 and 3.004 MiB, within the registered 4 MiB allowance. Sampled fit PSS rose by 4.65 and 3.90 MiB. All runs reached the configured evaluation cap and matched the fitted model, Q, whole tree with branch lengths, ordered trace, quality and independently verified sequence likelihood of −212,275.20150609041. Matrix publications and prunes were 4,039,596 and 2,019,798 in each arm.

## Direct replay and native verification

Jobs 134481504 and 134481899 supplied the two qualified direct orders, with 122.84 and 122.24 ms less elapsed per charged or restored fit and essentially unchanged observed memory. The original setup qualification exercised both matrices and states. The full direct science compared all 1,104 ordered site and 1,104 cumulative-scale values, signed fit states and work. Malformed values and an in-lane floating-point control each caused joined restoration of the original two banks at the same score. A weighted ambiguity case and the signed 255-pattern control reproduced the existing behavior. The first native placement omitted both measured orders under preview load. The first compact-first run on the alternate allocation exceeded the five-percentage-point paired activity limit and remains in the results.

The exact tested product and plugin passed 78 native CTests. The existing state kernel test, supplemented at width 92, checked 648,768 exact values. [Earlier TL17 fit layout](lg-tl17-184-fixed-fit-site-bands-20261205.md) · [Machine-readable evidence](lg-tl17-two-fit-row-padding-20261206.json.gz)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](lg-tl17-two-fit-row-padding-20261206.json.gz)
