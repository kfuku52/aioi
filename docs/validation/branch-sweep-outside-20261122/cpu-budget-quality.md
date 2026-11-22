# 10,000-tip search at 120 CPU seconds

On the registered asymmetric family with 1,000 species and 10,000 gene tips, the branch-sweep build `01429c19` reduced the unrooted Robinson–Foulds distance by 40 units relative to the campaign baseline `899a80c8` in both GTR+R4 and LG+R4. Both started at RF 106 and the newer build returned RF 66. The joint log objective improved by 35,000.11 in DNA and 12,570.59 in protein. This comparison includes all intervening search and likelihood changes. Attribution to a single commit requires its own matched comparison.

The Kew 4471 family is an empirical 10,000-tip sequence-only control. Both builds retained the supplied topology with a fixed root and the normal radius-four setting. Their GTR+R4 and LG+R4 sequence likelihoods improved by 8.37 and 350.71 respectively. Here RF is the distance to the supplied tree. The asymmetric family uses planted truth, DTL, all-edge rooting and unlimited SPR radius.

## Returned trees and first improvement

| Family | Model | Build | Sequence log likelihood | DTL log likelihood | Objective | Unrooted RF | First accepted SPR, CPU s | Baseline objective reached, CPU s |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Asymmetric | GTR+R4 | 899a80c8 | -2,744,826.189 | -36,376.301 | -2,781,202.490 | 106 | — | 120.09 |
| Asymmetric | GTR+R4 | 01429c19 | -2,720,312.933 | -25,889.444 | -2,746,202.378 | 66 | 57.18 | 120.07 |
| Asymmetric | LG+R4 | 899a80c8 | -1,289,234.770 | -36,376.301 | -1,325,611.071 | 106 | — | 120.64 |
| Asymmetric | LG+R4 | 01429c19 | -1,287,151.035 | -25,889.444 | -1,313,040.479 | 66 | 100.52 | 100.52 |
| Kew | GTR+R4 | 899a80c8 | -1,583,914.003 | — | -1,583,914.003 | 0 | — | 120.00 |
| Kew | GTR+R4 | 01429c19 | -1,583,905.637 | — | -1,583,905.637 | 0 | — | 114.34 |
| Kew | LG+R4 | 899a80c8 | -585,757.299 | — | -585,757.299 | 0 | — | 120.00 |
| Kew | LG+R4 | 01429c19 | -585,406.589 | — | -585,406.589 | 0 | — | 113.13 |

A dash in either timing column means no matching primary-search checkpoint was observed. Time to the baseline objective is the earliest recorded committed score at least as high as that model and family's independently verified reference objective, allowing 1e-7 for numerical verification. This is an upper bound on first crossing between checkpoints. A checkpoint at search end can be slightly past 120 seconds. The JSON provides the corresponding wall time and evaluation index.

## Process cost

| Family | Model | Build | Evaluations | Search CPU s | Verification CPU s | Total CPU s | Wall s | Peak RSS GiB |
|---|---|---|---:|---:|---:|---:|---:|---:|
| Asymmetric | GTR+R4 | 899a80c8 | 554,027 | 120.09 | 19.73 | 143.56 | 296.42 | 4.491 |
| Asymmetric | GTR+R4 | 01429c19 | 554,425 | 120.07 | 19.79 | 146.26 | 310.66 | 3.643 |
| Asymmetric | LG+R4 | 899a80c8 | 481,317 | 120.64 | 22.77 | 147.39 | 343.92 | 5.564 |
| Asymmetric | LG+R4 | 01429c19 | 481,335 | 120.59 | 23.52 | 150.94 | 331.34 | 3.983 |
| Kew | GTR+R4 | 899a80c8 | 493,380 | 120.00 | 1.83 | 122.17 | 264.06 | 4.682 |
| Kew | GTR+R4 | 01429c19 | 520,403 | 120.00 | 1.62 | 122.03 | 292.92 | 5.089 |
| Kew | LG+R4 | 899a80c8 | 228,523 | 120.00 | 7.02 | 127.36 | 303.42 | 7.374 |
| Kew | LG+R4 | 01429c19 | 244,753 | 120.01 | 6.60 | 126.79 | 283.12 | 6.043 |

All eight runs returned a verified partial (exit 6, `max-cpu-seconds`). Failed, missing and wall-timeout counts were zero. Each method/input combination was run once, with the order of the builds alternated across pairs. The search CPU ceiling was 120 seconds, the evaluation ceiling was one billion, and the independent process wall ceiling was 1,800 seconds. Total CPU and wall include setup, independent verification and reporting. Runs used one native thread on a shared Apple M2 Max with 64 GiB. Wall time varied with other work on the host.

The stopping rule limits search CPU. This panel measures the returned score and tree at that ceiling. It does not determine the converged score of Aioi, IQ-TREE or GeneRax. The newer verification-memory change `be16aea4` is measured separately at fixed work.

- [Exact commands, input and binary hashes, fitted models, component scores, checkpoints and stops](cpu-budget-quality.json)
- [Registered asymmetric simulation](../../../benchmarks/cpu_budget_r4/asymmetric_suite.json)
- [Empirical Kew registration](../../../benchmarks/cpu_budget_r4/kew_4471_suite.json)
- [Five-method regression and matched-work measurements](README.md)
- [Independent final verification at fixed work](../r4-verification-blocks-20261123/README.md)
