# Selecting FreeRate parameters after adjusting part of the starting tree

Delaying a 64-pattern FreeRate screen until 1/32 or 1/8 of the branches had been adjusted did not give a consistent improvement on these 10,000-tip alignments. On Kew TL17 with LG+R4 and a 15-second search CPU limit, every screened fit returned the same four rates and weights as the unscreened fit. The unscreened fit completed 4,608 branch updates. Immediate screening allowed 3,501, screening after 1/32 allowed 3,337, and screening after 1/8 allowed 3,517. The screened fits ended 549–637 sequence log units behind.

All four schedules used the same binary, supplied tree and substitution initialization, including the sister-pair estimate for GTR. The screen used 64 patterns stratified by sister-tip observations. For a delayed screen, the search visited the first 625 or 2,500 nonroot edges in the ordinary postorder, evaluated the proposed FreeRate model on the full alignment, then continued through the remaining edges. Each run used one worker on a shared macOS arm64 host. The Kew cases used sequence-only ML and fixed rooting, with SPR radius four. The simulated cases used constant undated DTL and all-edge rooting, with unrestricted SPR distance. Search CPU ceilings exclude final verification. The timings, scores and first-move times in the archive come from actual processes.

## Verified terminal scores

Each entry gives the objective minus the fit with the screen disabled at the same budget. The six 15-second and six 120-second conditions have one process per arm. The final row has a fixed evaluation ceiling. All four arms have the same RF within every row. Empirical RF is relative to the supplied tree. Simulations use the planted reference or the planted starting topology for the correct-start control.

| Family | Model | Budget | Immediate | After 1/32 | After 1/8 | RF |
|---|---|---:|---:|---:|---:|---:|
| Kew TL17 | LG+R4 | 15 s | −561.15 | −636.89 | −549.50 | 0 |
| Asymmetric DTL | LG+R4 | 15 s | +17,472.86 | +17,329.43 | +16,965.67 | 106 |
| Kew 4471 | GTR+R4 | 15 s | +2,066.29 | +2,061.24 | +2,063.88 | 0 |
| Kew TL17 | GTR+R4 | 15 s | +2,278.51 | +2,272.38 | +2,267.94 | 0 |
| Asymmetric DTL | GTR+R4 | 15 s | +36,124.60 | +35,712.32 | +35,399.39 | 106 |
| Kew 4471 | LG+R4 | 15 s | −151.88 | −121.05 | +2.42 | 0 |
| Kew TL17 | LG+R4 | 120 s | +2.88 | +16.97 | +4.33 | 0 |
| Asymmetric DTL | LG+R4 | 120 s | −1,052.96 | −1,054.54 | −1,578.57 | 66 |
| Kew 4471 | GTR+R4 | 120 s | +2,067.14 | +2,066.07 | +2,063.81 | 0 |
| Kew TL17 | GTR+R4 | 120 s | +0.34 | +0.24 | +7.78 | 0 |
| Simulated, correct start | GTR+R4 | 120 s | −2,593.96 | −2,602.00 | −2,502.09 | 0 |
| Simulated, displaced clade | LG+R4 | 120 s | −649.87 | −649.82 | −649.82 | 44 |
| Kew 4471 | GTR+R4 | 180000 eval | +2,062.36 | +2,063.43 | +2,061.65 | 0 |

None of the 24 fits at 15 seconds examined a topology candidate. At 120 seconds on the asymmetric protein simulation, all four fits accepted an SPR and reached RF 66. The first move occurred at 100.40 search CPU seconds with screening disabled, 104.65 with immediate screening, 104.15 after 1/32 and 103.09 after 1/8. With the 1/8 schedule, the 120-second joint score was 1,578.57 lower than the unscreened fit even though the same schedule gained 16,965.67 at 15 seconds. On the displaced-clade protein simulation the 1/8 schedule moved at 98.22 seconds, compared with 106.83 for immediate screening and 97.34 with screening disabled. All four returned RF 44. An earlier first move did not give a higher final score in that comparison.

## Historically matched targets and completeness

The archive records the first scored primary-search snapshot reaching the matching historical 899a80c8 terminal objective, the first accepted NNI or SPR, time after independent verification, peak RSS, fitted parameters and output hashes. Nine CPU-budget conditions (36 fits) had an archived historical fit with matching input digests, effective radius and inference settings. The 15-second Kew 4471 LG condition, correct-start and displaced-clade 120-second controls, and fixed-work condition have no matched historical target in this replay. On TL17 LG at 15 seconds, disabling the screen exceeded the historical verified score by 338.25 log units. The three screened schedules fell short by 211–299 log units. The historical comparison uses archived macOS timings, with the source and UTC timestamp given for each reference.

All 64 registered processes returned independently verified partial fits (exit 6). The 52 comparison fits comprise 48 CPU-limited and four evaluation-limited fits. The other 12 check very short evaluation budgets. Their trees, scores, fitted models and search work agreed across the three registered arms. There were zero missing, failed or timed-out processes. Each primary cell was run once. These measurements describe early search under a fixed budget. [Per-fit measurements, historical references and inventories](prefix-runs.json.gz) · [Experimental source patch against fa77fc78](prefix-source.patch.gz) · [Input preparation](../../../benchmarks/cpu_budget_r4/README.md)
