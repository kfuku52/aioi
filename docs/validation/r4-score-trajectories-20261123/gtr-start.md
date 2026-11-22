# What changes when GTR starts from disjoint sister-pair counts?

The starting model improved sequence log likelihood before the first branch pass on both independent 10,000-tip multicopy simulations and three empirical Kew loci. On the first simulation the estimated exchangeabilities alone recovered 116,342 log units on the initial tree. Updating the frequencies as well raised the gain to 124,595. On the second simulation the corresponding gains were 119,828 and 130,006. At 120 search CPU seconds the terminal gains were 18,714 and 26. Both pairs finished at unrooted RF 66.

## Substitution parameters on the same branches

For each rooted starting tree, the estimator counts unambiguous observations in disjoint pairs of sister leaves. The proposal uses a pseudocount of one half per base and one per unordered substitution, corrects pair counts for the estimated stationary frequencies, and sets the G–T exchangeability to one. A full sequence likelihood on the current tree decides whether to accept the joint proposal. The other objective components stay fixed during that decision.

Each row uses the same branch lengths and original FreeRate weights and rates for four combinations of frequencies and exchangeabilities. Gains are differences from the equal-frequency, equal-exchangeability model. The interaction is the combined gain minus the two individual gains. The constructed missing-data control has 1,024 tips. All five main alignments have 10,000 tips.

| Starting tree | Sister pairs | Observed base differences | Frequencies only | Exchangeabilities only | Both | Interaction | Inference decision |
|---|---:|---:|---:|---:|---:|---:|---|
| Multicopy B | 3,561 | 235,168 | +10,604.37 | +119,827.89 | +130,006.35 | -425.91 | Accepted |
| Kew 4757 | 3,033 | 46,555 | +379.20 | +26,743.30 | +29,122.52 | +2,000.02 | Accepted |
| Multicopy A | 3,592 | 229,001 | +8,957.72 | +116,341.77 | +124,594.74 | -704.75 | Accepted |
| Kew TL17 | 3,108 | 40,095 | -371.60 | +26,512.25 | +28,497.51 | +2,356.86 | Accepted |
| Kew 4471 | 3,095 | 82,698 | -2,504.01 | +49,325.51 | +55,606.24 | +8,784.74 | Accepted |
| Missing-data control | 512 | 512 | -36,707.79 | -36,234.51 | -7,587.36 | +65,354.94 | Rejected |

On the five main alignments exchangeabilities alone recovered 88.7–93.4% of the gain from changing both parameters on the fixed starting tree. Changing the frequencies alone lowered the score on Kew TL17 and Kew 4471.

Both aioi and IQ-TREE 3.1.4 rescored all 24 fixed states. The largest cross-program discrepancy was 0.00004835 log units. Independent reconstruction from the alignments reproduced all five accepted initial sequence scores within 10⁻⁶. For the rejected proposal the search spent its second evaluation on the trial and retained the starting score. The archive includes counts, coefficients, original frequencies and rate categories, all six fixed Newicks, command lines, process costs, and output hashes. [Fixed-state replay](gtr-start-components.json.gz)

## Timed fits on empirical and simulated families

These 24 runs compare a sister-pair start to its immediate parent on the 70ebb69b code line, before the bounded-memory block traversal change. Multicopy fits requested four workers for constant undated DTL and all-edge root search. Empirical fits requested one worker for sequence likelihood and a fixed root. DNA uses GTR+R4, and the amino-acid controls use LG+R4. The early update used one additional evaluation and took 0.23–0.55 process CPU seconds from the initial scored checkpoint on the 11 eligible DNA trials, including repeats. All twelve pairs returned the same reconciliation component within each pair to the displayed precision.

The parent column is the candidate's terminal objective minus its matching parent. RF is relative to simulation truth or, on Kew, the supplied starting topology. Reach time is the first recorded candidate search CPU time at the parent's independently verified terminal score within 10⁻⁷. The move time is the first accepted NNI or SPR. A dash marks an unobserved event or unavailable historical comparison. The final two rows repeat the 15-second conditions in reversed program order.

| Family | Alphabet | CPU ceiling (s) | Δ vs parent | RF parent / candidate | Reach parent (s) | First move (s) | Δ vs 899a80c8 |
|---|---|---:|---:|---:|---:|---:|---:|
| Multicopy A | DNA | 15 | +118,931.94 | 106 / 106 | 1.67 | — | +119,722.20 |
| Kew 4757 | DNA | 15 | +29,054.87 | 0 / 0 | 1.01 | — | +29,061.75 |
| Kew TL17 | DNA | 15 | +28,386.92 | 0 / 0 | 0.88 | — | +28,370.31 |
| Multicopy B | DNA | 15 | +127,993.92 | 120 / 120 | 1.77 | — | — |
| Multicopy A | AA | 15 | +110.16 | 106 / 106 | 14.69 | — | +33.83 |
| Multicopy A | DNA | 120 | +18,714.40 | 66 / 66 | 67.32 | 63.62 | +54,269.99 |
| Kew 4757 | DNA | 120 | +28,773.87 | 0 / 0 | 1.05 | — | +28,743.15 |
| Multicopy B | DNA | 120 | +25.72 | 66 / 66 | 120.03 | 67.17 | — |
| Kew 4471 | DNA | 120 | +55,242.44 | 0 / 0 | 2.36 | — | +55,246.36 |
| Kew TL17 | DNA | 120 | +211.18 | 0 / 0 | 120.01 | — | +9,059.66 |
| Multicopy B | DNA | 15 | +127,988.81 | 120 / 120 | 1.78 | — | — |
| Kew 4757 | DNA | 15 | +29,037.31 | 0 / 0 | 1.20 | — | +28,956.90 |

At 120 seconds, Multicopy A used 151.74 → 149.66 whole-process CPU seconds, 444.1 → 375.9 wall seconds, and 1.598 → 1.566 GiB peak RSS. The corresponding values on Multicopy B were 150.10 → 150.12 CPU seconds, 333.9 → 395.4 wall seconds, and 1.663 → 1.617 GiB. These are single fits per arm on a shared M2 Max host. The search CPU ceiling excludes final verification. An early crossing records an intermediate state. The CPU and RSS measurements cover the returned result.

## Earlier one-worker experiment at 120 and 300 seconds

These 20 runs tested the warm start on the earlier bounded-tip implementation with parent fa77fc78. The skewed and displaced-clade simulations, a known-correct start, and protein controls were registered before running the comparison. At 300 seconds on Multicopy A the candidate gained 34.10 joint log units while its unrooted RF distance increased from 66 to 68. The displaced-clade pair finished with the same objective and RF at 300 seconds.

| Family | Alphabet | CPU ceiling (s) | Δ vs parent | RF parent / candidate | Reach parent (s) | First move (s) | Δ vs 899a80c8 |
|---|---|---:|---:|---:|---:|---:|---:|
| Kew 4471 | DNA | 120 | +55,238.57 | 0 / 0 | 2.27 | — | +55,252.60 |
| Multicopy A | DNA | 120 | +12,152.96 | 66 / 66 | 62.65 | 59.11 | +55,060.01 |
| Skewed simulation | DNA | 120 | +0.00 | 38 / 38 | 120.04 | 49.86 | — |
| Displaced clade | DNA | 120 | -0.10 | 44 / 44 | — | 54.03 | +7,892.86 |
| Multicopy A | AA | 120 | +0.00 | 66 / 66 | 120.27 | 104.10 | +10,648.69 |
| Kew 4471 | AA | 120 | -14.00 | 0 / 0 | — | — | -121.83 |
| Correct start | DNA | 120 | +13,940.70 | 0 / 0 | 62.21 | — | +66,348.95 |
| Kew 4471 | DNA | 300 | +4,347.90 | 0 / 0 | 300.06 | — | +20,429.23 |
| Multicopy A | DNA | 300 | +34.10 | 66 / 68 | 231.07 | 63.26 | +12,272.60 |
| Displaced clade | DNA | 300 | +0.00 | 44 / 44 | 275.31 | 58.07 | — |

All 44 planned fits returned independently verified budget-limited results (exit 6, max-cpu-seconds). None failed, timed out or were missing. The archive records objective components, actual work, search and whole-process CPU, elapsed time, RSS, tree hashes and stopping conditions. The audit independently recomputed the unrooted RF distances. Historical comparisons use verified outcomes on the same Mac with matching inputs, model, effective SPR radius and search ceiling. The historical executable supports one worker, so the DTL comparisons in the four-worker experiment include the change in worker support. Verified historical matches were available for 18 of 24 runs in the recent panel and 16 of 20 in the earlier panel at the time of audit. Both timed panels used experimental code. [Commands, hashes, scores and historical comparison inventory](gtr-start-search.json.gz)
