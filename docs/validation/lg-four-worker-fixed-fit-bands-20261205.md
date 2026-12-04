# Four-worker site bands in fixed-branch LG fits

Eligible native x86 LG+R4 fits with 256 patterns can use two independent BEAGLE site bands when four compute workers are requested. Each band uses two numerical workers, including its caller, for matrix generation and one caller for its BEAGLE scoring. The existing eight-worker path uses four workers per band. With four requested workers, the existing wider LG and GTR gates keep their established scope. The original globally ordered score, private handle lifetime, memory accounting and failure rules apply.

## Fixed-work comparisons

The workload is the frozen Sim A protein fixture of 10,000 copies from 1,000 species and 256 patterns. Both Aioi 0.1.47-dev sources used sequence-only LG+R4, fixed branches and root, and the same four pinned physical cores within each pair. Every fit reached 100 evaluations and returned independently verified exit 6 `max-evaluations` results. The fitted model and Q, scores, tree, search trace and evaluation count matched.

| Job and run order | Quality of background activity match | Process wall s | Process CPU s | GNU peak RSS MiB | Estimated other selected-core activity |
| --- | --- | ---: | ---: | ---: | ---: |
| 134410529, parent first | Exceeded pair difference threshold | 104.71 → 57.44 | 111.83 → 120.17 | 3,469.43 → 3,476.93 | 34.69% → 8.96% |
| 134410529, candidate first | Qualified | 103.88 → 60.23 | 111.53 → 120.15 | 3,469.43 → 3,476.93 | 32.56% → 24.55% |
| 134410688, composed parent first | Qualified | 99.92 → 55.34 | 111.42 → 114.52 | 3,469.43 → 3,476.93 | 4.78% → 3.96% |

Values read from parent to candidate. Only one order of the original ABBA met its preregistered pair activity gate. The separate composed-source pair met both quiet previews and the whole-run pair activity gate. Its elapsed fell by 44.62%, with sequence parameter fit time 95.326 → 50.668 seconds. Process CPU rose 2.78%, and GNU peak RSS rose 7.50 MiB. Both CLI arms reported four numerical workers and sampled at most five tasks with progress logging enabled.

The original ABBA and the latest composed-source builds each passed 78/78 native CTests per arm. The x86 focused checks verified the admitted LG four- and eight-worker paths, the ordinary one- and three-worker routes, and the existing GTR dispatch. Explicit memory, partial backend setup and a failed lane root-score control exercised owner-side cleanup and exact incumbent restoration. The six-evaluation cap and independent result matched after an injected root-score failure. The explicit-memory control preserved the original counters and scientific outputs. The physical upload, partial and row counters reflect both active band backends. Logical fit and search counts matched at each endpoint.

The integrated macOS Release/reference build passed 111/111 CTests, with all 560 fresh standing fits matching the preceding scientific panel. The independent audit checked each fit inventory, 336 native search contracts and 1,120 RF values. [Machine-readable receipt](lg-four-worker-fixed-fit-bands-20261205.json.gz)
