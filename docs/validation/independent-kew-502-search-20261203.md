# Two independent 502-tip Kew gene alignments

Kew release 4 loci 4691 and 4757 were registered at 01:46 JST on 2026-12-03 before selecting taxa or running inference. For each alignment, a deterministic hash of species and accession selected 502 records with unique species from the preceding independently registered 10,000-species cohort. The two induced starting trees retain the relevant published gene-tree edges and lengths. Locus 4691 contains 552 nucleotides or 184 translated amino acids. Locus 4757 contains 585 nucleotides or 195 amino acids. The data inventory includes the source URL and hash, selected accessions and retained codon positions for each locus. [Kew Tree of Life release 4](https://sftp.kew.org/pub/treeoflife/releases/4.0/)

Each pair of sequence-only Linux Release searches shared one Shirokane allocation of eight physical cores, the same published starting tree and a 7,200-second ceiling. Each allocation bound eight physical cores and reserved 1 GiB RAM per slot. Peak virtual memory from Grid Engine accounting was 1.712–1.773 GiB per allocation. The baseline was the sequence search in commit `d54d63c6` (matrixanchor). The experimental search (sketchwide) adds an unrestricted SPR screen on 128 sampled alignment columns, re-scores the nominees on all sites and refines nearby branch lengths for up to 16 candidates. Both used sequence seeding off, unrestricted SPR with adaptive radius-4 staging, batching on and a 1-log-unit small-gain stopping rule. DNA used GTR+R4. Protein used LG+R4. Each locus/alphabet combination has one paired observation. The input inventory and paired measurements record both source archives and the executed binary hashes.

IQ-TREE 3.1.4 independently reoptimizes each fixed unrooted topology in IQ-TREE from two branch-length initializations, using the larger score. A separate IQ-TREE replay fixes the exact saved Aioi model and branch lengths. The maximum absolute difference between fixed-model replay and the native log likelihood was 0.0000462 across all eight trees. RF is measured relative to the starting tree. Positive score differences favor sketchwide. Execution time covers each native search and omits the subsequent independent scorer.

| Locus | Alphabet | Native log L change | Common IQ-TREE log L change | Baseline / sketch wall, s | Baseline / sketch evals | Native stop | Status |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| 4691 | dna | +34.5634 | +26.0176 | 83.19 / 122.22 | 8,800,614 / 20,340,620 | two-small-unrestricted-spr-rounds | complete |
| 4691 | aa | +27.0275 | +25.2738 | 363.43 / 856.61 | 8,957,304 / 49,486,811 | two-small-unrestricted-spr-rounds | complete |
| 4757 | dna | -43.4567 | -44.5684 | 76.79 / 109.47 | 6,553,370 / 15,684,381 | two-small-unrestricted-spr-rounds | complete |
| 4757 | aa | -6.3792 | -7.5367 | 309.37 / 533.41 | 8,810,440 / 30,284,550 | two-small-unrestricted-spr-rounds | complete |

Archive-verified pairs 4/4 as of 2026-12-03T06:14:22.716613+09:00. All eight searches reached the practical stopping rule before the 7,200-second limit. Expanded screening took longer in every pair and improved the independently refitted score on one of the two loci. These runs establish local search endpoints. The DNA and protein rows within a locus share the same selected sequences and phylogenetic starting state.

[Registered design, selected specimens and columns, input hashes and all measurements](independent-kew-502-search-20261203.json.gz)
