# When to search the topology on 10,000-tip families

On the shared arm64 Mac, screening four FreeRate categories and then attempting one SPR reached the unscreened fit's terminal objective in all eight primary conditions. It also reached the matching 899a80c8 historical objective in 8/8. At a 15-second search CPU ceiling it recovered most of the displaced simulated splits in the first 3.5–5.7 seconds. On family B with LG+R4, accepting an SPR before screening recovered two more splits (RF 66 versus 68), but the final joint objective was 18,730 log units lower. At 120 CPU seconds on family B with GTR+R4, delaying the screen until after one full sweep instead gave the highest measured score. One execution per primary arm and reversals on TL17 only limit the precision of close CPU-budget results.

Every schedule used the same frozen executable, supplied tree, GTR initialization, single worker and likelihood evaluator. Each screen proposed rates/weights using 32 patterns and accepted the proposal only after a full-data evaluation. The optional early SPR used the ordinary objective. Simulated multicopy A and B used constant undated DTL with unrestricted SPR distance and all-edge rooting. Empirical Kew fits used sequence-only ML, radius four and a fixed root. RF measures distance to the planted simulation tree, or displacement from the supplied empirical tree. The empirical RF has no interpretation as accuracy to truth.

## Final objective relative to the unscreened search

Positive values favor the column schedule. The early-move column attempts one SPR after screening. Move-only skips the extra screen. The last column attempts one SPR, optimizes one full branch sweep and then screens. CPU limits cover the primary search. Whole-process times include final verification.

| Family | Model | Search CPU s | Unscreened objective | Screen | Screen then move | Move only | Move then delayed screen |
|---|---|---:|---:|---:|---:|---:|---:|
| Kew TL17 | LG+R4 | 15 | −210,757.71 | +194.1 | +187.0 | +82.3 | +37.6 |
| A | LG+R4 | 15 | −1,350,980.79 | +17,125.3 | +17,637.3 | +426.0 | +185.9 |
| A | GTR+R4 | 15 | −2,806,591.76 | +36,244.7 | +35,319.3 | −1,034.6 | −956.9 |
| B | LG+R4 | 15 | −1,347,666.45 | +17,980.4 | +18,147.9 | −582.1 | −513.2 |
| Kew 4757 | GTR+R4 | 15 | −759,121.01 | +2,456.9 | +2,490.7 | −9.6 | −57.7 |
| A | LG+R4 | 120 | −1,314,962.39 | +871.8 | +967.6 | +77.7 | −2,834.5 |
| B | GTR+R4 | 120 | −2,818,957.26 | +536.2 | +67.0 | +76.3 | +596.2 |
| Kew 4757 | GTR+R4 | 120 | −754,512.45 | −204.4 | +3.8 | +39.4 | −167.6 |

For A LG at 120 seconds, screening then moving advanced the first accepted SPR from 105.33 to 4.98 search CPU seconds. It reached the unscreened terminal joint score at 107.96 seconds. The two processes used 151.31 and 149.8 CPU seconds in total, 382.4 and 293.8 wall seconds, and 3.89 and 3.86 GiB peak RSS. On B GTR the first SPR moved from 58.78 to 2.86 seconds, but the final score crossed the unscreened target only at the last recorded snapshot at 120.09 seconds. The zero crossing-time advantage at that resolution and RF 66 in both arms matter when comparing time to the same result.

## Where to place the first 625 branch updates

Contiguous and dispersed prefixes each adjusted 625 nonroot branches before screening. The dispersed version apportioned the same count across 16 postorder strata. Neither won consistently. With fixed work on Kew GTR (100,000 evaluations), relative to immediate screening, the contiguous prefix gained 1.38, the dispersed prefix lost 7.98 and the dispersed prefix followed by an early SPR gained 32.03. RF was 0, 0 and 4 respectively. With 160,000 evaluations on A LG, the same three differences were −94.46, −37.77 and +169.26. Only the last arm reduced RF from 106 to 66. At 120 CPU seconds on A LG, dispersing the updates with the screen *disabled* gained 1,921.9 against the ordinary unscreened search, more than any screened schedule. At 120 seconds on Kew GTR it lost 874.6. The reversed TL17 short runs changed terminal objectives by hundreds of log units, so the smallest time-limited differences need independent repeats.

All 100 processes returned verified budget-limited fits (exit 6), comprising 72 primary, four reverse-order, eight fixed-work and 16 boundary controls. There were zero missing, failed or wall-timeout fits. The four boundary groups agreed exactly on tree, model, score and search diagnostics within each group. The archive includes 9,691 scored primary snapshots, 76 matched historical CPU targets, 112 same-executable order comparisons, 30 permutation checks, per-process CPU/wall/RSS and inventories. All 83 configured native tests passed. [Runs and trajectories](early-spr-order.json.gz) · [Source patch against 7970c0b396](early-spr-order-source.patch.gz) · [Independent GNU experiment](early-spr-linux.md)

The standing suite completed 560/560 with the options in their default state. All eight compared scientific fields agreed with the validated cohort. The 224 GeneRax DL and DTL results reuse verified November 22 executions. The 336 aioi DL, DTL and DTLX executions were measured November 23. Each method has 112/112 successes, zero partial, missing, failed or timed-out results, and the same 60-second per-fit wall ceiling. Method mean wall times in that order were 0.202, 0.209, 1.319, 1.389 and 4.094 seconds. These small standing-suite families measure regression coverage. The 10,000-tip results above use distinct work and stop criteria. [Five-method records and audit](early-spr-order-standing.json.gz)

## Visiting graft-adjacent branches first after early SPR

The three experimental schedules used the same starting model, selected up to three improving SPR groups early, and reserved a final model fit. The original schedule kept the first full branch sweep in postorder. The two alternatives visited the endpoints of accepted grafts first, or included the paths connecting the cut and regraft edges. Each edge remained eligible for one visit per sweep. The experiments used one worker, 10,000 tips, and the same per-group CPU ceiling. The table compares the final objective with the ordinary postorder schedule. It gives joint objectives for simulated multicopy families and sequence log likelihoods for Kew4757 and TL17. RF compares with simulated truth or the submitted empirical tree.

| Input | Model | Search CPU ceiling (s) | Postorder objective | Endpoints-first gain | Paths-first gain | RF, postorder / ends / paths | Counted evaluations, same order |
|---|---|---:|---:|---:|---:|---:|---:|
| C3 | LG+R4 | 30 | -1,289,307.47 | +124.50 | +47.95 | 16 / 16 / 16 | 120,857 / 117,101 / 114,856 |
| C12 | LG+R4 | 30 | -1,293,844.87 | +158.72 | -909.04 | 320 / 320 / 320 | 102,430 / 105,174 / 84,314 |
| C3 | LG+R4 | 120 | -1,282,968.96 | +10,547.62 | +10,552.50 | 16 / 16 / 16 | 520,629 / 549,935 / 549,080 |
| C3 | GTR+R4 | 30 | -2,930,552.45 | +643.34 | +456.84 | 16 / 16 / 16 | 255,932 / 262,744 / 256,473 |
| C0 | GTR+R4 | 30 | -2,929,812.70 | -80.72 | -497.95 | 0 / 0 / 0 | 262,330 / 259,521 / 242,365 |
| C3 | GTR+R4 | 120 | -2,913,568.87 | -339.87 | -4.58 | 16 / 16 / 16 | 583,812 / 583,696 / 583,951 |
| K | GTR+R4 | 30 | -756,008.72 | +15.34 | +12.53 | 16 / 16 / 16 | 162,765 / 163,693 / 163,422 |
| TL | LG+R4 | 30 | -208,571.52 | +29.93 | -53.10 | 0 / 0 / 0 | 158,977 / 160,323 / 156,625 |
| K | GTR+R4 | 120 | -754,611.33 | -8.57 | -47.34 | 16 / 16 / 16 | 642,988 / 613,716 / 538,236 |
| TL | LG+R4 | 120 | -201,770.83 | +44.81 | +45.89 | 0 / 0 / 0 | 549,660 / 578,623 / 580,863 |

Prioritizing endpoints gained joint score on the displaced C3 protein input at both ceilings. At 120 seconds, the endpoint policy completed 29,306 additional evaluations. On C3 DNA at the same ceiling it lost 339.87 despite nearly equal work. The longer path policy lost 909.04 on the more displaced C12 protein start at 30 seconds. The active variants preserved the same RF distance in every complete group. C0 and TL17 had no accepted early SPR in the relevant control trajectories. Their elapsed-CPU endpoints show how differing amounts of ordinary work affect score even when the reordering has no edges to prioritize. These data support a matched-evaluation follow-up before changing the default ordering.

Of 60 enrolled processes, 51 had verified terminal scores and 10 of 12 five-arm groups were complete. The two groups on B had no complete comparison at this snapshot. Six controls reused exact original executions from November 22–23 UTC. The archive records their execution dates, arguments, input and output inventories. Among the 51 runs, 29 reported the CPU limit and 22 stopped at the reserved model-fit budget. All 51 had independent native and IQ-TREE sequence checks. [All five arms, search moves, endpoint and path verification, CPU and wall times, and standing-test results](graft-first-ordinary.json.gz)
