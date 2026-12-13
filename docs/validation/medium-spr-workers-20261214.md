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
checks the installed Mac build. The supplementary Linux check was pending.

## Shirokane

Build 135674530 used GCC 13.2 Release, double CPU BEAGLE and the
`1f14109e` source archive with the recorded patches. Each comparison
ran in one allocation of eight pinned physical cores. Short runs
used control, candidate, candidate, control. Competing CPU activity
varied, so small or inconsistent differences are inconclusive.

### Matched evaluation limits

At 502 tips both orders were faster for each model, with slightly
more total process CPU time and higher competing activity. Midpoint
scoring fell by about 40% in both cases. No run of the new path had
failed or exceeded the wall ceiling at this check. Ordinary-stop
effects remain open.

2/10 cases finished both orders with 120,000 evaluations and a
1,200 s wall ceiling per arm.

| Job | Tips | Model | Wall s | Saved | Midpoint s | CPU s | Peak MiB | Other busy cores | RF to start |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 135674531.1 | 502 | GTR+R4 | 26.16 → 24.37 | 6.8% | 4.79 → 2.84 | 49.1 → 50.1 | 398.2 → 396.5 | 1.2 → 2.1 | 20 |
| 135674531.2 | 502 | LG+R4 | 47.00 → 41.47 | 11.8% | 15.82 → 9.53 | 100.2 → 103.1 | 631.1 → 630.3 | 1.7 → 2.2 | 192 |

0/4 longer comparisons finished both orders with 562,001 DNA or
479,001 protein evaluations and a 2,400 s wall ceiling per arm.

### Ordinary stops

0/2 ordinary-stop pairs finished both arms. Limits were 21,600 s
and 10¹² evaluations per arm. Unfinished pairs do not enter ratios.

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
