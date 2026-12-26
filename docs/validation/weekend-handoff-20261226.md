# Verified DTLX rate refinement on 10,000-tip searches

26 December 2026 JST · [Linux receipt](weekend-handoff-20261226.json) · [Implementation status](../implementation_status.md) · [Five-method comparison](../five_method_comparison.md)

**Refinement improved the returned objective in 28/28 primary matched pairs.**
Median ΔJ was **+4.74208 nats**. The two arms returned the same unrooted
splits and RF to truth within each pair. Median paired wall and CPU costs rose
1.23% and 2.50%. On a newer baseline, all eight matched pairs also gained J.

**The one-hour searches split 4–4.** Whichever arm ran first had the
higher score before refinement and kept the lead at return in all
eight pairs. The matched evidence supports the [short pass adopted
in `3c1b7249`](verified-handoff-refine-adoption-20261226.md) for improving
a given handoff. End-to-end accuracy and speed remain unresolved.

All **132/132 historical 0.1.62-dev executions** returned feasible partial
results at `max-wall-seconds` (exit 6). There were **0 normal stops,
0 missing, 0 failed and 0 external timeouts**. The [fresh 0.1.64-dev checks](#local-release-checks)
are separate. No new benchmark timings were taken.

M1/M4/M6 and M7 build checks · [AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§3, 6–9, 11–13, 15–16 · RQ-04–06, RQ-08–12, RQ-14, RQ-16–18, RQ-20–21.

## What the comparisons measure

Each [gapped simulation](complex-inputs-20261225.md) has 10,000 genes in
1,000 species. Mosaic and Skew start at raw RF 602 and 626 in both
alphabets. DNA uses GTR+R4 with 1,536 sites and 1,536 patterns. AA uses
LG+R4 with 768 sites and 768 patterns. All runs used undated DTLX ML with
positive transfer. X1 represents discordance without assigning a cause.

* **J** adds the sum of per-site log likelihoods, including pattern
  multiplicities, to the log of the **sum** of reconciliation likelihoods
  over histories. Prior and penalty contributions are zero. Higher is
  better within a case. A single best history cannot replace the sum.
* **RF** is the raw unrooted Robinson–Foulds distance to truth
  (`truth_rf`), the size of the symmetric difference of nontrivial split
  sets. Lower is better. Each tree has 9,997 such splits. `start_rf`
  measures distance to the original start. All four cases have truth.
  For empirical trees only distances between observed outputs would apply.
* **A / B** always lists the baseline first in paired trials. B adds
  the refinement patch. Identify
  each executable in `first_commands` and read `records[].arm` chronologically.
  They reproduce every `order`. A suffix such as `-A60` identifies the
  input state. The six-hour B runs used an earlier production build.
* **P** is the best η-profile J before any rate pass. **Step** is the
  verified B rate objective minus its own P. **After P** is the returned J
  minus that arm's P, including any step and subsequent main search.
  **Δ** means B minus A, computed before rounding. Thus final ΔJ equals
  ΔP plus the difference in gains after P. All final scores use `records[].J`.

### Task inventory

Task numbers follow the array ID after the dot. Each block of four follows
the order Mosaic DNA, Skew DNA, Mosaic AA and Skew AA. Limits are
internal / external seconds per process. The partial column includes
warm-ups. Every block had zero missing, failed or timed-out executions.

| Tasks | Series | Array | Start | Limits s | Measured pairs | Warm pairs | Partial / planned |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: |
| U1–4 | `rates4` | 137297034 | Original | 3600 / 3840 | 4 | 0 | 8/8 |
| U5–8 | `rates4` | 137297034 | `fitwall` B | 90 / 330 | 12 | 4 | 32/32 |
| F1–4 | `r4flip` | 137305743 | Original, reversed order | 3600 / 3840 | 4 | 0 | 8/8 |
| T1–4 | `tail26` | 137314888 | U1–4 A | 60 / 450 | 8 | 4 | 24/24 |
| T5–8 | `tail26` | 137314888 | F1–4 A | 180 / 570 | 8 | 4 | 24/24 |
| N1–4 | `next/refine26` | 137318284 | `fitwall` B | 90 / 330 | 8 | 4 | 24/24 |
| N5–8 | `next/refine26` | 137318284 | Original | 1500 / 1740 | 4 | 0 | 8/8 |
| D1–4 | `deep26` | 137303899 | Original | 21600 / 22500 | 4 singles | 0 | 4/4 |
| Total | 32/32 tasks | | | | 48 pairs + 4 singles | 16 | 132/132 |

For a repeated case, parentheses mark the first **pair** as warm-up.
Retain all later pairs and every single pair or single launch. All 64
pairs enter the science checks. Arm values are medians of measured
processes. ΔJ is the median of the within-pair differences. Repeats share
a start and are not independent biological replicates.

### Stage accounting

The initial η = 0 search reached `dtlx-boundary-wall-fraction` in
132/132 runs. From original trees the default 0.975 fraction targets
3,510, 1,462.5 or 21,060 s. The fitted restarts use
`--dtlx-boundary-wall-fraction 1e-15` and one boundary evaluation.
All profiles completed and tested positive η. All 128 paired processes
accepted positive η after 18–23 profile evaluations and one verification.
All 132 runs entered main search. **No ordinary main fit started.**

The [trial](verified-handoff-refine-20261226.md#dispatch-and-safeguards)
tries transfer, duplication, loss, η, transfer and loss in order on
a fixed tree with fixed lengths and sequence model. It requires at least
30 s and 200 evaluations left after profiling. Trials may start for up
to 12 s or 15% of the remainder, whichever is shorter. A fresh scalar check must start with at least 80%
left. See the [dispatch and acceptance rules](../file_formats.md#experimental-dtlx-boundary-handoff).
**63/64 paired B processes** recorded the step, each accepting an
improvement after 18 trials on eight workers and one check. N5 was the
exception. These charges are separate from ordinary main fits.
The step changed η from the profile optimum in 11/63 runs, including
warm-ups. Returned η matched the verified step in all 63.

## One-hour searches in both orders

Shirokane job 137297034 and its reversal used the same two binaries. Boundary M
counts millions of evaluations before profiling. The first run completed
0.855–3.440 million more boundary evaluations and had higher boundary J
and P in **8/8** pairs. Recorded `other_core_seconds` was higher in the
second window in 8/8 (medians 2,504 then 4,195). Shared load and run
order complicate attribution.

| Task and case | Order | Boundary M | ΔP | Step | After P | Final J | ΔJ | RF (Δ) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| U1 Mosaic DNA | AB | 45.525 / 42.475 | -37.86867 | +6.25297 | 0.08202 / 6.38930 | -4897619.26346 / -4897650.82486 | -31.56139 | 134 / 142 (+8) |
| U2 Skew DNA | BA | 40.132 / 42.840 | +25.12309 | +0.90311 | 0.08494 / 0.97916 | -4840058.65829 / -4840032.64098 | +26.01731 | 244 / 238 (-6) |
| U3 Mosaic AA | AB | 26.389 / 22.949 | -43.02807 | +6.33175 | 0.89779 / 6.91950 | -4247776.40467 / -4247813.41103 | -37.00636 | 138 / 146 (+8) |
| U4 Skew AA | BA | 24.370 / 26.580 | +41.00223 | +2.12144 | 0.10372 / 2.44373 | -4184587.94550 / -4184544.60327 | +43.34223 | 288 / 282 (-6) |
| F1 Mosaic DNA | BA | 38.327 / 40.677 | +20.07814 | +7.93804 | 0.07099 / 8.00454 | -4897703.74691 / -4897675.73523 | +28.01168 | 150 / 144 (-6) |
| F2 Skew DNA | AB | 32.377 / 30.832 | -13.88206 | +7.20050 | 0.05151 / 7.30076 | -4840167.14587 / -4840173.77868 | -6.63281 | 260 / 264 (+4) |
| F3 Mosaic AA | BA | 23.674 / 25.048 | +13.39180 | +5.13139 | 0.60627 / 5.57690 | -4247808.36663 / -4247790.00420 | +18.36243 | 144 / 142 (-2) |
| F4 Skew AA | AB | 22.505 / 21.650 | -13.69624 | +3.02139 | 0.38007 / 3.09748 | -4184613.01929 / -4184623.99811 | -10.97882 | 292 / 294 (+2) |

B gained more after P in 8/8, by 0.89422–7.93354 nats relative to A.
The absolute pre-existing gap in P was 13.39180–43.02807 nats. B finished
with higher J and lower RF in the four BA pairs and lower J and higher
RF in the four AB pairs. Reversing order reversed both outcomes on
every case. The observed advantage after P compares different states.

## Matched restarts

U5–8 use four fitted [25 December returns](handoff-linux-20261225.md#one-hour-search)
from `fitwall` B (137210332.1–4). T1–8 use **eight distinct A returns** from the one-hour
searches above, indexed in `supplement.handoffs`. These are final trees
with lengths and fitted parameters. Restarting consumes part of each clock
and cannot recreate the original boundary state or warm caches. The 60
and 180 s groups use different frozen states, so they cannot isolate duration.

The two arms matched exactly on boundary J and the complete profile,
including best η and P, in all 40 primary pairs including warm-ups.
The median measured step was +4.74208 nats (range +0.90310 to +7.79268).
Final ΔJ ranged from **+0.90097 to +7.79269** across 28 measured pairs. The subsequent main search
changed the paired advantage by −0.00500 to +0.00057 nat (median zero).

| Task and case | Order | Shared P | Step | Final J | ΔJ | RF both | Tree bytes equal |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| U5 Mosaic DNA | (AB) BAABBA | -4897619.28763 | +4.74208 | -4897619.21922 / -4897614.47714 | +4.74208 | 134 | 3/3 |
| U6 Skew DNA | (BA) ABBAAB | -4840026.66678 | +0.90310 | -4840026.60651 / -4840025.70341 | +0.90310 | 236 | 2/3 |
| U7 Mosaic AA | (AB) BAABBA | -4247785.24804 | +5.12973 | -4247785.21556 / -4247780.08943 | +5.12591 | 140 | 0/3 |
| U8 Skew AA | (BA) ABBAAB | -4184545.29935 | +1.53034 | -4184545.29145 / -4184543.76111 | +1.53034 | 282 | 2/3 |
| T1 Mosaic DNA | (AB) BAAB | -4897619.26346 | +4.74208 | -4897619.22130 / -4897614.47922 | +4.74208 | 134 | 2/2 |
| T2 Skew DNA | (BA) ABBA | -4840058.65829 | +2.19803 | -4840058.62448 / -4840056.42645 | +2.19803 | 244 | 2/2 |
| T3 Mosaic AA | (AB) BAAB | -4247776.40467 | +5.12767 | -4247776.37036 / -4247771.24269 | +5.12767 | 138 | 2/2 |
| T4 Skew AA | (BA) ABBA | -4184587.94550 | +1.97807 | -4184587.92941 / -4184585.95407 | +1.97535 | 288 | 2/2 |
| T5 Mosaic DNA | (AB) BAAB | -4897703.74691 | +7.79268 | -4897703.61517 / -4897695.82248 | +7.79269 | 150 | 0/2 |
| T6 Skew DNA | (BA) ABBA | -4840167.14587 | +7.18904 | -4840160.53487 / -4840153.34526 | +7.18961 | 258 | 2/2 |
| T7 Mosaic AA | (AB) BAAB | -4247808.36663 | +6.32944 | -4247808.34615 / -4247802.01670 | +6.32945 | 144 | 0/2 |
| T8 Skew AA | (BA) ABBA | -4184613.01929 | +3.01587 | -4184612.99531 / -4184609.97944 | +3.01587 | 292 | 2/2 |

**Within-pair RF was zero in 28/28 measured pairs.** This conclusion
uses more than equal distances to truth. In 19 pairs the complete tree
hashes agreed. In the other nine, both arms began with the same tree
and reported zero topology candidates and zero SPR moves. Root placement
and branch lengths can change tree bytes while preserving unrooted splits.
On T6 both arms moved from RF 260 to 258 and returned identical trees.
The T8 warm-up alone differed in RF to truth (A 294, B 292) and to the
original start (724, 722). Both measured T8 pairs returned RF 292.

## Retest on the newer baseline

Job 137318284 applied the same patch to `dd9c01bd`. N1–4 repeat the four
90 s starts above. All 12 pairs matched at the boundary and profile.
Each case reproduced the profile and verified step from U5–8.
**8/8 measured pairs gained J**, median +3.12234 nats, range +0.89166
to +5.12971. RF to truth held throughout. One measured pair had equal
tree bytes. The other seven had no topology candidates or SPR moves,
again implying zero within-pair unrooted RF.

| Task and case | Order | Shared P | Step | Final J | ΔJ | RF both | Tree bytes equal |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| N1 Mosaic DNA | (AB) BAAB | -4897619.28763 | +4.74208 | -4897619.20528 / -4897614.47714 | +4.72815 | 134 | 1/2 |
| N2 Skew DNA | (BA) ABBA | -4840026.66678 | +0.90310 | -4840026.57205 / -4840025.67410 | +0.89795 | 236 | 0/2 |
| N3 Mosaic AA | (AB) BAAB | -4247785.24804 | +5.12973 | -4247785.22054 / -4247780.09179 | +5.12875 | 140 | 0/2 |
| N4 Skew AA | (BA) ABBA | -4184545.29935 | +1.53034 | -4184545.29072 / -4184543.76048 | +1.53024 | 282 | 0/2 |

N5–8 started from the original trees with a 1,500 s limit. B gained J
in 3/4. RF improved once, tied twice and worsened once.

| Task and case | Order | Boundary M | ΔP | Step | After P | Final J | ΔJ | RF (Δ) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| N5 Mosaic DNA | AB | 13.641 / 13.366 | -1.69184 | — | 0.12869 / 1.72598 | -4898019.03057 / -4898019.12512 | -0.09455 | 204 / 204 (+0) |
| N6 Skew DNA | BA | 12.457 / 12.119 | -7.46445 | +18.60427 | 0.60460 / 21.40995 | -4840469.38763 / -4840456.04673 | +13.34089 | 302 / 304 (+2) |
| N7 Mosaic AA | AB | 8.030 / 8.323 | +202.48527 | +55.22580 | 29.09796 / 173.30922 | -4249300.33758 / -4248953.64105 | +346.69653 | 302 / 270 (-32) |
| N8 Skew AA | BA | 8.506 / 8.506 | +0.00000 | +35.42570 | 8.68499 / 44.10583 | -4185804.37002 / -4185768.94919 | +35.42084 | 320 / 320 (+0) |

* N5 accepted η but B recorded no charged rate step. The 37.5 s nominal
  tail includes profiling. No specific reason for bypass is recorded.
  D, T, L and η matched. Tree bytes differed. Equal RF to truth alone
  cannot establish equal splits.
* N6 overcame a lower P while RF to truth rose by two.
  On N7, 202.48527 nats of the final gap already existed at P.
* N8 matched P, boundary work and final tree bytes. The +35.42570 nat
  step yielded a +35.42084 nat final advantage.

## Process costs

GNU time measured wall seconds through exit, CPU seconds as user plus
system, and each process's peak RSS in KiB. Parentheses show savings
of **100 × (1 − median of paired B/A)**. Negative values mean higher
cost. Lower B counts follow wall / CPU / RSS. Evaluations are reported
search charges. A fractional median averages two integer counts.
Equal wall ceilings allow unequal work and elapsed time.
Startup, in-flight work and final checks can extend elapsed time beyond
the cap. For example, the 60 s restarts took 86.46–96.00 s through
exit including warm-ups. Peak RSS across all 132 runs was 15,563,440 KiB.

* In the 28 primary restarts B used less wall in 5/28, CPU in 9/28 and
  peak RSS in 12/28. Median paired increases were **1.505 s (+1.234%)**,
  **11.980 CPU s (+2.504%)** and **1,468 KiB (+0.028%)** respectively.
* N1–4 cost an extra 1.970 wall s (+1.692%) and 6.255 CPU s (+1.343%)
  by paired medians. Peak RSS rose 0.100%. Wall fell in 1/8.
* U1–4 and F1–4 saved 0.014% wall with 1.364% more CPU. N5–8 took
  0.034% more wall with 1.732% less CPU. These ratios describe capped
  workloads. No measured pair had equal evaluation counts.

| Task and case | Wall s | CPU s | Peak RSS KiB | Lower B counts | Pairs | Evaluations |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| U1 Mosaic DNA | 3629.92 / 3629.26 (+0.02%) | 17307.76 / 16581.91 (+4.19%) | 3650052 / 3674152 (-0.660%) | 1 / 1 / 0 | 1 | 46163290 / 42857153 |
| U2 Skew DNA | 3629.30 / 3628.12 (+0.03%) | 14988.88 / 16154.45 (-7.78%) | 3647520 / 3658856 (-0.311%) | 1 / 0 / 0 | 1 | 40775427 / 43479921 |
| U3 Mosaic AA | 3632.70 / 3634.07 (-0.04%) | 16458.70 / 15612.23 (+5.14%) | 6711560 / 6696648 (+0.222%) | 0 / 1 / 1 | 1 | 26935380 / 23152583 |
| U4 Skew AA | 3636.37 / 3634.64 (+0.05%) | 16123.47 / 16864.62 (-4.60%) | 6673240 / 6669264 (+0.060%) | 1 / 0 / 1 | 1 | 24757046 / 27167401 |
| F1 Mosaic DNA | 3629.15 / 3627.48 (+0.05%) | 14696.79 / 15624.39 (-6.31%) | 3670748 / 3668508 (+0.061%) | 1 / 0 / 1 | 1 | 38532037 / 41125972 |
| F2 Skew DNA | 3627.96 / 3627.61 (+0.01%) | 12639.97 / 12136.80 (+3.98%) | 3684332 / 3707212 (-0.621%) | 1 / 1 / 0 | 1 | 32725958 / 30971584 |
| F3 Mosaic AA | 3632.06 / 3633.47 (-0.04%) | 16180.16 / 16727.67 (-3.38%) | 6689664 / 6650876 (+0.580%) | 0 / 0 / 1 | 1 | 24225273 / 25365562 |
| F4 Skew AA | 3631.93 / 3632.73 (-0.02%) | 14614.21 / 14518.31 (+0.66%) | 6661324 / 6665756 (-0.067%) | 0 / 1 / 0 | 1 | 22878940 / 22032245 |
| U5 Mosaic DNA | 119.89 / 120.34 (+0.58%) | 370.26 / 417.91 (-0.16%) | 3304244 / 3311140 (-0.224%) | 2 / 1 / 0 | 3 | 339529 / 339589 |
| U6 Skew DNA | 118.13 / 118.18 (-0.04%) | 413.87 / 421.47 (-1.59%) | 3208820 / 3215056 (-0.194%) | 1 / 0 / 0 | 3 | 206119 / 206062 |
| U7 Mosaic AA | 121.02 / 122.72 (-1.57%) | 466.77 / 496.66 (-5.54%) | 6144348 / 6146524 (-0.074%) | 0 / 0 / 1 | 3 | 523144 / 406220 |
| U8 Skew AA | 121.16 / 123.67 (-1.87%) | 489.84 / 505.03 (-4.74%) | 6066480 / 6062864 (+0.042%) | 0 / 1 / 3 | 3 | 201632 / 201618 |
| T1 Mosaic DNA | 86.71 / 87.83 (-1.29%) | 380.63 / 397.68 (-4.55%) | 3291458 / 3286656 (+0.146%) | 0 / 0 / 2 | 2 | 202632 / 202594.5 |
| T2 Skew DNA | 88.09 / 89.30 (-1.37%) | 279.39 / 267.49 (+4.26%) | 3210408 / 3226962 (-0.516%) | 0 / 2 / 0 | 2 | 206350 / 206229 |
| T3 Mosaic AA | 91.60 / 95.44 (-4.20%) | 373.72 / 353.70 (+5.35%) | 6151942 / 6145418 (+0.106%) | 0 / 2 / 1 | 2 | 205815.5 / 205759 |
| T4 Skew AA | 91.09 / 92.70 (-1.77%) | 285.92 / 273.62 (+4.44%) | 6061434 / 6063154 (-0.028%) | 0 / 2 / 0 | 2 | 374766.5 / 374735.5 |
| T5 Mosaic DNA | 211.42 / 211.76 (-0.17%) | 573.36 / 606.61 (-5.80%) | 3290022 / 3304746 (-0.448%) | 1 / 0 / 1 | 2 | 860153.5 / 870602 |
| T6 Skew DNA | 206.74 / 207.78 (-0.51%) | 568.80 / 566.33 (+0.37%) | 3215090 / 3210010 (+0.158%) | 0 / 1 / 2 | 2 | 805930 / 805770 |
| T7 Mosaic AA | 216.59 / 220.13 (-1.64%) | 546.08 / 587.52 (-7.59%) | 6146316 / 6146972 (-0.011%) | 0 / 0 / 1 | 2 | 601580.5 / 611784 |
| T8 Skew AA | 216.94 / 217.07 (-0.06%) | 574.74 / 614.76 (-6.97%) | 6154242 / 6072568 (+1.308%) | 1 / 0 / 1 | 2 | 709640.5 / 705121 |
| N1 Mosaic DNA | 117.13 / 119.04 (-1.63%) | 473.70 / 402.84 (+14.76%) | 3299466 / 3298480 (+0.030%) | 0 / 2 / 1 | 2 | 488840 / 339569 |
| N2 Skew DNA | 118.42 / 117.50 (+0.74%) | 464.16 / 480.05 (-3.45%) | 3204738 / 3213308 (-0.267%) | 1 / 0 / 1 | 2 | 609228.5 / 546438 |
| N3 Mosaic AA | 123.32 / 127.06 (-3.04%) | 456.13 / 467.57 (-2.52%) | 6147334 / 6168544 (-0.345%) | 0 / 0 / 1 | 2 | 340885 / 296040 |
| N4 Skew AA | 121.44 / 123.46 (-1.68%) | 527.18 / 510.40 (+3.23%) | 6062136 / 6068200 (-0.100%) | 0 / 1 / 0 | 2 | 239327.5 / 233317.5 |
| N5 Mosaic DNA | 1526.76 / 1527.42 (-0.04%) | 6509.82 / 6308.96 (+3.09%) | 3582356 / 3648340 (-1.842%) | 0 / 1 / 0 | 1 | 13923867 / 13794579 |
| N6 Skew DNA | 1527.36 / 1526.59 (+0.05%) | 5650.05 / 5572.92 (+1.37%) | 3626108 / 3643744 (-0.486%) | 1 / 1 / 0 | 1 | 12669058 / 12328860 |
| N7 Mosaic AA | 1532.12 / 1533.06 (-0.06%) | 6323.63 / 6362.94 (-0.62%) | 6654840 / 6654560 (+0.004%) | 0 / 0 / 1 | 1 | 8162088 / 8468030 |
| N8 Skew AA | 1532.70 / 1533.08 (-0.02%) | 6490.30 / 6354.03 (+2.10%) | 6622040 / 6621908 (+0.002%) | 0 / 1 / 1 | 1 | 8639862 / 8639816 |

## Six-hour production searches

**Job 137303899 used a single B per case, with no refinement.** This B
was historical production `d3125649`. There was no control or warm-up.
Each profile spent 17 evaluations and retained η = 0 without an extra
verification charge. P equaled the boundary objective. Transfer T stayed
positive. The gains after P came in main search. All four stopped on
the internal wall limit.

| Task and case | Rounds | Boundary / total evaluations | T | After P | Final J | RF | Wall s | CPU s | Peak RSS KiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| D1 Mosaic DNA | 119 | 1,303,550,596 / 1,306,324,069 | 0.00832824 | +0.95889 | -4897232.928911 | 144 | 21614.08 | 115824.39 | 12017212 |
| D2 Skew DNA | 115 | 1,428,745,333 / 1,432,236,883 | 0.00018397 | +3.05734 | -4839816.645421 | 326 | 21611.33 | 107729.20 | 11980020 |
| D3 Mosaic AA | 117 | 316,111,356 / 318,503,584 | 0.00832796 | +2.11711 | -4247386.440510 | 188 | 21619.05 | 86461.11 | 15563440 |
| D4 Skew AA | 143 | 316,737,639 / 319,689,108 | 0.00018408 | +4.06378 | -4184098.866814 | 448 | 21616.92 | 89324.93 | 15506256 |

Each six-hour J exceeded all four one-hour results for the same case. RF was worse than every one-hour return on
Skew DNA and both AA cases. Mosaic DNA fell within the one-hour RF
range of 134–150. Build, budget and host conditions differ.

The following inclusive phase seconds and candidate counts come from
`supplement.profiles`. Worker intervals overlap and phases nest. Do not
add these times or read them as fractions of process wall.

| Case | Native prep | DTL solve | Recipient sum | Sequence fit | Branches | SPR midpoint | SPR candidates |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| D1 Mosaic DNA | 13975.4 | 4997.4 | 3581.8 | 1878.3 | 1594.8 | 1280.1 | 3,661,996,882 |
| D2 Skew DNA | 12985.7 | 4568.5 | 2998.4 | 1792.6 | 1544.1 | 1233.7 | 4,048,708,747 |
| D3 Mosaic AA | 15168.9 | 4918.8 | 3560.2 | 1852.5 | 2397.7 | 9247.5 | 715,756,859 |
| D4 Skew AA | 17860.0 | 5481.5 | 3526.1 | 2072.2 | 2614.9 | 8964.1 | 661,877,809 |

For DNA, investigate repeated native preparation, DTL linear solves
and recipient aggregation alongside billions of SPR proposals. For AA,
SPR midpoint scoring alone occupied about 9,000 s in each profile,
alongside substantial native preparation and branch work. These are
targets for fixed-work checks. The profiles give no estimate of achievable
savings. The [six normal X1 endpoints](handoff-endpoints-20261226.md)
had different inputs and no internal wall limit.

## Reproduction and audit

The 26 December JST runs on Shirokane followed the
[25 December harness](handoff-linux-20261225.md#builds-and-reproduction)
with GCC 13.2, C++20 Release,
CPU BEAGLE 4.1.0 at `615c85312953c7febffc0d79b213d060e5302412` and
Intel Xeon 6966P-C. Each task used eight scheduler-bound physical cores
(`-pe def_slot 8 -binding linear:8`) on a shared host. Arms ran sequentially.
Use the inherited include flag and default dispatch from that build recipe.

### Builds

The receipt's `base` is the build-time source. Follow `dated_lineage` to
`current` for the corresponding revision at verification. The `src`,
`include`, `tests` and trial patch directories and `CMakeLists.txt` were
verified identical across each relabeling. Metadata changed separately.
The plan, normalized change and CLI columns show SHA-256 prefixes.

| Series | Build | Build base → current | Plan | Change | CLI A / B |
| --- | --- | --- | --- | --- | --- |
| U | 137297033 | `9ca24a28` → `47e77e3e` | `77cc2dd5f36e` | `ec38e9434c0e` | `e0afa350f0c9` / `0df16cc500d5` |
| F | 137297033 | `9ca24a28` → `47e77e3e` | `a269a7ac4d7a` | `ec38e9434c0e` | `e0afa350f0c9` / `0df16cc500d5` |
| T | 137297033 | `9ca24a28` → `47e77e3e` | `4291149db6d7` | `ec38e9434c0e` | `e0afa350f0c9` / `0df16cc500d5` |
| N | 137318283 | `f7490b23` → `dd9c01bd` | `44ee2153346d` | `ec38e9434c0e` | `50c4236cf40a` / `0923952b7a93` |
| D | 137298547 | `9ca24a28` → `47e77e3e` | `3c716b824b06` | `df5021adf6fc` | unused / `f663481e5d75` |

For paired builds use the clean base for A (`runtime/plain`). U, F and T
share the earlier `fitwall` B executable as A. N's A binary and source
hashes match the [Linux FreeRate comparison](weekend-fit-20261226.md#reproduction-and-audit).
Apply only [verified_handoff_refine.patch](../../benchmarks/streamed_spr/verified_handoff_refine.patch)
with `patch -p1 -F0` for B (`runtime/probe`). The patch file SHA-256 is
`e0f10014a85dbb6e486c5a44b0038fdb19ae8c148248a695924a1e8052249830`.
The step landed as `8b63e57c` → `3c1b7249` in 0.1.62-dev.
For D alone, B includes [DNA panel reuse](dna-rescore-work-adoption-20261226.md)
then [integrated LG screening](lg-rescore-integrated-adoption-20261226.md)
(`4001ccfb` → `d3125649`). N's base also includes
[late LG reuse](late-lg-clades-adoption-20261226.md).

Local scratch reconstruction matched both normalized change hashes,
including the refinement on both bases. Reverse sparse conflict rescue,
FreeRate sweep work and verified refinement on copies of affected files
to recover the N patch inputs. Reverse late LG, integrated LG and DNA
panel reuse to recover the U inputs. Check exact context-free hunks by
line position and content, including the deletion in `undated.cpp`.
The intermediate files matched the adoption digests. Follow the
[sorted unified diff recipe](refine-linux-20261225.md#build-and-run)
for the normalized hash. Use the recorded source snapshots for builds.

### Inputs and commands

The archive digest matched before extraction. In empty scratch, reject
absolute paths, traversal, duplicate destinations, links and special
files. Use Python 3.12 tarfile's data filter. All 30 file digests matched
the [inventory](handoff-linux-20261225.json). Its ordered lines with a final
LF reproduce `data` in all 32 tasks. Local checks reproduced the species,
tip, site and pattern counts and all six start RFs using unrooted trees
with DendroPy 5.0.8. Reserve `truth.nwk` for assessment.

| Verified item | SHA-256 |
| --- | --- |
| [Unchanged receipt](weekend-handoff-20261226.json), 469,198 bytes | `550b61d4e1af58f7766e1ca72d4cfa1a01766678fe90fa255992b06475793d5c` |
| Input archive | `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` |
| Ordered inventory | `2120d1def46b6a8b52377736a9bd2e0bfd1da9be22c1fef72b44f9c368ebc538` |
| Earlier etahour plan, provenance only | `cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6` |

Build each arm in a fresh directory. For each letter in `order` use
the corresponding `first_commands` entry, a new result directory and
the listed external limit in LIMIT. SRC, BUILD and BG identify the source,
build and BEAGLE directories. BIN selects the arm and DIR the case.
Set TYPE and MODEL to `dna` and `GTR+R4` or `aa` and `LG+R4`. WALL is the internal
limit. TREE is `start.nwk` for original searches.

```sh
export CXX=g++ OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$BUILD" --parallel 4

mkdir result
timeout "$LIMIT" env time -f '%e %U %S %M' -o result/time "$BIN" infer \
  --species-tree "$DIR/species.nwk" --gene-tree "$DIR/$TREE" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype "$TYPE" --model "$MODEL" --reconciliation DTLX \
  --parameter-mode ml --threads 8 --seed 0 --root-search all \
  --root-support off --traceback-mode off --topology-moves spr \
  --spr-radius 0 --spr-staging radius4-adaptive --spr-batching on \
  --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations 1000000000000 --max-rounds 100000 --max-wall-seconds "$WALL" \
  --profile-timing result/timing.json --prefix result/aioi \
  --progress-log result/progress.jsonl --progress-interval 10 \
  --freerate-scale-step off "$@"
```

For restarts use the archived `fit.nwk`, `rates4-A.nwk` or `r4flip-A.nwk`
respectively for 90, 60 or 180 s. Pass `--dtlx-boundary-wall-fraction 1e-15`
and `--dtl-parameters` with the matching JSON file through `"$@"`.
Write `duplication`, `transfer`, `loss` in order with Python's default
`json.dumps` and LF. Copy `--free-rate-rates` and `--free-rate-weights`
from the recorded command, plus DNA `--frequencies` and `--exchangeabilities`.
Refit η automatically. The four `fitwall` B tree hashes and eight
`supplement.handoffs` tree hashes matched `replay` along with all 12
reconstructed rate files. The eight A sources matched on job, index,
model hash, tree hash, η, J and RF. The compact receipt identifies these
saved trees by hash. Repeating a wall-bounded search can yield a different tree.

### Checks across all returns

The Linux audit rechecked uploads, task archives, members and returned
stdout against saved results. All five arrays have empty exception lists.
Local checks split the records into consecutive pairs, keyed each by
arm and reproduced **84/84** summary arrays of wall, CPU and RSS medians,
paired ratios and counts. Maximum absolute final reconciliation difference
was **7.0213 × 10⁻¹⁰** against a 10⁻⁶ tolerance.

* `diff` covers scores, search summary, tree, trace, model and rates,
  including warm-ups. Across 64 pairs J, search summary, trace and model
  differed in 64/64. Returned rates differed in 63/64. Tree bytes matched
  in 29/64. RF to truth matched in 53/64.
* `differences` compares separate hashes of the raw scores, search, model
  and reconciliation state sections. All four differed in 64/64 pairs.
  The four D runs have no comparator. B gained J in all 16 warm-up pairs
  and matched RF to truth in 15/16. No outliers or failed runs were removed.

## Local Release checks

The supplied snapshot `fc6e34d2` builds **aioi 0.1.64-dev**.
`aioi --version` reports `commit=unversioned`, schema 0.1.0, spec 0.3.0
and BEAGLE 4.1.0 CPU double. All 21 preserved specification files matched
their manifest. Fresh macOS 27.3.1 arm64 builds used AppleClang 21.0.0,
CMake and CTest 3.31.8 and the same pinned CPU BEAGLE source. Development
references used Python 3.12.16 with NumPy 2.5.4, SciPy 1.18.1 and
jsonschema 4.26.0.

Use a fresh scratch BUILD per row. BENCH enables benchmark correctness
tests. Pass `-DPython3_EXECUTABLE="$PY"` through `"$@"` only for REF on.
Run CTest serially by default and with `--parallel 4` for BENCH on.

```sh
cmake -S . -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_BUILD_BENCHMARKS="$BENCH" \
  -DAIOI_ENABLE_REFERENCE_TESTS="$REF" "$@"
cmake --build "$BUILD" --parallel 4
ctest --test-dir "$BUILD" --output-on-failure
```

| BENCH | REF | Jobs | Passed / run | Reference subset | Failed / timed out / skipped | CTest exit | Elapsed s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| OFF | OFF | 1 | 86/86 | — | 0 / 0 / 0 | 0 | 490.55 |
| OFF | ON | 1 | 106/106 | 20/20 | 0 / 0 / 0 | 0 | 474.59 |
| ON | OFF | 4 | 91/91 | — | 0 / 0 / 0 | 0 | 130.25 |
| ON | ON | 4 | 116/116 | 25/25 | 0 / 0 / 0 | 0 | 220.76 |

All four configurations and builds succeeded. Each build emitted 100
compiler warnings, including 51 signedness conversions and 23 shadowed
names. CTest logged one CMake CMP0054 developer warning per default
suite and two per expanded suite. No CTest was skipped. On macOS the
[Linux GNU time collector subtest](../../benchmarks/generax/fair_aa_linux_tests.py)
automatically skipped once in each reference suite.

The [original trial](verified-handoff-refine-20261226.md#verification-and-limits)
reported 2/4 supplementary references and CTest exit 8. Missing Python
dependencies blocked AA and FreeRate. Both passed in the [adoption checks](verified-handoff-refine-adoption-20261226.md#local-checks)
and in both fresh reference suites. Each FreeRate oracle covered 15
fixed cases (maximum absolute error 1.88 × 10⁻⁹), nine invalid cases
and two ML fits with zero replay error.

## Scope and open checks

The [interim 0.1.62-dev audit](weekend-first-20261226.md#freerate-fit-limits)
at `45a1a85e` (now `5899efb9`) found **two independent LG+R4 failures**
against 10⁻⁷ nat. Uniformization minus fitted score was −1.531 × 10⁻⁶
on Mosaic AA and −1.205 × 10⁻⁶ on Skew AA. Agreement using shared
matrices and small final reconciliation differences do not test this
sequence error. The [experimental matrix correction](protein-transition-speed-20261226.md)
passed both. Confirm those full-size independent checks on the production
implementation before claiming resolution.

The subsequent 0.1.63-dev [integration checks](sparse-conflict-rescue-adoption-20261226.md#local-verification)
passed 52/52 focused native, 5/5 reference and 24/24 sanitizer tests.
The [FreeRate sweep report](weekend-fit-20261226.md#local-release-checks)
records separate full Release checks. The [interim five-method regression](weekend-first-20261226.md#installed-five-method-regression)
finished 112/112 JC DNA fits apiece for GeneRax DL and DTL and aioi DL,
DTL and DTLX with a 60 s ceiling, zero missing, failed, partial or timed-out
fits. It predates refinement. The [standing comparison](../five_method_comparison.md)
and current Linux verification require separate evidence. These four
wall-bounded simulations leave convergence, event accuracy and speed
relative to GeneRax unresolved.
