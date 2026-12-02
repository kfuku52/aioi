# Ordered parallel SPR reconciliation on the 502-tip plant family

Six reconciliation workers reduced the median time of a complete GTR+R4/DTLX search from 1,686 to 668 seconds on eight physical cores. In the LG+R4/DTLX comparison, four reconciliation workers reduced it from 2,333 to 1,194 seconds. Both runs preserved every accepted search step and the fitted likelihood. The DNA and protein comparisons used the same family, Triphyophyllum OG0000042 with 502 copies across 24 species. These timings are for the experimental executables listed in the [paired execution records](dtlx-spr-prototypes-20261202.json.gz).

## Matched runs

Each repeat rotated the executables on the same eight-core Shirokane allocation. The sequence model and branches were fitted, the root search covered all edges, and unrestricted SPR followed adaptive radius-four staging. Every fit ended after two unrestricted rounds met the one-log-unit gain threshold. DNA used individual SPR and protein used grouped SPR. DNA had 1,503 alignment columns and protein had 501. The speedup column is the median of within-allocation ratios. Wall time includes the search and its final checks. CPU seconds sum user and system time. RSS is the process peak.

| Model and comparison | Repeats | Median wall s | Paired speedup | Median CPU s | Median RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| DNA, serial baseline for individual cache changes | 3 | 1,679 | 1.00× | 2,211 | 572 |
| DNA, reuse recipient means | 3 | 1,411 | 1.17× | 1,942 | 573 |
| DNA, hash lookups and direct access to cache eviction order | 3 | 1,509 | 1.12× | 2,034 | 572 |
| DNA, both cache changes | 3 | 1,230 | 1.34× | 1,762 | 572 |
| DNA, baseline for parallel comparison | 3 | 1,686 | 1.00× | 2,228 | 572 |
| DNA, both cache changes and four reconciliation workers | 3 | 705 | 2.39× | 1,785 | 571 |
| DNA, both cache changes and six reconciliation workers | 3 | 668 | 2.51× | 1,784 | 571 |
| Protein, baseline | 2 | 2,333 | 1.00× | 3,166 | 781 |
| Protein, both cache changes | 2 | 1,826 | 1.28× | 2,685 | 783 |
| Protein, both cache changes and four reconciliation workers | 2 | 1,194 | 1.96× | 2,704 | 797 |

The protein baseline predates the separate improvement to medium-protein sequence scoring. Each worker scores a block from its own copy of the SPR cursor and the search consumes scores in the original move order. An earlier four-worker design divided both the entry count and the byte limit among workers. It took 3,553 seconds against 1,752 for its own baseline, despite the same tree and search work. The byte and entry limits affect cache reuse differently.

## Score agreement

All 54 registered fits across five prototype comparisons completed, with zero missing, partial, failed or timed-out runs. Each DNA fit evaluated 6,175,057 topology proposals across 38 rounds and used 7,592,410 total evaluations. The joint objective was −154190.40436201743. Protein used 6,048,829 proposals across 32 rounds and 6,910,478 evaluations, ending at −80193.88098264967. The complete trace, rooted tree and branch lengths, fitted state, component scores and evaluation counts matched for each alphabet. The 27 runs in the serial and final parallel comparisons also matched their allocation partners under independent IQ-TREE sequence profiling, common fixed-rate DTL and GeneRax evaluation. [Root and rate sensitivity for both endpoints](og502-common-dtlx-20261202.md)

Across four complete SPR neighborhoods on starting and fitted trees, the four-worker prototype and a single reconciliation cursor returned bit-identical scores for 1,977,931 of 1,977,974 placements. The largest difference among the other 43 was 4.55 × 10⁻¹³. The two unrestricted DNA comparisons used initial and fitted rates. The two radius-four protein comparisons used those same two DNA rate settings to exercise different tree shapes. These scores test the ordering and numerical effects of parallel scoring independently of the final tree.
