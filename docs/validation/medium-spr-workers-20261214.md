# Worker reuse for medium SPR midpoint scoring

## Target and implementation

In the [prior ordinary-stop comparisons](subtree-spr-20261214.md),
the 524-tip LG+R4 candidate spent 2,217 of 3,864 elapsed seconds in
SPR midpoint scoring. The cut scorer previously launched a new set
of threads for each block of 16 protein or 64 DNA patterns. A batch
of cuts now keeps a single team through all blocks. The team first
prepares independent ranges of sites and then scores cuts. A short
tail can use fewer workers for preparation. Each cut still accumulates
site contributions in the same order.

This applies to FreeRate midpoint scoring on 250–999 tips with more
than one pattern block and multiple cut workers. Explicit memory and
CPU budgets retain the previous path. The unit test includes two full
blocks and a five-pattern tail for both alphabets, with and without a
radius limit. It checks the parallel scores bit for bit against serial
scoring and compares them to an independent full traversal.

## Protocol

[Paired records](medium-spr-workers-20261214.json) include commands,
input digests, binary hashes, individual measurements and checks on
trees and traces. Control `089867ec` and the candidate used Aioi
0.1.57-dev on empirical Triphyophyllum OGs, eight requested threads,
ML DTLX, seed 0, automatic η, all roots, screened initialization and
adaptive radius-four SPR staging. Protein used SPR batching. No input
had a known true tree. RF to start describes movement. Within each
verified comparison, the likelihood components, labelled tree,
fitted diagnostics and ordered trace matched exactly. Independent
unrooted RF between outputs was zero.

Short trials ran twice per arm, reversing the order. Each arrow gives
the control and then the candidate. Wall time, inclusive midpoint
time, process CPU time and other busy cores are means. Peak RSS is
the largest per-process value per arm. All trials had a 100,000-round
safety ceiling. Fixed evaluation limits produce partial searches.
The [one-worker five-method suite](../five_method_comparison.md)
separately checks the installed binaries.

## Shirokane

Build 135674530 used GCC 13.2 Release, double CPU BEAGLE and the
`1f14109e` source archive with the recorded patches. Each comparison
ran in one allocation of eight pinned physical cores. Capped runs used
control, candidate, candidate, control. The candidate ran first in
both ordinary-stop pairs. Competing CPU activity
varied, so small or inconsistent differences are inconclusive.

### Matched evaluation limits

10/10 cases finished both orders with 120,000 evaluations and a
1,200 s wall ceiling per arm.

| Job | Tips | Model | Wall s | Saved | Midpoint s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135674531.1 | 502 | GTR+R4 | 26.16 → 24.37 | 6.8% | 4.79 → 2.84 | 49.1 → 50.1 | 398.2 → 396.5 | 1.2 → 2.1 | 20 |
| 135674531.2 | 502 | LG+R4 | 47.00 → 41.47 | 11.8% | 15.82 → 9.53 | 100.2 → 103.1 | 631.1 → 630.3 | 1.7 → 2.2 | 192 |
| 135674531.3 | 524 | GTR+R4 | 36.13 → 33.61 | 7.0% | 4.84 → 2.53 | 64.4 → 64.9 | 581.8 → 582.2 | 1.7 → 2.7 | 14 |
| 135674531.4 | 524 | LG+R4 | 71.71 → 60.13 | 16.1% | 32.70 → 19.65 | 141.8 → 148.0 | 901.3 → 900.4 | 1.6 → 2.8 | 166 |
| 135674531.5 | 600 | GTR+R4 | 37.98 → 36.63 | 3.6% | 4.57 → 2.74 | 73.0 → 74.3 | 386.4 → 386.8 | 3.2 → 4.0 | 10 |
| 135674531.6 | 600 | LG+R4 | 154.78 → 139.63 | 9.8% | 22.21 → 12.64 | 399.3 → 407.6 | 802.4 → 801.0 | 3.1 → 2.5 | 146 |
| 135674533.11 | 400 | GTR+R4 | 27.80 → 26.17 | 5.8% | 3.26 → 1.91 | 66.2 → 67.1 | 951.2 → 952.5 | 2.3 → 2.0 | 22 |
| 135674533.12 | 400 | LG+R4 | 67.36 → 62.88 | 6.6% | 15.39 → 12.00 | 128.0 → 136.0 | 1,574.4 → 1,574.4 | 2.3 → 1.8 | 194 |
| 135674534.17 | 493 | GTR+R4 | 35.69 → 36.12 | -1.2% | 1.82 → 1.08 | 89.0 → 89.8 | 1,391.8 → 1,391.1 | 1.9 → 2.9 | 16 |
| 135674534.18 | 493 | LG+R4 | 95.02 → 90.82 | 4.4% | 18.04 → 13.77 | 189.3 → 191.9 | 2,180.3 → 2,180.5 | 1.5 → 1.9 | 230 |

4/4 longer comparisons finished both orders with 562,001 DNA or
479,001 protein evaluations and a 2,400 s wall ceiling per arm.

| Job | Tips | Model | Wall s | Saved | Midpoint s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135674536.1 | 502 | GTR+R4 | 98.00 → 90.10 | 8.1% | 15.22 → 11.49 | 156.9 → 157.8 | 428.3 → 426.3 | 1.4 → 2.1 | 52 |
| 135674536.2 | 502 | LG+R4 | 189.10 → 156.87 | 17.0% | 59.68 → 44.88 | 380.4 → 382.0 | 666.6 → 666.8 | 2.2 → 1.4 | 410 |
| 135674536.3 | 524 | GTR+R4 | 153.12 → 149.00 | 2.7% | 29.63 → 23.84 | 226.0 → 238.0 | 622.0 → 621.6 | 3.0 → 3.2 | 66 |
| 135674536.4 | 524 | LG+R4 | 146.36 → 131.95 | 9.8% | 45.66 → 30.58 | 339.6 → 346.4 | 931.3 → 933.7 | 2.6 → 2.7 | 430 |

Mean wall time fell in nine of ten short comparisons. On 493-tip DNA,
midpoint scoring took 0.74 s less but the whole search took 0.43 s
longer under higher competing load. All four longer comparisons
had lower mean wall time. None of these 14 pairs reached normal
stopping. No command failed or reached a wall ceiling.

### Ordinary stops

2/2 ordinary-stop pairs finished both arms. Limits were 21,600 s
and 10¹² evaluations per arm. Unfinished pairs do not enter ratios.

| Job | Tips | Model | Wall s | Saved | Midpoint s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135674537.2 | 502 | LG+R4 | 1,084.25 → 1,032.61 | 4.8% | 524.23 → 483.55 | 3,373.0 → 3,497.7 | 794.7 → 795.7 | 2.5 → 2.3 | 544 |
| 135674537.4 | 524 | LG+R4 | 3,862.08 → 3,255.56 | 15.7% | 2,067.31 → 1,646.12 | 11,950.4 → 12,326.7 | 1,163.0 → 1,164.8 | 3.1 → 2.0 | 920 |

Both pairs stopped after two small unrestricted SPR rounds. Each
pair reproduced the same branch-labelled tree and ordered trace as
the corresponding 0.1.57-dev release with the same input hashes.
The two 502-tip fits used 10,829,318 evaluations each and both
returned −80258.446481496 joint log likelihood. At 524 tips, both
used 36,838,657 evaluations and returned −119824.725445630.
RF within each pair was zero.

At 502 tips midpoint scoring accounted for 40.68 s of the 51.64 s
reduction. At 524 tips it accounted for 421.19 s of 606.52 s.
Total CPU time increased by 3.7% and 3.1% respectively. Competing
activity fell in both pairs, especially at 524 tips. A single pair
per input cannot separate all of the observed gain from that change.

## Apple M2 Max

All six cases finished both orders at 120,000 evaluations below
950 s per run. DNA began with the control and protein with the
candidate. The Mac did not pin threads or measure competing load.
Peak process RSS from `/usr/bin/time -l` varied between repeats.
At 502 tips on DNA the observed maximum rose from 478 to 613 MiB.
The wall time improvements do not imply lower memory use.

| Tips | Model | Wall s | Saved | Midpoint s | CPU s | Peak MiB | RF to start |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 400 | GTR+R4 | 13.91 → 13.11 | 5.8% | 2.07 → 1.29 | 39.42 → 39.48 | 1055.44 → 1210.30 | 22 |
| 400 | LG+R4 | 35.18 → 31.61 | 10.2% | 10.09 → 6.41 | 88.20 → 90.10 | 2204.61 → 2263.78 | 194 |
| 493 | GTR+R4 | 18.89 → 18.08 | 4.3% | 1.33 → 0.76 | 56.72 → 56.65 | 1910.17 → 1506.61 | 16 |
| 493 | LG+R4 | 54.71 → 49.77 | 9.0% | 12.61 → 8.19 | 134.19 → 136.92 | 2758.28 → 2834.58 | 230 |
| 502 | GTR+R4 | 14.14 → 12.94 | 8.5% | 3.02 → 1.87 | 24.16 → 24.59 | 478.31 → 612.98 | 20 |
| 502 | LG+R4 | 47.93 → 43.32 | 9.6% | 12.77 → 8.35 | 74.91 → 78.07 | 960.92 → 959.72 | 192 |
