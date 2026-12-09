# Medium DTLX root profiles and LG+R4 SPR

The two 253-copy simulations have 125 species and share their registered
NJ starting trees with the matched GeneRax arms. The DNA panel contains
768 columns and the protein panel 256. Aioi uses GTR+R4 or LG+R4 and
constant undated DTLX. GeneRax 2.1.3 uses GTR+FO+R4 or LG+R4 and
UndatedDTL. The comparisons use eight distinct physical cores in one NUMA
node, with GCC 13.2 Release Aioi builds. Both programs retain the stopping
rules in the registered protocol. Peak RAM is the sampled process-tree RSS.

## Root and eta profiles

Each lane advances the same root cursor in the same order and publishes
through a two-slot buffer. The consumer processes roots in the existing
order. Lookahead reserves the maximum number of evaluations for every
admitted root. At short evaluation tails, the ordinary scorer continues
at the same root as in the original batching policy. Publication checks
the wall deadline, and cancellation joins outstanding lanes.

Two reversed pairs on Xeon 6966P-C share eight physical cores per pair and
consume 6,400 evaluations with fixed fitted parameters. The returned
tree, score, eta, evaluation counts and trace agree byte for byte.

| Model | Scored roots | Wall s, base to pipeline | Process peak RSS MiB, base to pipeline | RF to truth |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 380 | 7.86 → 6.51 | 303.75 → 273.00 | 58 |
| LG+R4 | 420 | 9.71 → 7.78 | 335.25 → 296.25 | 92 |

The root-profile replay was job 135073713. Its four paired timings are
in `/opt/benchmark/user/local-benchmarks/aioi-root-pipeline.6v8QZ9SI/results/readout-with-rf.json`.
The Mac wait probe measured the gap from each lane's completion to its
next scoring start. The sum across lanes fell 28–29% in two reverse-order
comparisons and includes scheduler delays. The threaded search and capped
tail passed ThreadSanitizer and reproduced the serial search in the
181- and 421-evaluation regression cases.

## Medium LG+R4 SPR

The 250–499-copy gate extends the existing ordered SPR sequence batch
to LG+R4 with eta zero, the full pattern block, at least four threads, and
at least 2,048 applicable placements. The grouped SPR option also enables
the existing DTL graft scorer. The ordinary scorer checks acceptance
contenders before retaining them and rechecks the shortlist cutoffs
before branch refinement. The margin is `1e-6`. On the signed input,
the maximum absolute differences in the first 20,000 unrestricted
placements were `1.75e-10` for sequence and `6.82e-13` for reconciliation.

The Shirokane fixed-work regression in job 135073579 uses the registered
253-tip LG+R4 input with grouped SPR and a 550,000-evaluation cap. Exact
comparison covers scores, model, rooted lengths, trace, all evaluation
counters and final verification. The endpoint objective is
−77886.16202363414 and its unrooted RF to truth is 38. A separate
experiment increased the batch width from four to eight lanes and used
128 cuts. Its two same-core trials changed 108.86 → 107.21 and
106.40 → 107.11 seconds, with exact outputs.

| EPYC 9654 host and order | Base wall s | Sequence-only wall s | Both wall s | Base / both peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| node-2fdb1, base first | 392.53 | 154.79 | 106.90 | 581.55 / 631.67 |
| node-09ae2, both first | 397.78 | 158.58 | 110.53 | 581.32 / 624.21 |

The first unrestricted eta-zero round charged 263,774 evaluations in
all six runs. Its wall time was 234.61–237.65 seconds in the base,
47.05–50.08 seconds with sequence batching, and 9.97–10.61 seconds with
both batches. The per-run receipts and sealed output archives are under
`/opt/benchmark/user/local-benchmarks/aioi-medium-lg-spr.kKmByetr/fixed-collected`.

## Normal stopping on eight EPYC 9654 cores

Each pair uses the same core allocation and all algorithms finish with
their usual stop. The paired DNA job uses the two opposite aioi orders.
Both pairs reproduce the full native trace, rooted tree including branch
lengths, fitted parameters, the joint score −118486.93821461417, and all
4,115,932 charged evaluations. Aioi and GeneRax use different native models.
RF values are independently computed on the unrooted endpoints.

| 253 tips | Job task | Base wall s | Integrated wall s | GeneRax DTL wall s | RF to truth, aioi / GeneRax | Base / integrated peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135073692.1 | 972.08 | 881.66 | 34.91 | 18 / 30 | 602.58 / 501.18 |
| GTR+R4 | 135073692.2 | 996.05 | 927.66 | 36.60 | 18 / 30 | 595.43 / 501.58 |
| LG+R4 | 135073692.3 | 3,260.58 | 1,210.09 | 181.18 | 18 / 26 | 681.88 / 611.23 |
| LG+R4 | 135073692.4 | 3,386.38 | 1,253.76 | 187.71 | 18 / 26 | 684.93 / 611.09 |

The pipeline removes 68.39–90.41 seconds from the DNA runs and reduces peak
RSS by 93.85–101.39 MiB. The stage starting with positive eta changes from
694.88 to 616.65 seconds on node-09ae2 and from 709.34 to 649.18 seconds on node-b4530.

Both LG+R4 pairs reproduce the full native trace, branch lengths,
fitted model, objective −77830.2756472904 and 4,317,117 evaluations.
The isolated LG comparison (task 5) finished in 1,682.95 seconds
with only sequence batching and 1,332.45 seconds with both
sequence and graft batches. Peak RSS was 703.80 and 708.33
MiB. Both arms returned the exact reference endpoint and trace.

The normally stopped controls reproduce the original score, rooted
tree, parameters, counters and trace. The 247-copy simulation is below
the two new size gates. The 502-copy protein family is above the new
SPR size band and has 24 species, below the root-worker species band.

| Control | Job task | Base wall s | Integrated wall s | Native joint log-likelihood | Fitted eta | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 247 tips, GTR+R4 ILS simulation | 135073692.6 | 1,876.16 | 1,871.43 | -80068.17492782176 | 0.03558846 | 38 |
| 502 tips, LG+R4 Triphyophyllum OG0000042 | 135073692.7 | 1,201.70 | 1,191.44 | -80195.31515666666 | 0.12801656 | — |

Additional task 135073692.8 covers a 256-site, 562-copy LG+R4 ILS
simulation with a 7,080-second search ceiling in each arm. Its
comparison is in progress.

GCC Release binaries and all normal-run records are sealed. The
integrated Linux executable SHA-256 is
`80fa77bf002d1e7604b3d5b09271b9a62dfc23191539ee1f76a22337151c1e66`.
Receipts and archived files are collected under
`/opt/benchmark/user/local-benchmarks/aioi-next-253.1LdUbey0`.

## Fixed-root and fixed-topology refit experiment

The main-stage endpoint replay set the total allowance to 3.4 million
evaluations. This reproduced both preceding search stages, with the same
objectives, stage work counts and normal stop reasons. The optional second
start was skipped by the existing remaining-evaluations gate. The
registered previous uncapped comparisons provide the independent
positive-eta reference endpoints. Both reference endpoints ultimately
have eta zero. Their fitted reconciliation components differ from those at
the corresponding main-stage endpoints by roughly 3e-8 for DNA and by
+7.51432 for LG.

A scratch binary reuses the ordinary branch and substitution optimizers
with no topology moves. A separate fixed-parameter DTLX evaluation
verified each joint score using the exact rates at the main endpoint.
The refit kept the rooted clades and its RF to truth. Branch-only fits
stopped normally. Branch and substitution fits returned independently
verified partial endpoints at the stated evaluation ceilings. The
120,000-trial pilot was chosen after examining the longer DNA fit.

| Model | Main endpoint / full search RF | Branch-only gain | + model gain at 120,000 / wall s | + model gain at 500,000 / wall s | Independent positive-start gain |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 18 / 18 | 0.0000014 | 0.39670 / 40.04 | 0.58113 / 153.23 | 0.35146 |
| LG+R4 | 30 / 18 | 0.0000195 | 2.16195 / 58.64 | 4.33516 / 226.51 | 23.29514 |

The DNA endpoint's rooted clades also agree with the full search. For
LG the independent start improves both the joint score and the unrooted
topology. The study leaves the regular inference policy in use.
The first refit submission supplied a seed option to fixed-parameter
inference and exited at validation. The second treated a verified
evaluation-capped refit as a failed arm. The corrected runner retained
the verified partial outputs and recorded the stop reasons. Jobs
135073551 and 135075652 produced the replay and corrected diagnostic
receipts.

## Standing five-method regression and tests

The integrated macOS Release build passed 101/101 CTests and the updated
inside-reuse regression. The 112-input, 20-family JC DNA panel ran all
560 fits freshly with one worker and a 60-second per-fit wall ceiling.
All five methods reproduced their previous scores, eta, tree hashes,
RF and quartets. The audit verified 13,440 files. The tested executable
SHA-256 is
`75fce5b59a407155a2d1920b00289cf9da790cc80375736bcb5db03e88d66597`.
[Standing comparison](../five_method_comparison.md)
