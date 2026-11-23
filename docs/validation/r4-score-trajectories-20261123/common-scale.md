# Comparing FreeRate candidates after profiling a common branch-length factor

For each of 36 pairs of fitted GTR+R4 or LG+R4 models, two models were scored on the same 10,000-tip tree after optimizing one multiplier shared by all its branches. This preserves relative branch lengths. The 72 states include empirical Kew loci and an independently generated multicopy family B. Each candidate search kept the best fully scored scale, including scale 1. One search started at 1. The other used a pilot of 32 patterns stratified by divergence and coverage before the full-data search. The reference tried a grid spanning 1/16 through the lower of 16 and the scale allowed by the branch limit, incorporated all trial winners, and refined its local maxima. It is a measured reference over that range.

| Cohort | Scale search | States | Full evaluations | Largest shortfall in log L | Largest shortfall per site | Paired choices changed | Median process CPU s |
|---|---|---:|---:|---:|---:|---:|---:|
| Original | Start at 1 | 56 | 7–8 | 17.754956 | 0.09105 | 0/28 | 2.69 |
| Original | 32-pattern pilot | 56 | 7–8 | 6.227306 | 0.01064 | 0/28 | 4.46 |
| Original | Full reference | 56 | 36–56 | 0.000000 | 0.00000 | 0/28 | 11.77 |
| Independent multicopy B | Start at 1 | 16 | 7–8 | 28,174.864332 | 36.68602 | 0/8 | 3.99 |
| Independent multicopy B | 32-pattern pilot | 16 | 7–8 | 0.000000 | 0.00000 | 0/8 | 6.64 |
| Independent multicopy B | Full reference | 16 | 41–55 | 0.000000 | 0.00000 | 0/8 | 20.49 |

Both short searches agreed with the reference on 32 strict pairwise decisions and four ties at tolerance 0.000001. Model choice alone concealed a substantial difference on family B. Even when it selected the same winner, starting at 1 missed the best measured score by up to 28,174.86 log units. The pilot reduced that worst shortfall below 0.000001 on B. Its largest shortfall on the original cohort was 6.23 log units on a Kew GTR tree. Starting at 1 cost less process CPU in both cohorts. Two Kew LG states improved by 4.60 and 4.71 over the previous reference after refining multiple scale intervals.

Aioi and IQ-TREE independently rescored the three returned branch-scaled trees in each state. All 432 scores agreed within 0.0001 log units. A rebuilt executable interrupted the first pass after 41 complete states. The continuation retained the verified runs, reconciled the unfinished state and verified the original unscaled likelihood for the 24 states whose previous native evaluator path had changed. The archive identifies the binary in each execution. These times cover fixed-tree model comparison. The time to reach the same likelihood during topology search requires a separate measurement. [Traces, source, independent scores, per-site differences, commands and resources](common-scale-brackets.json.gz)

## Matched CPU schedules on multicopy families A and B

These ordinary inferences started from the same tree within each family and used one worker, DTL reconciliation, and a 120-search-CPU-second ceiling. For each model and family the stock, grid and profiled-grid schedules used the same experimental executable. The grid used 32 patterns stratified by divergence and coverage to propose a FreeRate mixture. The profiled-grid schedule additionally compared the incumbent and proposed mixture after optimizing a common branch multiplier on the full alignment. Family A ran this step before both initial branch sweeps. Family B ran it between the sweeps. Each simulation had 10,000 gene tips in 1,000 species.

| Family and model | Final joint score, stock | Grid | Profiled grid | True unrooted RF, stock / grid / profiled | First accepted topology move, search CPU s, stock / grid / profiled |
|---|---:|---:|---:|---|---|
| A, LG+R4 | −1,313,040.48 | −1,313,927.96 | −1,324,758.37 | 66 / 66 / 106 | 96.85 / 101.02 / none |
| B, LG+R4 | −1,309,261.15 | −1,311,092.30 | −1,322,461.24 | 66 / 66 / 120 | 97.42 / 99.53 / none |
| A, GTR+R4 | −2,743,891.86 | −2,746,033.64 | −2,744,208.29 | 66 / 66 / 66 | 61.92 / 62.65 / 64.82 |
| B, GTR+R4 | −2,821,220.26 | −2,821,580.19 | −2,819,940.36 | 66 / 66 / 66 | 60.23 / 62.45 / 62.80 |

For protein the stock and grid schedules each evaluated nine topology candidates on A and eight on B. Both profiled-grid searches returned the starting topology after zero candidates. Their progress logs recorded the FreeRate step at 1.97–26.80 search CPU seconds on A and 49.16–74.04 on B, with branch optimization still active at 119.76 and 119.95 seconds. The profiled-grid searches consumed 120.002 and 120.001 search CPU seconds. Independent final verification added 24.03 and 23.00 CPU seconds. The two protein families and their scheduling choices are paired, so their difference cannot identify a family effect alone.

A second six-run GTR+R4 comparison moved a short parameter step between the initial sweeps. Against that executable's own stock schedule, fitting rates alone lost 1,149.65 and 139.37 joint units on A and B. Fitting rates and nucleotide-model parameters lost 1,156.48 and 3,294.98. All six ended at RF 66. Every score comparison here uses the corresponding executable and family.

All 18 study inferences and 16 historical reference conditions returned a verified score at their CPU limit. Fourteen historical inferences were exact inventory-checked reuses with their original timing dates. Fixed-state native and IQ-TREE checks agreed with all 34 terminal sequence scores within 0.000001 and 0.0001 respectively. Each record includes objective and component scores, first observed crossing of each reference, search and whole-process CPU, wall time, peak RSS, fitted model, binary digest and input/output inventories. These finite-budget results measure the cost of installing the model step at this point in topology search. [All 34 fits, traces, scorer receipts and interrupted-pass provenance](schedule-baseline-complete.json.gz)

## How the model-fitting phase changes the empirical score at a budget boundary

The same executable compared the stock schedule with a short rate update between the initial branch sweeps on two empirical 10,000-tip inputs. At 120 search CPU seconds, the update gained 2,760.41, gained 91.61 and lost 85.57 sequence log units across three paired Kew 4757 GTR+R4 runs. On TL17 LG+R4 the corresponding gains were 480.10, 480.10 and 489.18. Each dataset had one previously measured pair, reused with verified original inputs and outputs, and two new pairs with alternating order. These are finite-budget sequence scores. Both empirical trees were compared to their supplied tree for RF.

A second comparison stopped Kew 4757 at six fixed total evaluation counts. The following counts include all search work. The model-trial columns give the optimizer's model-fitting trial counter. At 693,539 and 693,674 evaluations the stock run had the same final branch vector but completed 12 and 147 model trials. Those 135 additional trials gained 2,987.03 log units. At 700,000 evaluations both schedules approached the same score and the gap was 14.41.

| Total evaluations | Stock model trials | Early-rate schedule model trials | Final log L difference, early minus stock |
|---:|---:|---:|---:|
| 633,337 | 1 | 24 | +2,378.82 |
| 633,392 | 1 | 79 | +2,784.74 |
| 650,000 | 1 | 1,196 | +4,126.34 |
| 693,539 | 12 | 1,196 | +4,114.54 |
| 693,674 | 147 | 1,196 | +1,127.52 |
| 700,000 | 1,399 | 1,196 | +14.41 |

All 24 processes, including the four exact reuses, returned their budget-exhausted fitted result. Independent native and IQ-TREE replays agreed with every reported sequence score. The archive retains actual elapsed, CPU, RSS, phase observations, fitted state and first crossing of each matched stock target. [All 12 pairs, timings and replay receipts](empirical-model-phase-budgets.json.gz)
