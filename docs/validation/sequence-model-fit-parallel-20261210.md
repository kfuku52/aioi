# Ordered parallel finite differences for FreeRate fitting

The model fitter measures finite differences, line search, scalar fitting,
model installation, transition preparation, pruning and ordered likelihood
reduction. The root and SPR scorers also measure the time the ordered
consumer waits for a worker.

The finite-difference prototype evaluates two or four independent trial
models with private mutable likelihood workspaces. Site calculations
within a trial use the existing kernel. The optimizer consumes the score
of the lower perturbation before the upper perturbation, in coordinate
order, and retains the best point under the existing evaluation budget.
Tests cover an odd evaluation tail. The prototype also supports persistent
site workers, reuse of the LG transition preparation worker team, and
compact CPU affinity on Linux. The root and SPR experiments independently
test dynamic dispatch of funded roots and early launch of the next funded
SPR reconciliation block.

## Fixed-tree comparison on 10,000 tips

The Apple M2 Max benchmark reused the CLI model fitter through
`aioi_r4_model_fit_probe`, with 16 requested workers and a limit of 127
model evaluations. The candidate used two trial workspaces with up to eight
workers each. Each pairing runs in both orders. The timing column measures
model fitting and the RSS column includes the independent fixed-tree
likelihood verification at the process boundary. Simulation A and B have
1,000 species and 10,000 gene copies, with 768 DNA or 256 protein columns.
Kew release 4.0 locus 4471 has 10,000 tips, 1,416 DNA columns and 472 amino
acid columns. All Kew inputs match the registered suite hashes.

| Cohort | Model | Baseline fit s | Two concurrent trials s | Baseline → candidate peak RSS MiB | Two paired elapsed reductions | Persistent site workers reductions |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Sim A | GTR+R4 | 2.231 / 2.452 | 1.991 / 2.039 | 3,393 → 3,446 | +10.8% / +16.8% | +1.6% / +0.9% |
| Sim A | LG+R4 | 12.927 / 12.823 | 13.210 / 13.059 | 5,476 → 5,502 | -2.2% / -1.8% | -0.5% / +0.4% |
| Sim B | GTR+R4 | 2.346 / 2.376 | 2.122 / 2.062 | 3,393 → 3,446 | +9.5% / +13.2% | +0.8% / +0.1% |
| Sim B | LG+R4 | 13.005 / 12.938 | 12.960 / 12.909 | 5,467 → 5,520 | +0.4% / +0.2% | -0.2% / +0.5% |
| Kew 4471 | GTR+R4 | 2.127 / 2.126 | 2.139 / 2.175 | 6,514 → 6,595 | -0.6% / -2.3% | -3.7% / -4.3% |
| Kew 4471 | LG+R4 | 13.745 / 13.880 | 14.055 / 13.854 | 9,799 → 9,837 | -2.3% / +0.2% | +0.2% / +1.2% |

Positive values indicate a reduction from the paired baseline. Across the 48
probe executions the six input/model combinations reproduced the fitted
coefficients, the fitted and independently verified likelihoods, and the
127-evaluation budgets exactly. The simulation DNA reductions repeat in both
orders. Kew DNA and all three LG+R4 inputs show changes of a few percent.
The simulation and empirical comparisons include runs
that span more software workers than the 12 physical cores available on
the Mac. Linux and whole-analysis timing are required to choose an
automatic fanout.

## Branch optimization and DTLX search controls

The 10,000-tip simulation B DTL CLI runs used branch optimization
and stopped at 1,000,000 evaluations at 16 requested workers. A
single baseline/candidate pair per model ran on the Apple M2 Max,
with the protein candidate first. The tree including branch lengths,
ordered trace, model coefficients, score and RF match within each pair.

| Model | First fit, s | Whole process, s | Peak RSS, MiB | Joint log-likelihood | Unrooted RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 27.36 → 23.49 | 86.27 → 83.17 | 2,123 → 2,202 | −2818568.882776274 | 120 |
| LG+R4 | 49.26 → 50.95 | 244.63 → 246.07 | 4,072 → 4,313 | −1307858.7850965627 | 112 |

The branch-on sequence-only CLI pairs for Kew 4471 stopped at 650,000
evaluations. Both arms of each model returned the same sequence
log-likelihood, branch-labelled tree, coefficients and trace. The protein
candidate ran first.

| Model | First fit, s | Whole process, s | Peak RSS, MiB | Sequence log-likelihood |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 18.41 → 15.53 | 101.25 → 98.72 | 3,134 → 3,267 | −1523827.500183918 |
| LG+R4 | 42.50 → 43.14 | 268.47 → 264.43 | 4,515 → 5,055 | −580622.5867107691 |

In the 1,024-tip simulation B subsets, complete one-round CLI fits with
branch optimization enabled matched the rooted trees including lengths,
fitted models, likelihoods, traces and evaluation counts at 16 requested
workers. The GTR+R4 objective is −482787.1530219699 at 152,088 evaluations.
The LG+R4 objective is −237978.40376160527 at 132,350 evaluations. The first
pair ran during separate local diagnostic work. Use its scores and work
counts as compatibility evidence.

The local 253-tip DTLX diagnostics use seven search rounds and 32 requested
workers. The DNA root dispatch prototype matches the baseline at 873,238
evaluations. The LG SPR prefetch prototype matches at 801,736 evaluations.
For DNA the root wait changed from 7.86 to 7.48 seconds, while wall time
changed from 73.57 to 72.49 seconds. For protein the SPR wait changed from
15.65 to 13.96 seconds, while wall time changed from 109.86 to 107.57
seconds. Each is a single paired observation on 12 physical cores.

## Shirokane protocol

The Shirokane comparisons retain the previously registered simulation A
fixed-branch DTL workload at 800,000 evaluations. Each pair uses one
allocation and records physical core affinity, CPU model, process peak
RSS, elapsed time, input and binary hashes, stop reason, science outputs
and independently measured RF. Simulation B and Kew branch-on runs execute
one topology round with a 2,000,000-evaluation safety ceiling. The 253-tip
DTLX pairs use usual convergence, with a process safety ceiling, at 32 and
64 physical cores.

The Linux branch-length-fixed smoke run reached its odd, 17-evaluation
budget with serial and batched trial evaluation for both models. The two-workspace
arm used seven concurrent batches in DNA and six in protein. All scores,
fitted coefficients, branch-labelled trees and traces match the serial
trial order. This run checks arithmetic and budget handling on Linux.

On node-e3000 at 32 physical EPYC 9654 cores, job 135119521 ran GTR+R4
with one, two and four trial workspaces, then reversed the order on the
same allocation. The optimizer executes 58 gradients in each arm.
The gradient phase falls from 124.57–129.67 seconds to 59.51–61.36
seconds at four concurrent trials. The independent archive audit
reproduces joint log-likelihood −2757955.8761460334, RF 82, the rooted
tree including lengths, model, ordered trace and 800,000 evaluations
in all six arms.

| Concurrent trials | Observed fit workers | First fit, s | Whole process, s | Peak RSS range, MiB | Paired wall reduction |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 4 | 152.67 / 159.39 | 196.21 / 207.02 | 2,877–2,878 | — |
| 2 | 8 | 113.60 / 123.85 | 160.74 / 173.12 | 2,986–2,991 | 18.1% / 16.4% |
| 4 | 16 | 89.94 / 91.55 | 137.48 / 139.47 | 5,812–5,823 | 29.9% / 32.6% |

On node-e1ac5 at 16 physical cores, GTR+R4 job 135119524 paired the
persistent pattern workers against the original launch schedule in both
orders. The original and persistent wall times were 204.58 and 202.35
seconds in the first pair, and 204.95 and 204.84 seconds in the reverse
pair. First-fit times were 156.68 and 155.89 seconds in the first pair,
and 159.28 and 159.33 seconds in the reverse pair. The gradient accounts
for 127–130 seconds of those fits. All arms held at about 2,823 MiB peak
RSS and returned RF 82 and joint log-likelihood −2757955.8761460334 at
800,000 evaluations. Archive inventories, rooted trees with lengths,
models and ordered traces match. First-fit elapsed differed by less
than one second in either order.

The 253-tip GTR+R4 DTLX crossover in job 135119528 used 32 physical
cores on node-e1ac5. Both arms stopped normally at 4,115,932 evaluations.
Dynamic root dispatch reduced the measured wall time from 571.72
to 555.65 seconds and root-profile wait from 92.29 to 88.42 seconds.
Peak RSS was 1,152 and 1,150 MiB. The fitted tree including branch
lengths, trace, parameters, joint log-likelihood −118486.93821461417
and RF 18 match. This is one paired timing observation.

| Comparison | Job IDs |
| --- | --- |
| Simulation A finite differences, GTR+R4 / LG+R4 | 135119521, 135119523 |
| Simulation A persistent site workers, GTR+R4 / LG+R4 | 135119524, 135119526 |
| 253 tips, dynamic roots / SPR overlap at 32 cores | 135119528, 135119529 |
| Simulation A Linux CPU placement and LG matrix reuse | 135119703, 135119704 |
| Simulation B and Kew branch-on placement controls | 135119705, 135119706, 135119707 |
| 253 tips, dynamic roots / SPR overlap at 64 cores | 135119708, 135119710 |
| Simulation B GTR+R4 / LG+R4 and Kew with branch optimization | 135120083, 135120085, 135120086 |

At 18:13 JST, three comparison jobs had completed and passed the
archive audit. The Linux LG worker reuse, 32-core SPR prefetch, and
two CPU-placement and branch-on jobs were running. Nine additional
jobs, including both 64-core comparisons, were queued.

## Results collected at 19:36 JST

Ten of the 16 Shirokane jobs had finished. All completed pairs returned
identical scores, fitted models, branch-labelled trees, ordered traces
and evaluation counts within the pair. The two 64-core experiments and
four model-fit or CPU-placement jobs were queued.

| Job | Comparison | Baseline → trial wall s | Work at endpoint | RF to truth |
| --- | --- | ---: | ---: | ---: |
| 135119526 | Simulation A LG+R4, persistent workers, 16 cores | 492.93 → 490.36 and 481.43 → 485.84 | 800,000 evaluations | 82 |
| 135119529 | 253-tip LG+R4 DTLX SPR prefetch, 32 cores | 785.23 → 764.24 | Normal stop, 4,317,117 evaluations | 18 |
| 135119703 | Simulation A GTR+R4, compact first-fit placement, 32 cores | 209.08 → 215.56 and 204.52 → 209.38 | 800,000 evaluations | 82 |
| 135119707 | Kew 4471 LG+R4, compact placement and worker reuse, 16 cores | 711.91 → 703.41 | 1,999,999 evaluations | — |
| 135120083 | Simulation B GTR+R4 DTL with branch fitting, two trials and worker reuse, 16 cores | 371.96 → 277.40 | One round, 1,994,125 evaluations | 112 |
| 135120085 | Simulation B LG+R4 DTL with branch fitting, two trials and worker reuse, 16 cores | 445.08 → 349.66 | One round, 1,720,519 evaluations | 112 |
| 135120086 | Kew 4471 LG+R4 sequence-only with branch fitting, two trials and worker reuse, 16 cores | 849.11 → 736.36 | 1,999,999 evaluations | — |

The Simulation B and Kew trial comparisons are single pairs with
private native workspaces. In these three pairs the baseline model fit
uses one worker, and the concurrent fit uses two. The GTR+R4 pair spends
234.41 and 141.22 seconds over two sequence-model fits. The LG+R4
simulation and Kew pairs spend 267.72 and 176.51, and 395.47 and 295.16
seconds, respectively, in one fit. The whole-process results apply to
the listed endpoints.

## GeneRax DTL context

On the 253-tip simulation, the integrated aioi DTLX eight-core runs take
807.97 seconds for GTR+R4 and 1,047.57 seconds for LG+R4. The earlier
GeneRax DTL eight-core normal stops on the same inputs take 34.88–35.45
and 180.23–193.23 seconds, respectively. The elapsed ratios are 22.8–23.2
for DNA and 5.4–5.8 for protein. With 64 cores aioi DTLX takes 503.51 and
651.35 seconds. This latter comparison uses 64 aioi cores and eight
GeneRax cores. Unrooted RF is 18 in all these aioi arms and 30 or 26 in
the DNA or protein GeneRax arms. The programs use different reconciliation
models and native stopping rules.
[aioi scaling](free-rate-core-scaling-20261210.md) · [GeneRax timings and RF](positive-eta-local-spr-20261210.md)

For the 502-tip Triphyophyllum protein orthogroup, aioi DTLX takes
1,125.14 seconds on eight cores and 1,061.25 seconds on 16. Earlier
eight-core GeneRax DTL runs on the same family and sequence model report
916.09 and 1,041.73 seconds under their documented conditions.
[aioi DTLX](free-rate-core-scaling-20261210.md) · [Reference GeneRax arm](free-rate-empirical-search-20261202.md) · [Paired GeneRax study](medium-protein-spr-workers-20261202.md)

The historical 10,000-tip six-method array uses aioi 0.1.47-dev and
GeneRax 2.1.3. At the December 10 snapshot, five verified aioi DTLX
archives recorded the 159,000-second outer ceiling with no endpoint.
GeneRax DTL stopped normally on simulation C DNA in 7.26 hours, C
protein in 34.37 hours and B protein in 43.59 hours. The newer aioi
trials with fixed work or shorter time ceilings establish speed at those
endpoints. A matched pair of normal stops for the current aioi DTLX
build at this size remains outstanding.

The source archives, experimental patches, benchmark commands and
receipts are under `/opt/benchmark/user/local-benchmarks/aioi-fit-batches.xdGyEh9N`
and the placement and native directories identified there.

For reproduction, set `AIOI_FIT_TRIALS=2` or `4` to request parallel
finite differences on an eligible first FreeRate fit, and
`AIOI_FIT_REUSE=1` to reuse the pruning worker team. The experimental
Linux controls are `AIOI_FIT_COMPACT=1` and `AIOI_FIT_MATRIX_REUSE=1`.
The DTLX controls use `AIOI_DYNAMIC_ROOTS=1` and `AIOI_PREFETCH_SPR=1`
in independent runs. Collect individual phase timings with
`--profile-timing`.

The macOS Release/reference suite passed 111 of 111 tests. The current
binary passed 560 fresh standing fits, with 1,120 independent RF checks.
ThreadSanitizer passed the focused optimizer, ordered root and SPR tests
and a 17-evaluation, 10,000-tip native GTR+R4 fit with concurrent trials
and persistent workers enabled.
[Five-method results](../five_method_comparison.md)
