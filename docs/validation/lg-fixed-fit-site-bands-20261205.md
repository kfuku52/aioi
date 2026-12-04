# Parallel BEAGLE site bands for fixed-branch LG fits

The native x86 LG FreeRate fitter can score a fixed tree with 256 patterns using two contiguous 128-pattern bands. Each band owns a standard nonshared BEAGLE backend and can use four of the eight requested workers, including its caller. The private fit scope selects the bands when the gain in compact observations can cover the second store of transition matrices. It releases the current full workspace before allocating either band and releases both bands before the next ordinary full-tree score. The owning evaluator retains the model, and the final sum applies the original weights in original pattern order using the band site scores.

The owner creates and destroys backend handles serially. Both lanes join before cleanup after an evaluation error. Allocation or thread-start failure can retry the same logical trial through the original path without consuming another evaluation. Explicit memory limits, nondefault rounding and unsupported configurations use the established path. The final verifier creates its original independent full workspace.

## Fixed work on 10,000 Sim A protein copies

Both binaries report Aioi 0.1.47-dev. The Sim A protein fixture has 10,000 gene copies from 1,000 species and 256 distinct patterns. All four arms fit the same fixed branches and root using sequence-only LG+R4 and eight pinned Shirokane physical cores. Every arm completed exactly 100 evaluations with stop `max-evaluations` and exit 6. The fitted model and Q, sequence score, tree, search trace and other scientific output matched. Fresh verification reproduced the reported log likelihood of −1,299,514.6145100496 in every arm.

| Arm order, job 134410226 | Process wall s | Fixed sequence fit s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Baseline first | 99.06 → 50.72 | 94.609 → 46.192 | 111.51 → 113.75 | 3,469.43 → 3,475.43 | 15.19% → 11.65% |
| Candidate first | 97.56 → 50.91 | 92.989 → 46.308 | 111.65 → 114.57 | 3,469.43 → 3,475.43 | 4.55% → 3.68% |

Values read from baseline to candidate. Both pairs met the registered occupancy qualification. Whole elapsed fell by 47.82–48.80%, CPU rose by 2.01–2.62%, and peak RSS rose by about 6 MiB. RSS at the initial full score was about 3,469.7 MiB in all arms. Between initial scoring and final verification, the sampled fit-period PSS median went from 3,467.51 to about 3,474.57 MiB. The standalone split-only probe had lower RSS at its smaller boundary.

Physical work counters capture both lanes. BEAGLE matrix uploads rose from 2,079,792 to 4,059,594 and partial operations from 1,039,896 to 2,029,797. Checked rows rose from 2,079,896 to 4,059,797. The logical optimization work and all fitted results matched. Clean CLI telemetry reports eight compute workers, and the process sampler observed nine total tasks in both arms, including the progress reporter.

## Direct scoring and recovery checks

The standalone x86 probe matched 768 per-site values and all three ordered totals, including repeated and zero rates, changed endpoint weights and partly ambiguous observations. Direct concurrent evaluation returned to one process task after cleanup. The same-source Release build passed 78/78 tests. Focused Linux controls covered failure during second-handle creation, thread start, model installation and root scoring. An injected resource failure while the other lane was in BEAGLE root scoring was recovered only after both calls returned. The six-evaluation CLI control matched the serial budget stop, incumbent model, scores and scientific output. A simultaneous numerical and resource error took the numerical failure path with owner-side cleanup. One-worker and directed-rounding controls also matched.

The integrated macOS Release/reference build passed 111/111 CTests. All 560 fresh standing fits matched the preceding panel, with 560 verified inventories and resources, 336 native search-contract checks and 1,120 RF comparisons.

The receipt identifies the sources, binaries, frozen input and args, independent verdicts, per-arm metrics and resource-failure controls. [Machine-readable receipt](lg-fixed-fit-site-bands-20261205.json.gz)
