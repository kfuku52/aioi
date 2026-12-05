# Reuse LG sibling projections across exact site classes

During branch-length optimization, each outgoing message multiplies the incoming partial likelihood by the sibling's projected partial likelihood. For the registered GNU x86 Linux LG+R4 case with 10,000 taxa, 472 patterns and eight requested workers, Aioi now computes the sibling projection once per existing site representative when at least half of the sites repeat. It visits the projected rows in reverse site order so duplicates consume their representative before the scratch row is reused. Every site keeps its original multiplication, normalization and scale additions. Zero-rate categories use the ordinary kernel.

## Qualified native phase replay

Job 134462471 used GCC 13.2 Release with contraction disabled. Both modes replayed the same 4,096 recorded Kew4471 branch coordinates with eight requested workers. External core activity ranged from 1.13% to 2.19% and both orders met the activity gate. All four arms matched the same combined profile and branch-score digest.

| Order | Process wall, s | Edge-outside wall, s | Sibling miss CPU, s | GNU peak RSS, MiB |
| --- | ---: | ---: | ---: | ---: |
| Baseline first | 7.99 → 7.58 | 3.2133 → 2.7898 | 0.8778 → 0.4593 | 2,319.0 → 2,319.0 |
| Candidate first | 7.99 → 7.55 | 3.2144 → 2.7876 | 0.8738 → 0.4550 | 2,320.5 → 2,319.0 |

Each arm performed 4,126 sibling recomputations. The candidate reduced twenty-state projections from 7,789,888 to 1,110,620. The shadow replay matched 147,830,400 outgoing values and 7,391,520 scales bit for bit. Additional controls covered compact, dense and packed rows, ambiguous observations, zero and tied rates, identity transitions, branch and model restoration, WAG and branch optimization disabled. Two initial setup jobs ended before timing.

## Actual optimizer controls

Both clean native Release builds passed 78 CTests. Three complete candidate inferences reproduced the historical Kew4471 first-round tree, fitted Q and model, search trace and all 1,181,013 evaluations. Fresh independent sequence verification returned −579,729.6012271997 with the same −1.16 × 10⁻¹⁰ difference from the cached value in all three runs. All six baseline arms and three return-order candidate arms exhausted quiet admission. The completed arms' competing-core activity was 21.52%, 15.55% and 9.69%, leaving zero qualified whole-round pairs.

The separate first-branch-sweep comparison used a frozen model on the registered input tree. Both HC019 arms completed 19,998 coordinates and 411,166 charged evaluations with the same branch updates and bitwise identical trace, tree and scores. Edge-outside elapsed was 15.4753 → 13.6024 seconds, process wall was 44.61 → 44.41 seconds, and GNU peak RSS was 2,336.74 → 2,335.24 MiB. Competing activity rose from 5.62% to 16.10%, exceeding the 15% or 3-point paired limits. The earlier HC018 run completed a baseline before its other arms exhausted quiet admission. The frozen-model sweep has 85 fewer charges than the earlier integrated CLI sweep.

The adopted scope follows the qualified phase replay and the exact checks on the full inference. The first-round elapsed effect remains open. [Kew input registration](../../benchmarks/cpu_budget_r4/kew_4471_suite.json)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](lg-sibling-site-representatives-20261205.json.gz)
