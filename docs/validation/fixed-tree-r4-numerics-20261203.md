# Very short branches in fixed-tree FreeRate model fitting

On 502-tip and 10,000-tip DNA and protein alignments the updated compact fitter preserved all six naturally stopped likelihoods, parameter vectors and evaluation counts. It now returns the finite likelihood of a positive but subnormal substitution on an extremely short branch. A zero-length branch still assigns zero probability to conflicting states.

## Empirical fits

The Triphyophyllum orthogroup (OG) and Kew D2HGDH (Kew) have 502 tips. Kew10k uses the 10,000-tip real alignment. Each fit holds topology and branch lengths fixed, starts with the same coefficients and allows up to 4,096 evaluations. The 502-tip tests explicitly enable compact pattern classes at one worker. The 10,000-tip cases use eight workers. Wall and CPU times come from one model fit per executable on the shared Apple host. The paired numbers give original / updated times.

| Alignment | Model | Workers | Evaluations | Final log L | Wall s | CPU s |
| --- | --- | --- | --- | --- | --- | --- |
| Kew | GTR+R4 | 1 | 1749 | -156,011.656337 | 12.05 / 27.00 | 9.29 / 10.42 |
| OG | GTR+R4 | 1 | 1227 | -151,909.340008 | 22.09 / 19.36 | 8.46 / 7.72 |
| Kew | LG+R4 | 1 | 321 | -60,021.520750 | 40.27 / 30.68 | 13.82 / 13.12 |
| OG | LG+R4 | 1 | 360 | -77,950.554453 | 39.36 / 40.85 | 16.86 / 15.97 |
| Kew10k | GTR+R4 | 8 | 1968 | -1,522,035.054750 | 88.52 / 101.96 | 228.21 / 217.59 |
| Kew10k | LG+R4 | 8 | 448 | -578,769.140567 | 164.14 / 211.89 | 384.71 / 385.07 |

The common-parameter, 17-evaluation and 96-evaluation checks also matched on all 18 input/ceiling combinations. The machine-readable evidence includes independent rescores, input tree and alignment digests, model coefficients, work counts and per-process peak RSS.

## Scope and numerical accuracy

The compact fixed-tree engine normally rescales each internal conditional likelihood vector by its maximum. Multiplying very small probabilities can underflow before the rescaling step. A bound derived from the positive off-diagonal rates of GTR or LG, the edge length and the category rate identifies affected node/category combinations. Only those combinations and their immediate consumers require logarithmic arithmetic. A subtree-wide bound normally skips the per-node pass. The evaluator still uses the ordinary transition matrices and scaling on safe paths. The very-short-time transition formula uses the bounded exchangeabilities and frequencies of the fitted GTR model or the fixed LG generator.

The independent log-domain pruning check covered 4,608 site/category likelihoods in 16 stress cases, including missing tips, exact zero rates, conflicting zero-length tips, a caterpillar and a long connected sequence of zero edges. All 1,120 true zero states retained zero probability. Maximum finite absolute log error was 4.95e-10. A separate 90-decimal generator exponential verified the three-tip marginal on both alphabets down to the smallest positive binary64 branch, 4.94 × 10⁻³²⁴. Maximum absolute log error across 8 tests was 1.36e-12.

The public model-fitting regression isolates four positive rates using zero-rate controls, exercises a four-positive-rate mixture, and compares incompatible zero-length sites with analytical F81 and LG probabilities. The old binary failed this regression. In the 10,000-tip synthetic case with one extreme edge and 161 patterns, the per-edge guard selected eight of 39,996 node/category combinations. In the 20-state stress comparison it consumed 0.199–0.202 CPU seconds, compared with 3.58–3.68 seconds for the exploratory tree-wide guard. These timings concern the rare-edge fallback.

An alternative that rescales every ordinary site less frequently changed the final Kew10k DNA fit by −165.0623 log units, independently confirmed by fixed-parameter IQ-TREE 3.1.4 rescoring. Its scaling rule was excluded from this update.

## Software validation

- release — 100% tests passed, 0 tests failed out of 110.
- asan ubsan — 100% tests passed, 0 tests failed out of 86.
- linux — 100% tests passed, 0 tests failed out of 77.

The five-method verifier checked 560 execution inventories and 1,120 RF distances. All 560 scientific records match the certified dense-residual build. The suite covers 112 alignments in 20 families at 60 wall seconds and up to 500,000 Aioi evaluations per run. The shared Mac produced 336 fresh Aioi timings. The 224 GeneRax timings reuse complete December 2 results. Failed, missing, partial and timed-out counts are all zero.

| Method | Complete | Family-mean RF | Family-mean wall s |
| --- | --- | --- | --- |
| GeneRax_DL | 112/112 | 0.1300 | 0.2794 |
| GeneRax_DTL | 112/112 | 0.0981 | 0.3050 |
| aioi_DL | 112/112 | 0.1336 | 1.0962 |
| aioi_DTL | 112/112 | 0.1046 | 1.0039 |
| aioi_DTLX | 112/112 | 0.0866 | 2.9069 |

[Input and source hashes, fit receipts, independent numerical oracles, gate results and five-method inventories](fixed-tree-r4-numerics-20261203.json.gz)
