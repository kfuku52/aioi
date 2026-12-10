# Concurrent category groups for large FreeRate fits

The shared native GTR+R4 and LG+R4 pattern-class fitter now uses four
persistent category workers when it has at least 8,192 tips and would
otherwise use one worker with 8–15 requested. The first fit can evaluate
two finite-difference points in parallel. Each trial owns its partials,
transition caches and substitution state. The optimizer consumes points
and folds the site likelihoods in the existing order. Explicit CPU
budgets retain the previous scheduling. Explicit memory limits already
disable the pattern-class workspace.

The Shirokane runs use GNU 13.2 Release and eight pinned physical EPYC
9654 cores. Within each pair both arms use the same pinned cores and
BEAGLE library. The actual automatic candidate was compiled in job
135191878 from source `00caa51d` plus the recorded patch. No experimental
environment switches were set. The pairing uses the signed 1,000-species
Simulation B data, including an independently simulated 1,536-column
DNA alignment, and Kew 4.0 protein locus 4471 with 472 sites.

| Workload | Job | Evaluations | Whole wall s | Model fitting wall s | Process CPU s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| B GTR+R4/DTL, one topology round | 135196397 | 1,994,125 | 359.47 → 292.31 | 115.70 → 63.22 | 656.91 → 698.43 | 1932.07 → 1892.70 | 112 to truth |
| B LG+R4/DTL, one topology round | 135196398 | 1,720,519 | 485.89 → 430.88 | 170.01 → 76.86 | 824.02 → 840.84 | 2538.34 → 2547.20 | 112 to truth |
| B long GTR+R4/DTL | 135191973 | 1,100,000 | 383.58 → 314.08 | 158.39 → 84.52 | 685.58 → 731.19 | 2886.21 → 2827.24 | 120 to truth |
| B long LG+R4/DTL | 135194227 | 1,100,000 | 896.62 → 549.77 | 560.32 → 204.54 | 1752.33 → 1704.69 | 5691.43 → 5597.05 | 118 to truth |
| Kew LG+R4 sequence only | 135191977 | 1,100,000 | 633.19 → 383.25 | 259.92 → 85.24 | 1041.58 → 1012.37 | 2447.16 → 2386.49 | 0 to start |

Both DNA arms returned identical fitted coefficients, joint
log-likelihood −6,196,280.068449685, branch-labelled tree, full trace and
RF. Calculated other-core activity was equivalent to 3.68 → 3.20 pinned
cores. The new fit used eight workers in place of four. This is a
fixed-work latency result and the process used more total CPU.

The branch-inclusive first-round jobs reproduced the complete scientific
endpoints, with joint log-likelihoods −2,818,408.0020239474 and
−1,307,804.776714849. Other pinned-core activity was 2.72 → 2.41 cores
for DNA and 4.48 → 4.43 for protein. The long LG alignment has 768
distinct amino-acid patterns. Both long LG arms returned joint
log-likelihood −4,232,970.250000906 with identical tree, parameters and
trace. Other activity was 2.66 → 1.45 pinned cores in that pair.

The Kew pair ran in the opposite order. Both arms returned sequence
log-likelihood −580,815.3190695668 and the same fitted model, tree with
branch lengths, ordered trace and RF. Other pinned-core activity was
equivalent to 3.78 → 2.54 cores across the processes. The Kew wall
reduction includes a difference in competing activity. Both pairs
returned verified partial endpoints at the specified evaluation ceiling.

The explicit 1,000-second CPU-limit control (135193255) reached its
562,001-evaluation ceiling in both arms and retained one model-fit
worker. The complete scientific outputs and RF 120 matched.
The 8 GiB application-memory control (135204031) used fixed branches
and reached 127 evaluations in both arms. Each used one model-fit
worker and returned joint log-likelihood −2,900,484.5856034867 and
RF 120. Whole wall was 47.64 → 46.95 seconds and peak RSS was
3028.74 → 3029.86 MiB.

## Additional fixed-work experiments

An earlier build selected the same four-category, two-stencil layout
with explicit benchmark switches. Its branch-inclusive first-round
checkpoints and longer empirical sequence fit all reproduced objectives,
trees, branch lengths, model coefficients, trace and work exactly.

| Workload | Job | Evaluations | Whole wall s | Model fitting wall s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| B GTR+R4/DTL | 135189826 | 1,994,125 | 362.92 → 296.17 | 112.56 → 56.95 | 1932.52 → 1892.08 | 112 to truth |
| B LG+R4/DTL | 135189828 | 1,720,519 | 487.78 → 399.62 | 163.74 → 71.75 | 2540.17 → 2547.00 | 112 to truth |
| Kew LG+R4 sequence only | 135189831 | 1,100,000 | 630.77 → 474.48 | 266.75 → 97.67 | 2447.70 → 2384.55 | 0 to start |

Other work on the pinned cores averaged 2.50 → 2.85, 4.41 → 3.96
and 4.50 → 3.91 equivalent cores, respectively. The two Simulation B
runs stop at one topology round. The Kew run stops at the evaluation
ceiling and retains the starting topology. The whole-search benefit
depends on the fraction of time used by model fitting.

## Search results under the same wall ceiling

Both arms of each pair used the actual automatic build comparison
and the same requested search wall ceiling. Branch and topology
optimization were enabled. The total process includes independent
verification after each ceiling.

| Workload | Job | Search ceiling s | Process wall s | Completed evaluations | Joint log-likelihood change | Unrooted RF to truth | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| B GTR+R4/DTL | 135199665 | 340 | 347.21 → 346.93 | 5,216,704 → 5,216,821 | +519.6801 | 90 → 90 | 2040.19 → 2036.14 |
| B LG+R4/DTL | 135199666 | 450 | 465.34 → 465.37 | 1,740,515 → 2,445,832 | +48.1027 | 114 → 104 | 2539.97 → 2561.62 |

The GTR jobs had 1.68 → 1.66 equivalent pinned cores of other activity.
The LG jobs had 3.20 → 3.33. Both results are partial endpoints from
one pair per model. The GTR and LG pairs ran in opposite orders.

## Sharing site classes across model trials

Concurrent trials on a fixed tree now share the immutable pattern-class
layout when they traverse the same site band. Each trial allocates its
own pruning buffers, matrices and mutable model. The separate
eight-worker frontier schedule prepares its own layout before pruning.

| Workload | Job | Evaluations | Whole wall s | Process CPU s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| B long GTR+R4/DTL, EPYC 9654 | 135200420 | 1,100,000 | 253.18 → 251.90 | 719.75 → 708.14 | 2826.48 → 2798.11 | 120 to truth |
| Kew LG+R4 sequence only, Xeon 6966P-C | 135200422 | 1,100,000 | 225.47 → 217.43 | 739.31 → 723.95 | 2380.48 → 2350.82 | 0 to start |

Both pairs retained eight model-fit workers and the same scientific
outputs, including the full trace and fitted lengths. Other pinned-core
activity averaged 2.02 → 2.18 on the simulated DNA pair and 1.22 → 1.13
on Kew. The consistent result in these two pairs is the 28–30 MiB peak
memory reduction. The integrated build passed both focused GNU tests,
111 macOS Release/reference tests and the 560-fit standing audit.

Two further comparisons with the actual integrated executable also
reached their 1,100,000-evaluation limits with exact scientific
endpoints. Both used eight physical EPYC 9654 cores.

| Workload | Job | Whole wall s | Process CPU s | Peak RSS MiB | RF |
| --- | --- | ---: | ---: | ---: | --- |
| Kew LG+R4 sequence only, 472 columns | 135204501 | 351.99 → 318.78 | 887.37 → 896.58 | 2384.54 → 2354.71 | 0 to start |
| B LG+R4/DTL, 768 columns | 135204505 | 490.80 → 464.93 | 1551.97 → 1560.75 | 5614.69 → 5597.82 | 118 to truth |

Other pinned-core activity was 1.95 → 2.23 on Kew and 1.47 → 0.85 on
Simulation B. Peak memory fell by 29.82 and 16.87 MiB, respectively.

## Verification

The Release/reference build passed 111 CTests on macOS. The GNU package
passed the focused sequence-branch and parallel reconciliation tests.
The actual Mac candidate also completed the 336 aioi standing fits. The
collector reused 224 GeneRax records by exact key, audited all output
inventories and recomputed 1,120 RF values. Scientific results matched
for all 560 rows. [Standing five-method comparison](../five_method_comparison.md)

The original native build-tree test job 135199170 loaded Shirokane's
system `libstdc++`, which lacks the GCC 13 C++ symbols. Package job
135200808 set the GCC runtime library path for the build-tree tests and
passed all 78 GNU CTests. Its installed executables and BEAGLE plugins
were checked with the portable loader configuration. Standing job
135202322 matched every scientific endpoint and all 336 fitted native
models, with 1,120 audited output inventories across both arms.

Commands, input and binary hashes, physical CPU masks, load readings,
and sealed output archives are in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
