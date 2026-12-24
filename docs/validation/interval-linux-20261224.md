# Linux ML results and SPR diagnosis at 10,000 tips

24 December 2026, 16:54:55 JST · aioi 0.1.61-dev · production `6d795836` · main through `cf85ef18`

M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**X1 B DNA finished in 4,995.45 s with peak RSS 11.547 GiB and RF 4 to truth.**
Wall time fell **46.08%** from 9,264.45 s with identical scores, tree,
trace and work. This is one run per version on different shared Xeon
6966P-C nodes. Paired prefixes isolate gains from DNA intervals.
Separate LG and positive-transfer root tests support those changes in
their own workloads. Full 10,000-tip LG results remain open.

## Scope and controls

The unchanged [Linux receipt](interval-linux-20261224.json) contains
166,521 bytes, SHA-256
`4a0a9fdda5f795a2cb6d4e2142b7abe5f5bec0a667f73c9835f88037355bf537`.
At `as_of_jst` all **306/306** specialist processes in 53 tasks passed,
including 70 warm-up processes, 109 measured pairs and 18 audit processes.
Separately **15/19** ordinary jobs finished, four were running, zero
queued, missing, failed or timed out. Keep this snapshot immutable.
Record later finishes separately.

Shirokane shared `mjobs.q` used the [matrix recipe](matrix-linux-20261224.md),
GCC 13.2.0, C++20, CMake Release, [CPU BEAGLE](../../dependencies.lock.json)
`615c8531`, eight scheduler-bound physical cores and local XFS.
`/usr/bin/time` recorded process wall, CPU and maximum RSS. Wall is
primary. One GiB is 1,048,576 KiB. Independent jobs can differ in host
and load. Completed runs used Xeon 6966P-C except 137091319.2,
137091363.5, 137091385.1, 137093357.3 and 137096722.1 on EPYC 9654.

* Synthetic X1 B DNA and X1 A protein each cover 10,000 genes and
  1,000 species. Sites / distinct patterns are 1,536 / 1,536 and
  768 / 768. [Floored OG0000042](clade-positive-20261224.md#full-site-cases)
  has 502 genes in 24 species, 1,503 / 1,500 DNA and 501 / 501 protein.
  Models are GTR+R4 and LG+R4. Truth exists only for X1.
* J = S + R with zero prior. S is log sequence likelihood and R is log
  summed DTLX reconciliation with conditioning. RF is raw unrooted
  DendroPy `symmetric_difference` on identical label sets. RF to start
  compares the output with its input. In `complete`, `ref_job` is the
  first available result for that input. Self RF is bookkeeping.
* The Linux audit checked inputs, binaries, plans, archives and members
  against SHA-256 inventories, compared ranks and search outputs and
  checked tree splits. Local receipt checks covered job accounting,
  [input hashes](spr-root-trials-20261223/inputs.sha256), score sums,
  fingerprints and all 151 summaries with individual series. Another 26
  component summaries have no raw series here. Rechecking tree splits
  independently requires the archived trees.

## Ordinary ML from the original starts

The `ordinary` example runs DTLX ML, seed 0, eight threads, all roots,
automatic η starting on the zero boundary, initial D/T/L of 0.1/0.1/0.2,
branch fitting, unrestricted SPR with `radius4-adaptive` staging, SPR
batching and positive-start NNI batching. Sequence seeding, root support
and traceback are off. Each allows 100,000 rounds, 10¹² evaluations and
169,200 s (47 h). No completed ML run exhausted a budget. Equal ceilings
allow different work and time.

The fit key joins both tables. Each row below is one process. RSS is peak
GiB. Job numbers include the array task. F denotes
`free-rate-small-continuous-gain` and N denotes `no-improving-tested-move`.

| Job | Tag | Fit | Wall s | CPU s | RSS | Evaluations | Stop |
|---|---|---|---:|---:|---:|---:|---|
| 137080598.1 | matrix | X | 9264.45 | 38576.55 | 11.521 | 2,415,356,086 | F |
| 137091581.1 | fullrange | X | 6140.88 | 20038.86 | 11.489 | 2,415,356,086 | F |
| 137096425.1 | fullscale off | X | 4562.77 | 19918.05 | 11.508 | 2,415,356,086 | F |
| 137096425.2 | fullscale on | Y | 2491.57 | 7664.72 | 11.154 | 2,016,235,098 | N |
| 137096722.3 | integrated | X | 4995.45 | 21367.34 | 11.547 | 2,415,356,086 | F |
| 137090044.1 | originalog | D | 1043.70 | 2960.72 | 0.895 | 31,647,264 | F |
| 137091581.2 | fullrange | D | 923.99 | 2859.18 | 0.895 | 31,647,264 | F |
| 137094762.3 | fulllg | D | 931.32 | 2864.83 | 0.895 | 31,647,264 | F |
| 137096425.4 | fullscale on | D | 910.72 | 2873.64 | 0.889 | 31,647,519 | F |
| 137096722.1 | integrated | D | 1431.00 | 4409.83 | 0.899 | 31,647,264 | F |
| 137090044.2 | originalog | L | 1307.04 | 5002.27 | 1.286 | 29,782,771 | F |
| 137091581.3 | fullrange | L | 1294.88 | 5096.53 | 1.284 | 29,782,771 | F |
| 137094762.2 | fulllg | L | 1250.33 | 5059.48 | 1.284 | 29,782,771 | F |
| 137096425.5 | fullscale on | L | 1377.29 | 5322.92 | 1.284 | 29,782,951 | F |
| 137096722.2 | integrated | L | 1296.06 | 4994.90 | 1.285 | 29,782,771 | F |

| Fit | S | R | J | RF truth / start / ref | Rounds / accepts / branch updates |
|---|---:|---:|---:|---|---|
| X · X1 B | −6623093.918284004 | −24065.002009252643 | −6647158.920293257 | 4 / 132 / 0 | 17 / 13 / 160,504 |
| Y · X1 B scale | −6600104.557298814 | −24065.52410542262 | −6624170.081404236 | 6 / 134 / 2 | 17 / 11 / 234,815 |
| D · OG DNA | −151972.8218600759 | −2266.1137345272077 | −154238.9355946031 | — / 634 / 0 | 141 / 133 / 153,498 |
| L · OG LG | −77963.39287167002 | −2275.6892253862334 | −80239.08209705625 | — / 574 / 0 | 101 / 96 / 104,030 |

X and Y reference 137080598.1. D and L reference 137090044.1 and
137090044.2 respectively. Within
X, D and L the production steps matched exactly, including tree and
trace SHA-256. The scale experiment kept both OG trees and scores but
changed traces and added 255 DNA and 180 LG evaluations.

* The [earlier matrix comparison](matrix-linux-20261224.md#ordinary-ml-in-progress)
  timed partial overlaps of 137073942.1 and 137080598.1 at 6.8137× for
  scanning and 5.4244× for rescoring. Only the latter enters this snapshot.
  Its `fd56e5bf` plus matrix patch produced `744258438b93`, byte-identical
  to the baseline of 137091581.1. The plan name ends in `-probe`.
  All five X1 B hashes and the ordinary arguments agree despite different
  aggregate archives and manifests. `originalog` and `originallg` use
  that prior CLI.
* `fullrange` applied intervals to `12df4859` (production `a75a1723`),
  giving `feaf16bb` production, CLI `7fa98e4ed1e6`. `fulllg` added LG on
  `feaf16bb`, giving `4d5dec01` production, CLI `41f7b1019527`. Trial
  and adopted test files can differ. `integrated` used the actual
  `6d795836` Release, CLI `06b34c2a036c`.
* For matrix versus integrated X, 100 × (1 − 4995.45 / 9264.45) =
  **46.08%**. Inclusive SPR midpoint time went from 7284.81 to 3199.29 s,
  branch optimization from 901.72 to 914.59 s and root/η profiling
  from 10.79 to 10.88 s. Phase timers can overlap. The plain
  137096425.1 DNA run was faster than integrated. These single runs
  provide no estimate of a full ML gain from LG or root sharing.

### Same-node 502-tip confirmation

The first DNA comparison spans Intel 137090044.1 and AMD 137096722.1.
Use **137098261** for matched timing. Each task serialized prior A
and integrated B on one Xeon node. All eight additional ordinary ML
runs count in `ogfinal` within the 306, separately from the 19.
No warm-up was removed. Each reproduced D or L above including F,
evaluations, tree, trace and RF zero to its respective baseline.

| Task | Order | Wall s in order | Median A / B | Paired B/A | B wins | Peak GiB A / B |
|---|---|---|---:|---:|---:|---:|
| .1 DNA | AB BA | 927.18, 924.69, 909.99, 912.63 | 919.905 / 917.340 | 0.99721 | 2/2 | 0.892 / 0.895 |
| .2 LG | BA AB | 1208.74, 1197.72, 1245.43, 1203.60 | 1221.575 / 1206.170 | 0.98781 | 1/2 | 1.286 / 1.284 |

Wall differences were small. Inclusive midpoint medians were
117.51 / 119.05 s for DNA and 426.91 / 426.71 s for LG.

### FreeRate diagnosis

Build 137096424 used `4d5dec01` and the [scale trial](freerate-scale-20261224.md).
137096425.1 ran plain with the switch unset. Tasks .2–.5 used
`freerate_scale.patch`, CLI `d707175d815d` and
`AIOI_EXPERIMENTAL_FREERATE_SCALE=1`. The trial coordinates the fast
rate, weight and branch scale after joint fitting, retaining all four classes.

Compare **.2 against .1**. They started concurrently on disjoint allocated
cores of the same node. Task .4 partly overlapped there. Sharing and
possible memory pressure limit timing inference. Wall fell 45.39% with
399,120,988 fewer evaluations and a different stop (N versus F).
J gained **22,988.838889** from S +22,989.360985 and R −0.522096.
RF to truth worsened from 4 to 6. The two trees differ by RF 2 since
.1 matches the reference tree exactly. No third-party scorer was used.

The [unmodified R4 crosscheck](freerate-scale-crosscheck-20261224.md)
used 137091581.1 (also fit X) and 137096425.2. Production rescoring
reproduced the gain within 10⁻⁷. With Y's model and X lengths scaled
by 0.5415103446 to match Y's total, Y led by 1.248517. After two
fixed-topology branch sweeps each (39,996 coordinates), the lead fell
to **0.389878**. The driver deliberately stopped at the refit callback
below its budget. Residual length error remains possible. The evidence
supports a better fitted state on one family, with no demonstrated tree
accuracy gain or rationale for a rate cap. **Keep the step experimental.**

### Four partial jobs

All are `large-x1-a-aa` (10,000-tip LG), running at the η-zero boundary.
Times show job elapsed / last progress record in seconds. RSS is observed
peak GiB at that record. Counts refer to the named phase only.

| Job and tag | Seconds | Round and phase | Completed / total | Evaluations | J | RSS |
|---|---:|---|---:|---:|---:|---:|
| 137091579.1 originallg | 15661 / 15660 | 12 SPR scan | 332,121,233 / 399,516,058 | 739,569,172 | −4209389.805356 | 14.847 |
| 137094762.1 fulllg | 12061 / 12060 | 15 candidate rescoring | 121,942,044 / 399,536,054 | 1,331,531,234 | −4209389.624828 | 7.216 |
| 137096425.3 fullscale on | 9091 / 9060 | 14 candidate rescoring | 67,862,044 / 399,536,054 | 878,334,522 | −4199516.176066 | 7.172 |
| 137096722.4 integrated | 8011 / 7984 | 15 initialization | — | 809,251,418 | −4209389.625868 | 7.164 |

Final times, peaks, likelihoods, trees, RF and stops remain unknown.

## Where the time changed

Each row uses its own baseline A and candidate B. SHA-256 prefixes below
identify the patch and plan. `studies` gives full hashes, drivers,
uploads, arms and task archives. The common input digest starts
`dab243bd66dd`. Each process count includes warm-ups and audits.

| Study | Build → array | Tasks | Passed | A → B or audit | Patch / plan |
|---|---|---:|---:|---|---|
| interval | 137091362 → 137091363 | 8 | 64/64 | prior → [intervals](interval-adoption-20261224.md) | `55d9fc70fed8` / `5bb6c2af6c1d` |
| positions | 137091384 → 137091385 | 8 | 36/36 | [base → range](spr-interval-20261224.md) | `55d9fc70fed8` / `bc54a1d0787c` |
| deltaone | 137091317 → 137091319 | 6 | 20/20 | prior → [refit delta](spr-refit-delta-20261224.md) | `5e560884df2c` / `9261a05e37f1` |
| jointreuse | 137093356 → 137093357 | 4 | 20/20 | intervals → [interval delta](interval-delta-20261224.md) | `d51637c67732` / `2f52ed931730` |
| lg | 137094759 → 137094760 | 5 | 40/40 | intervals → [LG survivors](lg-survivors-adoption-20261224.md) | `9483965d217a` / `a13765784fca` |
| lgwindows | 137096156 → 137096157 | 6 | 6/6 | [LG audits](lg-survivors-20261224.md) | `9483965d217a` / `552469a70d35` |
| eta | 137094896 → 137094897 | 8 | 64/64 | intervals → [root/η sharing](root-eta-share-20261224.md) | `2a4e26f9d724` / `9f579a14a472` |
| joineta | 137096172 → 137096173 | 6 | 48/48 | LG → [integrated](root-eta-adoption-20261224.md) | `2a4e26f9d724` / `ef672353411d` |
| ogfinal | 137098260 → 137098261 | 2 | 8/8 | prior → integrated | `747237c64c85` / `3a5128fb5dbb` |

For the repeated specialist comparisons other than `ogfinal`, each
array task ran serially, excluded BA, then measured AB, BA, AB with
matched nominal work. `series` follows execution order. `stats` gives
A median, B median, median of within-pair B/A ratios and sometimes
strict B wins. Changes use unrounded paired ratios. All times are
seconds. `seconds` covers the entire process. Audit-only rows contribute
no timing estimates.

### Fixed CLI and branch-enabled ranked search

Fixed CLI uses one unrestricted round, fixed root, parameters and
branches, no staging or batching and a 2,400 s ceiling. These prefixes
stopped at `max-evaluations`. On X1 the initial score and 19,996 NNI
charges leave 3,200,003 or 660,003 SPR placements. OG caps are 155,000
evaluations. Fixed `spr_s` is inclusive midpoint time. Zero readings
on OG have no ratio. Peak RSS is the maximum over measured runs.

| Array task and case | Cap | Wall A / B | Paired B/A | Wins | Midpoint A / B | GiB A / B |
|---|---:|---:|---:|---:|---:|---:|
| interval .1 saved DNA | 3,220,000 | 24.52 / 14.81 | 0.60726 | 3/3 | 14.16 / 8.11 | 10.65 / 10.45 |
| .3 saved DNA | 680,000 | 17.56 / 15.27 | 0.86959 | 3/3 | 8.80 / 7.11 | 10.65 / 10.46 |
| .4 mix DNA | 3,220,000 | 39.08 / 28.07 | 0.64622 | 3/3 | 25.77 / 18.20 | 10.65 / 10.45 |
| .5 resumed LG | 680,000 | 44.80 / 47.06 | 1.03415 | 0/3 | 26.20 / 28.51 | 14.33 / 14.33 |
| .6 OG LG | 155,000 | 580.26 / 567.21 | 0.98046 | 3/3 | 0 / 0 | 0.33 / 0.33 |
| .7 OG DNA | 155,000 | 203.15 / 202.95 | 1.00222 | 1/3 | 0 / 0 | 0.31 / 0.31 |
| .8 ordinary-rate DNA | 680,000 | 12.15 / 12.30 | 1.00490 | 1/3 | 4.97 / 5.01 | 10.46 / 10.46 |
| lg .1 resumed LG | 680,000 | 36.28 / 19.07 | 0.52563 | 3/3 | 22.40 / 6.32 | 14.32 / 6.64 |
| .2 positive LG | 680,000 | 38.18 / 20.04 | 0.52353 | 3/3 | 22.83 / 6.96 | 14.32 / 6.63 |
| .5 saved DNA | 680,000 | 13.96 / 13.78 | 0.98711 | 2/3 | 6.72 / 6.65 | 10.46 / 10.46 |

Ranked runs time the real `search_nni` (`search_s`) and first SPR
proposal through return (`spr_s`). The driver forces `max-wall-seconds`
one proposal after the funded prefix. This diagnostic leaves the
neighborhood incomplete. B won all three search and SPR pairs on each input.

| Task | Funded SPR | Process A / B | Search A / B (B/A) | SPR A / B (B/A) | Evaluations / branch updates | Peak GiB A / B |
|---|---:|---:|---:|---:|---:|---:|
| interval .2 saved DNA | 3,201,024 | 48.24 / 43.35 | 47.73 / 42.84 (0.89757) | 21.62 / 16.69 (0.77180) | 3,458,030 / 238 | 10.98 / 10.81 |
| lg .3 resumed | 1,281,024 | 147.29 / 129.79 | 146.89 / 129.26 (0.87999) | 43.42 / 23.85 (0.54924) | 1,842,866 / 39,739 | 14.60 / 6.92 |
| lg .4 positive | 1,281,024 | 165.44 / 151.46 | 164.97 / 151.18 (0.91504) | 49.96 / 30.73 (0.64031) | 1,953,668 / 39,954 | 14.60 / 6.92 |

Paired scores, trees, scientific digests and charges matched. Saved
DNA uses the fitted tree and model from `previous.state`. Mix moves
its R4 distribution onto the moderate DNA control. Both long CLI cases
increased drops from 3,115,932 to 3,193,799 and retained truth RF 4.
The guarded postorder intervals require positive DNA lengths and rate
above 100. They stop at protected positions and keep canonical charging.
Saved DNA wall fell 39.27% on the long fixed prefix and 13.04% on
the short one. Ranked SPR fell 22.82% and search fell 10.24%.
The ordinary-rate control had identical drops. **LG was a negative
control** and took 3.42% longer before the separate LG change.

Both screens retain the large unrestricted R4 gates, 8,192–10,000 tips,
eight workers, full patterns, default caches, complete detection,
T = η = 0 and at least 150,000 funded placements. LG at rates ≤100
adds individual stem bounds, reusable subtree rows and cut scheduling.
Resumed LG has four isolated zeros. Fixed drops rose from 640,538 to
659,176 there and 641,795 to 659,622 on the positive tree. Truth RF
stayed 8 and 120 respectively. Paired CLI savings were **47.44% and
47.65%**, versus **12.00% and 8.50%** in ranked search. The six
`lgwindows` audits checked 21,280 stems in 900,000 positions with zero
violations at start, middle and tail.

### Position and refit diagnostics

`positions` uses one instrumented patched driver `64fda94e603f` for
both modes. Each local window starts with 1,024 seeds. Ten panels
of 320,000 follow in timed runs. Most of the reduction was in filtering.

| Task and offset | Scan `wall` A / B | Paired B/A | Filter A / B | Read A / B | Process A / B |
|---|---:|---:|---:|---:|---:|
| .1 · 0 | 30.95 / 19.37 | 0.61833 | 30.24 / 18.97 | 0.36 / 0.14 | 33.02 / 21.43 |
| .3 · 20,900,000 | 35.70 / 22.35 | 0.67307 | 31.37 / 18.12 | 4.03 / 4.06 | 38.93 / 25.48 |
| .5 · 199,710,000 | 23.75 / 19.43 | 0.81815 | 19.67 / 15.41 | 3.80 / 3.79 | 26.54 / 22.32 |
| .7 · 396,325,778 | 27.24 / 16.10 | 0.60673 | 25.67 / 14.75 | 1.36 / 1.14 | 32.15 / 21.02 |

Generation medians ranged from 0.26–0.33 to 0.21–0.26 s. The four
321,024-position audits recorded 875,108 drops and zero violations.
The two interior audits had zero early drops.

**Keep both refit deltas experimental.** `deltaone` compares the
`12df4859` core against `spr_refit_delta.patch`. `jointreuse` compares
`INTERVAL_ONLY` on `feaf16bb` against `interval_delta.patch` on that
same base. Each measures two passes. The small perturbation changes D/L and the
fast R4 coordinate. DTL changes only D/L. The large perturbation sets
the fast rate to 100, leaving the interval path.

| Task | Positions per pass | Replay hits | `scan_s` A / B | Paired B/A | Process A / B |
|---|---:|---:|---:|---:|---:|
| deltaone .1 small | 641,024 | 104 | 20.52 / 24.37 | 1.17690 | 25.18 / 28.59 |
| .2 DTL | 641,024 | 507,504 | 24.57 / 25.20 | 1.04207 | 26.69 / 27.40 |
| jointreuse .1 small | 1,601,024 | 1,146,485 | 17.09 / 24.82 | 1.65827 | 19.66 / 27.79 |
| .3 large | 1,601,024 | 0 | 29.99 / 30.20 | 1.00185 | 32.96 / 33.10 |

Replay setup in the two recorded `deltaone` examples took about
4.11 and 4.18 s. The small `jointreuse` scan ratios spanned 0.608–2.303.
Four `deltaone` and two `jointreuse` audit tasks checked 1,752,307 and
1,275,583 drops across both passes with zero violations.

### Root and η profiling

`eta` tests `root_eta_share.patch` on `feaf16bb`. `joineta` applies it
to `4d5dec01`. Eligible positive-transfer profiles reuse directional
rows and share spare lanes across masked columns. The driver starts at
D/L = 0.1/0.2 and η = 0.35 DNA or 0.45 LG by default, with 2,000,000
evaluations and 2,400 s available. Both trials preserved
ordered tables, charges, fitted η, scores and selected edge 2 for X1.
At T = 0.1, all 19,997 rows matched, including 19,986 DNA and 19,988
LG skips. Charges were 739,977 and 739,970. Every positive X1 pass
won 3/3 pairs. Integrated pass time fell 26.87% on DNA and 25.90%
on LG. Median peak RSS rose by about 0.03 GiB.

| Task and model | Pass `wall` A / B | Paired B/A | Screen A / B | Process A / B |
|---|---:|---:|---:|---:|
| eta .1 DNA | 102.23 / 74.94 | 0.73376 | 77.47 / 49.34 | 107.48 / 80.35 |
| .3 LG | 107.09 / 77.90 | 0.73031 | 77.47 / 48.31 | 113.30 / 83.98 |
| joineta .1 DNA | 102.46 / 75.40 | 0.73134 | 77.61 / 50.04 | 107.66 / 80.63 |
| .4 LG | 106.85 / 79.30 | 0.74103 | 77.44 / 49.24 | 112.50 / 84.93 |

Zero transfer keeps triangular dispatch. In `eta` .2/.4 full passes
took 1232.01 / 1233.94 s for DNA (paired 1.01433) and 1325.96 /
1314.50 s for LG (0.95533). The `joineta` T = 0 controls cover only
128 rows. With zero then positive starting η, DNA .2/.3 took
8.42 / 8.65 and 8.06 / 8.40 s (+3.43%, +4.12%), LG .5/.6
11.69 / 10.89 and 9.59 / 10.65 s (−6.80%, +3.77%).
On 1,001 OG rows, `eta` .5–.8 paired ratios for T = 0.1 then 0
were 1.00487 and 0.98707 for DNA, 1.00561 and 0.98696 for LG.
Positive OG used four workers and zero transfer one. These controls
show no consistent gain.

## Separate release evidence

The [macOS arm64 checks](interval-checks-20261224.md) passed 116/116
reference-enabled and 91/91 native Release CTests. Each adoption report
records 3/3 selected ASan/UBSan passes. The [five-method table](interval-checks-20261224.md#standing-five-method-comparison)
covers 560/560 fresh JC fits, 112 each for GeneRax DL, GeneRax DTL,
aioi DL, aioi DTL and aioi DTLX. Family-weighted normalized RF means
were 0.1300, 0.0981, 0.1336, 0.1046 and 0.0866. Zero missing, failed,
partial, timed out or reused. A single worker, 60 s ceiling and up to
500,000 aioi evaluations exercise smaller inputs with unequal work.

## Replay

Use the [fixture inventory](spr-root-trials-20261223/inputs.sha256),
[saved fit and interval driver](spr-interval-20261224.md#reproduction),
[LG driver](lg-survivors-20261224.md#reproduction-and-verification)
and [root driver](root-eta-share-20261224.md#reproduction).
Use matching historical builds and grouped fixtures in fresh working
directories with `ml` and `result` output directories. Verify the study
hashes first. The receipt supplies argv examples. Full replay requires
the archived binaries and plans. Use `runtime/plain` and `runtime/probe`
for A and B, `runtime/rankA` and `runtime/rankB` for paired drivers.
For `positions` use `base` and `range` on the same binary. Follow the
[scale replay](freerate-scale-20261224.md#linux-replay-on-the-installed-cli)
for the switch only. Keep the ordinary example's flags.

Export `RECEIPT` with the absolute path of the copied JSON. For a CLI case
choose `ordinary`, `ogfinal-normal`, `interval-fixed` or `lg-fixed` and
select the matching binary. For other ordinary inputs replace the fixture
directory and use `aa` and `LG+R4` for protein. Run each example below
in its corresponding study bundle.

```sh
CASE=ordinary ARM=probe python3 - <<'PY'
import json, os
with open(os.environ["RECEIPT"]) as f:
    argv = json.load(f)["examples"][os.environ["CASE"]]
argv[0] = "runtime/" + os.environ["ARM"]
os.execv("/usr/bin/time", ["/usr/bin/time", "-v", *argv])
PY

runtime/rankB ml-x1-b-dna dna 3201024
runtime/rankB resume-large-x1-a-aa aa 1281024
runtime/rankB large-x1-b-dna previous.state ml range 0 10
runtime/rankB large-x1-b-dna previous.state 1536 641024 small time 0
runtime/rankB large-x1-b-dna previous.state 1536 1601024 small time 0
runtime/rankB large-x1-b-dna dna 2400 0.1
runtime/rankB large-x1-a-aa aa 2400 0.1
```
