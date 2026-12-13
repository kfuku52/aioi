# Branch verification with cached subtree scales

The Linux x86-64 candidate extends the existing eight site workers to
protein FreeRate branch checks with cached subtree scales. The eligible
path has 500–999 tips, four rate classes, at least 256 patterns, at least
two million tip-pattern-state entries and at least five partial updates.
It requires the ordered GCC 13 Release configuration and synchronous
CPU-AVX20-Double BEAGLE. Explicit CPU and memory budgets, pattern
blocks, other thread counts and other kernels retain their previous
behavior. Workers split only the independent partial updates. Scale
accumulation and the final reduction retain their order.

## Validation on Shirokane

The [measurements](subtree-protein-20261213.json) include the commands,
input and executable digests, fitted scores, tree and trace digests and
individual observations. These are empirical Triphyophyllum OGs. For
each comparison the programs shared one allocation of eight pinned
physical cores and used Aioi 0.1.57-dev, double CPU BEAGLE, ML DTLX,
seed 0, all roots, automatic η, screened initialization and adaptive
radius-four SPR staging. Only protein used SPR batching. The common
archive is `1f14109e`. Each series records its own prerequisite and
candidate patch digests where applicable.

All paired comparisons below matched on likelihood components, fitted
state, parameter diagnostics, labelled Newick and ordered trace.
Independent unrooted RF between matched outputs was zero. RF to the
starting tree measures movement on real data. In the tables each arrow
goes from control to candidate. Wall and process CPU times, inclusive
branch optimization time and competing core estimates are arithmetic
means. Peak RSS is the largest GNU time value per arm. Short trials
ran in both orders, control then candidate then candidate then control.
All short trials are partial searches, with a 100,000-round safety
limit. Differences in competing activity limit attribution.

## Previous integration

Build 135531249 compared `aed760e0` and `f449cb68`, including the
portable build guards. It passed 78/78 native CTests in 51.33 s.
All four short cases reached 45,000 evaluations below 300 s per run.

| Job | Tips | Model | Wall s | Saved | Branch s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135531253.15 | 434 | GTR+R4 | 42.70 → 30.38 | 28.8% | 9.76 → 7.15 | 81.7 → 88.1 | 1,950.9 → 1,951.1 | 1.7 → 0.7 | 6 |
| 135531253.16 | 434 | LG+R4 | 83.45 → 55.27 | 33.8% | 18.98 → 12.16 | 126.0 → 141.6 | 3,013.1 → 3,013.6 | 2.2 → 1.9 | 8 |
| 135531255.19 | 457 | GTR+R4 | 63.19 → 52.47 | 17.0% | 14.03 → 11.69 | 118.0 → 141.7 | 2,373.7 → 2,373.9 | 1.6 → 1.7 | 4 |
| 135531255.20 | 457 | LG+R4 | 87.34 → 61.26 | 29.9% | 25.58 → 20.52 | 134.7 → 149.3 | 3,655.3 → 3,652.9 | 4.1 → 4.0 | 80 |

The 493-tip OG0000043 protein case ran once per binary, candidate
first, to two small unrestricted SPR rounds. Both used 15,644,109
evaluations with joint objective −62241.57886692813, below the limits
of 21,600 s and 10¹² evaluations per run. Competing activity fell by
more than two cores while CPU time rose. The 23.9% elapsed reduction
is a single observation.

The matching DNA pair finished on December 14, control first. Both
used 95,769,735 evaluations with joint objective −102057.761635871.
The candidate took 2.2% longer overall. Sequence evaluation fell
from 8,432 to 7,978 s but reconciliation rose from 3,893 to 4,419 s.
The candidate saw one more competing core on average. These phases
overlap with other work and cannot be added to recover wall time.

| Job | Tips | Model | Wall s | Saved | Branch s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135531257.17 | 493 | GTR+R4 | 11,733.04 → 11,986.62 | -2.2% | 2,812.70 → 2,722.77 | 21,228.6 → 24,694.0 | 1,517.9 → 1,521.4 | 2.7 → 3.7 | 824 |
| 135531257.18 | 493 | LG+R4 | 4,312.97 → 3,283.80 | 23.9% | 655.59 → 386.28 | 7,098.6 → 7,305.1 | 2,302.3 → 2,303.2 | 4.3 → 2.0 | 740 |

## Screening the larger trees

Build 135447928 switched on branch workers alone for the following
six inputs. All trials reached 120,000 evaluations below 1,200 s per
run. Wall time fell in both orders on all three proteins, with more
CPU time. The gain was small at 600 tips. DNA slowed on OG0000042, so
its existing behavior is unchanged.

| Job | Tips | Model | Wall s | Saved | Branch s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135531238.1 | 502 | GTR+R4 | 35.95 → 38.34 | -6.7% | 11.60 → 9.81 | 60.8 → 65.0 | 400.9 → 401.1 | 0.8 → 1.5 | 20 |
| 135531238.2 | 502 | LG+R4 | 60.62 → 50.41 | 16.8% | 26.70 → 16.05 | 87.7 → 95.3 | 630.3 → 631.0 | 2.2 → 1.8 | 192 |
| 135531238.3 | 524 | GTR+R4 | 34.27 → 30.08 | 12.3% | 16.34 → 12.15 | 60.8 → 63.1 | 580.6 → 581.4 | 2.9 → 2.2 | 14 |
| 135531238.4 | 524 | LG+R4 | 84.29 → 68.09 | 19.2% | 38.71 → 22.61 | 123.8 → 132.7 | 901.4 → 900.2 | 2.2 → 1.7 | 166 |
| 135531238.5 | 600 | GTR+R4 | 57.47 → 47.77 | 16.9% | 9.96 → 9.51 | 66.8 → 60.9 | 391.1 → 391.2 | 3.4 → 3.1 | 10 |
| 135531238.6 | 600 | LG+R4 | 268.56 → 263.21 | 2.0% | 26.05 → 18.59 | 286.4 → 296.4 | 807.4 → 805.8 | 3.2 → 2.9 | 146 |

Two further pilots added parallel SPR pruning to the branch workers.
This is a separate experiment. CPU time rose sharply and competing
activity fell. The change remains outside the implementation.

| Job | Tips | Model | Wall s | Saved | Branch s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135531241.5 | 600 | GTR+R4 | 47.90 → 42.93 | 10.4% | 8.56 → 8.69 | 65.9 → 96.2 | 391.2 → 393.2 | 1.6 → 1.1 | 10 |
| 135531241.6 | 600 | LG+R4 | 225.47 → 137.25 | 39.1% | 16.67 → 17.89 | 262.0 → 375.3 | 802.0 → 801.8 | 4.5 → 2.2 | 146 |

## Protein-only implementation

Build 135579321 compared the actual change against `f449cb68` with
the same 120,000-evaluation and 1,200 s ceilings. All three short
cases finished at the evaluation limit. At 600 tips, branch time
fell by 6.8 s but wall time fell by only 1.7% over two repeats.

| Job | Tips | Model | Wall s | Saved | Branch s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135579322.2 | 502 | LG+R4 | 63.53 → 50.97 | 19.8% | 26.73 → 16.42 | 89.1 → 94.8 | 632.0 → 628.1 | 2.6 → 2.9 | 192 |
| 135579322.4 | 524 | LG+R4 | 92.91 → 84.36 | 9.2% | 38.93 → 26.59 | 130.9 → 141.1 | 900.9 → 901.3 | 4.0 → 3.7 | 166 |
| 135579322.6 | 600 | LG+R4 | 286.15 → 281.36 | 1.7% | 27.94 → 21.14 | 301.6 → 310.9 | 805.6 → 805.8 | 2.8 → 2.9 | 146 |

### Ordinary stops checked on December 14

All three paired trials of `7a34f08e` against `f449cb68` finished,
each with the candidate first. Each stopped after two small
unrestricted SPR rounds below 21,600 s, 10¹² evaluations and 100,000
rounds per arm. No trials failed or reached a time limit.

| Job | Tips | Model | Wall s | Saved | Branch s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135579324.2 | 502 | LG+R4 | 1,207.58 → 1,117.58 | 7.5% | 285.54 → 193.97 | 2,944.5 → 3,006.7 | 798.6 → 797.6 | 2.5 → 2.6 | 544 |
| 135579324.4 | 524 | LG+R4 | 6,181.59 → 5,919.01 | 4.2% | 1,579.79 → 1,092.15 | 16,484.0 → 17,789.6 | 1,164.8 → 1,164.8 | 2.2 → 1.9 | 920 |
| 135579324.6 | 600 | LG+R4 | 13,907.32 → 13,437.50 | 3.4% | 152.25 → 138.33 | 16,748.1 → 16,446.1 | 1,045.8 → 1,045.2 | 4.2 → 3.6 | 972 |

OG0000042 used 10,829,318 evaluations with joint objective
−80258.4464814963. OG0000038 used 36,838,657 with −119824.72544563004.
Both pairs matched on scores, labelled tree, fitted diagnostics and
ordered trace with RF zero. Branch optimization time fell by 32.1%
and 30.9% respectively. CPU time increased by 2.1% and 7.9%.
Competing activity was slightly higher for the 502-tip candidate
and lower for the 524-tip candidate. Each had one ordinary-stop pair.

OG0000035 finished with 13,988,397 evaluations, joint objective
−14711.692317043338 and identical labelled tree, scores, fitted
diagnostics and trace. Its paired RF was zero. The candidate used
3.4% less elapsed time and 1.8% less CPU time under lighter load.
The separate [SPR follow-up](subtree-spr-20261214.md) uses this
candidate as its control in a new allocation.

### Regression test

The 500-tip regression uses uneven site ranges, a zero rate and
repeated worker changes. It checks the serial and parallel score bits,
search trace, branch updates, evaluation count and final tree. The
[one-worker comparison](../five_method_comparison.md) is an additional
regression check. It does not measure eight-worker performance.
