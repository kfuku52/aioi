# Four site bands for the 1,414-pattern Kew GTR fit

The native fixed-branch GTR+R4 path can score four contiguous site bands with an actual eight-worker request at 1,414 patterns. Band boundaries are 0, 353, 707, 1,060 and 1,414. The weighted fold traverses the original pattern order. The 10,000-sequence empirical Kew 4471 D2HGDH alignment has 1,416 nucleotide columns and 1,414 distinct patterns. The four band weight sums are 353, 354, 353 and 356.

## Direct controls

The native Kew direct replay matched the two-band and ordinary full scorer for all site and aggregate score bits. It exercised true repeated weights, zero and tied category rates, changed Q and IUPAC observations at each band boundary. Additional controls checked 768 patterns, odd total 1,413, and requests of sixteen workers. Six allocation, thread-start, root scoring and model-update failures exercised joined recovery with unequal band widths.

In job 134412974, warm install-and-score times were 244.37 → 188.01 ms and 242.57 → 184.63 ms from two to four bands. Whole replay wall was 8.87 → 8.42 and 9.12 → 8.57 seconds. GNU peak RSS rose 13.93 and 13.59 MiB. Standalone replay measures the recorded model-state sequence and owner controls.

## Whole-process fixed-work Kew fitting

Both qualified comparisons used the registered eight-request GTR+R4 CLI settings with fixed branches and root, sequence-only likelihood and the same initial tree. Each pair used the same eight physical cores on one Intel Xeon host. All timed processes report Aioi 0.1.47-dev.

| Job and order | Whole wall s | Fit wall s | Process CPU s | GNU peak RSS change MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| 134413056, two bands first | 26.63 → 23.09 | 23.110 → 19.393 | 46.29 → 55.00 | +12.00 | 1.72% → 11.05% |
| 134413263, four bands first | 28.49 → 17.94 | 24.921 → 14.358 | 49.75 → 53.77 | +12.00 | 13.40% → 6.48% |

Values read from two to four bands within each pair. Whole wall fell by 3.54 and 10.55 seconds. Sampled fit PSS rose about 13.1 MiB in both pairs. The first job's reverse candidate exhausted its quiet preview before launch. Its unpaired reverse baseline completed in 27.43 seconds. The second job reproduced the original executable and library bytes, selected its own fixed core set, and measured both arms from scratch.

All completed runs reached 100 evaluations with exit 6 and one fresh independent verification. The fitted model, Q, tree, trace, logical work and independently verified likelihood of −1,546,421.1637210264 matched. Actual fit workers increased from two to four. Both extra BEAGLE lanes increased physical matrix and partial counters in the same way in the two comparisons.

Both native Release builds passed 78/78 CTests. The integrated Release/reference build passed 111/111 tests and all 560 fresh standing fits matched the preceding scientific panel, with independently checked outputs, peak RSS, RF and native search contracts. [Machine-readable receipt](gtr-four-bands-kew-fixed-fit-20261205.json.gz)
