# Live internal partial slots for the fixed-branch GTR+R4 fit

The large sequence-only GTR+R4 fit can reuse internal BEAGLE partial slots on a certified fixed-root, fixed-branch tree with 10,000 tips, 768 compressed patterns and eight requested workers. Admission requires the synchronous scalar four-state CPU resource. The ordinary owner reserves stable virtual IDs for promotion; the private immutable fit bands allocate the maximum number of live internal partials. Transition-matrix and local scale IDs retain their previous layouts. A branch, topology or edge evaluation that invalidates the fixed tree promotes the ordinary owner to stable partial IDs and rebuilds its partial dependencies.

## Native comparison

Simulation A has 10,000 simulated gene copies from 1,000 species and 768 DNA columns and patterns. The certified tree needs only 17 live internal slots for its 9,999 internal nodes. The two GCC 13.2 Release builds used the same sealed BEAGLE resources and passed all 78 native CTests in job 134423591. Both orders of job 134424037 used the same eight pinned physical cores on one Intel Xeon 6966P-C socket.

| Order in job 134424037 | Wall s | Fit s | CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Stable layout first | 11.38 → 8.88 | 9.274 → 7.096 | 35.02 → 27.78 | 2110.328 → 1213.328 | 4.82% → 6.66% |
| Live layout first | 11.47 → 8.84 | 9.375 → 7.062 | 34.94 → 27.78 | 2110.313 → 1216.309 | 7.80% → 6.96% |

Arrows compare the stable layout with the live-slot layout. Both reduced whole-process elapsed by 2.50–2.63 seconds and peak RSS by 894.004–897.000 MiB. Sampled initial RSS fell from 2092.45 to 1197.08 MiB. Sampled fit and independent-verification PSS fell from about 2108.51 to 1214.58–1215.29 MiB. The verifier window supplied two or three PSS samples per arm. GNU peak RSS covers the complete process.

All four processes reached the same 100-evaluation cap with exit 6. Model, Q, tree, trace, initial score and independently verified final sequence likelihood of −2,787,115.1688268357 matched exactly. Every process counted 3,999,600 partial operations and 7,999,200 matrix updates. The trial used fixed branches and root through the registered model-fit evaluation limit.

The first enrollment, 134423703, completed one baseline and rejected the other three arms during launch previews. Job 134423760 completed all four arms and reproduced the peak reduction in both orders. Its baseline-first pair qualified and took 11.04 → 11.07 seconds. Its candidate-first pair exceeded the paired competing-activity limit. All nine completed processes across the three enrollments matched the frozen scientific output.

## Correctness controls

The final linked native job, 134424055, passed 27 controls. These checked all 9,216 scaled and 9,216 unscaled site values per eight-worker arm across 12 model states, the 17 private slots and stable scale and transition IDs. Cold and post-fit NNI, SPR and branch-length changes matched the stable owner. Separate cases covered different worker counts, input widths, branch optimization, a memory cap and incompatible BEAGLE resources. Allocation, worker launch, active evaluation and model-update failures tested joined recovery, stable fallback and propagation of scientific errors. Two earlier checker corrections involved the site-collection order and the number of emitted operations on a warm NNI.

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every output inventory, peak RSS and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](gtr-fixed-root-partial-slots-20261205.json.gz)

## Eight-way fit alternatives

Job 134466024 compared four 192-pattern bands with eight 96-pattern bands on the same eight physical cores and 16 fitted GTR+R4 model states. In the load-qualified order, warm evaluation time was 91.773 → 129.900 ms and physical transition uploads rose from 79,992 to 159,984 per changed model. Peak RSS grew 1.19%. Per-site values, the aggregate, the restored ordinary score and all 11 controls matched. The reverse order exceeded the load-gap limit. The 100-evaluation follow-up was omitted after the direct speed gate failed.

Job 134466936 tested another way to use eight cores. It scored independent model pairs on either one reusable four-band scorer or two simultaneous four-band scorers. In two quiet orders, setup-through-teardown elapsed was 3.335 → 3.149 and 3.354 → 3.243 seconds, while peak RSS grew by 910.50 and 908.09 MiB. Both alternatives performed the same 1,199,880 transition uploads and matched all 16 complete scores and their ordered site values against the independent full-width owner. The two-scorer method missed the 10% throughput and 136 MiB peak-memory screens. These are direct fitting measurements. Both alternatives remain on hold. [Machine-readable evidence](gtr-fixed-root-partial-slots-20261205.json.gz)

## Compact tip pairs in the four-band fit

Job 134471842 measured 7,822 compact/compact updates among the 39,996 partial updates for each full model change. On 400 sampled calls the mean kernel time was 2.914 µs after timer adjustment. The mean per-band gross estimate was 5.698 ms per changed model, motivating a direct comparison of cached matrix columns and an AVX multiply across the four parent states.

Job 134472207 replayed the 16 signed model states in both quiet orders on the same eight pinned Xeon 6966P-C cores. Changed-model elapsed rose from 80.477 to 80.527 ms and from 80.650 to 81.217 ms. Including lifecycle time also missed the 1.79 ms savings screen. All 12,288 ordered site values, scores, restored likelihoods and transition uploads matched, as did the floating-point controls for the raw kernel. Separate internal scale-row and input-model digests were omitted after the timing screen failed. Peak RSS changed by less than 1 MiB. The optimizer follow-up was omitted and the existing kernel remains in use. [Machine-readable evidence](gtr-fixed-root-partial-slots-20261205.json.gz)
