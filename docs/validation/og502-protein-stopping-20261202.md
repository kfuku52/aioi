# Search precision and final refitting on 502-tip LG+R4

On the Triphyophyllum protein orthogroup OG0000042, disabling the one-log-unit SPR stopping threshold added 639 seconds to median search time. Strict stopping improved Aioi's joint log likelihood by 0.01286. After independent branch and model refitting, the difference was 0.0005 log units. All positive-length unrooted splits agreed. [Scores, timing, trees and execution fingerprints for 24 searches](og502-protein-stopping-20261202.json.gz)

## Matched searches

All four methods started with the same IQ-TREE 3.1.4 tree on 502 copies in 24 species, with 501 amino-acid sites and 501 distinct patterns. The three Aioi configurations used LG+R4 with undated DTL, all-root scoring, adaptive radius-four and unrestricted SPR, and grouped moves. GeneRax 2.1.3 used its default UndatedDTL search under the corresponding protein model. The four arms ran sequentially in rotated order on each of three Shirokane allocations with eight physical cores. All twelve searches ended normally within their four-hour ceilings. The timings describe the grouped protein implementation preceding the wider eight-worker SPR experiment.

| Search | Median wall seconds | Native joint change | Common sequence change | Common fixed-DTL joint change | GeneRax-EVAL joint change |
| --- | ---: | ---: | ---: | ---: | ---: |
| Aioi, practical gain 1 | 484.36 | 0 | 0 | 0 | 0 |
| Aioi, gain 0 | 1,123.60 | +0.01286 | +0.0005 | +0.0005 | +0.0005 |
| Aioi, gain 1 and up to four terminal refits | 500.24 | +0.00544 | 0 | 0 | 0 |
| GeneRax, default stopping | 1,036.85 | — | −27.1630 | −27.3116 | −5.9830 |

Changes are relative to the practical Aioi endpoint. Common sequence scores use the better of two IQ-TREE fixed-topology fits started with different branch lengths. Joint scores add the best common fixed-DTL root or a GeneRax EVAL reconciliation score. The practical Aioi tree gained 36.1888 sequence log units and 94.2518 common fixed-DTL joint log units over the starting tree. [Independent score definitions and input provenance](free-rate-empirical-search-20261202.md)

The practical search completed 20 rounds and 4,515,403 evaluations. The strict search completed 35 rounds and 11,078,906 evaluations before its continuous FreeRate gain fell below the optimizer threshold. Their unrooted RF distance was four. Every split present in just one resolution had a zero-length branch. Both endpoints had the same native reconciliation log likelihood, −2,282.223639226492. Neither stopping criterion certifies a global optimum.

In a further twelve complete runs, allowing up to two, four or eight terminal refits produced the same native improvement of 0.00544 and the same independently rescored sequence and reconciliation endpoints. Each setting used 4,543,309 evaluations. The median wall times were 498.23, 515.42 and 509.80 seconds against the 499.93-second control. Each of the 24 registered fits has an independently scored endpoint, and the three repetitions within each arm agreed on the tree and scores. The biological tree for this orthogroup is unknown.
