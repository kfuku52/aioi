# Fitting FreeRate coefficients on 502 gene copies and 502 species

On the 502-copy Triphyophyllum orthogroup and the 502-species Kew D2HGDH gene, two experimental implementations shortened fixed-tree model fitting. Using subtree site-pattern classes with four workers had a median 5.64× speedup at 96 evaluations on the shared Mac. Scoring four finite-difference models in parallel had a median 2.27× speedup at the 96- and 400-evaluation ceilings. Both comparisons used identical data, starting tree and evaluation ceilings within each pair. [Execution plans, complete fit records and returned search states](medium-freerate-fitting-20261203.json.gz)

The Triphyophyllum input contains 502 copies from 24 species, with 1,503 nucleotide sites or 501 amino acids. Kew locus 4471 has 502 species, with 1,416 nucleotide sites or 472 amino acids. The native searches used GTR+R4 or LG+R4 with DTL on Triphyophyllum and sequence likelihood alone on Kew.

## Fits at fixed topology and branch lengths

The class experiment ran 32 groups with four arms per group. All 128 processes completed. The three class worker counts returned identical models, scores and evaluation counts to each other. Their largest difference from the ordinary evaluator was 0.00000711 log units. Each returned model was checked on the original tree in a fresh evaluator. The parallel finite-difference experiment ran 44 groups with three arms each. All 132 processes completed. Every sampled endpoint agreed exactly with the serial fit on model coefficients, objective, independent score, stopping status and evaluation count, including partial stencils.

| Candidate | Fit wall speedup, median | Groups at the longer ceilings |
| --- | ---: | ---: |
| Classes, 1 worker | 1.99× | 16 |
| Classes, 2 workers | 3.30× | 16 |
| Classes, 4 workers | 5.64× | 16 |
| Finite differences, 2 simultaneous models | 1.56× | 16 |
| Finite differences, 4 simultaneous models | 2.27× | 16 |

## Native radius-four SPR searches

Two orderings were registered for each dataset and alphabet. Each process requested eight threads and stopped at the three-round ceiling. The table gives the range of whole-process wall ratios over two runs on the shared host. The baseline, class candidate and both finite-difference candidates together produced 32 native search records. Controls were shared by exact input and option set. Wall ratios across distinct experiments on this host are descriptive.

| Data | Model | Classes | 2 simultaneous models | 4 simultaneous models | Class change in joint or sequence objective |
| --- | --- | ---: | ---: | ---: | ---: |
| Triphyophyllum | GTR+R4 | 1.42–1.60× | 1.08–1.13× | 1.31–1.48× | +0.00000207 |
| Triphyophyllum | LG+R4 | 1.57–1.58× | 1.70–1.96× | 1.37–1.66× | -0.00000005 |
| Kew | GTR+R4 | 1.89–2.12× | 0.91–1.32× | 1.17–1.49× | -0.00000630 |
| Kew | LG+R4 | 0.88–1.53× | 0.70–1.53× | 0.81–1.94× | -0.00000006 |

The unrooted topology matched in all 24 candidate-to-control comparisons. The finite-difference candidates reproduced the complete model, scores, tree with lengths, search record and trace in 16/16 comparisons. The four-model variant used up to 2.70 times the process peak RSS of its control. The class candidate changed fitted lengths or optimizer work, with objective differences no larger than 0.00000631. These runs measured limited search trajectories.

## Shirokane status

| Registered comparison | Physical cores | Allocation records received / planned | Fully returned allocations |
| --- | ---: | ---: | ---: |
| mediumfit502 | 8 | 0/4 | 0 |
| gradfit502 | 8 | 0/4 | 0 |
| fullfit502 | 8 | 0/4 | 0 |

The first two Shirokane designs use three ordinary radius-four rounds. The full-search class comparison uses the ordinary second start and a six-hour wall ceiling per arm. The machine-readable record keeps each registered arm, its ceiling and its execution state.

## Repeated trial coordinates

A separate audit kept a 128-entry table of optimizer coordinates within one fixed-tree fit. Across the 96- and 400-evaluation ceilings on the eight empirical starts, only 4 of 1,968 DNA trial vectors and 4 of 1,580 protein trial vectors repeated. Each repeated vector produced the same objective bits. All 48 executions of the control, the auditing implementation and the implementation that used stored scores reproduced their corresponding endpoint and optimizer counts. Avoiding these eight evaluations saves at most 0.23% of the observed trial calls. The default fitter retains its existing evaluation path.
