# Four independent site bands in 768-pattern GTR fits

Eligible nonshared x86 GTR+R4 fixed-branch fits with 768 patterns and exactly eight requested workers can use four independent 192-pattern bands. Each uses a synchronous single-thread CPU-4State double BEAGLE instance. The weighted sum traverses all patterns in the original order. The owner joins workers before finalizing handles or restoring the ordinary scorer, and an independent scientific error takes precedence over a recoverable allocation or worker error.

## Whole-process fixed-work Simulation A

Shirokane job 134412723 used the same synthetic 10,000-copy, 1,000-species DNA family, with 768 columns and distinct patterns, on eight pinned node-5dc31 physical cores. Each process requested eight workers and used fixed branches and root, a sequence-only GTR+R4 fit, the same start and a 100-evaluation cap. Both binaries report Aioi 0.1.47-dev. Both arm orders passed the activity gate.

| Order | Whole wall s | Fit wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Two bands first | 17.19 → 10.54 | 15.249 → 8.602 | 30.43 → 32.37 | 2,098.31 → 2,110.33 | 1.21% → 1.16% |
| Four bands first | 17.15 → 10.78 | 15.236 → 8.892 | 30.42 → 32.60 | 2,098.33 → 2,110.33 | 1.90% → 2.19% |

Values read from two to four bands. The two pairs reduced whole wall by 37.14–38.69%. Process CPU rose 6.38–7.17%, GNU peak RSS rose 12.00 MiB, and sampled peak PSS rose about 13.02 MiB. Active fit workers increased from two to four. The additional lanes increased physical uploads from 4,039,596 to 7,999,200 and partial operations from 2,019,798 to 3,999,600 with equal logical work.

All four processes ended with exit 6 at 100 evaluations. Initial likelihood was −2,902,159.8905324787. Fitted model, Q, tree and trace matched exactly, and fresh independent verification reproduced the incumbent objective of −2,787,115.1688268357 in every arm.

## AMD EPYC 9654 control

Job 134413055 used the same Simulation A inputs, fixed-branch settings and 100 evaluations on eight pinned physical cores of pc043i. The two builds used GNU 13.2 with identical compiler flags and BEAGLE libraries and both selected CPU-4State-Double. Effective fit workers increased from two to four. This pair used baseline `25a0601d` and candidate `6e47e3a8`.

| Order | Whole wall s | Fit wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Two bands first | 22.40 → 16.87 | 19.560 → 14.396 | 38.27 → 46.86 | 2,099.84 → 2,111.81 | 5.73% → 3.92% |

The pair passed the activity gate. Whole wall fell 24.69%, CPU rose 22.45%, and GNU peak RSS rose 11.97 MiB. Both processes returned exit 6 at 100 evaluations and reproduced the same model, Q, tree, trace and independent score of −2,787,115.1688268357. The first setup attempt 134413044 ended before building or scoring. The measured recovery used Shirokane's verified local `/work` device on this host.

## Native and integration controls

The linked-native controls compared 11 model-score states and 8,448 ordered site values in each arm for Simulations A and B. Both scopes passed tied or zero rates, the three split boundaries with IUPAC ambiguity, restored models and six allocation, worker-start and combined-failure scenarios. Requests of one, two, four and sixteen used one, two, two and two bands, respectively, in the regression controls.

Both native Release builds passed 78/78 CTests. The integrated Release/reference executable passed 111/111 tests. All 560 fresh standing fits matched the preceding scientific panel with independent inventory, peak-RSS, RF and native search-contract verification. [Machine-readable receipt](gtr-four-bands-fixed-fit-20261205.json.gz)

[Four-producer matrix preparation replay](gtr-four-producer-matrix-replay-20261206.md)
