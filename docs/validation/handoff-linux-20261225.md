**[26 December 2026 JST · Final results for all six independent searches](handoff-endpoints-20261226.md)**

All six exited normally, including the three X1-A runs still in progress at the cutoff below.

# Linux DTLX handoff and search on 10,000 tips

25 December 2026 JST · aioi 0.1.62-dev · base `50fe0158` · production `0e412dae` · [evidence](handoff-linux-20261225.json) through 23:22:18 JST (14:22:18 UTC)

M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§3, 6–9, 11–13, 15–16 · RQ-04–06, RQ-08–12, RQ-16–18, RQ-20 · [Implementation status](../implementation_status.md)

**Production preserved all six fixed-work results.** At 2.4 million evaluations
it used less CPU in 6/6 pairs and less wall time in 4/6. The largest wall
reductions were on protein inputs. Mosaic and Skew DNA took 1.89% and 0.71%
longer. With a one-hour allowance, J rose on four cases, tied on one and
fell on one. RF improved on three, tied on one and worsened on two.

**The largest repeatable gains came from specific operations.** One full
fixed SPR round took 51.28% less wall time on high-rate DNA and 74.69% less
on LG. The synchronized build saved 53.28–66.41% on short positive-transfer
handoff replays. Those results apply to the work measured. The experimental
early joint fit improved both matched DNA replays but finished with lower J
and worse RF in three of four live searches. It remains outside production.

## What the numbers mean

The [six inputs](refine-linux-20261225.md#inputs-and-measurement) each
have 1,000 species and 10,000 genes. [Mosaic and Skew](complex-inputs-20261225.md)
have gaps and share trees and mappings across alphabets within family.
The [X1 controls](scale-step-linux-20261225.md#fitted-states) are ungapped.
DNA uses GTR+R4 with 1,536 sites and AA uses LG+R4 with 768. Every column
is a distinct pattern. Start RF is 602 for Mosaic, 626 for Skew, 128 for
X1-B DNA and 122 for X1-A AA.

* **J** adds the sum of per-site log sequence likelihoods (pattern counts
  included) to the log of the **sum over reconciliation histories**. The
  prior contribution is zero. Higher J is better within a case. A best
  individual history cannot replace that sum. X1 models discordance
  without identifying its cause.
* **RF** is raw unrooted Robinson–Foulds distance to truth, the symmetric
  difference of nontrivial split sets. Lower is better. Divide by 19,994
  for normalized RF. Use `truth_rf` or `RF[0]`. Distance to the original
  start is separate. Δ means B minus A before rounding.
* **A / B** always means baseline / candidate. Order reads left to right
  in consecutive pairs. Parentheses mark the single warm-up pair where
  present. Timing summaries exclude only warm-ups. Fixed-work
  equivalence checks include them. Task numbers index the [arrays below](#builds-and-reproduction).
* **Wall and CPU** are GNU time process seconds through exit and user plus
  system seconds. Peak is maximum measured process RSS per arm in GiB
  (KiB ÷ 1,048,576). Phase times are inclusive CLI seconds. They can nest
  and overlap across workers. Do not sum them.
* **Saved** beside each metric is 100 × (1 − median of within-pair B/A).
  Negative means slower. Wins count lower B wall times over measured
  pairs. Arm medians are shown separately. For example, the three LG
  full scans give 74.69% paired savings even though dividing the two wall
  medians gives 71.93%. No outlier was removed.

Shirokane `mjobs.q` ran GCC 13.2 C++20 Release on XFS scratch. Each
sequential pair shared one host and eight bound physical slots
(`-pe def_slot 8 -binding linear:8`). Jobs could overlap on shared nodes.
aioi used eight threads with OpenMP and BLAS each limited to one.
All identified hosts used Intel Xeon 6966P-C except `137202022.5` on
AMD EPYC 9654, reported separately. Independent long runs have no
paired speed estimate.

## Production against the base

### Matched work

`stable` compares `50fe0158` with `0e412dae` once per case. Each arm
stopped on `max-evaluations` (exit 6), using 2,400,000 evaluations except
2,399,999 on X1-A AA. Both completed two rounds on Mosaic and Skew and
four on X1. All returned T = 0.1 and η = 0. The wall handoff never fired
and the new wide-scan counters stayed zero. Phase is `sequence_parameter_fit`.

| Task and case | Order | Wall s | Saved | Wins | CPU s | Saved | Peak GiB | Phase s (saved) | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 Mosaic DNA | AB | 246.33 / 250.99 | -1.89% | 0/1 | 1056.44 / 1054.92 | +0.14% | 3.196 / 3.193 | 78.73 / 81.70 (-3.77%) | -4920761.067364 | 594 |
| 2 Skew DNA | BA | 323.84 / 326.13 | -0.71% | 0/1 | 1066.20 / 1024.67 | +3.90% | 3.196 / 3.204 | 144.17 / 128.88 (+10.61%) | -4865639.183609 | 614 |
| 3 Mosaic AA | AB | 469.62 / 442.10 | +5.86% | 1/1 | 1762.28 / 1609.18 | +8.69% | 6.337 / 6.340 | 153.80 / 132.52 (+13.84%) | -4274054.577854 | 576 |
| 4 Skew AA | BA | 450.79 / 386.31 | +14.30% | 1/1 | 2033.09 / 1641.00 | +19.29% | 6.314 / 6.315 | 165.44 / 121.88 (+26.33%) | -4212256.369083 | 610 |
| 5 X1-B DNA | AB | 366.63 / 352.50 | +3.85% | 1/1 | 1425.34 / 1351.89 | +5.15% | 3.344 / 3.326 | 137.36 / 120.06 (+12.60%) | -6662600.724338 | 62 |
| 6 X1-A AA | BA | 694.85 / 576.56 | +17.02% | 1/1 | 2671.17 / 2378.65 | +10.95% | 6.388 / 6.384 | 373.57 / 288.17 (+22.86%) | -4222936.500416 | 32 |

CPU savings were small on Mosaic DNA, where fitting itself took longer.
On Skew DNA fitting took less time but total wall increased. In both
pairs the recorded other-core activity was higher during B. These
single observations cannot separate shared load from changes in execution.

### One-hour search

`fitwall` (array `137210332`) uses the same builds with the existing
[default fraction](default-boundary-20261225.md) in both arms. All
one-hour series use one sequential pair per case without warm-up.
The 0.975 target is 3,510 s from analysis entry, leaving a nominal 90 s.
A common 3,600 s ceiling permits different work and consumed time.
Exit 6 here means a feasible partial result at `max-wall-seconds`.
Exit 0 means `free-rate-small-continuous-gain`. Process wall includes
in-flight work, verification, reporting and exit. The 30 wall stops across
all three series finished 4.29–35.43 s beyond the allowance. Root η and
final check are `root_eta_profile` and `final_verification`.

| Task and case | Order | J | ΔJ | RF | Final η | Evaluations | Exit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 Mosaic DNA | AB | -4897626.001868 / -4897619.287627 | +6.714 | 136 / 134 | 0.005012 / 0.004812 | 45,639,271 / 46,097,785 | 6 / 6 |
| 2 Skew DNA | BA | -4839999.526616 / -4840026.666782 | -27.140 | 230 / 236 | 0.000000 / 0.001582 | 46,356,641 / 44,032,822 | 6 / 6 |
| 3 Mosaic AA | AB | -4247810.908718 / -4247785.248038 | +25.661 | 144 / 140 | 0.005415 / 0.005000 | 24,622,137 / 26,054,819 | 6 / 6 |
| 4 Skew AA | BA | -4184587.943066 / -4184545.299353 | +42.644 | 288 / 282 | 0.003129 / 0.002700 | 24,959,452 / 27,717,239 | 6 / 6 |
| 5 X1-B DNA | AB | -6647158.920293 / -6647158.920293 | +0.000 | 4 / 4 | 0.495435 / 0.495435 | 2,049,561,924 / 2,415,356,086 | 6 / 0 |
| 6 X1-A AA | BA | -4209057.470275 / -4209056.250245 | +1.220 | 6 / 14 | 0.529483 / 0.529701 | 365,802,576 / 1,529,522,840 | 6 / 6 |

| Task and case | Wall s | CPU s | Peak GiB | Root η s | Final check s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 Mosaic DNA | 3626.09 / 3627.53 | 16219.80 / 17221.31 | 3.523 / 3.484 | 53.79 / 4.73 | 10.13 / 11.54 |
| 2 Skew DNA | 3611.80 / 3628.51 | 16473.69 / 15996.83 | 3.460 / 3.491 | 42.52 / 3.56 | 5.50 / 10.08 |
| 3 Mosaic AA | 3632.20 / 3632.76 | 16317.69 / 16319.26 | 6.370 / 6.373 | 54.67 / 4.38 | 16.06 / 16.88 |
| 4 Skew AA | 3630.62 / 3635.43 | 17668.38 / 16508.09 | 6.347 / 6.353 | 51.75 / 4.53 | 15.31 / 16.74 |
| 5 X1-B DNA | 3604.29 / 3128.64 | 16684.19 / 11646.00 | 11.535 / 11.483 | 7.52 / 9.46 | 3.26 / 3.26 |
| 6 X1-A AA | 3606.41 / 3606.27 | 17860.83 / 13350.46 | 7.198 / 7.022 | 0.31 / 0.34 | 5.62 / 5.50 |

Ten of twelve runs reached the local deadline. All ten finished their
η profile and entered main search. Nine accepted positive η. Skew DNA A
retained zero. None of the ten started a main joint fit. The four
positive-transfer cases spent 42.52–54.67 s in root η on A and 3.56–4.73 s on B.
Skew DNA still lost 27.140 in J and added six RF splits. X1-A gained
1.220 in J while RF rose from 6 to 14. Both X1 cases returned T = 0.

Both X1-B arms left the boundary naturally and completed two main
fits each. A stopped at the wall. B finished normally in 3,128.64 s
with the same J and RF. In total 11/12 returns were partial. These data
establish neither general accuracy gains nor convergence.

## Fixed-work trials

For each comparison the [receipt](handoff-linux-20261225.json) records
`diff = []`. Across 62 verified tasks, 108 measured pairs and 23 warm
pairs, A and B matched on scores, model, rates, Newick with lengths,
ordered trace digest, selected search counts, stop and RF. The tables
therefore print one J and RF per row. All 262 processes returned
partial results (exit 6), 250 on evaluations and 12 on rounds.

### Wide SPR certificates

A is the base and B adds only [wide_spr_certificates](wide-spr-certificates-20261225.md)
(T2, [adopted](wide-spr-certificates-adoption-20261225.md) in `d835a181`).
Use the [fixed controls](wide-spr-certificates-20261225.md#bounded-linux-reproduction)
with a fixed root and branches, radius zero, staging and batching off,
one round and η = 0 unless indicated. D/T/L is 1.84687/0/1.1681 for
DNA and 2.20077/0/1.564 for LG. DNA uses the high maximum rate 5197.90069
unless marked low. The receipt gives the exact four rates and weights.
Phase is `spr_midpoint_scoring`. A dash means no recorded midpoint time.

* C denotes `cert8`. Caps are 1,939,997 on DNA and 1,619,997 on AA.
  The pos control supplies `positive.json` with D/T/L 0.1/0.01/0.2.
  Low keeps the original four DNA rates (maximum 3.55097).
* R denotes `certrep`. R1–2 fund 20 panels at 6,419,997. R3–4 use
  `--x-rate fixed:0.4` with positive loss at 39,997. R5–6 use 1,619,997,
  including the shorter low DNA repeat. All C and R runs allow 2,400 s.

| Task and case | Order | Wall s | Saved | Wins | CPU s | Saved | Peak GiB | Phase s (saved) | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| C1 X1-B DNA base | (AB) BAABBA | 14.49 / 13.59 | +6.83% | 2/3 | 60.02 / 51.30 | +14.53% | 10.472 / 10.700 | 7.19 / 6.26 (+13.32%) | -6990942.630231 | 126 |
| C2 X1-A AA base | (AB) BAABBA | 26.53 / 20.36 | +25.03% | 3/3 | 88.59 / 55.41 | +37.50% | 6.634 / 6.441 | 13.24 / 7.05 (+48.70%) | -4368839.401831 | 120 |
| C5 X1-B DNA pos | AB | 37.20 / 37.33 | -0.35% | 0/1 | 126.70 / 125.94 | +0.60% | 10.888 / 10.889 | 10.26 / 9.26 (+9.72%) | -7002665.344711 | 126 |
| C6 X1-A AA pos | BA | 94.38 / 98.83 | -4.71% | 0/1 | 335.64 / 342.38 | -2.01% | 14.532 / 14.533 | 60.86 / 63.46 (-4.27%) | -4380627.891936 | 120 |
| C7 X1-B DNA low | AB | 17.07 / 17.65 | -3.40% | 0/1 | 42.01 / 42.58 | -1.36% | 10.470 / 10.471 | 7.15 / 6.62 (+7.44%) | -6977936.505329 | 126 |
| R1 X1-B DNA 20 | (AB) BAABBA | 26.27 / 17.35 | +31.21% | 3/3 | 111.98 / 55.08 | +51.34% | 10.474 / 10.705 | 18.35 / 9.04 (+45.85%) | -6990942.630231 | 126 |
| R2 X1-A AA 20 | (AB) BAABBA | 63.85 / 28.14 | +55.87% | 3/3 | 262.66 / 84.43 | +67.48% | 6.635 / 6.446 | 48.76 / 13.40 (+72.51%) | -4368839.401831 | 120 |
| R3 X1-B DNA η | AB | 50.53 / 49.92 | +1.21% | 1/1 | 54.18 / 53.38 | +1.48% | 2.485 / 2.485 | — | -6990585.957166 | 126 |
| R4 X1-A AA η | BA | 140.31 / 145.84 | -3.94% | 0/1 | 151.40 / 159.35 | -5.25% | 5.517 / 5.515 | — | -4368519.719035 | 120 |
| R5 X1-A AA pos | (BA) ABBAAB | 91.33 / 88.61 | +2.32% | 2/3 | 302.37 / 293.69 | +1.91% | 14.532 / 14.532 | 57.33 / 55.40 (+2.40%) | -4380627.891936 | 120 |
| R6 X1-B DNA low | (AB) BAABBA | 16.66 / 17.90 | -3.36% | 0/3 | 42.65 / 43.42 | -4.02% | 10.465 / 10.465 | 6.32 / 7.65 (-17.51%) | -6977936.505329 | 126 |

**Two timeouts remain in the denominator.** C3 and C4 were the long
positive-η controls. Grid Engine killed each task at its 5,400 s
`h_rt` (exit 137). Only elapsed times survived. Neither task supplied
an output archive, scores, RF, CPU, RSS or a verified arm order.
R3–4 are distinct short controls. In all, 5/7 C tasks and 6/6 R tasks
returned verified outputs.

| Job | Case | Recorded walls s | Reported / planned processes | Verified |
| --- | --- | ---: | ---: | ---: |
| 137169525.3 | X1-B DNA | 2404.18, 2404.42 | 2/8 | 0/8 |
| 137169525.4 | X1-A AA | 2405.92, 2405.73 | 2/8 | 0/8 |

For full unrestricted scans, `scanround` tasks 1–2 precede `scanrep`
tasks 1–2 and 3–4, DNA first within each block. Each model has three
pairs without warm-up. The caps were 410,000,000 evaluations and 10,000 s.
All 12 processes finished **one round with one accepted move** and
stopped on `max-rounds`. This is a fixed scan, far short of an ML fit.

| Task and case | Order | Wall s | Saved | Wins | CPU s | Saved | Peak GiB | Phase s (saved) | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| X1-B DNA | AB BA AB | 575.77 / 284.62 | +51.28% | 3/3 | 2753.64 / 601.08 | +78.04% | 10.521 / 10.750 | 521.16 / 230.17 (+56.66%) | -6990942.630231 | 126 |
| X1-A AA | BA AB BA | 2625.73 / 737.14 | +74.69% | 3/3 | 11602.45 / 1869.98 | +84.17% | 6.640 / 6.467 | 2534.47 / 652.29 (+77.19%) | -4368839.401831 | 120 |

DNA used 399,533,393 evaluations and LG 399,533,855. Both arms recorded
the same candidate and dominated-bound counts. LG reused conditional
bounds during measurement. `spr_lg_early_targets` counts early rejections
including targets the old ceiling could also reject. DNA reused scale
blocks on guarded high-rate intervals. Neither counter measures extra
eliminations or evaluations saved.

| Case and scope | SPR candidates | Dominated A = B | B early LG targets | B reused scale blocks |
| --- | ---: | ---: | ---: | ---: |
| DNA C1 | 1,920,001 | 1,916,006 | 0 | 480 |
| DNA R1 | 6,400,001 | 6,386,759 | 0 | 1,824 |
| DNA full | 399,513,396 | 398,704,439 | 0 | 119,808 |
| LG C2 | 1,600,001 | 1,599,090 | 1,561,813 | 0 |
| LG R2 | 6,400,001 | 6,396,199 | 6,284,934 | 0 |
| LG full | 399,513,858 | 399,247,519 | 392,448,118 | 0 |

Full DNA scans cost about 0.23 GiB extra peak RSS. The long LG pair
at 3,359.05 / 794.97 s is included. The pos, low and short η controls
had zero new counter activity and mixed timings. Low DNA was slower
in all four measured pairs across its two caps.

### Positive-transfer η replay

E (`eta8`) adds only [transfer_handoff_eta](transfer-handoff-eta-20261225.md)
(T1) to the base. S (`safeta`) compares the base to `45e68769`, with
T2, [T1](transfer-handoff-eta-adoption-20261225.md) and
[explicit worker synchronization](handoff-worker-sync-20261225.md).
These are two independent comparisons against the base. Their difference
does not isolate synchronization cost.

Use the final tree with branch lengths and D/T/L from each earlier
[etahour 0.975 return](refine-linux-20261225.md#etahour--3600-s--integrated-probe).
Start substitution parameters afresh with automatic η. With
`--max-evaluations 200 --max-wall-seconds 700 --dtlx-boundary-wall-fraction 1e-15`
each boundary handed off after the first score. Phase is `root_eta_profile`.

| Task and case | Order | Wall s | Saved | Wins | CPU s | Saved | Peak GiB | Phase s (saved) | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| E1 Mosaic DNA | (AB) BAABBA | 88.68 / 36.88 | +58.80% | 3/3 | 132.74 / 101.91 | +23.23% | 2.674 / 3.149 | 56.53 / 4.82 (+91.48%) | -4930585.570819 | 132 |
| E2 Skew DNA | (BA) ABBAAB | 58.07 / 18.01 | +68.78% | 3/3 | 68.74 / 44.31 | +35.65% | 2.675 / 3.059 | 42.57 / 3.24 (+92.38%) | -4871547.986928 | 244 |
| E3 Mosaic AA | (AB) BAABBA | 91.79 / 45.55 | +50.38% | 3/3 | 135.55 / 108.04 | +19.80% | 5.410 / 5.874 | 50.73 / 4.54 (+91.06%) | -4258732.039028 | 142 |
| E4 Skew AA | (BA) ABBAAB | 88.48 / 40.87 | +53.75% | 3/3 | 126.44 / 96.92 | +23.50% | 5.406 / 5.782 | 51.26 / 3.88 (+92.45%) | -4195803.050373 | 284 |
| E5 X1-B DNA | AB | 8.77 / 7.72 | +11.97% | 1/1 | 9.33 / 8.27 | +11.36% | 2.612 / 2.613 | 0.35 / 0.35 (-0.89%) | -6811990.009153 | 4 |
| E6 X1-A AA | BA | 12.79 / 12.68 | +0.86% | 1/1 | 13.68 / 13.56 | +0.88% | 5.345 / 5.345 | 0.41 / 0.41 (+1.03%) | -4214752.354256 | 6 |
| S1 Mosaic DNA | (AB) BAABBA | 91.40 / 37.57 | +58.70% | 3/3 | 136.65 / 105.30 | +22.95% | 2.675 / 3.138 | 57.24 / 4.51 (+92.14%) | -4930585.570819 | 132 |
| S2 Skew DNA | (BA) ABBAAB | 58.30 / 19.53 | +66.41% | 3/3 | 70.22 / 46.53 | +33.61% | 2.674 / 3.063 | 42.77 / 4.09 (+90.43%) | -4871547.986928 | 244 |
| S3 Mosaic AA | (AB) BAABBA | 91.16 / 42.59 | +53.28% | 3/3 | 134.57 / 106.48 | +20.82% | 5.409 / 5.871 | 50.67 / 4.09 (+91.94%) | -4258732.039028 | 142 |
| S4 Skew AA | (BA) ABBAAB | 87.71 / 40.86 | +53.54% | 3/3 | 128.97 / 99.28 | +22.93% | 5.407 / 5.778 | 51.40 / 3.79 (+92.61%) | -4195803.050373 | 284 |
| S5 X1-B DNA | AB | 7.01 / 6.95 | +0.86% | 1/1 | 7.88 / 7.81 | +0.89% | 2.613 / 2.612 | 0.28 / 0.28 (-1.34%) | -6811990.009153 | 4 |
| S6 X1-A AA | BA | 11.75 / 11.79 | -0.34% | 0/1 | 12.56 / 12.62 | -0.48% | 5.344 / 5.345 | 0.32 / 0.32 (+0.03%) | -4214752.354256 | 6 |

All profiles completed. The following values apply to both builds in
each series. A positive accepted η cost one full verification. Skew DNA
kept zero. Mosaic AA and X1-A used 199 charges and the others 200.

| Case | T | Profile evaluations | Returned η |
| --- | ---: | ---: | ---: |
| Mosaic DNA | 0.00878458 | 21 | 0.00459704 |
| Skew DNA | 0.00009304 | 17 | 0 |
| Mosaic AA | 0.00873629 | 19 | 0.00520010 |
| Skew AA | 0.00016027 | 20 | 0.00274365 |
| X1-B DNA | 0 | 12 | 0.49543488 |
| X1-A AA | 0 | 13 | 0.52970079 |

With positive T the profiler shares raw joins and recipient projections
on the committed tree. Each series won 12/12 measured wall pairs.
In S the phase fell 90.43–92.61%, with about 0.37–0.46 GiB extra peak
RSS. The X1 controls bypass this path. The single 11.97% E5 wall
reduction came with a slightly slower η phase and did not recur at that
scale in S5.

The [focused macOS TSan checks](handoff-worker-sync-adoption-20261225.md#worker-safety)
went from 694 reports on the previous barrier to zero with explicit C++
acquire/release synchronization and no suppressions. This addresses
the observed reports. Shirokane GCC TSan control `137195612` failed
an allocator CHECK before execution (0/1 workloads). It supplies no Linux
race evidence.

### Fitted model work

Here A is the **pre-sync** integration `two` (base + T2 then T1).
B adds only [fitted_model_work](fitted-model-work-20261225.md), which
reuses class projections in FreeRate fitting. The
[production adoption](fitted-model-work-adoption-20261225.md) applied
it after synchronization. Neither timing arm includes the experimental
early joint fit. Phase is `sequence_parameter_fit`. All trials allowed
3,600 s and stopped on evaluations before reaching the wall handoff.
Each η-zero boundary used 75% of the cap (491,520 or 1,800,000),
as in the corresponding fixed-work production schedule.

**Short fits.** `joint/fit8` tasks 1–6 used 655,360 evaluations except
655,359 for Mosaic DNA and X1-A. Each ran one warm and three measured
pairs in one allocation. B saved wall time in 16/18 and CPU in 18/18.
No full round finished. The two slower B processes include the
96.75 / 110.46 s X1-B pair.

| Task and case | Order | Wall s | Saved | Wins | CPU s | Saved | Peak GiB | Phase s (saved) | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 Mosaic DNA | (AB) BAABBA | 83.63 / 78.61 | +4.97% | 2/3 | 337.03 / 279.93 | +16.94% | 2.695 / 2.696 | 29.96 / 25.88 (+13.61%) | -4985434.060903 | 602 |
| 2 Skew DNA | (BA) ABBAAB | 119.49 / 103.58 | +14.70% | 3/3 | 376.92 / 305.44 | +18.96% | 2.696 / 2.697 | 63.78 / 44.94 (+29.54%) | -4926060.893183 | 626 |
| 3 Mosaic AA | (AB) BAABBA | 166.26 / 144.28 | +11.08% | 3/3 | 782.39 / 673.28 | +13.91% | 5.429 / 5.430 | 83.93 / 65.68 (+21.06%) | -4297643.301017 | 600 |
| 4 Skew AA | (BA) ABBAAB | 183.62 / 147.90 | +19.03% | 3/3 | 956.61 / 699.76 | +26.76% | 5.429 / 5.435 | 110.26 / 71.64 (+35.03%) | -4234782.848948 | 626 |
| 5 X1-B DNA | (AB) BAABBA | 100.36 / 94.95 | +18.23% | 2/3 | 437.33 / 348.12 | +20.35% | 2.688 / 2.686 | 44.23 / 29.06 (+35.60%) | -6696792.071931 | 128 |
| 6 X1-A AA | (BA) ABBAAB | 242.45 / 208.67 | +16.94% | 3/3 | 1130.85 / 974.93 | +13.63% | 5.423 / 5.425 | 147.05 / 111.48 (+26.73%) | -4228512.871553 | 122 |

**Longer fits across allocations.** For case index i above, combine
`joint/fit8` task i + 6 (`-deep`) with `joint/fitrep` tasks i and i + 6
(rep2 and rep3). No warm-up. Counts and outcomes match `stable` at
the same 2.4 million cap, including X1-A's one-charge shortfall.
Keep X1-B rep2 (`137202022.5`) in its own AMD row.

| Task and case | Order | Wall s | Saved | Wins | CPU s | Saved | Peak GiB | Phase s (saved) | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | AB BA AB | 267.65 / 259.30 | +1.82% | 2/3 | 1072.13 / 1057.54 | +1.36% | 3.195 / 3.196 | 89.10 / 87.85 (+1.40%) | -4920761.067364 | 594 |
| Skew DNA | BA AB BA | 313.18 / 283.68 | +2.73% | 2/3 | 1048.17 / 1002.25 | +4.22% | 3.196 / 3.196 | 131.03 / 108.79 (+9.33%) | -4865639.183609 | 614 |
| Mosaic AA | AB BA AB | 458.68 / 397.54 | +10.94% | 3/3 | 1805.15 / 1643.10 | +9.30% | 6.335 / 6.335 | 151.00 / 108.80 (+18.71%) | -4274054.577854 | 576 |
| Skew AA | BA AB BA | 500.76 / 426.48 | +14.24% | 3/3 | 2087.65 / 1690.77 | +19.75% | 6.351 / 6.311 | 183.14 / 113.39 (+33.85%) | -4212256.369083 | 610 |
| X1-B DNA | AB AB | 341.81 / 351.25 | -2.82% | 0/2 | 1449.65 / 1369.13 | +5.55% | 3.335 / 3.332 | 128.16 / 131.80 (-2.73%) | -6662600.724338 | 62 |
| X1-A AA | BA AB BA | 526.86 / 485.67 | +9.63% | 3/3 | 2623.05 / 2354.10 | +10.25% | 6.386 / 6.429 | 248.98 / 196.55 (+25.39%) | -4222936.500416 | 32 |
| X1-B DNA AMD | BA | 1092.17 / 953.50 | +12.70% | 1/1 | 2396.76 / 2320.90 | +3.17% | 3.391 / 3.397 | 401.19 / 325.61 (+18.84%) | -6662600.724338 | 62 |

On Intel, B used less CPU in 17/17 pairs and less wall in 13/17.
Skew DNA's first pair took 253.70 / 283.68 s, then 315.99 / 307.36
and 313.18 / 254.09 s. Both Intel X1-B pairs took longer on B.
The AMD pair used 1,092.17 / 953.50 s with 4,852.65 / 4,038.96
other-core seconds. Its absolute times and ratio stay separate.

**DNA within allocations.** `joint/fitdna` repeated the long cap with
one warm pair then three measured pairs per case on the same node.
B won 8/9 wall and 9/9 CPU comparisons.

| Task and case | Order | Wall s | Saved | Wins | CPU s | Saved | Peak GiB | Phase s (saved) | J | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 X1-B DNA | (AB) BAABBA | 409.72 / 365.36 | +9.83% | 3/3 | 1473.21 / 1394.00 | +4.92% | 3.362 / 3.341 | 172.30 / 123.80 (+25.99%) | -6662600.724338 | 62 |
| 2 Mosaic DNA | (BA) ABBAAB | 297.97 / 303.91 | +2.38% | 2/3 | 1056.75 / 1048.91 | +0.75% | 3.194 / 3.198 | 95.89 / 102.37 (+7.12%) | -4920761.067364 | 594 |
| 3 Skew DNA | (AB) BAABBA | 251.06 / 241.27 | +3.40% | 3/3 | 1043.47 / 998.03 | +4.34% | 3.194 / 3.196 | 85.31 / 73.00 (+9.54%) | -4865639.183609 | 614 |

X1-B now favored B. The three measured Mosaic DNA pairs were
297.97 / 290.87, 311.33 / 303.91 and 281.16 / 305.85 s. The median
paired saving was positive even as the B median wall was higher.
Other-core time rose in all seven slower measured Intel B runs across
the three fitting groups. Load is a plausible contributor. A uniform
DNA wall gain is unsupported.

## One-hour trials before synchronization

### Integrated T2 and T1

`two` compares the base with T2 then T1 before worker synchronization.
All 11 local deadlines led to completed positive profiles and entry to
main without a joint fit. On X1-B, B left the boundary naturally and completed
two joint fits. J improved on 3/6 and fell on 3/6. RF tied on 3/6
and worsened on 3/6. This is a separate comparison from `fitwall`.

| Task and case | Order | J | ΔJ | RF | Final η | Evaluations | Exit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 Mosaic DNA | AB | -4897594.187954 / -4897635.778175 | -41.590 | 134 / 138 | 0.004811 / 0.005224 | 46,245,095 / 45,183,271 | 6 / 6 |
| 2 Skew DNA | BA | -4840040.632687 / -4840040.581763 | +0.051 | 240 / 240 | 0.001990 / 0.001990 | 42,534,667 / 42,758,863 | 6 / 6 |
| 3 Mosaic AA | AB | -4247829.522871 / -4247830.710531 | -1.188 | 148 / 148 | 0.005828 / 0.005819 | 22,462,617 / 22,832,548 | 6 / 6 |
| 4 Skew AA | BA | -4184620.138469 / -4184627.019563 | -6.881 | 292 / 294 | 0.003522 / 0.003907 | 22,558,683 / 22,193,211 | 6 / 6 |
| 5 X1-B DNA | AB | -6647711.770810 / -6647158.920293 | +552.851 | 4 / 4 | 0.473319 / 0.495435 | 1,314,268,870 / 2,415,356,086 | 6 / 0 |
| 6 X1-A AA | BA | -4209057.470275 / -4209056.251254 | +1.219 | 6 / 14 | 0.529483 / 0.529701 | 332,456,257 / 1,123,095,573 | 6 / 6 |

| Task and case | Wall s | CPU s | Peak GiB | Root η s | Final check s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 Mosaic DNA | 3626.91 / 3633.14 | 16492.44 / 16287.16 | 3.460 / 3.464 | 54.09 / 4.55 | 10.75 / 12.19 |
| 2 Skew DNA | 3625.56 / 3626.61 | 15263.29 / 15571.66 | 3.472 / 3.468 | 57.48 / 4.51 | 10.40 / 11.49 |
| 3 Mosaic AA | 3633.16 / 3632.92 | 15627.28 / 15686.83 | 6.381 / 6.382 | 57.71 / 4.18 | 16.79 / 17.05 |
| 4 Skew AA | 3630.45 / 3630.36 | 15962.73 / 16319.80 | 6.333 / 6.349 | 50.95 / 4.32 | 15.16 / 14.78 |
| 5 X1-B DNA | 3605.40 / 3306.77 | 10627.63 / 11152.92 | 11.136 / 11.524 | 0.41 / 8.58 | 4.58 / 3.27 |
| 6 X1-A AA | 3606.60 / 3607.10 | 16533.15 / 11188.65 | 7.236 / 7.074 | 0.33 / 0.31 | 5.83 / 6.05 |

The runner marked `two.5` (`137173149.5`) failed because it expected
exit 6 throughout. A stopped on the wall. B returned 0 in 3,306.77 s.
Both full inventories and the normal B stop were verified. The pair
remains included. Overall there were 11 partial and one normal return.

### Early joint fit in live searches

`joint/joint8` compares `two` with `two` plus
[dtlx_fitted_handoff](dtlx-fitted-handoff-20261225.md) (T3) on the four
T > 0 cases. T3 fits D, T, L and η jointly at main entry while holding
the tree, lengths and substitution model fixed. All eight profiles completed and all eight searches returned
partial results. The main stage started and completed a genuine joint fit
on 4/4 B runs and 0/4 A runs.

| Task and case | Order | J | ΔJ | RF | Final η | Evaluations | Exit |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 Mosaic DNA | AB | -4897743.874572 / -4897750.862635 | -6.988 | 158 / 160 | 0.007282 / 0.007477 | 34,976,013 / 33,614,084 | 6 / 6 |
| 2 Skew DNA | BA | -4840152.516926 / -4840156.696088 | -4.179 | 258 / 260 | 0.005496 / 0.005936 | 34,026,912 / 33,217,202 | 6 / 6 |
| 3 Mosaic AA | AB | -4247785.232704 / -4247789.829474 | -4.597 | 140 / 142 | 0.005000 / 0.005170 | 25,978,919 / 25,445,685 | 6 / 6 |
| 4 Skew AA | BA | -4184613.020333 / -4184585.907204 | +27.113 | 292 / 288 | 0.003522 / 0.003213 | 22,967,937 / 24,582,162 | 6 / 6 |

| Task and case | Wall s | CPU s | Peak GiB | Root η s | Final check s |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 Mosaic DNA | 3628.42 / 3628.93 | 13299.60 / 13160.16 | 3.530 / 3.507 | 4.47 / 4.74 | 12.40 / 12.54 |
| 2 Skew DNA | 3627.74 / 3628.81 | 12914.58 / 12913.12 | 3.499 / 3.489 | 5.02 / 5.39 | 12.62 / 13.25 |
| 3 Mosaic AA | 3630.94 / 3632.42 | 17354.18 / 17243.11 | 6.360 / 6.367 | 4.56 / 4.39 | 15.12 / 16.12 |
| 4 Skew AA | 3631.31 / 3632.45 | 16474.46 / 16790.36 | 6.359 / 6.361 | 3.63 / 4.24 | 16.27 / 16.93 |

The live arms reached different fitted states. B's verified profile
objective was already 18.957, 12.858 and 9.735 lower on Mosaic DNA,
Skew DNA and Mosaic AA, and 25.387 higher on Skew AA. From profile
to final, B gained 12.354, 9.063, 5.746 and 2.105 respectively,
against 0.386, 0.385, 0.607 and 0.379 for A. The first three deficits
persisted and RF worsened by two in each. Only Skew AA improved on
both measures. Different starts prevent a causal claim from these
final differences.

### Matched fitted DNA replay

`pairedjoint` build `137210426`, tasks `137210428.1` and `.2`, isolates
the 20 s main stage. Both arms start from the corresponding **final A**
DNA output of `joint/joint8`, including fitted substitution parameters,
tree and rates. The integrated baseline and T3 each used one warm
and three measured runs per case. Values are medians. ΔJ uses paired
differences. The second table covers whole processes including setup
and independent scoring.

| Case | Order | Initial J | Final J | ΔJ | Charges | Main wall s | Main CPU s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | (AB) BAABBA | -4897743.874572 | -4897743.843007 / -4897737.148256 | +6.694750 | 363,203 / 24 | 20.070 / 20.365 | 43.11 / 83.34 |
| Skew DNA | (BA) ABBAAB | -4840152.516926 | -4840152.492327 / -4840146.104598 | +6.387730 | 352,420 / 28 | 20.001 / 20.294 | 43.93 / 85.46 |

| Case | Wall s | Saved | Wins | CPU s | Saved | Peak GiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Mosaic DNA | 44.84 / 44.77 | -0.13% | 1/3 | 75.57 / 115.58 | -47.33% | 6.855 / 6.864 |
| Skew DNA | 45.22 / 45.07 | +1.19% | 3/3 | 77.64 / 118.13 | -51.86% | 6.863 / 6.863 |

All 16 probe processes returned 0 after the expected internal wall stop.
Independent J checks differed by at most 1.87 × 10⁻⁹ (tolerance 10⁻⁷).
The probe did not measure RF. B gained J in 6/6 measured pairs and spent
substantially more CPU. Charges reflect different work. The conditional
gain justifies further study, while the live results support keeping
T3 experimental.

## Searches without an internal wall limit

`natural` ran base and `two` on independent nodes. `natfit` ran
production. Each omitted `--max-wall-seconds`, kept the 10¹² evaluation
and 100,000 round ceilings and had an external 169,200 s timeout and
Grid Engine `h_rt` of 47:55:00. No timed handoff applies. Use `cmd[0]`
to identify plain versus probe and `baseline` / `program` for their
hashes. These launches have no paired order or speed ratio.

**Three of six finished** with exit 0. All three X1-B returns match
on tree hash, J, RF, evaluations and stop. **Three X1-A runs were still
active** at the cutoff. For those rows elapsed time, peak RSS, evaluations
and objective are **provisional progress** only. No final J, RF, CPU
or stop is inferred.

| Job | Case and build | Stop or latest phase | Wall s | CPU s | Peak GiB | Evaluations | J or progress | RF |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 137194867.1 | X1-B DNA base | free-rate-small-continuous-gain | 4238.94 | 19975.08 | 11.497 | 2,415,356,086 | -6647158.920293 | 4 |
| 137194867.2 | X1-B DNA two | free-rate-small-continuous-gain | 3864.31 | 12843.88 | 11.557 | 2,415,356,086 | -6647158.920293 | 4 |
| 137194867.3 | X1-A AA base | dtlx_eta0_boundary · candidate_rescoring | 13860.34 | — | 7.227 | 1,494,731,234 | -4209389.624828 | — |
| 137194867.4 | X1-A AA two | dtlx_main · candidate_rescoring | 13860.34 | — | 15.021 | 808,969,775 | -4208431.180388 | — |
| 137205737.1 | X1-B DNA final | free-rate-small-continuous-gain | 3085.42 | 11626.51 | 11.484 | 2,415,356,086 | -6647158.920293 | 4 |
| 137205737.2 | X1-A AA final | dtlx_main · spr_scan | 9440.30 | — | 15.014 | 315,891,089 | -4208431.418913 | — |

The separate historical X1-A run `137073330.2` finished on
`68b7f30b` (0.1.61-dev) at `free-rate-small-continuous-gain`.
Its J was −4208431.180388, RF 16, wall 121,855.17 s and peak RSS
15,710,144 KiB. It supplies no endpoint for the three running jobs.
A later update needs their final inventories, exit and stop, independent
score checks and both RF distances.

## Builds and reproduction

All current Linux comparisons used aioi 0.1.62-dev on 25 December 2026
with base `50fe015816bcdc021103ed6ea67cecec6ad3d7b0`. The adopted
sequence is `d835a181` → `45e68769` → `0e412dae`. No CLI, schema
or likelihood definition changed. The following SHA-256 prefixes identify
plans, patches and binaries. Full hashes are in `bin`, each task's
`binary` and each matched replay's `arms` field.

| Series | Build | Array | Plan | Patch | CLI A / B |
| --- | ---: | ---: | ---: | ---: | ---: |
| `cert8` | 137169521 | 137169525 | 1581e8513fd4 | 84c01041ec95 | 57b31d77613f / bc4fe233215f |
| `certrep` | 137169521 | 137173066 | dc4021edfb5e | 84c01041ec95 | 57b31d77613f / bc4fe233215f |
| `scanround` | 137169521 | 137177415 | a83939525ebb | 84c01041ec95 | 57b31d77613f / bc4fe233215f |
| `scanrep` | 137169521 | 137184242 | 2ade5de0a4f2 | 84c01041ec95 | 57b31d77613f / bc4fe233215f |
| `eta8` | 137172866 | 137172870 | 91df4bfad3f5 | 5ce87da7ca85 | 57b31d77613f / ba998f961965 |
| `safeta` | 137200486 | 137200488 | 91df4bfad3f5 | c10601e91ae4 | 57b31d77613f / 900f7b848004 |
| `two` | 137173147 | 137173149 | c316a55c79ab | 6f6b86243c4b | 57b31d77613f / f9019f6ef8ae |
| `joint/joint8` | 137192647 | 137192648 | 26bd49c72cd0 | aeb358ed3044 | f9019f6ef8ae / 5a340e22543c |
| `joint/fit8` | 137196565 | 137196567 | 0733bf02d896 | 8c3607350b53 | f9019f6ef8ae / e96ef3a9e249 |
| `joint/fitrep` | 137196565 | 137202022 | c310146511eb | 8c3607350b53 | f9019f6ef8ae / e96ef3a9e249 |
| `joint/fitdna` | 137196565 | 137207467 | 6ef1129da98c | 8c3607350b53 | f9019f6ef8ae / e96ef3a9e249 |
| `stable` | 137203051 | 137203053 | 21858cb7118f | a4004c6f32d0 | 57b31d77613f / e0afa350f0c9 |
| `fitwall` | 137203051 | 137210332 | a55dd3a624f6 | a4004c6f32d0 | 57b31d77613f / e0afa350f0c9 |

1. Verify the six-case archive SHA-256
   `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`
   before extraction. Use an empty scratch directory, reject absolute
   paths, traversal, duplicate destinations, links and special files,
   then use Python 3.12 tarfile's data filter. Match each file to
   `input_inventory`. Keep `truth.nwk` for assessment.
2. Recreate each arm in a fresh base tree using the
   patches in `benchmarks/streamed_spr` in the order given
   for that comparison. Apply each with `patch -p1 -F0`. For example,
   `two` uses [`wide_spr_certificates.patch`](../../benchmarks/streamed_spr/wide_spr_certificates.patch) then
   [`transfer_handoff_eta.patch`](../../benchmarks/streamed_spr/transfer_handoff_eta.patch).
   Add [`handoff_worker_sync.patch`](../../benchmarks/streamed_spr/handoff_worker_sync.patch) for the synchronized build and
   [`fitted_model_work.patch`](../../benchmarks/streamed_spr/fitted_model_work.patch) after that for production. The joint trials
   add their respective **single** patch to `two`. The recorded patch
   hashes use concatenated unified A-to-B diffs in sorted relative path
   order, labels `a/file` and `b/file`, with the null device as the old
   label for new files. For `two` the digest starts `6f6b86243c4be79f`.
3. Use GCC 13.2, the checked inherited include flag below, default CPU
   dispatch and pinned BEAGLE `615c85312953c7febffc0d79b213d060e5302412`.
   Set SRC, BUILD and BG to the arm source, empty build directory and
   BEAGLE source. Use GNU time for Linux process measurements.

```sh
export CXX=g++ CXXFLAGS=-I/usr/local/include
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$BUILD" --parallel 4
```

4. In a fresh working directory for each process use the case files and
   replay `first_commands` in `order` with fresh output names, or `cmd`
   for independent launches. The following ML template uses DIR for
   the case, TYPE and MODEL for the alphabet and model, and BIN for
   the selected arm. Set CAP to 1000000000000 for the wall trials or
   the fixed-work cap. Supply `--max-wall-seconds 3600` via `"$@"` for
   ordinary timed runs. Omit it for natural stops.

```sh
mkdir result
env time -f '%e %U %S %M' -o result/time "$BIN" infer \
  --species-tree "$DIR/species.nwk" --gene-tree "$DIR/start.nwk" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype "$TYPE" --model "$MODEL" --reconciliation DTLX \
  --parameter-mode ml --threads 8 --seed 0 --root-search all \
  --root-support off --traceback-mode off --topology-moves spr \
  --spr-radius 0 --spr-staging radius4-adaptive --spr-batching on \
  --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations "$CAP" --max-rounds 100000 --freerate-scale-step off \
  --profile-timing result/timing.json --prefix result/aioi \
  --progress-log result/progress.jsonl --progress-interval 10 "$@"
```

5. For E and S use `last.nwk` in place of `start.nwk`, add
   `--dtl-parameters "$DIR/rates.json"` and use the replay caps and
   fraction above. The [earlier receipt](refine-linux-20261225.json)
   indexes the six final tree files by `tree_sha` under the 0.975 policy.
   Write `duplication`, `transfer`, `loss` in that order using Python
   `json.dumps` defaults and a trailing LF. Verify both files against
   `replayed`. For the exact T3 probe use the saved final A outputs
   from the live DNA pairs. A fresh wall run can reach different states.
   Use the [replay build recipe](dtlx-fitted-handoff-20261225.md#reproduction)
   with unchanged `fitted_handoff_replay.cpp` from [T3](../../benchmarks/streamed_spr/dtlx_fitted_handoff.patch), linked separately
   to each arm's core. Compile both with `-DAIOI_FITTED_TIMED` and only A
   with `-DAIOI_FITTED_BASELINE`. Run each executable with the case folder
   and matching final A output prefix, in the listed order.

## Audit and limits

The [unchanged sanitized receipt](handoff-linux-20261225.json) is 598,902
bytes with SHA-256
`d8d30d9357f9146f1e1898df74d3d84b84e09f7e08055aa1782a2799b967c48e`.
The Linux audit covered scripts, commands, binaries, plans, uploads,
inventories, extracted file hashes, stdout against `run.json`, final
reconciliation differences and DendroPy raw unrooted RF to truth and
start on 10,000 tips. Of the 297 verified current CLI returns, 292 were
budget-limited and five normal. The maximum absolute final reconciliation
difference was 3.49246 × 10⁻¹⁰ against a 10⁻⁶ tolerance.

| Linux scope | Tasks with outputs / planned | Verified processes / planned | Outcomes |
| --- | ---: | ---: | --- |
| Fixed including warm-ups | 62/64 | 262/278 | 262 partial, two timed-out tasks covering 16 unverified slots |
| One-hour series | 16/16 | 32/32 | 30 partial, two normal including the flagged pair |
| No internal wall limit | 3/6 | 3/6 | Three normal, three running |
| Matched T3 probe | 2/2 | 16/16 | All checks passed at the internal limit |
| GCC TSan control | 0/1 | 0/1 | Allocator initialization failed |

Local checks reproduced the archive and 30 file hashes, all six start RF
values, the old etahour plan digest
`cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6`,
the 12 replay hashes, all seven distinct normalized patch digests,
13/13 `two_after` and 16/16 `stable_after` hashes. All 186 fixed summary
arrays matched independent calculations from the process records.
Verification used the supplied evidence without new Linux timing.

### Local Release checks

macOS 27.3.1 arm64 · AppleClang 21.0.0 · CMake and CTest 3.31.8 ·
CPU BEAGLE 4.1.0 at the revision above · Python 3.12.16 and NumPy 2.3.5
for reference tests only. The native executable reported 0.1.62-dev,
schema 0.1.0 and spec 0.3.0. Revision labels come from the supplied
snapshot. All 21 preserved specification files matched the manifest.

Use fresh scratch builds with the local default compiler and flags.
BENCH selects the additional correctness tests. Supply
`-DPython3_EXECUTABLE="$PY"` via `"$@"` only with REF on. JOBS was
one for the defaults and four for the expanded suites.

```sh
cmake -S . -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_BUILD_BENCHMARKS="$BENCH" \
  -DAIOI_ENABLE_REFERENCE_TESTS="$REF" "$@"
cmake --build "$BUILD" --parallel 4
ctest --test-dir "$BUILD" --parallel "$JOBS" --output-on-failure
```

| BENCH | REF | Passed / run | Failed | CTest exit | Elapsed s |
| --- | --- | ---: | ---: | ---: | ---: |
| OFF | OFF | 86/86 | 0 | 0 | 205.05 |
| OFF | ON | 93/106 | 13 | 8 | 203.95 |
| ON | OFF | 91/91 | 0 | 0 | 66.20 |
| ON | ON | 102/116 | 14 | 8 | 66.91 |

All four configurations and builds succeeded. Each emitted 100 compiler
warnings, including 51 signedness conversions and 23 shadowed names.
CTest logs contained one CMP0054 developer warning per default suite
and two per expanded suite. No CTest was skipped. The Linux GNU time
integration subtest skipped on macOS in both reference suites.

**Reference verification is incomplete in this runtime.** All native
tests passed in both reference runs. The reference subsets passed
7/20 and 11/25. The failures were missing imports. Names below omit
the common `_reference` suffix.

* `jsonschema` blocked nine tests in each run — `mixture_root`,
  `nonreversible_root`, `event_decision`, `event_sampled`,
  `event_stability`, `five_method_aa_linux`, `document_contract`,
  `aa_cli_independent` and `free_rate_independent`.
* `scipy` blocked `native_directional_codon`, `dated_independent`,
  `local_msc_independent` and `msc_eta_independent` in both runs,
  plus `coalescent_dense` with BENCH on.

For a fresh local reference pass use the
[full development environment](../../reference/requirements-ci.txt)
and repeat the two REF-on suites. The separate
[handoff verification](handoff-final-20261225.md) reports its own
successful checks and sanitizer limits. Its [five-method comparison](../five_method_comparison.md)
completed 112/112 JC DNA fits each for GeneRax 2.1.3 DL and DTL and
aioi DL, DTL and DTLX, with zero missing, failed, partial or timed-out
fits out of 560. The common external 60 s ceiling did not activate
the handoff. That small-case regression supplies no GeneRax timing
comparison for these 10,000-tip runs.
