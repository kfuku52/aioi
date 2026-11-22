# Moving model fitting forward by one branch sweep

On the 10,000-tip multicopy simulation, one initial branch sweep advanced the first accepted SPR from 62.87 to 35.72 search CPU seconds for GTR+R4, and from 100.4 to 52.8 seconds for LG+R4. At 120 search CPU seconds the shortened schedule scored 7,158 and 5,105 joint log units lower, with the same RF 66. At a fixed ceiling of 410,000 evaluations the GTR result favored the shorter schedule by 16,319 joint units, with RF 66 versus 106.

The experiment varied the maximum number of global branch sweeps before and after the initial sequence-model fit. All arms retained the ordinary per-sweep convergence check and used one worker. The stock schedule allowed two sweeps on each side. The shortened schedule allowed one on each side. The deferred schedule moved one sweep after the model fit, allowing one before and three after. The binary includes the initial GTR proposal. Each topology candidate was evaluated with the ordinary objective. Simulations use sequence plus DTL likelihood with all-edge root search. Kew 4471 uses sequence likelihood with a fixed root and the default radius four.

The table shows terminal objective changes relative to the stock schedule. Positive values favor the modified schedule. The first-SPR column gives search CPU seconds for the stock and shortened schedules. RF is relative to the known tree on simulations and the supplied tree on Kew. The correct-start control uses the true topology of the original simulation as its starting tree.

| Data | Model | Limit | One + one Δ | One + three Δ | First SPR s, stock → one + one | RF, stock → one + one |
|---|---|---|---:|---:|---|---|
| Multicopy A | GTR+R4 | 120 CPU s | -7,158.30 | -7,164.31 | 62.87 → 35.72 | 66 → 66 |
| Kew 4471 | LG+R4 | 120 CPU s | +19.80 | -271.82 | — → — | 0 → 0 |
| Independent clade displacement | LG+R4 | 120 CPU s | +23.31 | +22.65 | 93.82 → 46.08 | 44 → 44 |
| Kew 4471 | GTR+R4 | 120 CPU s | +3,989.50 | +3,990.29 | — → — | 0 → 0 |
| Multicopy A | LG+R4 | 120 CPU s | -5,104.94 | -5,104.94 | 100.43 → 52.84 | 66 → 66 |
| Independent clade displacement | GTR+R4 | 120 CPU s | +88.53 | +89.52 | 56.20 → 29.63 | 44 → 44 |
| Correct start | GTR+R4 | 120 CPU s | -7,972.97 | -7,980.15 | — → — | 0 → 0 |
| Correct start | LG+R4 | 120 CPU s | -3,144.48 | -3,143.22 | — → — | 0 → 0 |
| Multicopy A | GTR+R4 | 410,000 evaluations | +16,318.65 | +16,318.65 | — → 36.23 | 106 → 66 |
| Kew 4471 | LG+R4 | 260,000 evaluations | +0.00 | +0.00 | — → — | 0 → 0 |
| Multicopy A | LG+R4 | 300 CPU s | -3,323.27 | -3,323.27 | 122.82 → 55.62 | 66 → 66 |
| Kew 4471 | GTR+R4 | 300 CPU s | -53.31 | -97.01 | — → — | 0 → 0 |

The one-plus-one schedule improved four of ten CPU-limited conditions. Moving a sweep after model fitting improved three of ten. At 300 seconds the original multicopy LG search still lost 3,323 joint log units under both changes. On Kew DNA the one-plus-one schedule gained 3,990 sequence log units at 120 seconds and lost 53 at 300. The two-plus-two schedule remains the default.

All 36 searches returned independently verified partial fits, including 30 CPU-limited and six evaluation-limited runs. All 22 boundary checks matched their 11 previously verified controls. There were zero missing, failed or timed-out executions. The Release study build passed all 83 enabled CTests. For 27 of the 30 CPU-limited outputs, the archive identifies an independently verified 899a80c8 target with matched input hashes, one worker, effective radius, model and search limits on the same host. The three control AA outputs at 120 CPU seconds had no matching historical measurement in the registered sources. On the asymmetric GTR family at 120 seconds, stock exceeded the historical objective by 54,270 and one-plus-one exceeded it by 47,112. Whole-process CPU was 148.0 and 148.1 seconds, respectively.

The archive contains every model estimate, objective component, exact RF, first move, first recorded time to the stock and available historical targets, CPU, wall, peak RSS, logical evaluation count and original file fingerprints. [Protocols and all results](sweep-allocation.json.gz)

The same executable passed the standing five-method comparison under the default schedule. All five methods completed 112/112 inputs, with matching accuracy fields, trees, parameters, objective values and counted evaluations across all 560 rows. [Five-method results](../../five_method_comparison.md)
