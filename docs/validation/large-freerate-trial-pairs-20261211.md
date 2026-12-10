# Paired FreeRate model trials on 10,000-copy trees

Initial GTR+R4 fits on eligible trees with at least 8,192 copies and
16 requested workers use two independent finite-difference trials.
LG+R4 uses the same policy on the large native shared-root branch
workspace. The GTR+R4 and LG+R4 fixed-branch BEAGLE band routes use
four trials when at least 32 workers are requested. Each trial keeps its own
mutable likelihood state. Fit
replicas share unchanged site observations. The existing admission
checks reserve enough workers for each lane, preserve coordinate
order and continue to honor evaluation, CPU and memory limits.

## Shirokane measurements

The branch-on DTL comparisons used signed Simulation B, 10,000 copies
and 1,000 species, on 16 pinned physical cores. Input hashes, starting
rates, branch optimization, root search and topology options matched
within each pair. Both arms reached the
one-round ceiling with the same work, tree including lengths, fitted
model, trace and component and joint likelihoods. RF is the unrooted
distance to the simulated true gene tree.

| Model | Whole wall s | Reduction | Sequence-model fit s | Peak RSS MiB | Evaluations | RF | Shirokane job.task |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| GTR+R4 | 403.00 → 297.10 | 26.3% | 248.05 → 145.23 | 1889 → 1909 | 1,994,125 | 112 | 135142975.0 |
| LG+R4 | 482.00 → 381.61 | 20.8% | 287.37 → 188.22 | 2548 → 2551 | 1,720,519 | 112 | 135142976.0 |

These are single same-allocation pairs with the reference first. The
current two-lane implementation follows the verified scorer and optimizer
order. The separate ordinary-stop jobs use the same source input
contracts with the work limits raised. The input digests, fitted
outputs and archive inventories are in the local study directory
`/opt/benchmark/user/local-benchmarks/aioi-next-performance.84rToAEE`.

The first large-task submissions hit the scheduler's non-array
`SGE_TASK_ID=undefined` before launching aioi. Their logs are
preserved. The replacement runner accepts non-array jobs and
retains their zero task ID in the receipts.

The first Kew submission selected DTL and timed out on the reference
arm (135142978.0). Its receipt was preserved and the extra arm was
cancelled. Job 135145323 uses the registered sequence-only comparison.

## 32-core fixed-branch GTR+R4

Job 135142099.0 used signed Simulation A and 800,000 evaluations on
one 32-core Shirokane allocation. All four arms matched the complete
scientific output at RF 82. The shared-observation four-trial version
reduced wall time by 16.2% from the two-trial version in this order.
Peak RSS rose from 3,084 to 5,639 MiB. The two-trial version remains
the policy for the eligible branch-on fits.

| Arm | Wall s | Fit workers used | Peak RSS MiB |
| --- | ---: | ---: | ---: |
| Published baseline | 233.52 | 4 | 2,904 |
| Published baseline, experimental four trials | 156.17 | 16 | 5,819 |
| Shared observations, four trials | 149.59 | 16 | 5,639 |
| Shared observations, two trials | 178.50 | 8 | 3,084 |

The focused Linux build of the narrowed default passed branch and
parallel SPR tests (135147810). In the reverse-order default check
(135147811.0), the actual default reproduced the 800,000-evaluation
endpoint with 406 trial dispatches. Wall time was 184.28 → 117.55
seconds and peak RSS was 2,904 → 5,640 MiB.

## 32-core fixed-branch LG+R4

Job 135142100.0 used signed Simulation A and an 800,000-evaluation ceiling
on one 32-core Shirokane allocation. All four arms reproduced the
scientific endpoint, including RF 82. The four-trial shared-observation
version took 272.09 seconds compared with 300.26 seconds for two
trials, a 9.4% reduction. Peak RSS was 11,757 and 5,924 MiB.

| Arm | Wall s | Fit workers used | Peak RSS MiB |
| --- | ---: | ---: | ---: |
| Published baseline | 369.31 | 8 | 4,866 |
| Published baseline, experimental four trials | 263.03 | 32 | 11,816 |
| Shared observations, four trials | 272.09 | 32 | 11,757 |
| Shared observations, two trials | 300.26 | 16 | 5,924 |

The archived order-reversed pairs on the preceding source (135119523)
returned RF 82 and the same scientific output in all six arms.
Four trials took 304.48 and 313.85 seconds against 346.99 and 343.47
seconds for two trials. The actual default prefix check (135148624.0)
reproduced the 127-evaluation endpoint with 23 trial dispatches.
Wall time was 64.66 → 41.48 seconds and peak RSS was 3,500 →
11,753 MiB.

## Integrated default check

The Shirokane GCC build of the integrated default passed both targeted
native tests. In job 135145122.0, the actual default LG+R4 build
reproduced the branch-on 479,001-evaluation endpoint with 150
dispatched fit batches. Wall time was 284.11 → 191.01 seconds
and peak RSS was 1707 → 1706 MiB.
The GTR+R4 default check reproduced the 562,001-evaluation branch-on
endpoint at 106.77 → 82.49 seconds (135145808.0). The focused macOS
ThreadSanitizer branch and model-trial test passed.

## Standing five-method check

The reference-enabled macOS Release suite passed 111 tests and
three focused ASan/UBSan tests passed. All 336
aioi executions were fresh and all 224 GeneRax results were reused by
verified exact keys. All 560 standing rows match the scientific
outputs of the preceding SPR build. The independent audit verified
1,120 RF calculations.
[Common comparison](../five_method_comparison.md)
