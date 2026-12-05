# Four site bands in shorter GTR+R4 fits

The native GTR+R4 fixed-branch fitter can select four independent scalar CPU BEAGLE scorers for even 512–766 pattern counts when eight workers are requested. It calculates compact tip counts for each half and quarter from the actual alignment. Four scorers are eligible when the modeled padded tip and matrix payload falls by at least 128 MiB and the largest quarter takes at most 60% of the largest half. Site likelihoods still contribute in the original global order. The native checks also exercised the established four-band widths at 768 and 1,414 patterns.

## Native whole-fit comparisons

The two registered 10,000-species Kew DNA inputs are 4757 with 585 columns and 584 patterns, and TL17 (4691) with 552 columns and patterns. Both builds report Aioi 0.1.47-dev. Each pair used eight pinned physical Intel cores on one socket, the same supplied branch lengths and fixed root, and 100 evaluations of sequence-only GTR+R4 fitting.

| Locus, job and order | Whole wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: |
| 4757, 134415181, two bands first | 13.33 → 8.87 | 23.07 → 24.92 | 1611.76 → 1623.76 | 3.18% → 2.75% |
| 4757, 134415181, four bands first | 13.35 → 9.16 | 23.27 → 25.21 | 1612.84 → 1624.83 | 9.36% → 2.30% |
| TL17, 134415182, two bands first | 12.00 → 7.71 | 20.76 → 22.97 | 1527.88 → 1539.89 | 1.86% → 0.66% |
| TL17, 134415348, four bands first | 11.65 → 7.46 | 20.25 → 22.78 | 1526.39 → 1539.89 | 0.61% → 0.38% |

Values read from two to four bands within each pair. All timed arms finished at the 100-evaluation ceiling with exit 6. The paired model, Q, likelihood, tree and raw trace matched. Independent verification reproduced −760,527.7483123564 on 4757 and −698,390.9303544053 on TL17. Fit concurrency rose from two to four. Physical BEAGLE matrix uploads rose from 4,039,596 to 7,999,200 and partial updates from 2,019,798 to 3,999,600. The original TL17 reverse candidate finished at 7.76 seconds before its paired baseline missed the quiet preview. The fresh reverse job reused the verified runtime and supplied both arms.

## Compact-tip geometry and direct controls

On 4757, the four 146-pattern bands contain 16, 8,316, 9,012 and 4,465 compact tips. Their modeled combined tip and matrix payload falls 200.19 MiB. On TL17, the four 138-pattern bands contain 0, 9,950, 8,806 and 9,551 compact tips and the model predicts a 160.86 MiB reduction. The whole-process measurement covers the ordinary owner, all fit lifetimes and final verification. It increased 12.00–13.50 MiB across the four pairs.

Both direct orders on each locus saved 42.20–44.61 ms per warm score with changed model parameters. All per-site and ordered sums matched. Boundary controls exercised 514 patterns split into 128, 129, 128 and 129 sites and a 512-pattern fixture that retained two bands under the measured compact-tip geometry. Native controls checked fallback requests, nonuniform weights, owner recovery and worker cleanup after launch or BEAGLE resource failure. Both initial native Release builds passed 78/78 CTests.

An alternate source spelling with two explicit iterator casts produced a different x86 executable in a same-directory build. Its native tests and scientific controls passed. The qualified TL17 confirmation 134415502 measured 12.17 → 10.83 seconds wall, 20.93 → 23.87 seconds CPU and 13.52 MiB additional peak RSS. Its 1.34-second saving fell below the 3-second threshold. The integrated source uses the original translation unit from the four qualifying measurements.

The integrated macOS Release/reference executable passed 111/111 CTests. It completed 560 fresh standing fits with identical scientific records. The independent audit checked every inventory and peak RSS measurement, 336 native search contracts and 1,120 RF values. [Machine-readable receipt](gtr-shorter-four-bands-fixed-fit-20261205.json.gz)
