# Six-hour searches and early X1 handoff at 10,000 tips

The signed B, A and C simulations each contain 10,000 gene copies across
1,000 species. The GTR+R4 DNA alignments have 768 columns and the LG+R4
protein alignments have 256. Each row compares arms inside one
eight-physical-core Shirokane allocation on AMD EPYC 9654 with GCC 13.2.
The wall column includes finalization. Peak RSS is the GNU time process
high-water mark. RF is the unrooted split distance to the generating
gene tree on all verified tips.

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
