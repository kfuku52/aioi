# Live BEAGLE partial slots in large fixed-branch LG fits

A tree-bound root scorer can recycle internal partial slots after their final use in the original left-to-right postorder. Each operation acquires a distinct destination while both child rows are live. Tip IDs, transition matrix IDs, local scale IDs and grouped scale accumulation retain their original layout. The ordinary owner reserves its existing virtual space. At a topology or branch operation it drops the fixed-tree certificate and rebuilds stable partials in the same handle. Private immutable site bands can allocate only the live internal slots. The final independent verifier uses the existing bounded site layout.

The inference path applies to sequence-only x86 LG+R4 maximum-likelihood analyses with at least 8,192 taxa, fixed root search, branch optimization off and no explicit memory budget. The actual CPU-AVX20 double resource must use synchronous operations, no BEAGLE threading and manual log scaling.

## Exact storage and promotion controls

The Kew 4471 D2HGDH alignment has 10,000 protein sequences, 472 columns and 472 patterns. Its 9,999 internal operations require 42 live internal slots. Job 134411173 reproduced five root values and 2,360 ordered site values bit for bit across an independent fixed-tree replay. GNU peak RSS fell from 6,115.13 MiB to 3,245.63 MiB. The six-tip mixed compact control and compact singleton also matched.

The earlier design reduced the ordinary handle itself. A forced switch to NNI raised whole peak from 6,167.20 to 9,011.21 MiB. The adopted structure retains full virtual capacity in the ordinary handle and reduces allocated capacity only in the private model-fit bands. On a Kew 12-evaluation ML pilot, this structure matched all scientific outputs and counts at GNU peak RSS 6,168.70 → 3,339.70 MiB. The mixed initial-root, fit-band, recreated-owner and two-NNI replay matched all five root scores and every per-stage physical counter. Whole peak was 6,157.184 MiB at baseline and 6,155.820–6,156.555 MiB in the candidate. Both arms reached the same ordinary stable-buffer high-water at NNI.

An immediate NNI from the initial fixed-root state reused the same ordinary handle, including its dense tip and matrix data. It required one cold prune to populate stable internal IDs. The traced full-capacity prototype measured about 1.6 seconds of additional elapsed time in that four-evaluation control. Once the ordinary owner had already been recreated after model fitting, the mixed NNI control matched the baseline's partial and matrix work.

## Eight-core fixed-work Kew fitting

Job 134411912 used eight pinned physical cores on Shirokane node-abe13 and eight requested fit workers. Both arms report Aioi 0.1.47-dev. Inputs, model initialization, fixed root and branches, 600-second search ceiling and 100-evaluation cap matched. Both completed exits were 6 at the evaluation cap with zero topology candidates, branch updates and root candidates. One fresh independent verification matched the restored and emitted objectives bit for bit at −590,825.2029493616. The fitted model, Q, tree, trace and physical counters matched, including 4,139,586 matrix uploads and 2,069,793 partial operations.

| Order and arm | Status | Whole wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | --- | ---: | ---: | ---: | ---: |
| 1 ordinary | Verified at evaluation cap | 91.08 | 180.34 | 6,167.20 | 1.30% |
| 2 hybrid | Verified at evaluation cap | 87.56 | 173.88 | 3,338.20 | 6.37% |
| 3 hybrid | Quiet preview exhausted before launch | — | — | — | — |
| 4 ordinary | Quiet preview exhausted before launch | — | — | — | — |

The qualified order reduced peak RSS by 2,829 MiB (45.87%) and measured elapsed by 3.52 seconds. Peak sampled PSS was 6,166.67 → 3,340.18 MiB and sampled virtual size was 6,710.93 → 6,713.00 MiB. The initial registration 134411786 had four quiet-preview failures before any optimizer launched. The replay reused the two verified binaries, selected cores immediately before the measurement, and adjusted the preview threshold to 1.5 busy cores. Its actual timing thresholds remained a 40% per-arm maximum and a 10 percentage point pair gap.

The two native builds passed 78/78 CTests, including exact repeat and NNI promotion coverage. The integrated Release/reference executable passed 111/111 tests. All 560 fresh standing fits matched the preceding scientific panel with independent inventory, peak RSS, RF and native search-contract verification. [Machine-readable receipt](lg-fixed-root-partial-slots-20261205.json.gz)
