# Two-scorer fixed-branch GTR fits at two and four requested threads

The nonshared x86 GTR+R4 fixed-branch fitter admits its existing two single-thread BEAGLE bands when two or four numerical workers are requested. The same 8,192-tip minimum, even 768–1,536 patterns, compact-observation and storage gates apply. The two lanes preserve the site order and original weighted sum. The LG matrix workers and final independent full likelihood keep their established routes.

## Fixed-work Simulation A

Shirokane job 134410763 used the synthetic 10,000-copy, 1,000-species Simulation A DNA family with 768 columns and 768 patterns. Four fresh processes ran in ABBA order on the same two physical HC020 cores, requested two workers and used the same starting tree, fixed branches and root, sequence-only GTR+R4, a 100-evaluation cap and a 360-second search wall ceiling. Both binaries report Aioi 0.1.47-dev. Each process stopped at 100 evaluations with exit 6 and independently verified the same objective of −2,787,115.1688268357. The model, Q, tree, trace and logical work matched exactly.

| Order | Activity gate | Wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | --- | ---: | ---: | ---: | ---: |
| Baseline first | Qualified | 30.51 → 16.44 | 30.33 → 29.49 | 2,090.83 → 2,096.83 | 0.41% → 0.86% |
| Candidate first | Exceeded the activity and gap limits | 29.87 → 16.42 | 29.66 → 29.21 | 2,090.81 → 2,098.32 | 50.39% → 5.89% |

Values read from baseline to candidate. The qualified pair took 46.12% less wall and 2.77% less process CPU. The fit stage fell from 28.658 to 14.568 seconds. GNU peak RSS rose 6.00 MiB and sampled peak PSS 6.55 MiB. Maximum sampled tasks increased from two to three, including the progress reporter. The additional BEAGLE lane increased physical matrix, partial and row-check counters at equal logical work.

## Native width and owner controls

The initial x86 native comparison passed 78/78 CTests per arm and direct checks at requested one, two, four and eight workers with five scored and restored states. The combined larger-width build passed 78/78 native CTests. Two- and eight-request native runs on Kew's 1,414-pattern DNA alignment matched all 7,075 site and ordered score records, with both 707-pattern lanes active. The 12-evaluation Kew optimizer control returned the identical independently verified objective of −1,586,301.5808360274, fitted model, tree and trace. Allocation refusal and worker-start failure joined and finalized the two lanes before exact full scoring. Four-request GTR coverage uses direct controls. The earlier LG four/eight-worker outputs also matched.

The integrated Release/reference executable passed 111/111 tests. The 560 fresh standing fits matched the preceding scientific panel, with independent inventory, peak RSS, RF and native search-contract verification. [Machine-readable receipt](gtr-two-worker-fixed-fit-site-bands-20261205.json.gz)
