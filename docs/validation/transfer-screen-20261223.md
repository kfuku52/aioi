# Shirokane transfer probes · 23 Dec 2026 JST

**25 of 28 tasks finished.** Adaptive screening and reuse cut wall and CPU time in
every completed root test. The sibling SPR bound saved time on floored OG42 but gave
no consistent wall gain on X1. These component tests establish neither ML search
speed nor inference accuracy. Earlier
[Mac controls](positive-transfer-probes-20261223.md) and
[production dispatch timings](ordinary-root-dispatch-20261223.md) are separate.

## Conditions and checks

Archived drivers at `196bed8d`, GCC 13.2 Release, Linux mjobs. Each pair ran in one
task on eight scheduler-bound physical cores. Other tasks shared the 6966P-C or EPYC
9654 nodes on separate cores. Compare within rows only. Few repeats, order and
contention limit precision.

Tables give **baseline/candidate** wall and process CPU seconds, separate medians of
matched phases excluding startup as defined by each driver. × is baseline wall
divided by candidate wall.

In the [measurements](transfer-screen-20261223.csv), `load` estimates other busy
cores as (pinned busy ticks in seconds − process CPU) / wall across executions
including startup. Estimates ranged from 0.083 to 4.719. `peak_gib` is the largest
process peak RSS across a task (up to 16.27 GiB). Only incremental `cold_gib` and
`hot_gib` isolate arm peaks.

The [inventory](transfer-screen-20261223.json) records commands, source, input,
driver, patch, binary and archive hashes. Data and archives were verified upstream.
Task IDs and statuses match all 35 CSV rows (seven tasks report two policies).
Ratios agree within rounding, including 137028562.1 joint (1.354662 from printed
times vs 1.354663 recorded).

X1 B DNA and A protein (AA) have 10,000 tips each. OG42 is OG0000042 (502 tips).
D=.1 and L=.2 except **L=.5 at T=.3**, so that contrast changes two rates.

## Fixed-tree DTLX root pass · 8/10

The [fixed 32-knot and adaptive screens](positive-transfer-probes-20261223.md) each
visited 19,997 edges per pass. Edge 2 won all eight X1 tests. The linked study
verifies identical ordered rows for 137028147.1. The summaries omit individual edge
rows. Grid scores fell 62.8–66.9% from 639,904 under the same charging rule
(2,000,000 cap). Skipped optima remain untested.

| Task | X1 | T | Pairs | Wall | CPU | × | Adaptive scores |
|---|---|---:|---:|---:|---:|---:|---:|
|137028147.1|DNA|.1|2|152.98/105.03|1015.83/528.19|1.457|226113|
|137028147.2|AA|.1|2|161.13/117.88|1037.43/534.27|1.367|220226|
|137028147.3|DNA|.01|1|151.03/103.47|1017.58/522.43|1.460|222129|
|137028147.4|AA|.01|1|154.94/112.05|1020.26/523.86|1.383|219977|
|137028147.5|DNA|.0001|1|148.64/102.07|1014.53/512.49|1.456|212086|
|137028147.6|AA|.0001|1|155.03/107.50|1018.37/517.01|1.442|214285|
|137028147.7|DNA|.3|1|157.42/111.53|1053.81/572.73|1.411|237879|
|137028147.8|AA|.3|1|165.25/123.50|1124.68/636.76|1.338|222105|

## Incremental η · 6/6

[Cold rebuild and hot reuse](incremental_eta-20261223.md) scored reconciliation on
six preset trees per arm (input and five NNI neighbors). Two alternating pairs used
separate processes without warm-up. Each arm scored 959,856 cells at eight knots or
3,839,424 at 32. Ordered score digests and maximizing positions matched upstream.
Reuse saved 30.3% of DNA joins and 18.6% of AA joins but roughly doubled peak RSS.
ML edits depend on prior results.

| Task | X1 | T | Knots | Wall | CPU | × | RSS GiB |
|---|---|---:|---:|---:|---:|---:|---:|
|137028169.1|DNA|.1|8|148.78/103.16|1173.21/811.05|1.442|1.80/3.62|
|137028169.2|AA|.1|8|159.11/127.27|1185.20/965.30|1.250|1.79/3.60|
|137028169.3|DNA|.1|32|606.11/427.13|4666.92/3241.51|1.419|1.82/3.64|
|137028169.4|AA|.1|32|602.87/490.30|4725.38/3856.25|1.230|1.81/3.62|
|137028169.5|DNA|.01|8|149.08/103.08|1170.54/814.20|1.446|1.80/3.62|
|137028169.6|AA|.01|8|155.48/121.94|1180.37/961.63|1.275|1.79/3.60|

## Sibling SPR bound · 11/12

The [SPR probe](spr_group_bound-20261223.md) adds a sibling sequence ceiling to the
native filter with a fixed root and inherited lengths. Both arms run full
reconciliation (scalar at T=0). Each completed policy ran `verify` with unfiltered
replay before two alternating timed pairs (four for 137028562). The
[local patch](../../benchmarks/streamed_spr/spr_group_bound.patch) gives the tested
sources. Restoring two blank context markers recovers its archived hash.

`joint` tests against the incumbent. `rank` also protects component nominees. X1
prefixes cover 320,013 positions. OG42 prefixes cover 24,577 with raw lengths or the
historical 1e-5 floor in both arms. Tasks 137028587.1–4 cover all 977,772 floored
OG42 positions. Width is positions per panel.

| Task | Input | T | Width | Policy | Wall | CPU | × |
|---|---|---:|---:|---|---:|---:|---:|
|137028178.1|X1 DNA|.1|160000|joint|15.90/17.55|74.00/74.09|0.906|
|137028178.1|X1 DNA|.1|160000|rank|19.55/19.01|84.52/87.29|1.029|
|137028178.2|X1 DNA|0|160000|joint|45.15/46.05|56.14/58.91|0.980|
|137028178.2|X1 DNA|0|160000|rank|46.97/49.48|64.70/70.07|0.949|
|137028178.3|X1 AA|.1|160000|joint|36.08/36.35|110.44/111.33|0.993|
|137028178.3|X1 AA|.1|160000|rank|39.40/41.61|158.01/161.36|0.947|
|137028178.4|X1 AA|0|160000|joint|69.50/72.26|100.11/108.61|0.962|
|137028178.4|X1 AA|0|160000|rank|73.22/72.90|147.76/152.08|1.004|
|137028178.6|raw AA|.1|6144|joint|1.15/1.16|3.60/3.62|0.994|
|137028178.6|raw AA|.1|6144|rank|1.29/1.29|4.12/4.32|0.998|
|137028562.1|floor DNA|.1|6144|joint|1.07/0.79|2.23/1.50|1.355|
|137028562.1|floor DNA|.1|6144|rank|1.21/1.01|2.90/2.22|1.207|
|137028562.2|floor AA|.1|6144|joint|2.03/1.52|4.77/3.21|1.339|
|137028562.2|floor AA|.1|6144|rank|2.37/1.86|6.10/4.69|1.270|
|137028587.1|floor DNA|.1|6144|rank|19.77/16.77|52.94/35.83|1.179|
|137028587.2|floor AA|.1|6144|rank|37.55/28.04|97.82/62.35|1.339|
|137028587.3|floor DNA|.1|160000|rank|14.19/13.57|38.34/36.78|1.045|
|137028587.4|floor AA|.1|160000|rank|37.33/31.28|104.25/89.00|1.193|

The [independent audit](transfer-spr-audit-20261223.csv) matches all 18 policy rows
on positions, bounds, paired exclusions (2 × pair drops) and extra exclusions.
Unfiltered checks found zero errors or violations in 6,618,654 comparisons including
repeats, with 4,404,032 bounds and minimum slack 0.0004332. Of 5,607,294 exclusions,
3,636,526 were early sibling removals. Only 34 were additional to the native filter,
all in 137028587.1. Both panel widths agreed on the best full-scan ordinals (DNA
403830, AA 403865).

All X1 prefixes retained the incumbent. Joint midpoint work fell 97–99%, yet CPU
rose in all eight X1 comparisons. Raw OG42 AA had no sibling bounds. For full scans
of floored OG42, wall ratios ranged from 1.045 to 1.339 across hosts and widths.

## Failed tasks · no timed pairs

| Task | OG42 raw, T=.1 | Failure |
|---|---|---|
| 137028147.9 | Root DNA | Nonfinite starting objective |
| 137028147.10 | Root AA | Ordered worker dispatch unavailable |
| 137028178.5 | SPR DNA | Nonfinite incumbent |
