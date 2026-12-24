# Linux performance and FreeRate diagnosis at 10,000 tips

24 December 2026 JST · aioi 0.1.61-dev · production `a75a1723` · main through `82e0e996`

M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

**Keep the high-rate DNA matrix checks.** On the saved X1 B fit,
screening cut median paired wall time by **56.23%** for a fixed CLI
prefix and **46.87%** for a branch-enabled ranked search prefix.
Both cost about **8 GiB** more peak RSS. Scores and trees matched.
Keep projection reuse and write avoidance experimental. The FreeRate
profile supports retaining the fitted model without a new rate cap.

## Evidence and comparisons

The [Linux receipt](matrix-linux-20261224.json) is the unchanged 189,025-byte
aggregate, SHA-256
`eb636f9d0f15ab5831dc41c0cd03c4cc3f5050b84920247e38a1ecb75ac550a5`.
The upstream audit checked each task archive and member inventory,
physical core binding, command arguments and digests before aggregation.
It compared production files byte for byte using case-sensitive names.
Local checks covered the receipt hash, task counts, score sums,
fingerprints, pairing and checkpoint interpolation. Recomputing splits
requires the archived trees. The receipt includes commands and ranked
driver source in `examples`, fitted parameters in `fit` and build hashes
in `studies`.

| Study | Build | Array | Tasks archived | Commands | Shared files |
|---|---|---|---:|---:|---:|
| Fixed CLI | 137080540 | 137080541 | 4/4 | 32/32 | 31 |
| Ranked search | 137080546 | 137080547 | 2/2 | 16/16 | 25 |
| Projection A/B/C | 137082482 | 137082483 | 5/5 | 90/90 | 34 |
| Two NNI starts | 137082501 | 137082503 | 2/2 | 14/14 | 25 |
| Common-scale NNI | 137083096 | 137083097 | 1/1 | 7/7 | 22 |

All **159/159 planned commands** in 14/14 tasks ran as designed,
including warm-ups and deliberate prefix stops, from 10:19:39 to 11:23:42 JST.
The diagnostic trace and two live ML snapshots are separate. The Linux
builds used GCC 13.2, C++20, CMake Release and [pinned CPU BEAGLE](../../dependencies.lock.json)
`615c8531`. Each task used eight bound physical cores on shared
`mjobs.q` with local XFS scratch. Task 137080541.2 used AMD EPYC 9654.
The rest used Intel Xeon 6966P-C. Each timed block ran serially within
its allocation. This exploratory design repeats cases under variable load.

Each simulated family has 10,000 labelled tips in 1,000 species.
X1 B uses all 1,536 DNA sites and X1 A all 768 amino acid sites.
Joint = S + R, where S is log sequence likelihood and R is the log of
the sum over reconciliation histories, including conditioning. The prior
is zero. Linux RF is raw unrooted Robinson–Foulds distance from DendroPy
`symmetric_difference`. A pair compares arms on the same input.

**Paired** means the median of within-block time ratios, using unrounded
observations. Paired changes use 100 × (paired ratio − 1).
**Arms** divides the two arm medians. Wins count strictly shorter times.
Times are seconds. GNU time measures whole commands and process peak RSS.
Ranked search uses steady-clock `ns / 1e9` around `search_nni` and
`spr_ns / 1e9` from the first SPR proposal to return. CPU seconds are
separate. Peaks are maxima over measured runs, excluding warm-ups.
One GiB equals 1,048,576 KiB.

## Stage 1 · Guarded clade screening

A is `fd56e5bf` and B is `a75a1723`. CLI binary SHA-256 prefixes are
`44146f9b30ce` / `744258438b93`, ranked binaries `7a4e1de63f46` /
`e7c8e05d40dc`. Each task excluded BA then timed AB, BA, AB in order.

The [original gate study](high-rate-clade-20261224.md) traced the lost
screening to the fourth rate exceeding 100. Above 100 the extension
requires positive DNA branches, the matching workspace, safe full,
half and fused transition matrices and per-site scale checks. Uncertain
cuts stay open. The existing unrestricted R4 gates include 8,192–10,000
tips, full patterns, default caches, eight workers, at least 150,000
funded placements, complete detection and T = η = 0. High-rate protein
and zero edges remain excluded. Scoring, charging and fitting are unchanged.

* **ML** denotes the earlier fit reconstructed from `previous.state`.
  It uses the saved tree, lengths, π, R4 rates and weights, the original
  mapping and D/L = 1.8469665433/1.1681932977. GTR exchangeabilities
  come from Qᵢⱼ / πⱼ relative to GT.
* **Mix** puts only that R4 mixture on the previous fitted DNA tree with
  the positive control's other GTR parameters and D/L = 1.84687/1.1681.
* **DNA** and **LG** use the fitted control trees and [moderate R4 settings](../../benchmarks/streamed_spr/clade_hierarchy.cpp)
  with maximum rates 3.5510 and 3.2772. LG uses D/L = 2.20077/1.564.

### Fixed CLI

`aioi infer` used fixed DTLX parameters, branches and root, seed 0,
one unrestricted SPR round, radius 0, support, traceback, staging and
both batching options off. All 32 commands returned exit 6 at
`--max-evaluations 680000` before the 2,400 s ceiling. One initial
score and 19,996 NNI charges left **660,003 SPR placements** per run.

| Task | Wall A / B | Arms B/A | Paired B/A | Wins | CPU A / B | Pruned A / B |
|---|---:|---:|---:|---:|---:|---:|
| .1 ML | 29.29 / 12.82 | 0.43769 | 0.43769 | 3/3 | 100.50 / 32.48 | 0 / 642,654 |
| .2 Mix | 64.42 / 27.06 | 0.42006 | 0.40418 | 3/3 | 186.48 / 82.49 | 0 / 642,654 |
| .3 DNA | 16.32 / 15.54 | 0.95221 | 0.94975 | 2/3 | 54.84 / 52.18 | 642,654 / 642,654 |
| .4 LG | 36.45 / 36.64 | 1.00521 | 1.00460 | 0/3 | 108.36 / 108.29 | 640,538 / 640,538 |

B pruned 97.37% on both high-rate cases. Mix wall time fell 59.58%.
The controls already screened. DNA paired ratios spanned 0.945–1.122
and LG took 0.46% longer with nearly unchanged CPU.

### Branch-enabled ranked search

The receipt driver calls the real `search_nni` with fixed root, branch
fitting, one round and 500,000,000 evaluations available. It forces
`max-wall-seconds` on proposal **1,601,025** after 1,024 seed placements
and five panels of 320,000. This artificial stop leaves the neighborhood
incomplete in all 16 commands. The 1,621,021 proposals include 19,996
NNI and the uncharged stop. Each source has 399,526,802 legal SPR positions.

| Task and interval | Median A / B | Arms B/A | Paired B/A | Wins |
|---|---:|---:|---:|---:|
| .1 ML command | 75.73 / 39.22 | 0.51789 | 0.53427 | 3/3 |
| ML search | 75.213507 / 38.721947 | 0.51483 | 0.53127 | 3/3 |
| ML SPR | 49.421961 / 13.334175 | 0.26980 | 0.28088 | 3/3 |
| ML branches | 22.953637 / 22.973027 | 1.00084 | 1.00028 | 1/3 |
| .2 Mix command | 119.54 / 93.24 | 0.77999 | 0.77408 | 3/3 |
| Mix search | 118.943175 / 92.554292 | 0.77814 | 0.77284 | 3/3 |
| Mix SPR | 45.825267 / 17.368150 | 0.37901 | 0.37901 | 3/3 |
| Mix branches | 72.737928 / 72.870033 | 1.00182 | 1.01721 | 1/3 |

SPR time fell **71.91%** on ML and **62.10%** on mix. Branch fitting
took about 73 s on mix, limiting the search saving to **22.72%**.
Median search CPU was 246.644 / 78.214 s on ML and 357.155 / 186.742 s
on mix.
A pruned zero. B pruned 1,587,864 / 1,601,024 on ML and
1,587,901 / 1,601,024 on mix. Evaluations and branch updates matched
at 1,858,030 and 238 on ML, 2,209,859 and 39,781 on mix.

### Memory and equivalence

| Case | Peak RSS A / B KiB | A / B GiB |
|---|---:|---:|
| CLI ML | 2,784,732 / 11,166,904 | 2.656 / 10.650 |
| CLI mix | 2,793,756 / 11,171,540 | 2.664 / 10.654 |
| CLI DNA | 10,962,204 / 10,964,444 | 10.454 / 10.457 |
| CLI LG | 15,021,220 / 15,020,404 | 14.325 / 14.325 |
| Ranked ML | 3,133,832 / 11,513,856 | 2.989 / 10.980 |
| Ranked mix | 3,134,532 / 11,510,820 | 2.989 / 10.978 |

The high-rate increase of 7.99 GiB is consistent with the existing
8 GiB projection cache across panels. Including warm-ups the largest
peak was 15,022,024 KiB (14.326 GiB) on LG.

| Case | Joint | S | R | RF truth / start | Tree / history or search digest prefixes |
|---|---:|---:|---:|---:|---|
| CLI ML | −6648076.696051471 | −6623093.918368696 | −24982.777682774744 | 4 / 0 | `e3ea829c3a4f` / `d9101f980fd5` |
| CLI mix | −6710307.608099144 | −6685324.830416819 | −24982.77768232489 | 4 / 0 | `4f63430e60cc` / `64fcd78ed342` |
| CLI DNA | −6726911.683588284 | −6701928.905905959 | −24982.77768232489 | 4 / 0 | `4f63430e60cc` / `c3424a130f1b` |
| CLI LG | −4221994.839689288 | −4196960.858045847 | −25033.981643441202 | 8 / 2 | `431221180a87` / `dab5b0bd9c28` |
| Ranked ML | −6648076.6959914044 | −6623093.9183086297 | −24982.777682774744 | 4 / 0 | `3ebaa844e90b` / `5a39d2cc3eee` |
| Ranked mix | −6709844.4818009017 | −6684861.7041185768 | −24982.77768232489 | 4 / 0 | `3ebaa844e90b` / `7b96e67fc54f` |

Within each case, component scores, joint, tree and scientific digests
matched. CLI paired RF was zero. Only LG accepted an NNI. No run
accepted an SPR. Ranked RF follows from the unchanged starting topology.
The ranked digest also covers lengths, trace, counts and stop reason.

## Stage 2 · Projection reuse and write avoidance

Array 137082483 resets A to guarded production. B tests the
[projection experiment](saturated-projection-20261224.md) at `bad5a627`,
including exact fourth-class reuse, positive-zero shortcuts and fewer
sister input writes. C avoids those writes alone and keeps dense
arithmetic. B and C passed Linux `spr_boundary` before submission.

Task .1 ran the [census and unfiltered scorer](../../benchmarks/streamed_spr/saturated_projection.cpp)
once each per arm. All three census outputs matched SHA-256
`5f5b90b691bf337ede52b49281d412323768c866aecae2953a4626af179df783`.
Full and half matrices matched bitwise on **19,834/19,998** source
edges in class four and **19,996/19,996** potential fusions. Classes
1–3 and the moderate R4 control had zero matches. No matrix had four
identical parent rows. The local source count was 19,816, so reuse
depends on the computed bits.

All three arms gave the same ordered digest of cut, target and binary64
midpoint over **321,024/321,024** unfiltered placements,
`78d57ff76cc42acdc70ec6c3bb803868e3f89034f966a7cefec7949c2f67b9f8`.
The earlier local A/B digest starts `d256f9bebc30`. Agreement is
within platform. A/B/C scorer times were 6.077 / 6.191 / 4.410 s and command
times 6.58 / 6.70 / 4.95 s, with peaks 594,492 / 594,188 / 594,188 KiB.
These single checks supply no repeat estimate.

Tasks .2–.5 used the Stage 1 CLI and ranked windows. Each excluded
BCA, then measured ABC, BCA, CAB, ACB, CBA, BAC. All **84/84** commands
(42 CLI budget exits and 42 forced ranked stops, including warm-ups)
reproduced the guarded scores, counts, drops, tree and history or ranked
digest above. Each CLI arm retained RF 4 to truth. Output hashes that
include timing vary across repetitions.

| Command | Wall medians A / B / C | Paired B/A | C/A | B/C | Wins B/A, C/A, B/C | Arms B/A, C/A |
|---|---:|---:|---:|---:|---:|---:|
| .2 CLI ML | 16.420 / 15.430 / 15.520 | 0.99124 | 0.96351 | 1.03971 | 4, 4, 2 of 6 | 0.93971, 0.94519 |
| .3 CLI mix | 15.750 / 15.660 / 15.655 | 1.00447 | 0.99288 | 1.00516 | 3, 3, 3 of 6 | 0.99429, 0.99397 |
| .4 Ranked ML | 41.440 / 41.205 / 40.515 | 0.97940 | 0.98094 | 1.01451 | 5, 5, 2 of 6 | 0.99433, 0.97768 |
| .5 Ranked mix | 103.810 / 104.880 / 105.390 | 1.01586 | 0.97817 | 1.04262 | 2, 4, 2 of 6 | 1.01031, 1.01522 |

| Ranked interval | Wall medians A / B / C | Paired B/A | C/A | B/C |
|---|---:|---:|---:|---:|
| ML search | 40.904 / 40.669 / 39.959 | 0.97877 | 0.98139 | 1.01508 |
| ML SPR | 15.118 / 14.911 / 14.036 | 0.93094 | 0.95675 | 1.05418 |
| Mix search | 103.112 / 104.250 / 104.768 | 1.01615 | 0.97791 | 1.04252 |
| Mix SPR | 19.779 / 19.527 / 18.438 | 0.98645 | 0.90900 | 1.21579 |

| Command | CPU medians A / B / C | Paired CPU B/A, C/A | Peak RSS A / B / C KiB |
|---|---:|---:|---:|
| CLI ML | 53.495 / 50.625 / 50.250 | 0.91011, 0.93373 | 11,166,980 / 11,166,232 / 11,166,220 |
| CLI mix | 44.600 / 46.455 / 46.205 | 0.99854, 1.05645 | 11,167,392 / 11,168,132 / 11,166,928 |
| Ranked ML | 95.310 / 100.055 / 97.380 | 1.02427, 0.99499 | 11,509,672 / 11,509,612 / 11,510,760 |
| Ranked mix | 198.835 / 201.860 / 190.525 | 1.00542, 0.95271 | 11,511,352 / 11,509,440 / 11,509,756 |

Peak RSS stayed near 10.65 GiB for CLI and 10.98 GiB for ranked.
B beat A in 14/24 command pairs and beat C in 9/24. Paired B/C exceeded
one in every case. C beat A in **16/24** with savings of 0.71–3.65%.
Its CLI mix CPU rose 5.64% and its ranked mix command median rose
1.52% despite a 2.18% paired wall saving. All four C/A wall ranges
crossed one. Neither experiment shows a stable whole-command benefit
on these shared allocations.

## Stage 3 · Rate and branch scale

### Two starts and a common model

Production ran 14/14 ordinary batched NNI searches in 137082503.
Task .1 started at the original tree (truth RF 128, all lengths 0.075)
and .2 at the saved fit (RF 4). Each used seven fixed profiles,
`--topology-moves nni --nni-batching on`, fixed root, T = η = 0 and
no SPR, branch or model optimization. Limits were 100,000 rounds,
10¹² evaluations and 2,400 s. Each stopped at
`no-improving-tested-move`.

For saved fast rate r and weight w, set the fourth rate to h and divide
the other rates by c = (1 − wr)/(1 − wh). Weights and unit mean stay
fixed. Adjusted lengths multiply by c to preserve the three slower
rate × length products. Fixed lengths leave those products free to change.
Each joint uses its own profile. Counts and RF refer to the original
start. RF compares its endpoint to truth and to the profile 0 endpoint.

| Profile | h | Length factor | Accepted / evaluations | RF truth / 0 | Original joint | Fitted joint | Wall original / fitted |
|---|---:|---:|---:|---:|---:|---:|---:|
| 0 saved | 5197.900693 | 1 | 2 / 59,990 | 14 / 0 | −6910912.483220 | −6648076.696051 | 9.70 / 6.57 |
| 1 adjusted | 1000 | 0.593782 | 2 / 59,990 | 14 / 0 | −6910912.483220 | −6648076.696051 | 12.95 / 6.66 |
| 2 adjusted | 100 | 0.546212 | 2 / 59,990 | 14 / 0 | −6910912.483220 | −6648076.696051 | 10.31 / 6.46 |
| 3 adjusted | 10 | 0.541871 | 2 / 59,990 | 14 / 0 | −6910912.483220 | −6648076.696051 | 10.92 / 6.60 |
| 4 adjusted | 3 | 0.541536 | 1 / 39,994 | 16 / 2 | −6896314.605826 | −6648076.696051 | 7.85 / 6.57 |
| 5 fixed | 100 | 1 | 2 / 59,990 | 18 / 4 | −6941567.970886 | −6747132.938277 | 10.19 / 6.57 |
| 6 fixed | 3 | 1 | 1 / 39,994 | 18 / 4 | −6944657.271233 | −6746332.518426 | 8.64 / 6.35 |

All seven fitted starts took 19,997 evaluations, accepted zero moves
and retained RF 4. Their adjusted scores agreed with the saved fit
within 1.87 × 10⁻⁹. At fixed lengths h = 100 cost 99,056.242225 log
units. Peak RSS was 2,602,052 / 2,591,748 KiB (2.482 / 2.472 GiB)
for original / fitted. Each profile ran once per start.

**Compare topologies at common lengths and rates.** Task 137083097.1
restored all 19,998 lengths of each original-start endpoint to 0.075,
installed the fitted high-rate model, recorded the first joint and
repeated the same NNI search. Differences use the original profile 0
endpoint as reference.

| Profiles | First joint | Difference | Further accepts | Evaluations per run |
|---|---:|---:|---:|---:|
| 0–3 | −6910912.483219675 | −9.31 × 10⁻¹⁰ | 0 | 19,997 |
| 4 | −6910912.741349690 | −0.258130 | 1 | 39,993 |
| 5–6 | −6910914.005275222 | −1.522056 | 1 | 39,994 |

All 7/7 stopped with no improving tested move at −6910912.483219675,
tree hash prefix `dd4d5a1d9321`, RF 14 to truth and zero to profile 0
(6.48–7.97 s, peak 2,598,380 KiB or 2.478 GiB). The apparent gain for
adjusted h = 3 on its own scale disappears on the common scale.
The [local FreeRate profile](freerate-profile-20261224.md) found zero
modal sites out of 1,536 for the fastest class and a log₁₀ posterior
expected count of −2510.263 on the saved fit. A very small weight can
still carry 45.86% of the mean rate. This near-flat direction on one
fitted tree gives no basis for clipping or dropping a class.

### Linux optimizer trace

Build 137086444 applied the committed [trace instrumentation](../../benchmarks/streamed_spr/freerate_profile.patch)
to **`fd56e5bf`**. Job 137086445.1 followed the ordinary ML settings
below from the original start. Automatic η begins on the η = 0 boundary.
D/T/L start at 0.1/0.1/0.2. The trace records 39 stages and 5,364 trials.
Share is rate times weight. The first trial above 100 beat the best
sample so far in its optimizer step. The next row shows the committed fit.

| Linux action | Evaluation | Rate | Weight | Share | Joint |
|---|---:|---:|---:|---:|---:|
| Initial | 1 | 2.386294 | 0.25 | 0.596574 | −7099473.790774 |
| Initial DNA fit | 315,170 | 4.531617 | 0.10662384 | 0.483178 | −6701822.256221 |
| End round 5 | 3,437,774 | 4.531617 | 0.10662384 | 0.483178 | −6687337.360845 |
| First trial above 100, improving | 3,439,701 | 128.533163 | 0.0036182013 | 0.465059 | −6648132.118325 |
| First joint refit | 3,440,210 | 4362.341171 | 0.0001051330 | 0.458626 | −6648125.151085 |
| Round 6 refit | 4,578,506 | 5197.748006 | 0.0000882301 | 0.458598 | −6648099.179302 |
| Round 9 refit | 6,844,856 | 5197.900693 | 0.0000882293 | 0.458607 | −6648077.507822 |
| Round 10 broadening | 7,695,449 | 5197.900693 | 0.0000882293 | 0.458607 | −6648076.696051 |

Four SPR batches and one NNI preceded the first joint refit. It gained
39,212.209760 log units (S +26,230.026688 and R +12,982.183071).
Multiple parameters changed together. Round 6 accepted an SPR and
rounds 7–10 accepted NNIs. At broadening the total length was 2028.466616,
with 10 accepts, 152,051 branch updates and the saved R4 vector.

The [local Apple trace](freerate-profile-20261224.md) first fitted
11.956712. Its early trial at 194.974450 lost. Its first improving
crossing was 112.047067 at evaluation 3,438,324, also in the first
joint refit, which ended at 5198.605985. At broadening it reached
5199.080721 and joint −6648076.696721 after 7,703,168 evaluations
and 159,735 branch updates. The onset agrees despite different paths.

The Linux round 11 `spr_scan` checkpoint at 780.003 s showed
2,558,500/399,526,802 placements, 10,293,942 evaluations and reported
`getrusage` peak RSS 3,452,656 KiB (3.293 GiB). The separate
[resident sample](../../src/numerics/progress.cpp) from `statm` was
2,968 KiB higher. Deliberate SIGTERM at 781.615 s gave
`diagnostic_stop` (−15). This run supplies no speed comparison.

## Ordinary ML in progress

A is 137073942.1 (build 137073941) and B is 137080598.1 (137080596).
A's earlier build has the exact Stage 1 CLI baseline binary hash.
B matches the production CLI. Both plans and all [five input hashes](spr-root-trials-20261223/inputs.sha256)
match. These two runs overlapped on different shared Xeon 6966P-C hosts.

The `scan.A.plan` command uses X1 B, GTR+R4, DTLX ML, all roots,
automatic η, eight threads, seed 0, unrestricted SPR with
`radius4-adaptive` staging, SPR batching and positive-start NNI batching.
Sequence seeding, support and traceback are off. Each allows 100,000
rounds, 10¹² evaluations and 169,200 s (47 h). The shared ceiling
allows unequal work and elapsed time.

For each phase, intersect the ranges of completed positions. Interpolate
elapsed seconds linearly between the checkpoints bracketing each end of
that overlap. Subtract the two times within each run. Here **A/B** divides
partial durations from one run per arm. Checkpoints are repeated samples.

| Phase | Samples A / B | Common positions from → to | Count | Seconds A / B | Positions/s A / B | A/B |
|---|---:|---:|---:|---:|---:|---:|
| First unrestricted SPR | 24 / 15 | 12,801,027 → 388,161,055 | 375,360,028 | 8585.302646 / 1260.006300 | 43,721 / 297,903 | 6.8137× |
| `candidate_rescoring` | 11 / 15 | 20,501,021 → 41,008,363 | 20,507,342 | 429.643842 / 79.206113 | 47,731 / 258,911 | 5.4244× |

Both scan incumbents were **−6648076.696051472** (S −6623093.918368697,
R −24982.777682774744). Both last observed best proposals were at
20,944,473 with joint −6648083.248325926, below the incumbent.
Rescoring showed **−6648076.695978305** (S −6623093.918295566,
R −24982.777682739426), 10 accepts and 152,421 branch updates on both.
Observed peaks were 3,454,780 / 11,808,860 KiB (3.295 / 11.262 GiB).

At 11:23:49 JST A was still rescoring. At 11:24:13 B showed branch
optimization in round 11 at 807,743,596 evaluations and 152,647 branch
updates with the same objective. Both snapshots were open. Host load,
sampling gaps and incomplete windows limit the comparison. Full ML
wall time, final RF and convergence remain unresolved.

## Separate release checks

The [release report](matrix-checks-20261224.md) and [verification receipt](matrix-checks-20261224.json)
cover the installed `a75a1723` Release on macOS arm64, AppleClang 21
and CMake 3.31.8. All 130 production files here match the recorded
source digest. CTest passed 116/116 with references, 91/91 native and
3/3 under ASan/UBSan. The high-rate and instrumented hierarchy self-tests
passed. One Linux-only GNU time subtest was skipped on macOS.

The [standing comparison](../five_method_comparison.md) completed
560/560 fresh fits, 112/112 each for GeneRax DL, GeneRax DTL, aioi DL,
aioi DTL and aioi DTLX. Family-weighted normalized unrooted RF means
were 0.1300, 0.0981, 0.1336, 0.1046 and 0.0866 respectively. Missing,
failed, partial, timed out and reused counts were each 0/560. All 560
tree hashes and 336 aioi evaluation counts matched the previous check.
One-worker JC fits under a 60 s ceiling with up to 500,000 aioi
evaluations test endpoints. Consumed time and work differed. The suite
does not exercise the eight-worker screen.
