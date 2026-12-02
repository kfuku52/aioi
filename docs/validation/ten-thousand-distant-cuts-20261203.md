# Distant subtree moves on 10,000-tip gene trees

Choosing cut branches by length and clade size recovered a single move that corrected 40 unrooted Robinson–Foulds (RF) splits on simulation C, with either GTR+R4 or LG+R4. Random cut selection left both starting trees unchanged. On simulation B, both strategies moved two splits farther from truth while improving the likelihood. [Registered cases, cut and target indices, local branch fits, independent scores and native search records](ten-thousand-distant-cuts-20261203.json.gz)

## One-move comparisons

Each arm cut 24 branches, tried every valid target for each cut, and screened approximately 480,000 moves on the same 64 sampled sites. The stratified arm chose 12 long tips, six long branches subtending up to eight tips, three long branches subtending larger clades, and three remaining cuts by seeded random sampling. The control chose 24 random cuts. The screen retained candidates by rank and diversity of cut and target branches. It rescored the shortlist on all sites and fitted up to six neighboring lengths for each of the best eight. The starting tree remained eligible. Both arms used seed 7.

Families A, B and C have 10,000 gene copies across 1,000 species, with 768 nucleotides or 256 amino acids. The reported gain is the change in the full sequence plus DTL objective with the same model and rates on each side. Selection used the sequence likelihood. For Kew locus 4471 the 10,000 copies represent distinct plant species. It was scored on sequence alone. Its RF measures distance from the published starting tree. Its generating tree is unknown. A, B and C use RF to the known generating tree.

| Panel | Stratified gain | Random gain | Starting RF | RF after stratified cut | RF after random cut |
| --- | ---: | ---: | ---: | ---: | ---: |
| A DNA | +504.7852 | 0 | 68 | 44 | 68 |
| A protein | +2.9427 | +5.2661 | 106 | 108 | 108 |
| B DNA | +2.3951 | +2.3951 | 120 | 122 | 122 |
| B protein | +6.9315 | +0.0293 | 120 | 122 | 122 |
| C DNA | +630.2035 | 0 | 78 | 38 | 78 |
| C protein | +411.8032 | 0 | 78 | 38 | 78 |
| Kew DNA | +126.1105 | +3.8854 | 0 | 56 | 4 |
| Kew protein | +134.1489 | +13.9190 | 0 | 88 | 4 |

Every one of the 32 before/after evaluations has both an independent whole-tree score and a fixed-tree native CLI check. These cover 20 distinct input states across the eight panels. Their maximum absolute differences were 9.32 × 10⁻¹⁰ for sequence, 2.26 × 10⁻¹⁰ for reconciliation, and 9.32 × 10⁻¹⁰ for the full objective. All RF distances agreed. The fixed-root CLI ran its ordinary dense reconciliation verifier on the simulated cases. The initial A-protein CLI checks read rates from a different fitted tree. The archive contains those runs and the repeated checks using the rates recorded for the actual starting tree.

## Integration into a native search

In the first complete comparison, both arms used eight requested workers, 1.25 million evaluations and a 1,200-second search ceiling on the same simulated C DNA input. Both stopped at the evaluation limit (exit 6). The existing adaptive search scored −2,911,370.7022 at RF 112. Screening distant cuts early scored −2,910,876.2144 at RF 36, a gain of 494.4878. The existing search examined 59,991 root positions across three rounds. The early-screen prototype examined zero root positions in its single round. Wall times were 893.81 and 304.58 seconds on a shared Apple M2 Max, with peak process memory of 1.78 and 2.41 GiB. The arms spent their evaluations on different operations.

A second prototype put the full root scan first. It examined 19,997 roots and reached −2,910,886.9210 at RF 36 in 428.75 seconds at the same evaluation count, under a 1,800-second search ceiling. These limited runs establish that it is possible to retain the accuracy gain on this family while also examining every root. Additional arms and cohorts appear with their individual completion status in the archive. Converged performance on this suite remains open.

## Fewer cuts and a second sampling seed

Thirty-two additional runs crossed eight or 12 stratified cuts with seeds 7 and 23 on the same eight starting states. Every proposed tree received both full-tree checks, reusing a score only for the same tree bytes, alignment, model, mapping and rates. Eight cuts kept the +630.20 DNA and +411.80 protein gains on C with either seed, while screening about one third as many targets as 24 cuts. On A DNA the smaller screens gained 466.60 and reached RF 28, compared with +504.79 and RF 44 for 24 cuts. On B DNA, both smaller cut counts gained 2.40 and reached RF 122 with seed 7. Seed 23 retained the starting RF 120 and gained zero. Kew DNA varied from +43.75 to +304.31 across the four cases. All 32 rows and both scorers are in the archive.

When the root-first whole-search prototype limited the distant scan to 12 cuts and reserved at least half of the remaining evaluation budget for subsequent work, C DNA completed two rounds, assessed 39,994 root positions, and reached −2,910,779.8855 in 621.62 shared-host seconds. It improved the joint objective by 107.0355 over the otherwise matched 24-cut root-first run, while RF increased from 36 to 78. Both consumed 1.25 million evaluations. The higher joint score and greater distance to the generating tree make the choice of cut count consequential even on the same simulated alignment.

## How the early distant scan changes the search budget

On simulated B DNA, all three native searches reached the same ceiling of 1.25 million evaluations. The ordinary search reached −2,817,893.4373 and RF 104 to the generating tree. Screening 24 distant cuts after the first complete root scan reached −2,817,531.8857 and RF 22. Screening 12 cuts with a reserve for later work reached −2,817,459.7839 and RF 62. They took 930.58, 503.94 and 697.07 seconds respectively on the shared Mac. The three searches examined 59,991, 19,997 and 39,994 roots. The 12-cut run improved the joint score by 72.10 over the 24-cut run, while losing 40 RF units of accuracy.

On real Kew DNA, the ordinary search reached −1,522,037.4723 after 1,837,333 evaluations at the 1,500-second wall limit. The early 24-cut search reached −1,523,269.8231 at its two-million-evaluation limit in 970.98 seconds. The early screen lost 1,232.35 sequence log-likelihood units. It used 919,436 topology candidates across two rounds. The ordinary search used 66,894 across four rounds, including a first batch of 369 NNIs that gained 633.59 log units before branch refitting. Both commands requested eight workers and the same two ceilings. RF distances of 1,020 and 188 describe distance to the published starting tree, whose true gene topology is unknown.

IQ-TREE 3.1.4 reproduced the native sequence likelihood on 10 completed endpoints using each endpoint's branch lengths and fitted coefficients. The maximum absolute difference was 4.8e-05 log units. The archive gives separate results for fixed states, a shared set of coefficients, and branch refits on fixed topologies. It records the status of each registered comparison.
