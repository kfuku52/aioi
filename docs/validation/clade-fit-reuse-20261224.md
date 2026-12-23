# Reusing clade bounds across an SPR refit

24 December 2026 JST · supplied integrated tree 866a596f · aioi 0.1.61-dev
· M4/M6 · AIOI_SPEC v0.3.0 §§8.2–8.5, 12–13, 15.3 · RQ-04, 05, 08–12, 16–18, 20

**Keep reuse experimental.** After real DNA ML fitting, B avoided
8,375 of 8,397 group queries and saved 4.06% on the SPR replay alone.
Including recording, median paired wall time for both SPR passes rose
0.12% across four pairs. In protein ML both generations changed, so
there were **zero skips** and the two passes cost 1.17% more in one pair.
Only the branch-only control reused sequence rejections, saving 7.64%
across both passes in two pairs. Every paired objective and tree matched.

## What ran

[The experimental patch](../../benchmarks/streamed_spr/clade_fit_reuse.patch)
and [private header](../../benchmarks/streamed_spr/clade_fit_reuse.hpp) add
round-local storage to `search_joint`. Production files are unchanged.
A is the supplied [fixed groups of 64](clade-integrate-20261224.md)
with [isolated-zero guards](clade-zero-20261224.md). B adds reuse.
Both retain the [native clade filter](clade-screen-production-20261223.md).
No hierarchy, installed switch, new dependency, transfer calculation or
likelihood change. The one addition in `undated.cpp` exports the immutable
context owner and parameters of an already admitted bound to its internal key.

The [scratch control](../../benchmarks/streamed_spr/clade_fit_control.patch)
is separate and identical for A and B. It runs the CLI's real search, fitter
and final verification. The earlier [identical-input replay](clade_replay-20261223.md)
and [small-search experiment](spr_revisit-20261223.md) measure different work.

* Use the resumed X1 B DNA and X1 A protein trees, each with all 10,000
  distinct genes, original mapping to 1,000 species and starting edge lengths.
  Take the first 64 of 1,536 DNA sites and first 128 of 768 AA sites.
  These give 64 and 128 full, unblocked patterns. AA is at the LG lower
  admission threshold. The four isolated AA zeros mark 18 incident edges.
  No optimizer state is imported.
* D and A1 use **ML** GTR+R4 and LG+R4, respectively. Use DLX with
  η fixed at zero to enforce T = 0 while fitting D and L. DNA starts at
  D/L = 1.84687/1.1681 and AA at 2.20077/1.564. This tests the same
  undated zero-transfer search path. The historical `dtlx_eta0_boundary`
  can also fit T. The reported Linux 32,671 s SPR and 32,100 s
  `candidate_rescoring` over two rounds are motivation only.
* F is a separate positive control with DTLX fixed at the DNA starting
  parameters, T = η = 0. It fits branches, including the stored proposals.
  It measures the case of two unchanged model generations. Only D and AA
  measure reuse after both sequence and reconciliation ML fitting.
* The control omits the initial branch sweeps to preserve the supplied
  source and the eligibility of its zero pattern at reduced site counts.
  The initial ML sequence fit runs. Each search takes one round, fixed
  root, unrestricted radius, K = 8, no staging or batching, no sequence
  seed, 8 requested workers, default caches and 20,000,000 evaluations.
  It caps both the declared and consumed legal SPR stream at the same
  first **321,024** positions. Full counts are
  [399,526,802 and 399,516,058](clade-hierarchy-20261224.md).
  The four exploratory positions use the capped total including 19,996
  NNI rows. The first 1,024 SPR placements seed the heaps. The next
  320,000 fill one standard production panel.
* Force the stall path despite a first-pass gain and bypass the return to
  topology search for a continuous gain. Keep real shortlist rechecks,
  refinement, `fit()`, `all_branches(8)`, NNI rescoring and SPR replay.
  Each replay visits three stored, fitted SPR trees. Commit after replay
  and return `forced-replay` for ordinary CLI verification. There is no
  stall rescue, subsequent round or convergence claim. The observed
  gains would **prevent** this exact replay in a regular search.
  The experiment measures conditional savings and hit potential.
  It cannot estimate replay frequency.
* P1 and P2 have **no scratch control**. These are regular fixed-model,
  fixed-branch DTLX DNA and AA runs from the same inputs, limited to
  341,021 evaluations. The regular commands test the unaffected path.
  No compact refit is expected. All cases have a cooperative 240 s search
  wall cap, no CPU cap, no memory plan and no binding to cores.

## Reuse and invalidation

The patch stores no candidate scores, trees, site vectors or rank decisions.

1. Reapply the boundary and clade gates on each pass. Require compact ranking,
   an unrestricted streamed binary tree with 8,192–10,000 tips, full R4
   patterns, eight workers, default cache limits, 511–2,047 species-tree
   nodes, inside reuse, tree elimination, positive loss and duplication,
   T = η = 0, finite midpoints, safe lengths and arithmetic, and at least
   150,000 funded placements. CPU limits, memory plans, MAD, local MSC,
   root η profiling or failed certification exclude reuse. Both passes
   construct the ordinary bound and sequence workspace.
2. The store lives inside one round. The source is the round-local
   `const Tree current`, including root, ordered node IDs, labels, topology and inherited
   lengths. Its lifetime includes both scans. Fitting mutates `result.tree`,
   a separate incumbent. Require identical source owner, stream count and
   NNI offset. The ordinary walk checks the same cut and every target of a
   complete postorder interval, eligibility and zero mask. Store only groups
   of 3–63 edges. Match their exclusive SPR end ordinal, cut and target root.
   Root and source determine size and start. Missing, shifted, open or
   uncertain records fall through. Fitted and exploratory ordinals invalidate
   the whole containing record, then ordinary protection still opens their
   individual lanes. A masked endpoint prevents the group from forming.
3. **R** requires the pinned shared immutable context and bit-identical
   finite D/T/L and η. Backend replacement can preserve this key. Recreating
   the context misses even for equal values. Identity covers the species
   tree, mapping, multiplicities, detection, exposure and origin. Admission
   requires unit exposures, complete detection, uniform origin including
   the stem and at-least-one conditioning. The stored absolute upper bound
   includes the same copy and ascertainment corrections for the log of
   summed histories. Recompute the floor from the current incumbent,
   prior and all three heap cutoffs. An open result uses the fresh path.
4. **S** requires the same immutable `SequenceLikelihood` compressed table
   (taxa, masks, order and weights) and exact substitution state count,
   FreeRate flag and finite bit patterns for frequencies, Q, rate categories,
   weights, eigensystem and empirical exchangeabilities. Only a fully
   validated first panel can certify S. If every member was rejected at
   one finite floor f, every S is below f. Reuse that fact only at a new
   finite floor ≥ f, computed with either a reused or a fresh R bound.
   Submit remaining rows to the native filter in order, then scatter
   results to their original slots. No survivor or recheck value is cached.
5. The existing `SprClade::floor` still guards the joint and component
   comparisons at 10⁻⁶ with 10⁻⁵ padding. The original cursor charges every
   position. Ordinary re-evaluation of contenders, zero handling, shortlist
   ties, the 10⁻⁸ acceptance test and fitted-tree evaluation stay in place.
   The objective remains S + R with unit weights and zero prior here.
   Nonfinite retained midpoints abandon speculation. Fallback clears the
   store before rebuilding the ordinary workspace.
6. One 24-byte record per group, allocated in 16,384-record blocks up to
   512 blocks, gives **8,388,608 records or 192 MiB** maximum payload.
   Allocation failure while extending stops recording. Subsequent groups
   use fresh bounds. One block (393,216 bytes) sufficed in each measured
   forced run. Extra costs include block handles, one substitution copy,
   a pinned context and, on an S hit, a byte mask and temporary compacted
   move, threshold and result vectors for at most one panel. The payload
   cap is separate from RSS. Full scans could exhaust it. Compacting
   can also change when the native repeated-panel site cache is admitted.

## Observations

Per process, each forced case charged **642,048** SPR placements and
two NNI passes of 19,996. The table distinguishes work avoided by B
from the total number of dominated placements, which includes the
existing filter in both arms. The S columns count individual placements.
R columns count complete groups and exclude singletons. One R skip
avoids a call to `upper`. Surviving candidates still get exact R.

| Case | First / replay dominated | Records | Finite first floors | S certified | Same R / S | R calls avoided | S inputs omitted |
|---|---:|---:|---:|---:|---|---:|---:|
| D · DNA ML | 306445 / 306446 | 8397 | 8378 | 294794 | yes / no | 8375 | 0 |
| A1 · AA ML | 310307 / 310307 | 9037 | 8999 | 310072 | no / no | 0 | 0 |
| F · DNA branch fit | 307044 / 307044 | 8397 | 8378 | 296338 | yes / yes | 8375 | 296338 |

R stayed bit-identical in D even though the fit built 255 trial reconciliation
backends. Every S input needed a new filter decision. In A1, D/L changed
to **2.200584723764308 / 1.5638377858584096**. The small numerical
change matters. S also changed. B released all records before any replay
lookup. In D and F, groups spanning 161 placements were excluded by the
fitted or exploratory test. The 19 open first floors and three additional
exclusions leave 8,375 reusable R bounds. F omitted 92.31% of the whole
replay from sequence filtering. The fit still changed the incumbent
lengths. The old source remained intact.

| Case | ML trials in CLI | Pre-fit objective | After parameters | After branch fit | Fit updates / total | Evaluations |
|---|---:|---:|---:|---:|---:|---:|
| D | 4296 | -344852.9501618015 | -344851.0927237321 | -334910.5268092965 | 98027 / 98156 | 1836009 |
| A1 | 1635 | -711988.8344427303 | -711987.5168093081 | -703093.626150073 | 70201 / 70332 | 1825790 |
| F | 0 | -348509.7040465788 | fixed | -338181.47818067233 | 99897 / 100026 | 1854722 |

The ML trial counts include the initial sequence fit. The stall
fit raised the objective by 9942.423352504964 in D, 8895.2082926571602
in A1 and 10328.225865906454 in F. The first scan had already found
higher-scoring proposals in each case. The forced boundary discards
these first-pass incumbents when it enters rescoring. No topology
proposal beat the post-fit incumbent on replay.

In all 12 pairs, A and B had byte-identical output trees including
lengths, search histories and species quality files. The model, fit
diagnostics, stop and evaluation data, S, R, correction, prior and
objective matched. Between-arm rooted and unrooted RF were **0 / 0**
and Δobjective was **0** in every pair. The final fresh reconciliation
log difference was zero throughout. All 9 numbered pairs also matched
every native timing counter. All 7 numbered forced pairs had identical
retained SPR rows. There were no missing, failed or timed-out processes.

The ten forced pairs reached the artificial stop with exit 0.
Both regular pairs exited 6 at the intended evaluation limit, with
one accepted NNI and no completed neighborhood. Each charged 321,024 SPR
positions and generated 321,025 including the next budget check.
P1 and P2 dropped 312,557 and 311,538 positions respectively. Neither
produced any evidence of across-fit reuse.

| Case | S | R | Ascertainment correction | Objective | Rooted / unrooted RF to truth |
|---|---:|---:|---:|---:|---:|
| D | -309927.74912697164 | -24982.77768232489 | 0.4657621021663038 | -334910.5268092965 | 6 / 4 |
| A1 | -678059.6445073001 | -25033.981642772902 | 0.5747751784787503 | -703093.626150073 | 8 / 6 |
| F | -313198.7004983474 | -24982.77768232489 | 0.4657621021663038 | -338181.47818067233 | 6 / 4 |
| P1 | -323523.91781258275 | -24978.536522738945 | 0.4657621021663038 | -348502.4543353217 | 8 / 6 |
| P2 | -689267.1697029436 | -25030.27590018453 | 0.5748093658550862 | -714297.4456031282 | 10 / 8 |

I compared all rooted nontrivial descendant label sets and canonical
unrooted splits (smaller integer bit mask across both shores, omitting
singletons). Each tree had 10,000 unique gene IDs, 9,998 clades and
9,997 splits. RF is the raw symmetric difference. RF to the starting
topology was 0 / 0 for each forced tree and 2 / 2 for P1 and P2.

| Case | First / replay retained | Tree SHA-256 prefix | Trace prefix | Rank log prefix |
|---|---:|---|---|---|
| D | 41 / 38 | `431002830e72d694` | `cba4aa3cc6cfbdea` | `f3935c7acf8ba188` |
| A1 | 39 / 36 | `67b02e2b6b8d794d` | `e98cfce4507514fa` | `4769f04b5fdd3ac9` |
| F | 40 / 37 | `793bde86c5c27f9c` | `2ecd42eecbd35cf7` | `bdccb3fb54667cc9` |
| P1 | — | `50db2bd690a1d546` | `65447bfe59e7b779` | — |
| P2 | — | `bc4cc75d31dfc660` | `b831b882fda1be27` | — |

Rank logs concatenate the control's `pass=` and `rank ` lines in
original order, each ending with LF. They cover the ordered restored
SPR union, source variant, S, R, correction, prior and objective at both
passes. Pilots predate this extra instrumentation.

## Exact timings

Shared macOS 27.0.1 (26A434), Darwin 27.0.0 arm64, macOS 27 SDK,
AppleClang 21.0.0 (clang-2100.3.34.2), CMake 3.31.8, C++20 Release
`-O3 -DNDEBUG`, ordered Apple transitions, CPU double BEAGLE 4.1.0
`615c85312953c7febffc0d79b213d060e5302412`. Both programs reported
`0.1.61-dev commit=unversioned`. The sandbox denied the hardware model query.
Python 3.12.16 only prepared, timed and audited the runs.
The native targets have no Python dependency.

Each row is one fresh process. D0 and A0 were development pilots with
the first implementation, before the final counter, allocation handling
and rank logging changes. They overlapped other setup work. F0 is the
excluded warm-up for F. All rows numbered 1 or higher ran serially
without concurrent builds or tests from this experiment. Run order is
shown below. CPU user and system are wait4 microseconds. Peak is Darwin
`ru_maxrss` in bytes. All duration columns other than CPU are ns.
`wall` spans process launch through wait4. `search` is CLI
`wall_budget.search_seconds` rounded to ns. `mid` is inclusive native
`spr_midpoint_scoring` across passes. `scan` includes recording and
first SPR readout. `fit` includes parameter fitting and incumbent branch
sweeps. `spr` is the replay SPR call inside `replay`, which covers NNI and
SPR rescoring. Timers overlap. Zero for an absent scratch timer means
unmeasured. Start times are JST on 24 December 2026.

```csv
pair,arm,start,code,wall,usr,sys,peak,search,mid,scan,fit,spr,replay
D0,A,07:51:08.081376,0,36446062875,93811395,449602,787742720,33582798875,484956709,574872416,19868500583,815730416,1346100416
A0,A,07:51:40.221706,0,174991783250,920910626,4064629,2984738816,172342872792,4906991000,3051486375,81257382084,3543695750,5493274708
D0,B,07:55:00.180146,0,35793232667,93165368,453647,810237952,33110460416,375018999,574085459,19619623125,548665041,1069583916
A0,B,07:55:36.002990,0,184193115125,943416090,3990981,2960998400,181603988625,4665113876,3265709416,81785099167,3130318875,4581347916
F0,B,07:58:40.253241,0,11323318958,12523461,116291,1098776576,9372376333,302932792,556083959,7460792000,480775625,855339375
F0,A,07:58:51.578681,0,11593776208,13066564,127979,1106231296,9613109875,371678084,570062583,7596896542,572695083,943188125
D1,A,07:59:03.206134,0,36015057250,94531374,453273,1122353152,34016025792,347695208,540082709,20469065042,585023250,1132516875
D1,B,07:59:39.223262,0,36334439917,94903452,457962,1127596032,34346372625,375485917,597990958,20691469583,563576625,1081773083
D2,B,08:00:15.590531,0,34120908834,91002701,437618,1120141312,32144488958,359106542,561677417,19687410500,543477500,1070074375
D2,A,08:00:49.713471,0,35819087750,94603459,481067,1114652672,33753122625,365896500,570401500,21041313542,568854959,1113611541
F1,A,08:01:25.568528,0,11371092167,13035459,139337,1130708992,9641697958,359196916,565735750,7635121000,557267708,926512791
F1,B,08:01:36.941812,0,11225121458,12621822,134785,1102512128,9482658041,296143167,554614209,7600262166,463003375,833603083
F2,B,08:01:48.206350,0,11339175292,12751498,129516,1101086720,9554014708,306967042,578885916,7605890208,481348083,844943875
F2,A,08:01:59.547709,0,11482364209,13152299,155343,1116356608,9680707542,372796833,564108833,7690542334,562519667,935263334
A1,B,08:02:11.064256,0,186549609500,961817209,4532436,2973204480,184016277500,4733077209,3355601958,85804997750,3078985792,4617242250
A1,A,08:05:17.615962,0,169891799750,925803149,3385280,2960736256,167295520625,4655019126,3090413209,74633176750,3269620625,4904879500
D3,A,08:08:07.540606,0,37541578917,96790842,491822,1111736320,35528112041,376902458,581724750,19782191333,571652667,1092986416
D3,B,08:08:45.084071,0,42353703542,105341485,627466,974995456,40301055500,507341125,725272500,20576588541,578146208,1130761042
D4,B,08:09:27.470615,0,35431525417,93526125,421778,1125842944,33429849875,343943333,550467500,19964748417,525257000,1055024917
D4,A,08:10:02.904147,0,35862331916,93780019,444393,784515072,33777884667,359899374,573969375,20641000583,567312875,1100670584
P1,A,08:10:38.800976,6,2900074875,3402116,118066,727400448,834564833,176710084,0,0,0,0
P1,B,08:10:41.703335,6,3033566916,3325903,119269,726679552,1017447958,158145624,0,0,0,0
P2,B,08:10:44.769354,6,6965629375,12351006,274642,2897657856,4657056416,2630925584,0,0,0,0
P2,A,08:10:51.737605,6,6997589417,12377788,300329,2896232448,4661978666,2640420042,0,0,0,0
```

Arm medians below are in seconds, except peak RSS in GiB. Change is
100 × (median paired B/A − 1). Range shows individual percentage changes.
B lower counts pairs where B used less of the measured resource. **Both SPR passes** includes
recording. **Scan + rescoring** also includes the repeated NNI work.
Search and process totals include fitting. The independent regular
prefixes are correctness checks, with no repeated timing claim.

| Case | Measure | A | B | Change | Range (%) | B lower |
|---|---|---:|---:|---:|---:|---:|
| D | First SPR | 0.572185 | 0.579834 | +4.60% | -4.09 to +24.68 | 2/4 |
| D | Replay SPR | 0.570254 | 0.553527 | -4.06% | -7.41 to +1.14 | 3/4 |
| D | Both SPR passes | 1.140269 | 1.133361 | +0.12% | -5.74 to +13.01 | 2/4 |
| D | Rescoring | 1.107141 | 1.075924 | -4.03% | -4.48 to +3.46 | 3/4 |
| D | Scan + rescoring | 1.674676 | 1.655758 | -1.34% | -4.13 to +10.83 | 2/4 |
| D | Search | 33.896955 | 33.888111 | -0.03% | -4.77 to +13.43 | 2/4 |
| D | Process | 35.938695 | 35.882983 | -0.16% | -4.74 to +12.82 | 2/4 |
| D | CPU | 95.034587 | 94.654658 | +0.05% | -3.83 to +8.93 | 2/4 |
| D | Peak RSS | 1.036743 | 1.045868 | +0.48% | -12.30 to +43.51 | 1/4 |
| A1 | First SPR | 3.090413 | 3.355602 | +8.58% | — | 0/1 |
| A1 | Replay SPR | 3.269621 | 3.078986 | -5.83% | — | 1/1 |
| A1 | Both SPR passes | 6.360034 | 6.434588 | +1.17% | — | 0/1 |
| A1 | Rescoring | 4.904879 | 4.617242 | -5.86% | — | 1/1 |
| A1 | Scan + rescoring | 7.995293 | 7.972844 | -0.28% | — | 1/1 |
| A1 | Search | 167.295521 | 184.016278 | +9.99% | — | 0/1 |
| A1 | Process | 169.891800 | 186.549610 | +9.80% | — | 0/1 |
| A1 | CPU | 929.188429 | 966.349645 | +4.00% | — | 0/1 |
| A1 | Peak RSS | 2.757401 | 2.769012 | +0.42% | — | 0/1 |
| F | First SPR | 0.564922 | 0.566750 | +0.33% | -1.97 to +2.62 | 1/2 |
| F | Replay SPR | 0.559894 | 0.472176 | -15.67% | -16.92 to -14.43 | 2/2 |
| F | Both SPR passes | 1.124816 | 1.038926 | -7.64% | -9.38 to -5.89 | 2/2 |
| F | Rescoring | 0.930888 | 0.839273 | -9.84% | -10.03 to -9.66 | 2/2 |
| F | Scan + rescoring | 1.495810 | 1.406024 | -6.00% | -6.97 to -5.04 | 2/2 |
| F | Search | 9.661203 | 9.518336 | -1.48% | -1.65 to -1.31 | 2/2 |
| F | Process | 11.426728 | 11.282148 | -1.27% | -1.28 to -1.25 | 2/2 |
| F | CPU | 13.241219 | 12.818810 | -3.19% | -3.21 to -3.17 | 2/2 |
| F | Peak RSS | 1.046371 | 1.026131 | -1.93% | -2.49 to -1.37 | 2/2 |
| P1 | Process | 2.900075 | 3.033567 | +4.60% | — | 0/1 |
| P2 | Process | 6.997589 | 6.965629 | -0.46% | — | 1/1 |

The D3 outlier stays in the summary. Its progress log already shows
13.59627 vs 17.33981 s elapsed at round entry, before recording.
Inclusive sequence fitting in A1 was 120.227 vs 131.015 s and branch
optimization was 35.617 vs 41.122 s. Those two differences account for
about 16.29 s of the 16.66 s process gap. The AA replay time itself
fell 5.83% with **zero** reuse. These differences illustrate how much
timings can move on a shared machine, especially for a single AA pair.
Peak RSS also varied considerably. The largest D ratio came from D4,
where A reported 784,515,072 bytes versus 1,125,842,944 for B despite
identical work and only 393,216 bytes of record payload in B. RSS alone
cannot identify the allocation responsible. The evidence does not support
a general end-to-end gain.

## Reproduction

Use a disposable directory under the system temporary directory. Set
`CMAKE` to CMake 3.31.8, `BEAGLE` to the pinned source, `PY` to the Python
interpreter above and `ARCHIVE` to the approved `inputs.tar.gz`. The
supplied Linux CLI receipt matched the [repository receipt](clade-linux-20261224.json)
byte for byte (SHA-256 prefix `d08d36db23b7f044`). No network is needed.
The following commands start in the supplied integrated source root.

```sh
set -e
export P="$PWD"
export W="$(mktemp -d)"
export TMPDIR="$W" PYTHONDONTWRITEBYTECODE=1
export X="$P/benchmarks/streamed_spr"
for v in plain reuse A B
do
  mkdir "$W/$v"
  cp -R CMakeLists.txt cmake dependencies.lock.json src include tests examples assets schemas licenses README.md LICENSE THIRD_PARTY_NOTICES "$W/$v/"
  (
    cd "$W/$v"
    if [ "$v" = reuse ] || [ "$v" = B ]
    then
      cp "$X/clade_fit_reuse.hpp" src/search/
      patch --batch -F0 -p1 < "$X/clade_fit_reuse.patch"
    fi
    if [ "$v" = A ] || [ "$v" = B ]
    then
      patch --batch -F0 -p1 < "$X/clade_fit_control.patch"
    fi
  )
  "$CMAKE" -S "$W/$v" -B "$W/$v-out" -DCMAKE_BUILD_TYPE=Release \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
  "$CMAKE" --build "$W/$v-out" --parallel 4 --target aioi
done
```

Only `reuse` and `B` receive the header. The control's line numbers
shift on B. Apple patch can keep a scratch `.orig` backup. The primary
patch applies without offsets. Patch, header and control SHA-256 prefixes
are `b190f1da1cec1631`, `dd2b6d9a5458939d` and `277c1d3e0a0085fc`.
The timed CLI hashes in plain, reuse, A, B order start with
`dddd2eca774641b0`, `4e8e4da844caeaf9`, `6132f97947de81d8` and
`bc56753eb34bd69d`. Scratch paths affect binary hashes.

Prepare and run the final controls with the receipt's exact frequencies,
exchangeabilities, rates, weights and other options. The script uses
the fixture's single sequence line per record. SHA-256 prefixes of the
reduced FASTAs are `b5ac5141f4001358` and `6b49c3cbf3cd9fdd`.
Warm-ups below use the final code. The historical pilots are excluded.

```sh
"$PY" - "$ARCHIVE" <<'PY'
import datetime, hashlib, json, os, pathlib, subprocess, sys, tarfile, time
W = pathlib.Path(os.environ["W"]).resolve()
P = pathlib.Path(os.environ["P"])
archive = pathlib.Path(sys.argv[1])
assert hashlib.sha256(archive.read_bytes()).hexdigest() == "32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8"
with tarfile.open(archive) as src:
    assert all(m.isfile() or m.isdir() for m in src)
    src.extractall(W / "inputs", filter="data")
os.chdir(W / "inputs")
plans = json.loads((P / "docs/validation/clade-linux-20261224.json").read_text())["cli_plan_examples"]
def pair(tag, aa, order):
    name = "resume-large-x1-" + ("a-aa" if aa else "b-dna")
    n = 128 if aa else 64
    folder = pathlib.Path(name)
    fasta = folder / f"{n}.fa"
    if not fasta.exists():
        lines = (folder / "alignment.fa").read_text().splitlines()
        assert len(lines) == 20000
        fasta.write_text("".join((x if x.startswith(">") else x[:n]) + "\n" for x in lines))
    d, l = (2.20077, 1.564) if aa else (1.84687, 1.1681)
    rate = pathlib.Path("aa.json" if aa else "dna.json")
    rate.write_text(json.dumps(dict(duplication=d, transfer=0, loss=l)))
    for arm in order:
        out = W / (tag + arm)
        out.mkdir()
        regular = tag.startswith("P")
        program = ({"A":"plain", "B":"reuse"}[arm] if regular else arm)
        args = plans[name][1:]
        def setopt(flag, value):
            args[args.index("--" + flag) + 1] = str(value)
        setopt("prefix", out / "run")
        setopt("profile-timing", out / "timing")
        setopt("progress-log", out / "progress")
        setopt("progress-interval", 2)
        setopt("alignment", fasta)
        setopt("max-wall-seconds", 240)
        setopt("max-evaluations", 341021 if regular else 20000000)
        if not regular:
            setopt("branch-optimization", "on")
            if not tag.startswith("F"):
                setopt("parameter-mode", "ml")
                setopt("reconciliation", "DLX")
                args.extend(["--sequence-seed", "off"])
        with (out / "log").open("w") as log:
            start = datetime.datetime.now().isoformat()
            t = time.perf_counter_ns()
            proc = subprocess.Popen([W / (program + "-out") / "aioi", *args], stdout=log, stderr=log)
            _, status, usage = os.wait4(proc.pid, 0)
            ns = time.perf_counter_ns() - t
            proc.returncode = os.waitstatus_to_exitcode(status)
            print(tag, arm, start, ns, proc.returncode, usage.ru_utime, usage.ru_stime, usage.ru_maxrss)
            assert proc.returncode == (6 if regular else 0)
    a, b = [W / (tag + arm) for arm in "AB"]
    for file in ("run.gene_tree.nwk", "run.search.jsonl", "run.species_quality.used.tsv"):
        assert (a / file).read_bytes() == (b / file).read_bytes()
    left, right = [json.loads((x / "run.run.json").read_text()) for x in (a,b)]
    for key in ("model","scores","search","search_budget","parameter_diagnostics","final_reconciliation_log_difference"):
        assert left[key] == right[key]
    def rows(x):
        return [s for s in (x / "log").read_text().splitlines() if s.startswith(("pass=","rank "))]
    assert rows(a) == rows(b)
for tag in "D0 A0 F0 D1 D2 F1 F2 A1 D3 D4 P1 P2".split():
    pair(tag, tag.startswith("A") or tag == "P2", "AB" if tag in "D0 A0 D1 F1 D3 P1".split() else "BA")
PY
```

## Verification and limits

The expanded `spr_boundary` exercises actual ordered panels of 18,323
placements after a 1,024-position offset on generated DNA with 4,096 tips
and on the 8,192-tip mask fixture. Artificial high cutoffs produce known
drop opportunities. It compares every regenerated floor, dropout and
retained midpoint with fresh screening for each active case. It checks
both generations changing, a one-ULP R4 rate change, D/L = 0.37/0.53,
a lower S cutoff, an open rank, fitted and exploratory positions, shifted
ordinals, different source lengths and owner, η, NNI prefix, stream size
and independent context and pattern owners. The original tests retain
the unfiltered cursor, stable heap, budget and zero-edge checks.

| Perturbation | 4,096 tips R / S skips | 8,192 tips with zeros R / S skips |
|---|---:|---:|
| Same keys | 291 / 17805 | 299 / 17793 |
| Change D/L only | 0 / 17805 | 0 / 17793 |
| Change one R4 rate only | 291 / 0 | 299 / 0 |
| Change both or open the R rank | 0 / 0 | 0 / 0 |
| Lower S cutoff | 291 / 0 | 299 / 0 |
| Shift ordinal | 0 / 0 | 0 / 0 |

The first panels recorded 295 / 303 groups and certified 18,025 /
17,981 placements. Newly protected groups covered 220 / 188 placements.
The changed-D/L result demonstrates independent S reuse under a new R
ceiling in the test. Neither real ML case retained its S generation.

At 08:10:59 JST the two uninstrumented CLIs also completed the five-tip
example without a forced stop. Both accepted one SPR and one NNI,
made 9,004 evaluations in four rounds, stopped with
`free-rate-small-continuous-gain` and returned objective
−117.6996243466412. Trees and traces matched byte for byte. The fitted
loss was zero. This is a small ineligible correctness check.
Reported CLI runtime was 0.027790125 / 0.026838083 s.

```sh
(
  cd "$W/reuse/examples"
  for v in plain reuse
  do
    "$W/$v-out/aioi" infer --species-tree species.nwk --gene-tree initial_gene.nwk \
      --alignment family.dna.fasta --mapping gene_to_species.tsv --datatype dna \
      --model GTR+R4 --reconciliation DLX --x-rate fixed:0 --parameter-mode ml \
      --seed 0 --threads 8 --root-search fixed --root-support off --traceback-mode off \
      --topology-moves spr --spr-radius 0 --spr-staging off --spr-batching off \
      --nni-batching off --branch-optimization on --sequence-seed off \
      --max-evaluations 2000000 --max-rounds 100 --max-wall-seconds 120 \
      --prefix "$W/small-$v" --progress-log "$W/small-$v.progress" --progress-interval .001
  done
)
cmp "$W/small-plain.gene_tree.nwk" "$W/small-reuse.gene_tree.nwk"
cmp "$W/small-plain.search.jsonl" "$W/small-reuse.search.jsonl"
```

A fresh copy with only the header and reuse patch built in Release.
At 08:11–08:13 JST, **12/12 targeted native tests passed**.
The DLX contract took 1.43 s and the other 11 tests took 88.40 s
together, including `spr_boundary` at 13.58 s. They include 10,000
move and rollback sequences, 1,812,566 sequence candidate checks,
1,068 rate reuse checks and 5,762 candidate ordering checks.
At 08:14:29–08:15:52 JST, the separate Release build with AddressSanitizer
and UndefinedBehaviorSanitizer passed `spr_boundary` in 83.33 s.
The protected-row and changed-rate controls reported the same skip counts.

All three patch applications succeeded with zero fuzz in clean scratch
copies. The resulting source and include files matched the builds.
A local whitespace scan found no trailing blanks. The documented script
regenerated both reduced FASTAs byte for byte and the same CLI argument
vectors after relocating paths.

```sh
CTEST="$(dirname "$CMAKE")/ctest"
"$CTEST" --test-dir "$W/reuse-out" --output-on-failure -R '^dlx_contract$'
"$CMAKE" --build "$W/reuse-out" --parallel 4 --target \
  aioi_spr_boundary_tests aioi_spr_stream_tests aioi_spr_compatibility_tests \
  aioi_spr_dtl_neighborhood_tests aioi_parallel_spr_reconciliation_tests \
  aioi_candidate_selection_tests aioi_sequence_candidate_tests aioi_rate_reuse_tests \
  aioi_inside_reuse_tests aioi_cpu_budget_tests aioi_memory_budget_tests
"$CTEST" --test-dir "$W/reuse-out" --output-on-failure \
  -R '^(spr_boundary|spr_stream_correctness|spr_public_compatibility|spr_dtl_neighborhood|parallel_spr_reconciliation|candidate_selection_correctness|sequence_candidate_correctness|rate_reuse_correctness|inside_reuse_correctness|cpu_budget_correctness|memory_budget_correctness)$'
"$CMAKE" -S "$W/reuse" -B "$W/san" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DAIOI_ENABLE_SANITIZERS=ON
"$CMAKE" --build "$W/san" --parallel 4 --target aioi_spr_boundary_tests
UBSAN_OPTIONS=halt_on_error=1 "$CTEST" --test-dir "$W/san" --output-on-failure -R '^spr_boundary$'
```

**Next run.** On the integrated Linux binary, count actual natural
stalls, generation matches, protected groups, cap exhaustion and runs
that paid recording cost without a replay. Include free T and the
full-site multi-panel scans before deciding whether to integrate.
Check repeated-panel cache behavior and peak memory under those conditions.
This isolated trial did not run the full native suite, reference oracles,
TSan, allocator fault injection or a full-cap stress test. No Linux,
cluster, publication or five-method work was performed. The parent owns
integration, implementation status and the standing comparison.
