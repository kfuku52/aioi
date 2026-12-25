# Linux DTLX search speed and timed η handoff on 10,000 tips

25 December 2026 JST · aioi 0.1.61-dev · snapshot `02519205` · measured `6d9153ef` · final `32e48f84`

M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§3, 6–9, 12–13, 15–16 · RQ-04–06, RQ-08–12, RQ-16–18, RQ-20

**The integrated CLI used less wall and CPU time in 16/16 fixed-work pairs.**
At 2.4 million evaluations the median paired wall savings were 18.19–26.60%
on DNA and 12.63–12.88% on AA. Longer pairs saved 12.10–13.58% and
24.19–25.63% respectively. All fitted results matched. Peak RSS rose on AA.

**Keep the timed handoff experimental and off by default.** In a separate
one-hour comparison, `0.975` improved the verified joint log likelihood J
on four inputs, tied on one and lost on one. RF improved twice, tied twice
and worsened twice. All searches stopped on a budget. None establishes
convergence.

## Inputs and measurement

The [two simulated families](complex-inputs-20261225.md) each have 10,000
tips in 1,000 species. Mosaic moves clades across the species root. Skew
concentrates copy bursts in a few species. Within each family, DNA and AA
share the same truth, start and mapping. Gaps mask about 3.6% of cells.
DNA uses GTR+R4 at 1,536 sites and 1,536 distinct patterns. AA uses LG+R4
at 768 sites and 768 patterns. Only the schedule trials add the older,
ungapped [X1-B DNA and X1-A AA controls](scale-step-linux-20261225.md#fitted-states)
at the same sizes.

J is log sequence likelihood plus log summed reconciliation likelihood,
with zero parameter prior. Higher is better within a case. RF is the raw
symmetric difference between the returned and true sets of 9,997 nontrivial
unrooted splits. Lower is better. Start RF is 602 for Mosaic, 626 for Skew,
128 for X1-B and 122 for X1-A. Use `truth_rf` or the first entry of
`RF_to_truth_and_start`. The other distance measures change from the start.

Each Shirokane `mjobs` task bound eight physical Intel Xeon 6966P-C cores
on a shared node. GCC 13.2 Release ran eight aioi threads. GNU time
measured process wall from launch through exit, CPU as user plus system
seconds and peak RSS in KiB. Jobs could overlap. The
[sanitized receipt](refine-linux-20261225.json) covers **102 tasks and 222
processes**. All returned feasible exit 6. There were no missing runs,
failures, external timeouts or unexpected stops. The largest absolute
final verification difference was below 1.79 × 10⁻¹⁰ (`abs(final_diff) < 1e-6`).

## Fixed work

A is always unpatched `08c625a9`, with the same production files as
[`fc6f4930`](complex-linux-20261225.md). Its inherited-environment CLI
matches the prior `confirm` probe. B adds the changes named below.
All use automatic η with the handoff option omitted. Across 84 tasks,
**88/88 measured pairs** and two warm-up pairs matched exactly on scores,
work ledger, rates, fitted model, ordered trace, Newick including branch
lengths, RF and final verification. All 180 processes stopped on
`max-evaluations` with transfer T > 0 and η = 0.

Tables show **A / B**. Each `stats` array gives the two arm medians,
the median within-pair B/A ratio and the number of lower B values.
Saved is 100 × (1 − median ratio). A negative saving is a slowdown.
Wins count lower B wall times. Peak GiB uses the actual maximum RSS per
arm from `max_gib` (KiB / 1,048,576). Warm-ups enter the output checks
only. All measured pairs are included.

### verifyall · 2,400,000 evaluations

Three fresh sequential pairs ran in separate allocations per case, BA,
AB, BA on Mosaic and AB, BA, AB on Skew. No warm-up. Each ran two rounds,
scoring 19,997 root candidates twice. The four cases below made 38, 38, 36 and 37 SPR
moves respectively.

| Case | Wall s | Saved | Wins | CPU s | CPU saved | Peak GiB | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 326.98 / 239.99 | +26.60% | 3/3 | 1187.44 / 1055.99 | +11.04% | 3.238 / 3.198 | -4920761.067363706 | 594 |
| Skew DNA | 298.71 / 245.05 | +18.19% | 3/3 | 1160.99 / 1056.93 | +9.28% | 3.195 / 3.194 | -4865639.183608733 | 614 |
| Mosaic AA | 508.36 / 410.01 | +12.63% | 3/3 | 2055.43 / 1784.72 | +14.15% | 6.278 / 6.377 | -4274054.577854063 | 576 |
| Skew AA | 497.29 / 436.93 | +12.88% | 3/3 | 2343.13 / 2032.08 | +13.27% | 6.294 / 6.356 | -4212256.369082659 | 610 |

On Mosaic AA the arm medians imply 19.35% saved. The three actual wall
pairs were 511.03 / 477.85, 508.36 / 410.01 and 442.52 / 386.64 s,
giving **12.63%** median paired savings. In this series
`other_core_seconds` ranged from 25.67 to 1,329.73 s per process.
Load and CPU utilization varied. The DNA CPU reductions were smaller
than the elapsed reductions.

### verifydeep · 11,200,000 DNA or 8,800,000 AA evaluations

One fresh pair per case ran BA on Mosaic and AB on Skew, without warm-up.
DNA completed 18 rounds with 359,946 root candidates and AA completed 15
with 299,955. These single observations give no estimate of repeatability.

| Case | Wall s | Saved | Wins | CPU s | CPU saved | Peak GiB | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 1327.22 / 1166.61 | +12.10% | 1/1 | 5297.91 / 4957.30 | +6.43% | 3.348 / 3.346 | -4898621.111245251 | 212 |
| Skew DNA | 1244.31 / 1075.33 | +13.58% | 1/1 | 5138.99 / 4870.79 | +5.22% | 3.319 / 3.315 | -4840925.683051094 | 292 |
| Mosaic AA | 2028.61 / 1537.93 | +24.19% | 1/1 | 8868.56 / 6741.12 | +23.99% | 6.304 / 6.342 | -4249494.291657999 | 268 |
| Skew AA | 1970.37 / 1465.38 | +25.63% | 1/1 | 8980.34 / 6831.58 | +23.93% | 6.262 / 6.322 | -4186054.6387027465 | 318 |

### Where time changed

Selected [inclusive elapsed seconds](../../src/numerics/timing.cpp#L99)
show arm medians and paired savings. Columns use `sequence_parameter_fit`,
`branch_optimization`, `branch_coordinate_verify`, `edge_outside` and
`spr_midpoint_scoring`. Dashes omit phases outside the focus of that row.
Scopes nest and workers overlap. Do not add these counters. DNA outside
timing now includes normalization.

| Series | Case | Sequence fit | Branches | Coordinate check | Outside | SPR midpoint |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| verifyall | Mosaic DNA | 101.5 / 76.9 (+24.24%) | 135.5 / 80.5 (+40.60%) | 57.9 / 26.6 (+54.07%) | 23.1 / 6.3 (+72.52%) | — |
| verifyall | Skew DNA | 98.4 / 77.6 (+20.67%) | 127.7 / 85.1 (+31.74%) | 50.8 / 31.1 (+34.52%) | 23.0 / 7.1 (+69.38%) | — |
| verifyall | Mosaic AA | — | — | — | — | 92.0 / 43.6 (+58.13%) |
| verifyall | Skew AA | — | — | — | — | 96.1 / 43.0 (+55.85%) |
| verifydeep | Mosaic DNA | 266.9 / 234.5 (+12.15%) | 402.3 / 273.2 (+32.09%) | 118.1 / 80.0 (+32.26%) | 95.8 / 31.7 (+66.93%) | — |
| verifydeep | Skew DNA | 279.0 / 241.2 (+13.54%) | 393.5 / 260.5 (+33.80%) | 113.9 / 74.4 (+34.73%) | 92.5 / 27.1 (+70.75%) | — |
| verifydeep | Mosaic AA | — | — | — | — | 762.1 / 292.3 (+61.65%) |
| verifydeep | Skew AA | — | — | — | — | 751.2 / 308.3 (+58.95%) |

## Isolating the changes

The same case and evaluation cap gave the same scientific result across
all builds. Use the two integrated tables above for those J and RF values.
The four additional case and cap combinations are below. On Mosaic the
short search stopped one evaluation below its cap in both arms.

| Case | Cap | Evaluations | J | RF |
| --- | ---: | ---: | ---: | ---: |
| Mosaic DNA | 655,360 | 655,359 | -4985434.060902523 | 602 |
| Skew DNA | 655,360 | 655,360 | -4926060.893182711 | 626 |
| Mosaic DNA | 5,600,000 | 5,600,000 | -4907321.003553549 | 522 |
| Skew DNA | 5,600,000 | 5,600,000 | -4848363.020355393 | 542 |

### LG midpoint reuse

`lgfirst` and `lgdeep` add only [`lg_midpoint_reuse`](lg-midpoint-reuse-20261225.md).
It reuses projections during eligible radius-four LG+R4 SPR scans.
`spr_midpoint_scoring` fell by 53.72% and 55.61% on Mosaic and Skew AA at
2.4 million, then by 63.68% and 57.76% at 8.8 million. The DNA controls
moved in opposite directions. The [local adoption checks](lg-midpoint-reuse-adoption-20261225.md)
covered exact move scores, cancellation and allocation recovery. Their
sequence replays excluded reconciliation.

| Series | Case | Cap | Wall s | Saved | Wins | CPU s | CPU saved | Peak GiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| lgfirst | Mosaic DNA | 2,400,000 | 306.57 / 327.72 | -6.90% | 0/1 | 1175.35 / 1173.36 | +0.17% | 3.193 / 3.192 |
| lgfirst | Skew DNA | 2,400,000 | 289.13 / 287.40 | +0.60% | 1/1 | 1149.32 / 1152.19 | -0.25% | 3.192 / 3.195 |
| lgfirst | Mosaic AA | 2,400,000 | 453.68 / 397.44 | +10.60% | 3/3 | 2043.20 / 1815.15 | +11.16% | 6.277 / 6.336 |
| lgfirst | Skew AA | 2,400,000 | 476.86 / 440.44 | +7.64% | 3/3 | 2339.53 / 2136.28 | +8.36% | 6.292 / 6.314 |
| lgdeep | Mosaic AA | 8,800,000 | 2033.25 / 1504.07 | +26.03% | 1/1 | 8728.83 / 6724.99 | +22.96% | 6.308 / 6.348 |
| lgdeep | Skew AA | 8,800,000 | 1979.66 / 1525.62 | +22.94% | 1/1 | 9137.60 / 7189.25 | +21.32% | 6.262 / 6.320 |

### DNA fitting, branches and edge control

`dnafirst` adds only [`dna_fit_branch`](dna-fit-branch-20261225.md).
`fitonly` isolates [`dna_fit_isolated`](dna-fit-isolated-20261225.md).
The inherited results were essentially flat. A later `nm` check found no
`combine_dna` in the `dnafirst` probe. Inherited
`CXXFLAGS=-I/usr/local/include` blocked the required ordered Release
definition. Only the two `dnafirst` tasks at 655,360 had a warm-up pair
each, followed by three measured pairs in the same allocation.

`dnaclean` and `fitclean` repeated the respective patches with `CXXFLAGS`
unset in **both** fresh builds. The definition and symbol appeared.
The baseline binary also changed, so compare within each series.
`dnaclean` won all six DNA pairs. Median paired `edge_outside` savings
were 70.15% and 69.86%. Fitting alone was less consistent. At 2.4 million
on Mosaic `fitclean` saved 10.48% CPU but took 5.09% longer on the clock.

`edge` tested [`dna_edge_ordered`](dna-edge-ordered-20261225.md) separately.
Its DNA `edge_derivatives` savings were 10.62% and 10.91%, yet wall time
rose on all three Mosaic pairs and fell on all three Skew pairs. This
patch was not adopted.

| Series | Case | Cap | Wall s | Saved | Wins | CPU s | CPU saved | Peak GiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dnafirst | Mosaic DNA | 655,360 | 98.07 / 97.71 | +0.37% | 2/3 | 369.03 / 369.14 | -0.03% | 2.694 / 2.696 |
| dnafirst | Mosaic DNA | 2,400,000 | 306.65 / 308.41 | +0.23% | 2/3 | 1175.37 / 1172.54 | -0.14% | 3.194 / 3.196 |
| dnafirst | Skew DNA | 655,360 | 110.17 / 115.06 | -4.44% | 1/3 | 422.13 / 419.59 | +0.60% | 2.697 / 2.697 |
| dnafirst | Skew DNA | 2,400,000 | 286.41 / 284.58 | +2.27% | 2/3 | 1153.11 / 1154.38 | -0.60% | 3.195 / 3.195 |
| dnafirst | Mosaic AA | 2,400,000 | 438.47 / 436.81 | +0.38% | 1/1 | 2027.83 / 2018.50 | +0.46% | 6.274 / 6.274 |
| dnafirst | Skew AA | 2,400,000 | 462.82 / 462.09 | +0.16% | 1/1 | 2292.11 / 2266.84 | +1.10% | 6.254 / 6.257 |
| fitonly | Mosaic DNA | 2,400,000 | 300.52 / 303.94 | -1.43% | 1/3 | 1174.68 / 1181.99 | -0.02% | 3.196 / 3.197 |
| fitonly | Mosaic DNA | 5,600,000 | 710.31 / 702.05 | +1.16% | 1/1 | 2597.22 / 2647.50 | -1.94% | 3.275 / 3.274 |
| fitonly | Skew DNA | 2,400,000 | 308.38 / 305.16 | +1.04% | 3/3 | 1150.67 / 1153.56 | -0.06% | 3.194 / 3.195 |
| fitonly | Skew DNA | 5,600,000 | 653.10 / 669.43 | -2.50% | 0/1 | 2483.28 / 2475.79 | +0.30% | 3.286 / 3.285 |
| dnaclean | Mosaic DNA | 2,400,000 | 319.17 / 243.67 | +23.54% | 3/3 | 1176.75 / 1050.61 | +10.72% | 3.196 / 3.195 |
| dnaclean | Skew DNA | 2,400,000 | 310.44 / 248.32 | +20.07% | 3/3 | 1163.15 / 1051.40 | +10.14% | 3.193 / 3.193 |
| dnaclean | Mosaic AA | 2,400,000 | 435.13 / 451.31 | -3.72% | 0/1 | 2021.55 / 2018.04 | +0.17% | 6.276 / 6.273 |
| dnaclean | Skew AA | 2,400,000 | 467.63 / 468.03 | -0.09% | 0/1 | 2285.59 / 2289.42 | -0.17% | 6.253 / 6.254 |
| fitclean | Mosaic DNA | 2,400,000 | 297.82 / 305.45 | -5.09% | 1/3 | 1180.19 / 1051.95 | +10.48% | 3.197 / 3.196 |
| fitclean | Mosaic DNA | 5,600,000 | 783.58 / 748.00 | +4.54% | 1/1 | 2666.75 / 2477.40 | +7.10% | 3.358 / 3.295 |
| fitclean | Skew DNA | 2,400,000 | 287.30 / 284.12 | +2.03% | 3/3 | 1140.16 / 1042.57 | +8.56% | 3.197 / 3.194 |
| fitclean | Skew DNA | 5,600,000 | 644.53 / 624.76 | +3.07% | 1/1 | 2436.76 / 2292.74 | +5.91% | 3.300 / 3.310 |
| edge | Mosaic DNA | 2,400,000 | 314.67 / 325.35 | -4.56% | 0/3 | 1173.14 / 1174.81 | -0.20% | 3.197 / 3.195 |
| edge | Skew DNA | 2,400,000 | 305.89 / 283.29 | +5.50% | 3/3 | 1169.84 / 1146.95 | +1.71% | 3.193 / 3.194 |
| edge | Mosaic AA | 2,400,000 | 470.49 / 473.60 | -0.66% | 0/1 | 2088.14 / 2103.32 | -0.73% | 6.274 / 6.275 |
| edge | Skew AA | 2,400,000 | 659.12 / 664.72 | -0.85% | 0/1 | 2318.88 / 2316.31 | +0.11% | 6.256 / 6.256 |

### Combined builds before the wall option

`jointfit` and `jointdeep` combine `lg_midpoint_reuse`, `dna_fit_branch`
and [`ordered_release_include`](ordered-release-include-20261225.md).
The [DNA adoption](dna-fit-branch-adoption-20261225.md) covers ordered
FreeRate work, branch verification and outside updates. The CMake change
admits only the exact additional cached string `-I/usr/local/include`
with GCC 13 and AVX20 enabled. GNU Linux Release, `-O3 -DNDEBUG` and
sanitizers off remain required. Arbitrary flags do not qualify. The
original include stayed in both arms.

| Series | Case | Cap | Wall s | Saved | Wins | CPU s | CPU saved | Peak GiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| jointfit | Mosaic DNA | 2,400,000 | 301.78 / 242.60 | +19.10% | 3/3 | 1171.90 / 1048.65 | +10.52% | 3.195 / 3.197 |
| jointfit | Skew DNA | 2,400,000 | 316.06 / 251.50 | +20.43% | 3/3 | 1167.07 / 1061.08 | +8.99% | 3.193 / 3.193 |
| jointfit | Mosaic AA | 2,400,000 | 475.11 / 404.63 | +14.83% | 3/3 | 2058.54 / 1772.32 | +13.90% | 6.275 / 6.339 |
| jointfit | Skew AA | 2,400,000 | 487.48 / 439.47 | +9.85% | 3/3 | 2336.46 / 2071.86 | +11.13% | 6.251 / 6.310 |
| jointdeep | Mosaic DNA | 11,200,000 | 1409.62 / 1165.85 | +17.29% | 1/1 | 5305.01 / 4873.41 | +8.14% | 3.307 / 3.307 |
| jointdeep | Skew DNA | 11,200,000 | 1448.33 / 1208.05 | +16.59% | 1/1 | 5130.55 / 4851.98 | +5.43% | 3.361 / 3.385 |
| jointdeep | Mosaic AA | 8,800,000 | 2161.84 / 1642.13 | +24.04% | 1/1 | 9107.76 / 7002.01 | +23.12% | 6.307 / 6.349 |
| jointdeep | Skew AA | 8,800,000 | 1933.48 / 1478.79 | +23.52% | 1/1 | 8961.19 / 6934.42 | +22.62% | 6.260 / 6.324 |

`verifyall` and `verifydeep` add `dtlx_boundary_share` with its default
inactive. They and `etahour` use the same integrated probe. Each build
comparison has its own baseline runs. Subtracting savings across series
cannot isolate a further effect.

## Matched wall schedules

Each series ran **the probe for every policy**, including default.
Within each case and series, policies ran once each, sequentially on one
node with the same wall allowance. Order rotated across cases. The cap was
10¹² evaluations per search, including up to 750 billion at the η-zero
boundary. All 42 returned exit 6 on `max-wall-seconds`.
Work, elapsed time and opportunities to finish a move differed. Compare
each policy only with its own series default. Do not pool defaults.

The experimental [`--dtlx-boundary-wall-fraction F`](../file_formats.md#experimental-dtlx-boundary-handoff)
sets a local target F × wall allowance from analysis entry, including setup.
It changes scheduling only. The DTLX likelihood stays the same. The η = 0
boundary can end naturally. `reached` means the search observed the local
deadline. In these runs each such stop led from `dtlx_eta0_boundary` to
`dtlx_handoff_eta`, a profile of the incumbent root with fixed lengths,
topology and duplication, transfer and loss rates. The separate
`dtlx_main` stage can improve J without completing a joint fit.

Tables give final verified J, ΔJ and ΔRF relative to the row's own default,
final transfer T and returned η. **Done** shows the completed handoff
profile's best η. Each positive accepted gain had one charged full-tree
check. A best value of zero retained the incumbent. **Cut** shows an
interrupted, unverified trial best that did not replace η = 0. **None**
means no extra handoff profile. Main reports entry and joint fits
started/completed. Default omits the counters, shown as n/a if main ran.
The ledger records search evaluations. ΔJ uses unrounded scores.
A dash under Reached denotes a default run without a local deadline.
Read final η for the verified return, which can differ from the profile
best after main fitting or an interruption.

### etahour · 3,600 s · integrated probe

`0.975` targets 3,510 s. This example reserves a nominal 90 s for
profiling and main search. The actual time left can vary, and the default
sets no fraction.

| Case | Policy | Reached | J | ΔJ | RF (Δ) | T | Profile and best η | Final η | Main | Evaluations |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | default | — | -4897712.456303356 | 0 | 134 (0) | 0.00879083 | none | 0 | no | 46,130,523 |
| Mosaic DNA | 0.975 | yes | -4897585.780407622 | +126.676 | 132 (-2) | 0.00878458 | done 0.00459704 | 0.00459704 | yes 0/0 | 47,444,197 |
| Skew DNA | default | — | -4839961.608195885 | 0 | 240 (0) | 0.00009304 | none | 0 | no | 48,704,262 |
| Skew DNA | 0.975 | yes | -4839980.076318951 | -18.468 | 244 (+4) | 0.00009304 | done 0 | 0 | yes 0/0 | 47,568,670 |
| Mosaic AA | default | — | -4247893.641300875 | 0 | 138 (0) | 0.00873629 | none | 0 | no | 26,479,065 |
| Mosaic AA | 0.975 | yes | -4247795.132318751 | +98.509 | 142 (+4) | 0.00873629 | done 0.00520010 | 0.00520010 | yes 0/0 | 25,444,939 |
| Skew AA | default | — | -4184607.941196928 | 0 | 284 (0) | 0.00016027 | none | 0 | no | 25,972,956 |
| Skew AA | 0.975 | yes | -4184564.9820632916 | +42.959 | 284 (0) | 0.00016027 | done 0.00274365 | 0.00274365 | yes 0/0 | 25,908,905 |
| X1-B DNA | default | — | -6647158.920293257 | 0 | 4 (0) | 0 | none | 0.49543539 | yes n/a | 2,149,401,924 |
| X1-B DNA | 0.975 | no | -6647158.920293257 | 0 | 4 (0) | 0 | none | 0.49543539 | yes 2/2 | 2,182,041,924 |
| X1-A AA | default | — | -4209390.601622002 | 0 | 8 (0) | 0 | none | 0 | no | 370,041,077 |
| X1-A AA | 0.975 | yes | -4209057.47027464 | +333.131 | 6 (-2) | 0 | done 0.52948255 | 0.52948255 | yes 0/0 | 349,392,492 |

Five deadlines triggered and **5/5 profiles completed**. Four accepted
positive η. Skew DNA retained zero. All five entered main and **zero
joint fits started or completed** there. On X1-B DNA both policies had
already left the boundary naturally on `free-rate-small-continuous-gain`.
At `0.975` it ended after 2,354.35 s, `reached` was false and both main
fits completed. The two policies tied on J and RF despite different work.

Overall J improved/tied/fell in **4/1/1** and RF improved/tied/worsened
in **2/2/2**. Mosaic AA gained 98.509 in J while RF rose from 138 to 142.
Skew DNA lost 18.468 and RF rose from 240 to 244. All four complex cases
retained T > 0. The two X1 controls returned T = 0. On X1-A AA, η rose to
0.52948255 and RF fell from 8 to 6. Timing variation alone can change
search progress. One observation per policy cannot establish a general
improvement, an optimal share or a biological explanation for X1.

### etafirst · 1,200 s · handoff patch alone

The [`dtlx_boundary_share` trial](dtlx-boundary-share-20261225.md)
compared default with `0.4` and `0.7` (480 and 840 s). The six defaults
stayed at the boundary. All 12 timed profiles completed and accepted
positive η. All 12 runs entered main. All eight Mosaic and Skew comparisons lost J and worsened
RF. At T = 0 both X1-B DNA trials completed two main fits, gained about
918 in J and kept RF 4. X1-A AA improved RF but lost J at `0.4` with
T = 0.1. At `0.7` it gained J but worsened RF with T = 0.

| Case | Policy | Reached | J | ΔJ | RF (Δ) | T | Profile and best η | Final η | Main | Evaluations |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | default | — | -4899343.120309399 | 0 | 276 (0) | 0.00903768 | none | 0 | no | 9,276,252 |
| Mosaic DNA | 0.4 | yes | -4906577.694788311 | -7,234.574 | 530 (+254) | 0.00926637 | done 0.04193906 | 0.04193906 | yes 0/0 | 4,934,623 |
| Mosaic DNA | 0.7 | yes | -4901976.768193004 | -2,633.648 | 454 (+178) | 0.00914507 | done 0.03461113 | 0.03461113 | yes 0/0 | 7,040,625 |
| Skew DNA | default | — | -4841123.871733745 | 0 | 304 (0) | 0.00010291 | none | 0 | no | 9,747,343 |
| Skew DNA | 0.4 | yes | -4847137.78835041 | -6,013.917 | 536 (+232) | 0.00008982 | done 0.04807367 | 0.04807367 | yes 0/0 | 5,473,217 |
| Skew DNA | 0.7 | yes | -4843280.2768260315 | -2,156.405 | 478 (+174) | 0.00012253 | done 0.03914401 | 0.03914401 | yes 0/0 | 7,361,129 |
| Mosaic AA | default | — | -4254513.962349465 | 0 | 446 (0) | 0.00924254 | none | 0 | no | 5,526,417 |
| Mosaic AA | 0.4 | yes | -4265451.758648693 | -10,937.796 | 546 (+100) | 0.10000000 | done 0.04018342 | 0.04018342 | yes 0/0 | 3,516,002 |
| Mosaic AA | 0.7 | yes | -4260006.272261432 | -5,492.310 | 522 (+76) | 0.00931566 | done 0.03946147 | 0.03946147 | yes 0/0 | 4,624,864 |
| Skew AA | default | — | -4194170.3039304838 | 0 | 528 (0) | 0.00005789 | none | 0 | no | 4,538,008 |
| Skew AA | 0.4 | yes | -4207306.681069182 | -13,136.377 | 590 (+62) | 0.10000000 | done 0.04808853 | 0.04808853 | yes 0/0 | 3,151,419 |
| Skew AA | 0.7 | yes | -4195938.41666388 | -1,768.113 | 548 (+20) | 0.00005582 | done 0.04569810 | 0.04569810 | yes 0/0 | 3,937,670 |
| X1-B DNA | default | — | -6648076.695978306 | 0 | 4 (0) | 0 | none | 0 | no | 572,183,311 |
| X1-B DNA | 0.4 | yes | -6647158.921047819 | +917.775 | 4 (0) | 0 | done 0.47360654 | 0.49542816 | yes 2/2 | 125,727,435 |
| X1-B DNA | 0.7 | yes | -6647158.920296208 | +917.776 | 4 (0) | 0 | done 0.47362157 | 0.49542816 | yes 2/2 | 302,899,200 |
| X1-A AA | default | — | -4209390.601622002 | 0 | 8 (0) | 0 | none | 0 | no | 41,401,077 |
| X1-A AA | 0.4 | yes | -4221379.668000511 | -11,989.066 | 4 (-4) | 0.10000000 | done 0.53626380 | 0.53626380 | yes 0/0 | 3,499,307 |
| X1-A AA | 0.7 | yes | -4209056.1317643095 | +334.470 | 10 (+2) | 0 | done 0.52996642 | 0.52996642 | yes 0/0 | 7,996,250 |

### etalate · 1,200 s · same handoff-only probe

The `0.96` target left 48 nominal seconds after 1,152 s. All six timed
runs hit the local deadline. Only three profiles completed. On Mosaic AA the profile
finished and passed verification, but its stage ended at the global wall
stop before main. Mosaic DNA, Skew DNA and Skew AA retained
η = 0 after interruptions. Only the two X1 controls reached main. Both gained J
at T = 0 and tied RF. Neither began a joint fit.

| Case | Policy | Reached | J | ΔJ | RF (Δ) | T | Profile and best η | Final η | Main | Evaluations |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | default | — | -4899343.117631627 | 0 | 276 (0) | 0.00903768 | none | 0 | no | 9,276,674 |
| Mosaic DNA | 0.96 | yes | -4899343.133328312 | -0.016 | 276 (0) | 0.00903768 | cut 0.01942243 | 0 | no | 9,275,885 |
| Skew DNA | default | — | -4840881.932294594 | 0 | 292 (0) | 0.00010291 | none | 0 | no | 10,357,327 |
| Skew DNA | 0.96 | yes | -4841116.922034054 | -234.990 | 304 (+12) | 0.00010291 | cut 0.01764567 | 0 | no | 9,839,452 |
| Mosaic AA | default | — | -4255153.967522855 | 0 | 444 (0) | 0.00924254 | none | 0 | no | 5,380,238 |
| Mosaic AA | 0.96 | yes | -4255624.509893762 | -470.542 | 472 (+28) | 0.00924254 | done 0.03563648 | 0.03563648 | no | 5,202,670 |
| Skew AA | default | — | -4190388.882533082 | 0 | 492 (0) | 0.00005789 | none | 0 | no | 5,704,188 |
| Skew AA | 0.96 | yes | -4190403.2444031127 | -14.362 | 490 (-2) | 0.00005789 | cut 0.03908176 | 0 | no | 5,503,209 |
| X1-B DNA | default | — | -6648076.696039062 | 0 | 4 (0) | 0 | none | 0 | no | 407,584,349 |
| X1-B DNA | 0.96 | yes | -6647711.569229503 | +365.127 | 4 (0) | 0 | done 0.47362157 | 0.47362157 | yes 0/0 | 403,900,182 |
| X1-A AA | default | — | -4209390.601622002 | 0 | 8 (0) | 0 | none | 0 | no | 37,561,077 |
| X1-A AA | 0.96 | yes | -4209057.819324086 | +332.782 | 8 (0) | 0 | done 0.52948255 | 0.52948255 | yes 0/0 | 35,557,804 |

The [adoption checks](dtlx-boundary-share-adoption-20261225.md) also
found that a partial fit can change η while `eta_estimated` is false
and that a seed deadline can leave an earlier boundary stop reason.
Read the returned model, `reached` and stage ledger together. In a separate local
90 s trial, `0.4` lost J twice.

### Clocks and resources in execution order

Read each cell in the indicated run order from `i`. **Over** is search
time beyond the global allowance, including in-flight work. **Verify**
is the additional independent final check from `wall_budget`. Process
wall also includes launch, reporting and exit. The largest RSS was
12,081,404 KiB (11.522 GiB) on X1-B DNA at `0.4`, compared with at most
6,686,720 KiB (6.377 GiB) across fixed work.

| Series | Case | Run order | Over s | Verify s | Wall s | CPU s | Peak GiB |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| etafirst | Mosaic DNA | default / 0.4 / 0.7 | 0.046 / 1.327 / 0.095 | 5.08 / 13.31 / 12.01 | 1207.63 / 1234.36 / 1231.70 | 4665.14 / 3151.65 / 3763.67 | 3.244 / 4.588 / 3.244 |
| etafirst | Skew DNA | 0.4 / 0.7 / default | 0.660 / 0.017 / 0.003 | 10.29 / 9.39 / 5.44 | 1227.08 / 1226.47 / 1207.51 | 3261.26 / 3905.91 / 4790.34 | 4.585 / 3.267 / 3.307 |
| etafirst | Mosaic AA | 0.7 / default / 0.4 | 0.026 / 0.125 / 1.949 | 16.27 / 9.49 / 16.94 | 1235.76 / 1211.76 / 1237.51 | 4589.62 / 5306.48 / 3701.53 | 6.305 / 6.302 / 7.760 |
| etafirst | Skew AA | default / 0.4 / 0.7 | 0.012 / 0.008 / 0.014 | 9.82 / 17.32 / 17.99 | 1211.57 / 1234.88 / 1235.55 | 4769.33 / 3530.52 / 4214.60 | 6.335 / 7.751 / 6.341 |
| etafirst | X1-B DNA | 0.4 / 0.7 / default | 0.541 / 0.661 / 0.363 | 3.33 / 3.44 / 2.83 | 1204.57 / 1204.77 / 1203.64 | 4289.30 / 5172.53 / 6148.53 | 11.522 / 11.510 / 11.108 |
| etafirst | X1-A AA | 0.7 / default / 0.4 | 0.008 / 0.117 / 0.268 | 5.48 / 4.14 / 12.13 | 1206.15 / 1204.67 / 1232.13 | 5475.53 / 6040.47 / 4379.29 | 6.334 / 7.169 / 7.759 |
| etalate | Mosaic DNA | default / 0.96 | 0.014 / 1.447 | 5.00 / 5.15 | 1207.54 / 1209.08 | 4830.47 / 4611.72 | 3.243 / 3.245 |
| etalate | Skew DNA | 0.96 / default | 2.426 / 0.027 | 5.40 / 5.41 | 1209.96 / 1207.13 | 4904.54 / 4962.45 | 3.223 / 3.220 |
| etalate | Mosaic AA | default / 0.96 | 0.004 / 2.741 | 9.78 / 15.62 | 1211.89 / 1228.27 | 5444.26 / 5376.45 | 6.299 / 6.300 |
| etalate | Skew AA | 0.96 / default | 0.520 / 0.037 | 9.65 / 10.69 | 1212.27 / 1212.63 | 5473.77 / 5795.41 | 6.261 / 6.260 |
| etalate | X1-B DNA | default / 0.96 | 0.042 / 0.010 | 3.03 / 4.45 | 1203.49 / 1205.45 | 5307.23 / 5363.27 | 11.101 / 11.090 |
| etalate | X1-A AA | 0.96 / default | 0.001 / 0.086 | 5.29 / 4.33 | 1205.92 / 1204.81 | 5869.64 / 5920.20 | 7.151 / 7.133 |
| etahour | Mosaic DNA | default / 0.975 | 0.015 / 0.060 | 5.23 / 13.27 | 3607.28 / 3629.42 | 16097.97 / 16935.87 | 3.495 / 3.441 |
| etahour | Skew DNA | 0.975 / default | 0.011 / 0.038 | 5.24 / 5.12 | 3611.33 / 3606.84 | 17159.84 / 17164.88 | 3.461 / 3.484 |
| etahour | Mosaic AA | default / 0.975 | 0.201 / 0.176 | 10.56 / 14.32 | 3612.80 / 3630.53 | 17296.59 / 16941.77 | 6.372 / 6.359 |
| etahour | Skew AA | 0.975 / default | 0.104 / 0.058 | 14.64 / 11.40 | 3629.96 / 3613.20 | 17749.12 / 17736.13 | 6.347 / 6.320 |
| etahour | X1-B DNA | default / 0.975 | 0.916 / 0.453 | 3.49 / 3.25 | 3605.09 / 3604.36 | 17848.19 / 18416.60 | 11.496 / 11.451 |
| etahour | X1-A AA | 0.975 / default | 0.032 / 0.047 | 5.78 / 4.68 | 3606.51 / 3605.21 | 16843.65 / 17074.08 | 7.199 / 7.158 |

## Provenance and reproduction

The [receipt](refine-linux-20261225.json) is a byte-for-byte copy,
429,764 bytes, SHA-256
`858fb08ae44319c080467a1f589b7d47fcba5aead1eb59cf3b503ef3c06cce8f`.
The 14 series below identify the lab builds. The Tests column gives
`test_count` per build. The receipt omits individual Linux test names.
Plain, probe and patch are SHA-256 prefixes. The JSON retains
full hashes, source inventories, plan digests, jobs, hosts, bound cores,
UTC starts and archive and process digests.

| Series | Build | Tasks | Tests | Flags | Plain | Probe | Patch |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| lgfirst | 137139758 | 8 | 3 | inherited | 4a7102b0d20f | 3470acbbd5ab | 1953068fac3a |
| lgdeep | 137141613 | 2 | 5 | inherited | 4a7102b0d20f | 3470acbbd5ab | 1953068fac3a |
| dnafirst | 137139809 | 10 | 5 | inherited | 4a7102b0d20f | 8c8e8cf97248 | bd80e8242dfc |
| fitonly | 137140827 | 8 | 5 | inherited | 4a7102b0d20f | 5396937e6c68 | 07eaba6ee452 |
| dnaclean | 137142487 | 8 | 5 | cleared | 028efea3e192 | 9caf5609cc23 | bd80e8242dfc |
| fitclean | 137142681 | 8 | 5 | cleared | 028efea3e192 | d39e43480b77 | 07eaba6ee452 |
| edge | 137143070 | 8 | 6 | verified include only | 4a7102b0d20f | 138590d548a6 | 3e2e9d5b40f2 |
| jointfit | 137143252 | 12 | 6 | verified include only | 4a7102b0d20f | a4fe8496cd5a | 455b0500890d |
| jointdeep | 137143923 | 4 | 6 | verified include only | 4a7102b0d20f | a4fe8496cd5a | 455b0500890d |
| verifyall | 137144861 | 12 | 7 | verified include only | 4a7102b0d20f | d6fb6a609796 | bf31c0f20570 |
| verifydeep | 137146618 | 4 | 7 | verified include only | 4a7102b0d20f | d6fb6a609796 | bf31c0f20570 |
| etafirst | 137139814 | 6 | 5 | inherited | 4a7102b0d20f | 48564e56b436 | 800fd8b490c2 |
| etalate | 137143272 | 6 | 6 | verified include only | 4a7102b0d20f | 48564e56b436 | 800fd8b490c2 |
| etahour | 137144402 | 6 | 6 | verified include only | 4a7102b0d20f | d6fb6a609796 | bf31c0f20570 |

* **Inventory.** The 84 fixed tasks give 176 measured processes plus
  four warm-ups. Another 18 tasks give 42 schedule processes. Summed
  process wall was 166,935.43 s and CPU 715,129.81 s. Overlapping jobs
  make these unsuitable as total turnaround time.
* **Receipt checks.** Independent recounts reproduced all 978 `stats`
  arrays, 44 pairs of RSS maxima, score sums, schedule deltas and stage
  charges. The 84 fixed records agree at each of 12 distinct case and
  cap combinations. The lab compared per-arm outputs. Fixed records
  store one shared scientific result per task and separate run metrics.
  Comparing raw Newick, model and trace files again requires the archives.
* **Source checks.** All 12 `o1check` source hashes, the final 132-file
  [production digest](refine-final-20261225.md#evidence-and-limits) and
  all 21 preserved specification entries match this copy. Substituting
  the recorded pre-fix likelihood hash also reproduces the earlier
  production digest. Reversing and replaying exact patch hunks in memory
  with the later Apple guard held constant reproduced all seven distinct
  normalized patch hashes. The integrated patch SHA-256 is
  `bf31c0f2057028e49c71e24445a115fe0c5ba35ab98532de761168fa09a70243`.
  Revision labels come from the supplied record.

### Build and run

1. Use the [complex generator](complex-inputs-20261225.md#reproduce-from-the-project-root)
   and the original [X1 fixtures](spr-root-trials-20261223/inputs.sha256)
   `large-x1-b-dna` and `large-x1-a-aa`. Match all five file hashes per
   folder under `inputs`. The six inventories match the
   [prior receipt](complex-linux-20261225.json). Start on `start.nwk`
   and reserve `truth.nwk` for RF.
2. Start with separate clean copies of the `08c625a9` archive. For B
   apply the named [original patches](../../benchmarks/streamed_spr/)
   using `patch -p1 -F0 < "$PATCH"` in the clean B tree. The integrated
   order is `lg_midpoint_reuse`, `dna_fit_branch`,
   `ordered_release_include`, `dtlx_boundary_share`.
   For `jointfit` and `jointdeep` omit the last. To reproduce `patch`,
   concatenate `diff -u` outputs for the changed files in alphabetical
   relative path order with labels `a/$file` and `b/$file`. Hash that
   stream, including the final LF. Hashing the original `-U0` patches
   gives different digests. This example uses pristine `A`, patched `B`
   and a file `FILES` listing the sorted keys of `source_inventory`.

```sh
export LC_ALL=C
set -e
while IFS= read -r file
do
  rc=0
  diff -u -L "a/$file" -L "b/$file" "$A/$file" "$B/$file" || rc=$?
  test "$rc" -eq 1 || exit 1
done < "$FILES" > combined.patch
sha256sum combined.patch
```

3. Use fresh C++20 CMake Release builds for both arms with GCC 13.2,
   CPU BEAGLE `615c85312953c7febffc0d79b213d060e5302412`, default SIMD
   dispatch and the flags above. Set `CXXFLAGS=-I/usr/local/include`
   for the inherited or verified include, or unset it for the clean pair
   before configuring. Use separate `BUILD` directories and the pinned
   source at `BG`.

```sh
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$BUILD" --parallel 4
```

4. Check the build hashes. Bind the recorded eight physical cores and
   replay each `runs` array or schedule index `i` in order.
   Use a fresh working directory with an empty `ml` subdirectory
   for each process. Set `BIN` to plain or probe as specified, `DIR` to
   the fixture, and `TYPE` and `MODEL` to `dna` and `GTR+R4` or `aa`
   and `LG+R4`. The two templates are `cli_dna` and `cli_aa`. Supply no
   positional arguments for fixed work or default. For a timed policy
   pass `--dtlx-boundary-wall-fraction "$F"` via `"$@"`.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
/usr/bin/time -v "$BIN" infer --species-tree "$DIR/species.nwk" \
  --gene-tree "$DIR/start.nwk" --mapping "$DIR/mapping.tsv" \
  --alignment "$DIR/alignment.fa" --datatype "$TYPE" --model "$MODEL" \
  --reconciliation DTLX --parameter-mode ml --threads 8 --seed 0 \
  --root-search all --root-support off --traceback-mode off \
  --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-batching on --nni-batching positive-start --sequence-seed off \
  --x-rate auto --max-evaluations "$CAP" --max-rounds 100000 \
  --max-wall-seconds "$WALL" --profile-timing ml/timing.json \
  --prefix ml/aioi --progress-log ml/progress.jsonl --progress-interval 10 \
  --freerate-scale-step off "$@"
```

| CAP | WALL in seconds |
| ---: | --- |
| 655,360 | 1,200 |
| 2,400,000 | 2,400 |
| 5,600,000 | 3,500 for fitonly and 3,800 for fitclean |
| 8,800,000 | 2,400 for lgdeep and 3,600 for jointdeep and verifydeep |
| 11,200,000 | 3,600 |
| 1,000,000,000,000 | 1,200 for etafirst or etalate, 3,600 for etahour |

Check feasibility, [exit and budget](../file_formats.md#inference-budgets),
verification and ordered outputs before comparing timing. These ceilings
do not describe uncapped performance.

## Release checks and separate JC regression

The [initial checks](refine-checks-20261225.md) for `6d9153ef` passed
91/91 macOS native Release, 116/116 including references twice, 7/7
selected ASan and UBSan CTests and the hierarchy self-test. A separate
uninstrumented AppleClang 21 arm64 O1 workspace test failed 3/3 times
(CTest exit 8), including once with contraction off. The
[diagnosis](refine-o1-20261225.md) reproduced the WAG+R4+I rounding
mismatch on `08c625a9`. Its first occurrence is unknown.

`32e48f84` [restricts specialized protein pruning](refine-o1-fix-20261225.md)
to verified schedules. Generic non-cherry pruning restored exact O1
agreement. The [final checks](refine-final-20261225.md) passed all three
unchanged O1 controls, 91/91 native, 116/116 with references twice,
8/8 selected ASan/UBSan CTests and the hierarchy self-test. No CTests
skipped. One Linux GNU time Python subtest skipped on macOS in each
reference pass. The five final clean builds emitted 100 compiler warnings
each. CMP0054 developer warnings remained. No sanitizer findings were
reported. The [forced Apple sanitizer configuration](dna-fit-branch-adoption-20261225.md#focused-checks)
had LG length differences on both sources and remains excluded.

Linux `o1check` job `137149410` passed the workspace check. Before and
after the Apple fix the Linux likelihood object (`72d27a7d79d5`) and
CLI (`d6fb6a609796`) were byte-identical. This is the measured integrated
probe for `verifyall`, `verifydeep` and `etahour`. The timings come from
`6d9153ef`. The check establishes binary identity with `32e48f84`.

The [registered macOS comparison](../../benchmarks/generax/README.md#reusable-five-method-report)
ran twice, [before](refine-checks-20261225.md#standing-five-method-comparison)
and [after the fix](refine-final-20261225.md#standing-five-method-comparison).
Each refresh verified **560/560 fresh fits** on all 112 JC DNA inputs.
Per refresh, missing, failed, partial, timed out, unavailable, late,
censored, imported and reused rows were each 0/560. All 560 tree hashes
and RF values matched between sessions. The following table uses only the
[final records](refine-final-20261225.json). RF here is normalized.
Means weight each of 20 families equally after averaging within family.
Maxima and evaluation ranges are per fit.

| Method | Success | Mean RF | Mean wall s | Mean CPU s | Mean peak MiB | Max peak MiB | Evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [GeneRax DL](refine-final-20261225.md#standing-five-method-comparison) | 112/112 | 0.1300 | 0.1826 | 0.1582 | 11.2784 | 12.22 | unavailable |
| [GeneRax DTL](refine-final-20261225.md#standing-five-method-comparison) | 112/112 | 0.0981 | 0.1904 | 0.1661 | 11.3243 | 12.33 | unavailable |
| [aioi DL](refine-final-20261225.md#standing-five-method-comparison) | 112/112 | 0.1336 | 0.2535 | 0.2373 | 7.6256 | 12.33 | 19,450–208,389 |
| [aioi DTL](refine-final-20261225.md#standing-five-method-comparison) | 112/112 | 0.1046 | 0.2377 | 0.2212 | 7.8474 | 12.16 | 19,781–170,953 |
| [aioi DTLX](refine-final-20261225.md#standing-five-method-comparison) | 112/112 | 0.0866 | 0.5863 | 0.5671 | 9.6172 | 15.28 | 42,007–272,374 |

These 6–20-gene regressions used one worker, seed 0, one run per method
and input, and a common 60 s process ceiling. aioi allowed 100 rounds
and 500,000 evaluations with the handoff off. GeneRax 2.1.3 used native
stopping and has no comparable counter. Actual work and time differed.
The JC suite cannot assess the large FreeRate paths or the timed option.
There was no GeneRax comparison at 10,000 tips and no publication.
