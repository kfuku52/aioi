# Four-site AVX DNA normalization

30 December 2026 JST · aioi 0.1.74-dev · M4/M6 · parts of RQ-05–06, RQ-08–12 and RQ-20

## Change

The four-category CPU4 path now takes four independent maxima
across categories and reduces across states into one lane per site.
A single packed division produces the ordinary reciprocal scales.
Zero and unit peaks skip normalization. Peaks too small to invert
safely still use direct division by the peak. Each scaled site
keeps its scalar log and its existing cumulative addition order.
The last zero to three sites and CPU20 use their previous loops.
Only active rows are read and written.

## Direct evidence

Shirokane jobs 137602544 and 137602607 used GCC 13.2 Release and
one pinned core for each comparison. The first measured the prototype
and the second the final source. A was the previous AVX routine.
The driver used seed 9274361, four categories, a padded stride of
n + 7 and offset one. It checked all arrays byte for byte at 7, 80,
511 and 1,536 patterns with and without cumulative scales. It covered
variable peaks, unit peaks, mixtures, signed zeros and subnormals.

The timed matrix used the last three widths and the first three modes
in ABBAABBA order, then BAABBAAB in the second job. Each of the
72 measurements per job included input restoration and floor(4,096,000 / n)
calls, alternating cumulative and local scales. Times are sums in
seconds for each arm.

| Job | Wall A / B | CPU A / B | Δ CPU variable | Δ CPU unit | Δ CPU mixed | Δ CPU total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 137602544 | 1.6695 / 1.3607 | 1.6609 / 1.3537 | −22.79% | −5.21% | −15.81% | −18.50% |
| 137602607 | 1.6562 / 1.3557 | 1.6485 / 1.3485 | −22.35% | −4.87% | −15.80% | −18.20% |

The second job also passed 1,368/1,368 comparisons at seed 827215.
These covered 19 widths from 1 to 1,536, nine distributions, four
flush-to-zero and denormals-are-zero combinations and both cumulative
settings. The checks included the reciprocal cutoff, neighboring
subnormals, an offset of three and untouched padding.

An alternative with independent category maxima cost 0.34% more CPU
in DNA job 137602514. Two accumulators saved 1.97% and 1.96% in
137602524 and 137602528. Extending four-site scaling to protein in
137602620 saved only 0.53% overall and cost 1.36% on unit peaks
and 3.58% on mixtures. None of those alternatives was selected.

## Real DNA alignments

The [GTR+R4 medium-tree protocol](dna-identity-pairs-20261230.md)
used all roots, DTLX ML, automatic η, eight pinned cores, an external
1,800 s ceiling and one round with up to 10¹² evaluations. The paired
builds were 137602545 and 137602551 from source trees `5cd640af`
and `8b28cbd1`. Both used the same input files and checked runtime
and loaded CPU library inventories. Every OG ran in AB and BA order.
Each row sums both orders for elapsed, CPU and exclusive sequence
evaluation time. Memory is peak RSS over those runs.

The first panel (137602552) used four OGs. Wall rose 3.68% in total,
CPU fell 0.99% and exclusive sequence time fell 8.92%.

| OG | Wall s | CPU s | Max MiB | Sequence s | Evaluations | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 46.99 → 45.36 | 82.23 → 81.09 | 398 → 398 | 14.83 → 13.89 | 162542 | -21924.698171 |
| 38 | 59.09 → 65.01 | 128.78 → 127.07 | 578 → 577 | 11.13 → 10.27 | 157125 | -167035.266925 |
| 42 | 40.25 → 39.29 | 88.46 → 87.80 | 406 → 406 | 8.10 → 6.29 | 141581 | -159099.718328 |
| 65 | 33.41 → 36.70 | 71.16 → 71.01 | 582 → 583 | 7.53 → 7.44 | 100896 | -85156.793416 |

The follow-up (137602664) used all ten OGs. Wall improved in 14/20
pairs, CPU in 17/20 and exclusive sequence time in 16/20.

| OG | Wall s | CPU s | Max MiB | Sequence s | Evaluations | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 35 | 52.96 → 46.55 | 82.15 → 79.53 | 397 → 397 | 16.77 → 14.97 | 162542 | -21924.698171 |
| 38 | 114.03 → 122.78 | 189.10 → 193.07 | 585 → 585 | 17.02 → 18.97 | 157125 | -167035.266925 |
| 43 | 65.74 → 61.41 | 123.47 → 121.26 | 856 → 854 | 18.79 → 17.77 | 148062 | -113815.325352 |
| 42 | 48.47 → 58.23 | 110.99 → 110.28 | 412 → 412 | 8.52 → 9.19 | 141581 | -159099.718328 |
| 65 | 38.61 → 34.06 | 71.27 → 70.03 | 582 → 584 | 8.67 → 7.62 | 100896 | -85156.793416 |
| 50 | 78.63 → 77.20 | 182.83 → 179.94 | 1409 → 1409 | 19.29 → 17.71 | 115181 | -340720.648434 |
| 67 | 48.41 → 47.67 | 121.82 → 120.60 | 664 → 663 | 7.23 → 6.72 | 91490 | -274287.762527 |
| 56 | 59.97 → 62.22 | 127.04 → 124.89 | 1182 → 1180 | 15.20 → 13.77 | 125378 | -206330.875278 |
| 57 | 26.61 → 28.13 | 51.91 → 52.15 | 581 → 584 | 5.90 → 5.88 | 129356 | -99492.273182 |
| 68 | 36.86 → 39.65 | 67.24 → 66.81 | 589 → 589 | 9.67 → 9.38 | 103238 | -76832.447845 |

Median paired elapsed change was −1.84%. Total elapsed rose 1.33%
(570.29 to 577.90 s), with +3.41% in AB and −0.81% in BA.
CPU fell 0.82% (1127.82 to 1118.56 s) and exclusive sequence time
fell 4.01% (127.06 to 121.97 s). Both orders saved CPU and sequence
time. Both panels support using this kernel for its measured CPU
savings. Neither establishes a reduction in total wall time.

All 56/56 executions reached the round cap. No normal stops,
missing fits, failures or timeouts occurred. All 28 pairs had
identical sequences of search records, output trees, model and
reconciliation state, scores and evaluation counts. Mutual RF
was zero.

## Checks

The AVX unit suite retains its 11-site comparison and adds a
19-site comparison, including a full block of zeros and ones and
an incomplete tail. Shirokane Release CTest passed 92/92 in 306.00 s.
Mac Release CTest passed 121/121 in 208.83 s. The Mac fallback
[five-method comparison](../five_method_comparison.md) completed
560/560 fresh fits with unchanged results.
