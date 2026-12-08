# Six-hour searches and early X1 handoff at 10,000 tips

The signed B, A and C simulations each contain 10,000 gene copies across
1,000 species. The GTR+R4 DNA alignments have 768 columns and the LG+R4
protein alignments have 256. Each row compares arms inside one
eight-physical-core Shirokane allocation on AMD EPYC 9654 with GCC 13.2.
The wall column includes finalization. Peak RSS is the GNU time process
high-water mark. RF is the unrooted split distance to the generating
gene tree on all verified tips.

## Six-hour comparison

Job 134649359 compared `7be4818f` and `c2180124` within each allocation,
with reciprocal arm order across panels. Both sources identify as aioi
0.1.50-dev. All eight arms reached the 21,600-second application search
ceiling and returned independently verified native likelihoods.
The DTLX arms finished in the eta-zero boundary stage.

| Panel | Native joint base → adopted | Joint gain | RF base → adopted | Wall s base → adopted | Peak RSS MiB base → adopted |
| --- | ---: | ---: | ---: | ---: | ---: |
| B GTR+R4 DTL | −2,815,001.114 → −2,814,511.408 | +489.706 | 20 → 16 | 21,608.47 → 21,608.56 | 2,779.37 → 2,916.93 |
| A LG+R4 DTLX | −1,308,070.241 → −1,308,056.885 | +13.356 | 32 → 50 | 21,611.14 → 21,607.30 | 3,182.32 → 4,851.28 |
| C GTR+R4 DTL | −2,908,691.029 → −2,907,751.022 | +940.007 | 34 → 20 | 21,606.01 → 21,609.91 | 2,581.47 → 2,881.87 |
| C LG+R4 DTLX | −1,269,648.678 → −1,269,463.953 | +184.725 | 34 → 44 | 21,607.49 → 21,608.06 | 3,694.99 → 3,595.62 |

Every panel scored more unrestricted candidates by the last progress tick.
The baseline and adopted counts, in table order, were 8.39 and 10.65 million,
10.10 and 20.04 million, 8.18 and 10.95 million, and 10.42 and 16.66 million.
Each unrestricted scan allowed approximately 400 million candidates.
Native sequence preparation, inside recurrences and linear solves led
the measured work in the adopted arms. The same-tree and same-score
speedups on those paths are in the [fixed-evaluation report](exact-large-spr-20261208.md).
The auxiliary IQ-TREE/common DTL collector 134649382 began after the
six-hour pairs published their endpoints.

## Early X1 handoff

Job 134649734 compares auto-X with an immediate eta profile after the
75% share of a 1,500-second search ceiling. Job 134763416 repeats the
same two panels with the later zero-transfer rotation optimization in
both arms. All eight processes reached the application wall ceiling
and returned independently verified native scores.

| Job | Panel | Native joint base → handoff | RF base → handoff | Wall s base → handoff | Peak RSS MiB base → handoff |
| --- | --- | ---: | ---: | ---: | ---: |
| 134649734.1 | B GTR+R4 DTLX | −2,814,531.312 → −2,814,542.223 | 8 → 2 | 1,504.34 → 1,538.68 | 2,032.41 → 2,033.94 |
| 134649734.2 | C LG+R4 DTLX | −1,269,472.264 → −1,269,636.526 | 30 → 34 | 1,506.02 → 1,545.74 | 2,727.89 → 2,553.91 |
| 134763416.1 | B GTR+R4 DTLX | −2,814,527.127 → −2,814,532.249 | 16 → 6 | 1,504.79 → 1,529.12 | 2,039.98 → 2,032.59 |
| 134763416.2 | C LG+R4 DTLX | −1,269,469.361 → −1,269,482.616 | 34 → 28 | 1,506.50 → 1,531.50 | 2,553.96 → 2,727.98 |

The original handoff estimated eta 0.01550 on B and 0.03034 on C.
The faster replay estimated positive eta in both panels and improved
both RF values. Its native objective decreased by 5.12 and 13.26 log
units. Early handoff remains experimental.

The auxiliary common-score collector 134756624 independently reproduced
all four RF values. All four first fixed-topology IQ-TREE refits reached
the 3,600-second refit ceiling. Common refitted joint scores are missing
for those four arms.

## Forty-minute matched ML checks

Job 134758296 used automatic ML fitting and the same 2,400-second
search ceilings on `aac0c253` and the source with the zero-transfer
ancestor solve and site-pattern pair table. Both pairs returned the
same final model, tree with branches, native likelihood and RF.

| Panel | Native joint log-likelihood | RF | Wall s base → trial | Peak RSS MiB base → trial | Unrestricted candidates at last progress tick base → trial |
| --- | ---: | ---: | ---: | ---: | ---: |
| B GTR+R4 DTL | −2,814,511.408 | 16 | 2,404.26 → 2,404.23 | 2,026.75 → 2,025.84 | 239,416 → 823,891 |
| A LG+R4 DTLX | −1,308,056.885 | 50 | 2,406.63 → 2,406.44 | 2,551.28 → 2,550.91 | 429,326 → 1,166,186 |

The accelerated processes entered unrestricted SPR earlier. The progress
counts describe the work reached under the common wall ceiling. The
[matched evaluation comparisons](exact-large-spr-20261208.md) measure
speed at a fixed amount of work.

## Ranked-move storage trial

Job 134758706 tested deque storage for ranked candidates on A LG+R4 DTLX.
The 3,200-second search ceilings returned the same native likelihood
and RF of 50. Process wall was 3,207.28 s with the vector and 3,206.24 s
with the deque. Peak RSS decreased from 2,551.16 to 2,519.46 MiB.
The deque arm entered unrestricted SPR earlier and scored 2,200,184
placements by its last progress tick, compared with 1,727,796.

At matched evaluation counts on job 134758705, the deque took
301.10 vs 288.64 s for B GTR+R4 and 201.60 vs 191.41 s for
A LG+R4. Both pairs reproduced the exact tree, likelihood and trace.
Peak RSS fell by 4.06 and 3.71 MiB. The storage change is experimental.
