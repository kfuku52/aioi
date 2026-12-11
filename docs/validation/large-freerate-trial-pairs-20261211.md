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

## Eight GTR+R4 trials with recycled AArch64 partial rows

Eligible GNU 13 AArch64 initial GTR+R4 fits can run eight independent
stencil evaluations. A private synchronous CPU-4State-Double replica
reuses partial slots after their last consumer on the fixed tree.
The model and branch layout stay fixed within each pruning pass.
Scale indices and the score and optimizer order retain their existing
arithmetic. The path requires at least 8,192 tips, at least eight
requested workers, at most 15,360,000 tip-pattern pairs, and the
default memory and floating-point policy.

The installed Shirokane pairs each used eight pinned pca20 cores and
fixed branches. Each arm returned a verified endpoint at 350
evaluations. Simulation B has 768 nucleotide columns and used DTL.
Kew locus 4471 has 1,416 nucleotide columns and 1,414 patterns and
used sequence-only ML. Both reproduced the fitted coefficients,
likelihood, tree and trace. Simulation B retained RF 120 to truth and
Kew had zero paired RF. Active fit workers increased from four to eight.

| Job | Input | Sequence fit s | Whole wall s | CPU s | GNU peak RSS MiB | Other busy core equivalents |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135282866 | Simulation B | 94.18 → 64.58 | 142.55 → 112.90 | 206.61 → 199.12 | 7968.44 → 9422.12 | 3.45 → 3.47 |
| 135282867 | Kew locus 4471 | 90.96 → 66.98 | 94.49 → 70.62 | 281.77 → 288.89 | 14576.31 → 16877.19 | 0.55 → 0.18 |

In independent eight-trial controls, enabling only the recycled
partial slots matched every fitted result. Peak RSS dropped from
15980.56 to 9242.38 MiB on Simulation B (135282321) and from
28913.19 to 16877.19 MiB on Kew (135282322). Whole wall fell
from 70.32 to 63.69 and 76.83 to 71.01 seconds, respectively.

The installed Linux build passed 78 CTests (135282865). The macOS
build passed 111 CTests and verified 560 standing results, including
336 exact fitted states, diagnostics and ordered traces.
[Standing comparison](../five_method_comparison.md)

## Two initial GTR+R4 trials on Apple silicon

The initial finite-difference gradient can evaluate two perturbations
concurrently. Each trial uses four category workers and owns its
pruning and substitution workspaces. The trial workspaces share the
immutable site-class layout. Line searches and scalar refinements
use the original eight-worker site bands. The optimizer consumes one
ordered score per trial and preserves the evaluation budget.

The default applies to the ordered AppleClang arm64 build with eight
requested threads, at least 8,192 tips and at most 15,360,000
tip-pattern pairs under the default memory and floating-point controls.
The branch lengths and substitution coefficients were fitted in both
10,000-tip controls. Simulation B used 768 nucleotide columns and
fixed eta zero with DTLX. Kew 4.0 locus 4471 used sequence-only ML with
1,416 columns and 1,414 distinct patterns. The pairs matched the
fitted model, likelihoods, trees with branch lengths and ordered trace
at the evaluation caps. Simulation B had RF 22 to truth. Kew's paired
RF and RF to the registered starting tree were zero.

| Input | Evaluation cap | Gradient wall s | Whole wall s | Process CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| Simulation B | 650,000 | 19.80 → 14.86 | 56.24 → 51.19 | 184.44 → 155.66 | 2011.28 → 2016.61 |
| Kew locus 4471 | 810,000 | 15.69 → 11.98 | 131.95 → 123.12 | 233.18 → 206.01 | 3133.47 → 3168.47 |

Both pairs used the installed Release executables on the same Apple
M2 Max and requested eight workers. Simulation B ran baseline first
and Kew ran the candidate first. All four runs returned independently
verified partial outputs at the evaluation limit. The candidate
dispatched 574 trial pairs on Simulation B and 504 on Kew.

The same-binary prototypes also tested the existing worker reuse
option separately. On Simulation B the gradient took 20.58 → 15.11
seconds and the full process 56.63 → 50.67 seconds. On Kew the
gradient took 15.92 → 11.90 seconds and the full process 126.42 →
121.85 seconds. The six interrupted model fits at caps of 3, 4, 5, 7,
31 and 43 evaluations reproduced the fitted states bit for bit.
[Kew input registration](../../benchmarks/cpu_budget_r4/kew_4471_suite.json)

The installed macOS Release/reference build passed all 111 CTests.
The current collector verified all 560 standing executions and 336
exact fitted models, diagnostics and ordered traces.
[Standing comparison](../five_method_comparison.md)


## Two initial LG+R4 trials on Apple silicon

Eligible LG+R4 fits reuse the ordered independent gradient
workspaces. Each trial uses four category workers with its own
pruning and transition data. An immutable full-alignment layout
is shared. The original site bands remain in use for scalar and
line-search evaluations. At eight requested threads, the LG
limit is 5,120,000 tip-pattern pairs with at least 8,192 tips
under the default memory and floating-point controls.

Both 10,000-tip workloads optimize branches and the substitution
model. Simulation B has 256 amino-acid positions and runs DTLX
at fixed eta zero. Kew locus 4471 uses sequence-only LG+R4 with
472 amino-acid positions. Every arm reached its evaluation cap
after the first model fit with zero topology candidates. The
installed pairs reversed the prototype's timing order.

| Pair | Dataset | Evaluations | Parallel trial batches | Initial gradient s | Model fit s | Whole wall s | Process CPU s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Prototype | Simulation B LG+R4 DTLX | 452,000 | 180 | 36.16 → 25.79 | 53.72 → 43.49 | 85.61 → 75.36 | 478.14 → 401.04 | 3286.06 → 2996.81 |
| Prototype | Kew 4471 sequence-only LG+R4 | 693,349 | 150 | 31.16 → 22.96 | 57.22 → 48.87 | 144.02 → 135.06 | 707.52 → 645.99 | 4495.78 → 5980.08 |
| Installed | Simulation B LG+R4 DTLX | 452,000 | 180 | 36.32 → 25.72 | 53.92 → 43.43 | 85.85 → 75.03 | 478.66 → 402.29 | 3810.42 → 2998.75 |
| Installed | Kew 4471 sequence-only LG+R4 | 693,349 | 150 | 31.71 → 22.70 | 57.54 → 48.60 | 142.96 → 134.03 | 710.45 → 646.46 | 4488.31 → 5725.16 |

Results matched for branch lengths, model coefficients, likelihood
components, diagnostic records, RF and ordered search traces.
Simulation B retained RF 42 to the generating tree and joint
log-likelihood −1,304,465.4290918673. Kew retained RF 0 to the
starting tree and sequence log-likelihood −580,843.2044694569.

The public estimator reproduced fitted values and scores on
8,192-tip, 137-pattern LG+R4 and GTR+R4 controls at evaluation
ceilings 3, 4, 5, 7, 31 and 43. The installed LG path dispatched
0, 1, 1, 2, 13 and 19 batches, respectively. DNA retained the
same dispatch counts and results. The reference-enabled Release
build passed 111 CTests and the standing comparison verified
all 560 results and 336 fitted states and traces.

[Standing comparison](../five_method_comparison.md)
