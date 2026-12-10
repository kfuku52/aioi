# Paired FreeRate model trials on 10,000-copy trees

Initial GTR+R4 fits on eligible trees with at least 8,192 copies and
16 requested workers use two independent finite-difference trials.
LG+R4 uses the same policy on the large native shared-root branch
workspace. Each trial keeps its own mutable likelihood state. Fit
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

## Standing five-method check

The reference-enabled macOS Release suite passed 111 tests and
three focused ASan/UBSan tests passed. All 336
aioi executions were fresh and all 224 GeneRax results were reused by
verified exact keys. All 560 standing rows match the scientific
outputs of the preceding SPR build. The independent audit verified
1,120 RF calculations.
[Common comparison](../five_method_comparison.md)
