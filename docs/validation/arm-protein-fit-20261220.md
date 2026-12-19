# Two protein pattern rows per projection on Linux Arm

## Method

The fixed-branch model fit can reuse projected child classes in
a four-category protein model. The paired kernel reads each
transition coefficient once for two independent rows. NEON
accumulates each output state in increasing input-state order.
A lone row at the end uses the same arithmetic. At a tip with
one possible residue the result is a transition column. Ambiguous
tips keep the full sum. The parent still combines the projected
children in the original order.

The path targets the native ordered GCC 13 Linux AArch64 Release
configuration with default floating-point controls, LG+R4, a
rooted full-pattern fit and at least 4,096 tips. Existing category,
nonzero-rate and storage checks remain active. The projection buffer
stays within the existing 2 MiB bound. Log-space rows keep the
usual evaluator.

## Initial fit

The [simulation manifest](../../benchmarks/streamed_spr/initial_fit_20261220.json)
records the arguments, input identities and both build overlays.
B AA has 256 amino acids. X1 A AA has 768. Each alignment has 10,000
tips in 1,000 species. The runs start from the supplied topology
without transferring fitted model parameters. The search enables LG+R4 and DTLX
parameter estimation, including η, and can change branch lengths.
The caps stop these runs before a full DTLX fit.
The root stays fixed. Eight bound Neoverse-N1 cores on Shirokane
ran each pair sequentially on December 20, 2026 JST with GCC 13.2,
Release, aioi 0.1.57-dev. A is the control, B the variant.

There are two evaluation ceilings, 310,000 and 450,000, each with
4,300 wall seconds and a 100,000-round ceiling. The smaller count
does not leave enough evaluations in the initial η = 0 search to
reach the model fit. Both variants include these negative controls.
Only the six longer pairs executed the fitted kernel. All 24 arms
stopped at their evaluation cap. Wall time includes setup, branch
optimization, the initial model fit where reached, and finalization.
Model fit is the inclusive sequence parameter timer. Other cores
estimates competing CPU usage on the assigned cores. RSS is per
process. The results describe startup work.

The paired kernel saved 36.9–37.9% of fitting time on B and 48.0%
on X1 A. The full capped runs saved 24.4–25.4% on B and 32.2% on
X1 A. CPU time fell by about 33% on B and 44.3% on X1 A. The
simpler shared-projection variant gave mixed results on B. No speed
claim uses the short negative controls. The two B pairs ran in
opposite orders and the second shared more than three worker cores
with other tasks.

### Shared projections, 310,000 evaluations

Build 136551704, 3/3 pairs verified. Binary prefixes `9d0ab78a6fa388b1` → `402d51fe8eda6675`.

| Job | Input | Order | Wall s | CPU s | Model fit s | Peak MiB | Other cores | Joint log L | RF truth | RF pair |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136551705.1 | B AA | AB | 102.66 → 106.06 | 296.35 → 300.94 | 0.00 → 0.00 | 2,073.00 → 2,073.00 | 0.33 → 0.37 | -1,327,416.57873229 | 120 | 0 |
| 136551706.2 | B AA | BA | 113.23 → 115.06 | 301.72 → 303.93 | 0.00 → 0.00 | 2,073.00 → 2,073.00 | 0.89 → 0.52 | -1,327,416.57873229 | 120 | 0 |
| 136551708.3 | X1 A AA | AB | 219.17 → 224.35 | 637.54 → 641.84 | 0.00 → 0.00 | 5,535.75 → 5,535.75 | 0.69 → 0.97 | -4,270,147.23750485 | 122 | 0 |

### Paired rows, 310,000 evaluations

Build 136551845, 3/3 pairs verified. Binary prefixes `9d0ab78a6fa388b1` → `3471de86bad9fdb5`.

| Job | Input | Order | Wall s | CPU s | Model fit s | Peak MiB | Other cores | Joint log L | RF truth | RF pair |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136551846.1 | B AA | AB | 116.04 → 119.08 | 300.83 → 305.89 | 0.00 → 0.00 | 2,073.00 → 2,073.00 | 0.66 → 1.56 | -1,327,416.57873229 | 120 | 0 |
| 136551847.2 | B AA | BA | 119.67 → 97.71 | 303.35 → 305.68 | 0.00 → 0.00 | 2,073.00 → 2,073.00 | 1.79 → 0.67 | -1,327,416.57873229 | 120 | 0 |
| 136551848.3 | X1 A AA | AB | 231.28 → 245.51 | 631.36 → 628.03 | 0.00 → 0.00 | 5,535.81 → 5,535.75 | 1.39 → 2.05 | -4,270,147.23750485 | 122 | 0 |

### Shared projections, 450,000 evaluations

Build 136551704, 3/3 pairs verified. Binary prefixes `9d0ab78a6fa388b1` → `402d51fe8eda6675`.

| Job | Input | Order | Wall s | CPU s | Model fit s | Peak MiB | Other cores | Joint log L | RF truth | RF pair |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136552152.1 | B AA | AB | 465.53 → 474.68 | 2,161.48 → 2,174.05 | 325.44 → 331.82 | 2,086.50 → 2,087.69 | 0.54 → 0.42 | -1,319,680.24927477 | 66 | 0 |
| 136552153.2 | B AA | BA | 463.51 → 462.89 | 2,135.41 → 2,149.65 | 320.42 → 318.32 | 2,086.50 → 2,086.81 | 0.76 → 0.76 | -1,319,680.24927477 | 66 | 0 |
| 136552154.3 | X1 A AA | AB | 1,173.07 → 1,120.33 | 5,458.00 → 5,057.36 | 887.25 → 811.09 | 5,551.12 → 5,552.31 | 0.35 → 0.47 | -4,229,383.14928002 | 122 | 0 |

### Paired rows, 450,000 evaluations

Build 136551845, 3/3 pairs verified. Binary prefixes `9d0ab78a6fa388b1` → `3471de86bad9fdb5`.

| Job | Input | Order | Wall s | CPU s | Model fit s | Peak MiB | Other cores | Joint log L | RF truth | RF pair |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136552288.1 | B AA | AB | 484.12 → 361.05 | 2,146.96 → 1,434.36 | 337.07 → 212.67 | 2,086.50 → 2,087.25 | 0.47 → 0.65 | -1,319,680.24927477 | 66 | 0 |
| 136552289.2 | B AA | BA | 681.92 → 515.47 | 2,139.61 → 1,428.23 | 439.63 → 273.05 | 2,086.62 → 2,087.19 | 3.67 → 3.77 | -1,319,680.24927477 | 66 | 0 |
| 136552293.3 | X1 A AA | AB | 1,115.68 → 756.97 | 5,440.07 → 3,028.89 | 810.31 → 421.61 | 5,551.12 → 5,553.31 | 0.60 → 1.15 | -4,229,383.14928002 | 122 | 0 |

## Correctness

All 12 pairs kept the same rooted tree with lengths, search trace,
parameter values, individual log likelihoods, joint objective,
evaluation count and unrooted splits. Independent CPU BEAGLE scoring
of distinct endpoints differed by less than 5.6e-9. RF truth is the
unnormalized unrooted distance to the generating tree.

Both Arm candidates passed all 79 native tests. The portable
guard used for integration also compiled in the later full
search build. The additional 4,096-tip test covers ambiguous observations,
a zero rate and one, three and eight workers. Apple Release passed
113 tests including the Python references. The [standing comparison](../five_method_comparison.md)
is a separate common workload.
