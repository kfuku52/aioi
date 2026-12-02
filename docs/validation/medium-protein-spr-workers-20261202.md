# Eight-worker SPR scoring on three empirical protein families

On the 502-copy Triphyophyllum family OG0000042, commit `29707be3` reduced the median LG+R4/DTL search from 492.01 to 370.44 seconds. GeneRax took 1,041.73 seconds on the same allocations. All three Aioi pairs reproduced the rooted tree with branch lengths, parameters, complete search trace, likelihood and evaluation count. Two other orthogroups and the single-move search also finished sooner with matching outputs. [Paired measurements and score-stream hashes](medium-protein-spr-workers-20261202.json.gz)

| Family and SPR setting | Paired allocations | Previous Aioi, s | Eight-worker Aioi, s | Median paired speedup | Median peak RSS before → after, MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| OG0000042, 502 copies, grouped | 3 | 492.01 | 370.44 | 1.327× | 774.8 → 800.5 |
| OG0000041, 505 copies, grouped | 2 | 1,899.95 | 1,481.74 | 1.282× | 765.4 → 793.0 |
| OG0000040, 508 copies, grouped | 2 | 1,169.90 | 884.30 | 1.323× | 1,057.3 → 1,084.2 |
| OG0000042, 502 copies, individual | 2 | 2,468.98 | 2,160.18 | 1.144× | 774.0 → 801.2 |

On the grouped 502-copy search, median user plus system CPU time was 1,072.08 seconds before and 1,069.13 seconds after the change. Median CPU time per wall second rose from 2.18 to 2.89 effective cores. GeneRax used 8,260.68 CPU seconds and 7.93 effective cores. On 505 copies, the shorter wall time cost about 5.5% more CPU time (4,545.88 to 4,797.78 seconds). On 508 copies, CPU time was similar (2,711.84 to 2,705.14 seconds). For individual moves on 502 copies, it fell from 4,041.95 to 3,923.58 seconds.

Each pair ran sequentially on the same eight physical Shirokane cores. Execution order varied between allocations. Both Aioi builds requested eight threads, all-root scoring, adaptive radius-four and unrestricted SPR, and an explicit one-log-unit stopping threshold. The selected implementation batches up to 128 cuts and distributes unrestricted scoring across eight workers on eligible 500–999-tip inputs. Bounded-radius scoring uses up to four. The grouped OG0000042 searches made 4,022,445 topology proposals over 20 rounds and ended at a native joint log likelihood of −80,196.514476. GeneRax used eight colocated MPI ranks under its default UndatedDTL search. Aioi's endpoint scored 27.1630 sequence log units, 27.3116 common fixed-DTL joint log units and 5.9830 GeneRax-EVAL joint log units above GeneRax's. [Independent scoring and stopping rules](og502-protein-stopping-20261202.md)

OG0000042 has 501 amino-acid columns and 24 represented species. The shared start was an optimized IQ-TREE 3.1.4 gene tree. The two holdouts began with IQ-TREE randomized parsimony topologies with fitted lengths. OG0000041 has 502 columns and two represented species. OG0000040 has 790 columns and 24 represented species. All nine paired comparisons reached the practical stopping rule with the same native scores, independently profiled scores, fitted model, branches, trace, round count and work counters. Timing and memory figures describe these inputs and this hardware.

## Numerical and resource checks

On the starting and emitted OG0000042 trees, the old and new workers evaluated all 1,976,852 placements at radii two, four and unrestricted. All six score streams matched byte for byte. A separate ordinary whole-tree evaluation checked 381 placements per executable. The largest absolute difference between finite midpoint and ordinary scores was approximately 3.07 × 10⁻⁹ log units. The emitted tree yielded 4,250 negative-infinite midpoint proposals. All 21 independently checked nonfinite proposals also had negative-infinite ordinary scores. The search rechecks nonfinite scores with its ordinary evaluator.

A preliminary three-allocation comparison on the larger historical workspace held eight broad workers fixed and varied the cut batch size. Batches of 16, 32, 64 and 128 took median times of 444.97, 403.80, 386.99 and 371.32 seconds. A separate two-allocation control of the preceding grouped-graft change on individual SPR returned the same outputs and median times of 2,473.47 and 2,470.99 seconds. These two experiments had separate executables and baselines. All 37 commands across the six registered studies completed, with zero missing, failed, partial or timed-out rows.

The selected source passed 108 macOS reference tests, 84 macOS sanitizer tests and 75 Linux native tests. All 560 standing default-suite fits reproduced the preceding tree, objective and accuracy records. [Default five-method comparison](../five_method_comparison.md)
