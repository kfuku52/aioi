# Search precision and final refitting on 502-tip GTR+R4

On Triphyophyllum OG0000042, disabling the one-log-unit stopping threshold gained 0.171 native joint log units and 0.113 independently rescored joint log units. The practical search took 175 seconds, the strict search 394 seconds and GeneRax 265 seconds on the same eight-core allocations. The two Aioi trees differed at a single split whose branch length was exactly zero in both resolutions. Their reconciliations had the same log likelihood. [Per-run evidence, scores, trees and registered order](og502-dna-stopping-20261202.json.gz)

## Matched searches

Aioi and GeneRax started from the same IQ-TREE 3.1.4 gene tree with optimized branch lengths on 502 copies in 24 species, 1,503 nucleotides and 1,500 distinct site patterns. Aioi searched all roots and used adaptive radius-four and unrestricted SPR, with individual moves and ML fits under GTR+R4/DTL. GeneRax 2.1.3 used its native UndatedDTL search with GTR+FO+R4 and eight local MPI ranks. All four arms ran sequentially within each of three rotated eight-physical-core Shirokane allocations. The four-hour per-arm ceiling was never reached.

| Search | Median wall seconds | Native joint change | Common sequence change | Common fixed-DTL joint change | GeneRax-EVAL joint change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Aioi, practical gain 1 | 174.78 | 0 | 0 | 0 | 0 |
| Aioi, gain 0 | 393.54 | +0.1707 | +0.1126 | +0.1126 | +0.1126 |
| Aioi, gain 1 and four final refits | 202.36 | +0.1112 | +0.0071 | +0.0071 | +0.0071 |
| GeneRax, default stopping | 265.28 | — | −6.3911 | −9.1611 | −0.9511 |

Each difference uses the practical Aioi endpoint as its reference. Independent sequence scores use the better of two IQ-TREE fixed-topology fits from different branch lengths. The joint columns add either a common fixed-rate DTL score or GeneRax EVAL. Relative to the IQ-TREE starting tree, the strict Aioi tree lost 3.6473 sequence log units and gained 30.4443 fixed-DTL joint log units. The practical tree lost 3.7599 sequence log units and gained 30.3317 fixed-DTL joint log units. [Fixed-score and MPI protocols](free-rate-empirical-search-20261202.md)

## Where the extra time went

In a separate counterbalanced four-threshold experiment, the 1, 0.1, 0.01 and 0 gain thresholds took 204.49, 238.29, 411.12 and 466.68 seconds. The corresponding search counts were 5.01, 7.24, 12.72 and 14.94 million evaluations. The strict run completed 50 rounds and stopped on a small continuous FreeRate gain. The practical run completed 26 rounds and stopped after two small unrestricted SPR rounds. Neither stop certifies a global maximum.

In three further same-allocation comparisons, adding two, four or eight terminal refits to the practical search raised its native objective by 0.0722, 0.1112 and 0.1448. The median time rose from 171.05 to 184.11, 198.93 and 216.77 seconds. Independent sequence profiling gained 0.0645, 0.0071 and 0.0811 log units respectively. All four trees shared every unrooted split. The strict and practical trees also shared every positive-length split. Small improvements to the native fit did not consistently predict the gain after independent branch and model optimization.

All 36 registered commands across these three studies completed normally with independently profiled endpoints. The three repetitions within each arm produced identical final tree files and scores. The three studies used different executable comparisons and allocations, so timings in each paragraph refer to that study's paired controls.
