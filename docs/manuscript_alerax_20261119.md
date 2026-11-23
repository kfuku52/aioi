# AleRax added to the independent manuscript benchmark

AleRax 1.4.3 ran with two MrBayes 3.2.9 cold chains, using the same NJ start, JC alignment, species tree and mapping as the six archived methods. All seven fitted rates within each family. The extension was designed after the original six-arm results. The original six-arm design is archived separately. The AleRax evaluations cover the simulation cohorts.

Of 1600 scheduled AleRax fits, 124 passed the short-chain diagnostics. Longer chains qualified another 1452. The final set included 1576 qualified fits and 24 completed fits with convergence flags. There were 0 failures, 0 partial fits, 0 timeouts and 0 missing families. All six earlier methods completed every family.

The primary estimate uses only families passing both the topology and scalar ESS diagnostics. All-complete estimates include flagged chains. Rows for models excluding transfer have structurally zero transfer calls. Transfer F1 is micro-averaged across strict gene-child and directional species-branch signatures. False T is the fraction of transfer-free MSC loci with any two-sided transfer. Direction recovery requires the documented donor and recipient in the correct order.

## Qualified families

The common cohort included 1178/1,200 main, 198/200 vertical and 200/200 replacement-transfer families.

| Method | Mean RF ↓ | Correct root ↑ | Directional T F1 ↑ | TP/FP/FN | D F1 ↑ | L F1 ↑ | False T ↓ | Correct direction ↑ | Median wall s ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 0.0151 | 69.4% | 0.000 | 0/0/747 | 0.568 | 0.323 | 0.0% | 0.0% | 0.538 |
| GeneRax DTL | 0.0111 | 65.4% | 0.249 | 328/1557/419 | 0.788 | 0.580 | 48.0% | 67.5% | 0.546 |
| aioi DL | 0.0143 | 69.7% | 0.000 | 0/0/747 | 0.568 | 0.322 | 0.0% | 0.0% | 0.538 |
| aioi DLX | 0.0100 | 69.4% | 0.000 | 0/0/747 | 0.659 | 0.469 | 0.0% | 0.0% | 1.164 |
| aioi DTL | 0.0110 | 66.5% | 0.289 | 322/1163/425 | 0.789 | 0.617 | 50.0% | 71.0% | 0.614 |
| aioi DTLX | 0.0080 | 75.5% | 0.396 | 307/496/440 | 0.795 | 0.717 | 31.8% | 60.5% | 1.394 |
| AleRax DTL | 0.0095 | 61.0% | 0.345 | 261/506/486 | 0.799 | 0.627 | 34.8% | 60.5% | 9.237 |

AleRax minus aioi DTLX, paired and stratified by generator and regime in 10,000 bootstrap draws. Intervals are percentile 95% intervals.

- Main-panel RF difference +0.00148 (+0.00050 to +0.00249) and strict transfer F1 difference -0.051 (-0.085 to -0.020).
- Coalescent-control false transfer fraction difference +0.030 (-0.040 to +0.101) and difference in recovery of the documented direction +0.000 (-0.065 to +0.065).

Across all 398 matched coalescent families, strict directional transfer micro-F1 was 0.507 for AleRax and 0.435 for aioi DTLX. The paired difference was +0.073 (+0.024 to +0.119). On the positive families alone the respective false event counts were 72 and 153.

- AleRax DTL median pipeline CPU 8.497 s, observed process peak RSS 5.89 MiB.
- aioi DTLX median pipeline CPU 1.330 s, observed process peak RSS 14.16 MiB.
- aioi DTL median pipeline CPU 0.580 s, observed process peak RSS 11.64 MiB.
- GeneRax DTL median pipeline CPU 0.530 s, observed process peak RSS 12.22 MiB.

Averaging event counts over the 64 posterior draws before computing micro-F1 yields 0.200, versus 0.345 for majority-supported events. A single random history has estimated vertical false-call probability 49.9% and correct-direction probability 61.7%. The corresponding majority values are 34.8% and 60.5%. Draws within a family are dependent.

## Complete families

The common cohort included 1200/1,200 main, 200/200 vertical and 200/200 replacement-transfer families.

| Method | Mean RF ↓ | Correct root ↑ | Directional T F1 ↑ | TP/FP/FN | D F1 ↑ | L F1 ↑ | False T ↓ | Correct direction ↑ | Median wall s ↓ |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GeneRax DL | 0.0155 | 68.9% | 0.000 | 0/0/776 | 0.568 | 0.321 | 0.0% | 0.0% | 0.541 |
| GeneRax DTL | 0.0112 | 65.5% | 0.252 | 342/1596/434 | 0.789 | 0.579 | 48.5% | 67.5% | 0.549 |
| aioi DL | 0.0148 | 69.2% | 0.000 | 0/0/776 | 0.568 | 0.320 | 0.0% | 0.0% | 0.540 |
| aioi DLX | 0.0101 | 69.0% | 0.000 | 0/0/776 | 0.659 | 0.465 | 0.0% | 0.0% | 1.168 |
| aioi DTL | 0.0110 | 66.6% | 0.294 | 339/1193/437 | 0.790 | 0.616 | 50.5% | 71.0% | 0.618 |
| aioi DTLX | 0.0081 | 75.4% | 0.397 | 319/514/457 | 0.796 | 0.716 | 32.0% | 60.5% | 1.404 |
| AleRax DTL | 0.0095 | 61.2% | 0.346 | 272/525/504 | 0.800 | 0.625 | 35.5% | 60.5% | 9.255 |

AleRax minus aioi DTLX, paired and stratified by generator and regime in 10,000 bootstrap draws. Intervals are percentile 95% intervals.

- Main-panel RF difference +0.00145 (+0.00050 to +0.00242) and strict transfer F1 difference -0.051 (-0.083 to -0.019).
- Coalescent-control false transfer fraction difference +0.035 (-0.040 to +0.105) and difference in recovery of the documented direction +0.000 (-0.065 to +0.065).

Across all 400 matched coalescent families, strict directional transfer micro-F1 was 0.505 for AleRax and 0.434 for aioi DTLX. The paired difference was +0.071 (+0.022 to +0.119). On the positive families alone the respective false event counts were 72 and 153.

- AleRax DTL median pipeline CPU 8.513 s, observed process peak RSS 5.89 MiB.
- aioi DTLX median pipeline CPU 1.340 s, observed process peak RSS 14.17 MiB.
- aioi DTL median pipeline CPU 0.580 s, observed process peak RSS 11.66 MiB.
- GeneRax DTL median pipeline CPU 0.530 s, observed process peak RSS 12.23 MiB.

Averaging event counts over the 64 posterior draws before computing micro-F1 yields 0.202, versus 0.346 for majority-supported events. A single random history has estimated vertical false-call probability 50.4% and correct-direction probability 61.7%. The corresponding majority values are 35.5% and 60.5%. Draws within a family are dependent.

## Diagnostics and interpretation

The initial two chains ran for 12,000 generations each. Only nine of the first 96 families met the prespecified diagnostic bounds. Before comparing any inferred events or trees to truth, we locked an extension to 96,000 generations per chain for diagnostic failures. Both stages have the same 25% burn-in, 180 retained trees per chain, 64 sampled histories, majority rule and combined 120 s budget. Short and extended wall times are added. Peak RSS is the maximum of the separately measured native executables, excluding the shared Python driver. Single-run timing comparisons with the six archived arms are descriptive.

- In main/undated_forward, 594/600 families met the diagnostic criteria and 600 completed.
- In main/finite_time_asymmetree, 584/600 families met the diagnostic criteria and 600 completed.
- In msc/vertical, 198/200 families met the diagnostic criteria and 200 completed.
- In msc/transfer, 200/200 families met the diagnostic criteria and 200 completed.

### Coalescent conditions

| Method | Ne0.1/transfer (n=100) | Ne0.1/vertical (n=100) | Ne1.0/transfer (n=100) | Ne1.0/vertical (n=98) |
| --- | ---: | ---: | ---: | ---: |
| GeneRax DL | 0.0% | 0.0% | 0.0% | 0.0% |
| GeneRax DTL | 99.0% | 4.0% | 36.0% | 92.9% |
| aioi DL | 0.0% | 0.0% | 0.0% | 0.0% |
| aioi DLX | 0.0% | 0.0% | 0.0% | 0.0% |
| aioi DTL | 98.0% | 6.0% | 44.0% | 94.9% |
| aioi DTLX | 94.0% | 0.0% | 27.0% | 64.3% |
| AleRax DTL | 97.0% | 8.0% | 24.0% | 62.2% |

Values give the false-transfer fraction on vertical families (lower is better) and correct-direction recovery on positive families (higher is better).

The majority rule can discard uncertain transfer calls. Its false-call and sensitivity rates combine the fitted model with this reporting rule. A random sampled history helps distinguish this effect. Exact direction recovery on the coalescent panel tests a single terminal replacement between distant branches. The data do not identify which component of the model caused any remaining difference.

![Figure 8. Seven-method comparison](validation/manuscript-alerax-20261119/figures/figure8.png)

[Evaluation rules](../benchmarks/manuscript_alerax_20261119/design.md) · [Convergence extension](../benchmarks/manuscript_alerax_20261119/extension.md) · [Posterior-draw sensitivity](../benchmarks/manuscript_alerax_20261119/secondary.md) · [Measurements and receipts](validation/manuscript-alerax-20261119/) · [Original six arms](manuscript_confirmation_20261119.md)

[AleRax paper](https://doi.org/10.1093/bioinformatics/btae162) · [MrBayes paper](https://doi.org/10.1093/sysbio/sys029)

Detailed benchmark records are listed in the [manuscript archive index](manuscript_benchmark_archives_20261123.md).
