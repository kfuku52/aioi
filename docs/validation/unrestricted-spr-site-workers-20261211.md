# Parallel site preparation and cut scoring in unrestricted SPR

With at least 4,096 tips and the default memory policy, unrestricted
SPR can use more than four workers to score independent prune cuts.
The worker limit uses the size of the outside rows, changed paths and
node pointers. Additional workers are admitted within a 4 GiB scratch
allowance, up to the requested thread count and 64 workers. The same
team prepares independent site ranges when a block is large enough.
The scoring order within each candidate remains the original site
order. An explicit memory plan uses the existing worker limits.

## Isolated placement scores on Shirokane

Simulation B has 10,000 copies, with 768 nucleotide or 256 amino-acid
columns. Each assay used the same tree, FreeRate model and ordered
sequence of 200,000 unrestricted SPR placements. Results matched all
raw double-precision scores. Wall times are means of two repeats
and RSS is the maximum of the two. The last column compares two
allocation widths. The placement ceiling admitted ten workers on
the 16-core allocation.

| Job | Model | Default, 4 workers s / MiB | 8 workers s / MiB | 10 workers s / MiB |
| ---: | --- | ---: | ---: | ---: |
| 135265349 | GTR+R4 | 12.27 / 361.31 | 8.49 / 449.44 | 6.07 / 492.31 |
| 135265350 | LG+R4 | 55.38 / 943.81 | 47.17 / 1144.44 | 31.65 / 1244.69 |

The preparation-only and width-only assays on the same cores took
10.15 and 12.20 seconds for GTR+R4, and 48.40 and 46.94 seconds
for LG+R4. Scoring workers allocate their scratch as the active
batch grows. These measurements isolate sequence scoring, and the
different allocations show placement throughput at the same work.

## Isolated placement scores on Mac

The Apple M2 Max with eight performance and four efficiency cores
ran the same scoring comparison on three 10,000-tip cases. The
simulated alignments have 768 nucleotide or 256 amino-acid columns.
The empirical Kew 4.0 locus 4471 alignment has 472 amino-acid columns.
Each case reproduced all scores for every worker setting. Wall times
are means of two runs for four and eight workers, with one run for
12 workers. RSS is the maximum for each setting.

| Input | Placements | 4 workers s / MiB | 8 workers s / MiB | 12 workers s / MiB |
| --- | ---: | ---: | ---: | ---: |
| Simulated GTR+R4 | 600,000 | 8.77 / 388.83 | 6.00 / 472.75 | 5.56 / 558.89 |
| Simulated LG+R4 | 400,000 | 17.33 / 951.78 | 13.88 / 1152.36 | 12.60 / 1352.67 |
| Empirical Kew LG+R4 | 300,000 | 24.75 / 995.27 | 19.09 / 1197.53 | 17.52 / 1400.00 |

The isolated driver uses the same native SPR sequence workspace as
inference. It writes one binary64 score per placement so the ordered
score array can be checked byte for byte between runs. The input
inventory and per-arm commands are in the Shirokane job receipts.

## Matched CLI comparison

Two runs per build on the Mac used Simulation B GTR+R4, eight
requested threads, sequence likelihood alone, model fitting and
no branch optimization. Unrestricted SPR had a two-million-evaluation
ceiling. The program stopped at that ceiling with the same fitted
model, tree, trace, sequence log-likelihood −2843323.148550896 and
unrooted RF 118 to the latent tree in all four runs.

| Stage or resource | Baseline | Candidate |
| --- | ---: | ---: |
| Mean process wall, s | 118.51 | 111.56 |
| Mean SPR midpoint scoring, s | 22.58 | 16.54 |
| Mean process CPU, s | 317.04 | 333.27 |
| Maximum process RSS, MiB | 8457.02 | 8538.73 |

Two additional Mac pairs used the same sequence-only settings and
two-million-evaluation ceiling with LG+R4. Within each pair, the
fitted model, score, tree and ordered trace matched. Simulation B
kept RF 118 to truth and the paired Kew trees had RF zero.

| Input | Process wall s | SPR midpoint scoring s | Process CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: |
| Simulation B LG+R4 | 578.63 → 550.25 | 62.76 → 45.22 | 715.86 → 730.11 | 4851.17 → 5051.33 |
| Kew LG+R4 | 568.58 → 541.24 | 115.29 → 82.73 | 820.14 → 871.21 | 7741.17 → 7946.59 |

The exact build passed 78 native CTests on Shirokane and 111
reference CTests on Mac. The installed Shirokane GTR+R4 DTL pair
(135266958) reproduced the fitted output at one million evaluations.
Scoring took 95.72 → 50.31 seconds. Whole wall time was
1065.08 → 1426.06 seconds, and sequence model fitting took
558.68 → 913.62 seconds. Other activity on the pinned
cores was 4.13 → 5.19 equivalent cores. The Simulation B LG+R4 pair
in job 135266959 reached the same one million evaluations, joint
log-likelihood −1329212.6925066884 and RF 118 in 2424.18 → 2375.72
seconds. SPR midpoint scoring fell from 150.89 to 100.12 seconds.
CPU time was 3527.70 → 3527.96 seconds and peak RSS 4692.75 → 4892.81
MiB. The Kew LG+R4 pair in job
135266960 completed the same one million evaluations in 1787.50 →
1704.41 seconds and reduced SPR scoring time from 311.93 to 220.95
seconds. Process CPU was 2339.10 → 2352.63 seconds and peak RSS was
7064.44 → 7267.12 MiB. Competing activity rose from 0.26 to 1.03
equivalent cores. Both Kew arms returned exactly the same tree,
trace, fitted parameters and sequence log-likelihood −590752.6658528958.

The native standing suite (135266962) matched all 560 scientific
rows and 336 paired fitted results and ordered traces.

## Site preparation for short blocks

A large unrestricted SPR scan now sizes its preparation team from
the sites in each block. On eight-core LG+R4 runs, a block of eight
sites can use four preparation workers while scoring still uses
eight workers. Both Shirokane comparisons visited the same 600,000
placements and reproduced all scores bit for bit. Wall and CPU
times are means of two repeats. RSS is the maximum per arm.

| Job | 10,000-tip input | Wall s | Process CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: |
| 135267096 | Simulation B LG+R4 | 74.27 → 59.88 | 289.80 → 292.53 | 1148.62 → 1148.62 |
| 135267097 | Kew LG+R4 | 137.76 → 111.16 | 539.09 → 543.63 | 1185.75 → 1185.81 |

The installed build passed 78 native CTests. Job 135267497 measures
the Kew CLI path. The native standing suite in job 135267498 verified
all 560 scientific rows and all 336 paired fits, diagnostics and traces.

[Standing five-method comparison](../five_method_comparison.md)
