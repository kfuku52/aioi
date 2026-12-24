# High FreeRate categories in unrestricted clade SPR

24 December 2026 JST · aioi 0.1.61-dev · supplied fd56e5bf · Stage 1 only
· M4/M6 · AIOI_SPEC v0.3.0 · RQ-04, RQ-05, RQ-08–12, RQ-16–18, RQ-20

On the fitted 10,000-tip DNA source with all 1,536 sites, checking the
actual matrices enabled 169,436 drops in 174,000 placements. The median
paired wall saving was **45.78%** with 106 MiB extra peak memory. Scores
and trees matched exactly. A full-site ranked audit also matched all
three ordered shortlists over 321,024 placements.

## Scope

The supplied Linux diagnostic for round 11 of X1 B DNA, job 137076894.1,
records 399,526,802 legal placements and a funded ranked scan with 8/4/4
shortlists. The boundary accepted it. The previous clade gate rejected
the fitted fourth category, rate 5197.9006925189688 with weight
8.8229280562661304e-5. The diagnostic with only that mixture installed
also failed admission. The starting mixture passed. These are prior
partial runs. All times below come from fresh local processes.

[Admission](../../src/search/spr_clade.hpp) retains the old fast path
through rate 100. Above 100, only positive-length DNA can enter, and
only with the actual unrestricted [scoring workspace](../../src/sequence/spr_likelihood.cpp)
for the same tree and substitution object. The standalone hierarchy
calls the three-argument gate and stays excluded at high rates. The
[search](../../src/search/nni.cpp) constructs the workspace each generation,
including replay. LG and [isolated zeros](clade-zero-20261224.md) retain
their old limits. There is no change to transitions, model fitting, CLI,
format, objective or evaluation charging.

All [production gates](clade-screen-production-20261223.md) still apply
apart from the conditional rate extension. Require rooted binary input,
8,192–10,000 tips, at least 150,000 funded placements, full unblocked R4
patterns, eight requested SPR workers, default caches, no explicit memory
plan or CPU budget and a finite incumbent and preceding midpoints.
Wall polling remains active. Local, learning, filtered, MAD, local MSC
and root-η profiling passes stay outside. The optimized triangular DL
solver with inside reuse needs 511–2,047 species nodes, D and L positive,
T = η = 0, complete detection, unit exposures, uniform origin including
the stem and at-least-one conditioning.

## Why the numerical checks apply

* Keep the minimum rate 10⁻⁴, absolute generator entries in [10⁻⁸, 100],
  frequencies and weights in [10⁻⁵, 1], lengths at most 10 and minimum
  effective half length 10⁻¹⁰. Missing lengths still mean 0.1. On the
  extension require finite rates, frequency and weight sums and weighted
  mean rate within 10⁻¹⁰ of one. Thus each rate is at most
  (1 + 10⁻¹⁰) / weight and a fused length is at most 20. No parameter
  is clipped or normalized by this test.
* Inspect the stored full and half matrices of every non-root edge in
  **all four categories**. Require entries ≥ 10⁻¹², diagonals ≥ 10⁻⁵
  and parent row sums in [0.999999, 1.000001]. The ordered comparisons
  reject NaN and infinity. Check the same conditions on both matrices of
  the actual fused sister edge when each cut is prepared. A failed source
  check leaves the ordinary boundary in place. A failed fusion opens
  every floor for that cut.
* For a residual edge let F be its full matrix and H its half matrix,
  indexed parent first. The native filter bounds each site by residual
  likelihood times the cut-stem peak **within each category**, summed
  with the actual weights. Reversing one edge costs at most the maximum
  ratio of πᵢ Fᵢⱼ and πⱼ Fⱼᵢ in either direction. Splitting costs at most
  the maximum of Σₜ πₜ Hₜᵢ Hₜⱼ divided by the smaller directed mass.
  Nonnegative products and sums preserve these comparisons. Use the
  actual fused matrices on changed paths. Subtract the padded path log
  ratios and summation allowance times site mass from the floor. Open
  any target whose reversal plus split allowance fails the < 0.5 test.
* A finite initial root score alone cannot guarantee a finite midpoint
  under shared category scaling. The extension activates the existing
  [per-site scale check](clade-zero-20261224.md#sequence-arithmetic-before-any-rejection)
  and disables optional target penalties. With M the power-of-two upper
  estimate of each stored projection peak including its exponent, propagate
  K = max(M, K₁ M₂, M₁ K₂), starting with max(M, 1) at a tip. Use only
  the two products at the root. Recompute suppression and its ancestors.
  P = K(root) M(stem) bounds off-path peak products including the target
  inside and cut stem. Require a finite site ceiling W with
  log W > log P − 190 log 2 on **every** site before pruning a cut.
  The reverse path retains at least exp(−0.5), the parent diagonal term
  in the split at least 10⁻¹⁷ / 1.000001 and the projected stem at least
  10⁻¹² / 1.000001 of its category peak. Together they leave more than
  10⁻⁸⁸ P before rounding, above the existing absolute error allowance
  of 10⁻¹¹¹ P. This uses the same binary64 rescaling at 10⁻⁶⁵, gradual
  underflow, nearest rounding, row growth below 1.03 over 20,000 edges
  and [libm assumptions](clade_rec-20261223.md#numerical-argument).
* Substitution rates never enter the [conditioned reconciliation bound](../../include/aioi/detail/clade_rec_bound.hpp).
  Its solver certificate, positive joins of summed rows, componentwise
  envelope, copy and ascertainment terms and outward rounding are unchanged.
  The bound includes complete eligible intervals only. Fixed groups cover up
  to 64 edges. Full 320,000-placement ranked DNA panels can use the
  [hierarchy](clade-integrate-20261224.md). An uncertain bound opens its floor.

For upper reconciliation U, prior p and incumbent I (minimum of original
and current best), the joint floor is I − p − U − 10⁻⁵. Ranking first
fills all heaps and freezes their weakest joint, sequence and reconciliation
scores J, S, R. Require U < R − 10⁻⁶ and use
min(S, min(I,J) − p − U) − 10⁻⁵. Existing rounded comparisons protect
the 10⁻⁶ band. Heaps can only improve. Fitted and exploratory ordinals
stay open. Surviving scores use the original block order and contender
rechecks. A nonfinite survivor discards all pending decisions. Allocation
or worker failure during speculative preparation retains the existing
fallback. Only the canonical cursor charges rows, including rejected runs
of at most 1,024. No estimate becomes a candidate score.

## Reproduction

A is the supplied core built before edits. B is the candidate from the
same project copy. Shared macOS 27.0.1 arm64, AppleClang 21.0.0.21000334,
CMake 3.31.8 Release, C++20, -O3 -DNDEBUG and CPU-double BEAGLE 4.1.0
at 615c85312953c7febffc0d79b213d060e5302412. No affinity or exclusive
allocation. Hardware identification was unavailable. Python 3.12.16
handled fixture extraction, paired runs and development checks only.

| Artifact | SHA-256 |
|---|---|
| inputs.tar.gz | 32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8 |
| linux.json | d08d36db23b7f044990496736f9d4ad3c99ac6d55e0535465e8f97d8df9d0330 |
| previous.state | edd4b2fe0ad1aadeff56171f62c9f5385e7e1b7fdcbdbdc67972ce78e634f56b |
| comparison.json | 6b730589b997c63f896a86a15d694ffacd77d5c353cce78ed6525248dd073910 |
| [Probe source](../../benchmarks/streamed_spr/high_rate.cpp) | 149892ae9bb8eefb6ce5744a62ab411d2847ab0cd3c68d96796e7c1219473137 |
| A probe | e72b306c40a38ba70b222743c96adbcdc5ce2271e10c98123d258b58e5b0c941 |
| B probe | f8c26cdee90e7357458726d7b1b634846a7106603c2df79f0aaf7b729d4647ba |

Verify the input hashes. Extract only regular files under
`large-x1-b-dna/` with Python tarfile's `filter="data"` into fresh
scratch. DIR names that directory. STATE names previous.state. Retain
the 10,000 distinct labels, mapping, 1,000 species and all requested
columns. Use the saved Newick and π. The probe supplies GTR exchangeabilities
proportional to Qᵢⱼ / πⱼ at a common scale chosen to recover **all 16**
stored Q entries exactly with either mean reduction. It checks equality
before using the native eigensystem and installing the four saved rates
and weights directly. D = 1.8469665432908, L = 1.168193297651436,
T = η = 0. Complete detection, uniform origin, at-least-one conditioning,
zero prior. The control changes only R4 to the [fixed X1 B values](../../benchmarks/streamed_spr/clade_hierarchy.cpp).

Use separate scratch BUILD directories and each revision's headers.
PROBE names the same high_rate.cpp in both builds. A only needs the
aioi_spr_boundary_tests target to build the core. BEAGLE names the
pinned local source. Put temporary files and module caches in scratch.

```sh
cmake -S . -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$BUILD" --parallel 4
c++ -std=c++20 -O3 -DNDEBUG -Isrc/search -Iinclude "$PROBE" \
  "$BUILD/libaioi_core.a" -L"$BUILD/lib" -Wl,-rpath,"$BUILD/lib" \
  -lhmsbeagle -pthread -o "$BUILD/high_rate"
"$BUILD/high_rate" --self-test
"$BUILD/high_rate" "$DIR" "$STATE" "$SITES" "$COUNT" "$MODE"
```

A separate matrix audit on B called `Substitution::transition` for every
non-root length and every non-root child plus non-root parent length,
at full and half length times each rate. Maxima are unpadded over both
directions, all states and all categories. Minimum diagonal was
0.1911327902071363 and maximum absolute row-sum error 6.66134e-16 in
both sets.

| Edges | Length range | Minimum entry | Minimum high-rate entry | Max log reversal | Max log split |
|---|---|---:|---:|---:|---:|
| 19,998 source | 0.00245244–0.685480 | 2.91160e-5 | 0.19037533 | 5.11813e-13 | 1.56586e-12 |
| 19,996 possible fusions | 0.0275934–0.973729 | 3.27444e-4 | 0.19113279 | 6.92779e-14 | 1.19682e-13 |

## Joint results

The probe calls search_nni with eight workers, fixed root and branches,
one round of unrestricted SPR, default caches and no staging, fitting
or batching. The 2,400 s wall ceiling never bound. Each search charged
1 + 19,996 NNI + COUNT, then stopped at max-evaluations. Each fresh
process timed the entire search including setup within search, rechecks,
commit and teardown. Parsing, initial object construction and output
were outside the clocks. No other build or test from this task overlapped
timing. Peak is process ru_maxrss. Every row used distinct patterns for
every column. Wall and process CPU are arm medians in seconds. Saving
is 100 × (1 − median paired B/A). Peak is the measured maximum in MiB.

| ID | Mode | Sites | COUNT | A / B drops | Wall A / B | Saving | CPU A / B | Peak A / B |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| F | joint | 1536 | 174000 | 0 / 169436 | 6.842912 / 3.628376 | 45.78% | 23.936429 / 13.012708 | 3258 / 3365 |
| L | joint | 120 | 482301 | 0 / 469618 | 3.521822 / 1.100002 | 68.72% | 12.859350 / 2.742143 | 972 / 1651 |
| C | control | 120 | 174000 | 169436 / 169436 | 0.628638 / 0.666330 | −6.62% | 1.244934 / 1.254507 | 943 / 944 |
| S | joint | 120 | 149999 | 0 / 0 | 1.528620 / 1.422344 | 6.54% | 4.823431 / 4.663428 | 935 / 928 |

B used less wall and CPU time in all eight measured F and L pairs. L
spans two panels and can activate the existing projection cache. Peak
rose 679 MiB on L and 106 MiB on F. Repeated full-site panels can use
up to 8 GiB for that cache in addition to other allocations.

C took the ordinary-rate screen in both builds. S stayed below the
funding threshold in both. To investigate C's slowdown and S's spread,
each control ran eight more pairs with reversed starting order after
another warm-up. Paired wall savings reversed to +3.23% and −1.47%.
Across all 12 measured pairs per control the wall savings were −1.08%
and −0.54%, CPU +0.83% and −0.81%. No reliable control speed change
emerged.

All 84 searches in the paired runs matched their case's component scores, correction
(0.46578758132742448), counts, trace and full precision canonical Newick
byte for byte. DendroPy 5.0.8 symmetric_difference on the first measured
pair per case with shared taxa, force-rooted and force-unrooted, gave
**paired RF 0 / 0**. Other runs had identical trees. RF columns below
are rooted / unrooted. No SPR was accepted. L, C and S accepted one NNI.
F differs from the prior Linux joint by 3.73e-9 in the sequence term.
All within-host A/B comparisons used exact equality.

| ID | Evaluations | Sequence | Log of summed reconciliation | Joint | RF to entry | RF to truth | Tree / trace SHA-256 prefixes |
|---|---:|---:|---:|---:|---:|---:|---|
| F | 193997 | −6623093.9183686934 | −24982.777682774744 | −6648076.6960514681 | 0 / 0 | 6 / 4 | a11d21b3969f / 4c49bc3cf3f5 |
| L | 502298 | −564341.89982441289 | −24982.777689492494 | −589324.67751390534 | 2 / 2 | 8 / 6 | 671e1e0b7458 / 072e90d78c5e |
| C | 193997 | −566117.19705114269 | −24978.517305082787 | −591095.71435622545 | 2 / 2 | 8 / 6 | 46c6ee2c14c8 / fd1776aae9ab |
| S | 169996 | −564341.89982441289 | −24982.777689492494 | −589324.67751390534 | 2 / 2 | 8 / 6 | 671e1e0b7458 / fa35890b728a |

### Observations

Pair starts in JST. Columns stay A then B regardless of execution order.
Zero is the excluded warm-up. For F/L/C/S use pairs 1–4 and append
`--profile` only on excluded pair 5 for drop counts. Cr/Sr are the
additional control runs with measured pairs 1–8. Times converted to
nearest ns for wall and µs for CPU.

```text
ID  start    order wallA_ns wallB_ns cpuA_us cpuB_us peakA_bytes peakB_bytes
F0 10:04:59 BA 6713796708 3822609792 23573421 13548164 3410935808 3529261056
F1 10:05:10 AB 7003443583 3949883083 24374237 12861891 3414278144 3527262208
F2 10:05:21 BA 6794873208 3810348625 23660771 13860598 3410329600 3527933952
F3 10:05:33 AB 6582542667 3446403084 23553766 12981229 3416424448 3526656000
F4 10:05:44 BA 6890950625 3444112833 24212087 13044186 3414704128 3527376896
F5 10:05:55 AB 7470894250 4020386417 24784593 13474176 3413213184 3526868992
L0 10:06:07 BA 3447941542 1054131667 12729657 2351639 1013596160 1714978816
L1 10:06:12 AB 3530705625 1066604458 12592954 2140289 1014644736 1730854912
L2 10:06:17 BA 3512938125 1123361875 13156164 2408768 1016365056 1724776448
L3 10:06:22 AB 3547715833 1084749000 13125745 3139448 1018970112 1714536448
L4 10:06:27 BA 3128451708 1115255042 12353605 3075518 1014153216 1711374336
L5 10:06:32 AB 3482752000 1131368791 13613907 3121276 1014530048 1725497344
C0 10:06:37 BA 726637208 724823458 1155424 1277014 990855168 989888512
C1 10:06:39 AB 619733375 606741292 1268211 1218122 988250112 989741056
C2 10:06:41 BA 608903291 649010250 1231862 1266158 988889088 989839360
C3 10:06:42 AB 641050541 683648834 1258005 1242857 989052928 989446144
C4 10:06:44 BA 637543041 685192125 1203608 1368266 989020160 988561408
C5 10:06:46 AB 658996292 728373667 1225142 1361233 989495296 989380608
S0 10:06:48 BA 1318085875 1343400625 4454305 4559933 974274560 967639040
S1 10:06:51 AB 1621916458 1407346792 4860393 4672339 976797696 968065024
S2 10:06:55 BA 1435324375 1437340709 4786468 4613669 976486400 973389824
S3 10:06:58 AB 1773937834 1373122291 5054220 4654516 979976192 967475200
S4 10:07:02 BA 1365703625 1785619792 4523264 5002036 974209024 966885376
S5 10:07:05 AB 1518369584 1405812042 5223011 4860113 975880192 966934528
Cr0 10:07:13 AB 755846833 641008583 1421374 1269013 989216768 989675520
Cr1 10:07:15 BA 772732875 723579625 1362344 1260828 990412800 989364224
Cr2 10:07:17 AB 720386375 649014750 1342713 1289606 990265344 989315072
Cr3 10:07:19 BA 651751625 716110083 1294392 1314016 990478336 990363648
Cr4 10:07:20 AB 685063708 713974916 1293201 1356510 989741056 988758016
Cr5 10:07:22 BA 805470042 843501084 1428534 1434982 989691904 989265920
Cr6 10:07:25 AB 763084542 715890208 1476145 1376509 989216768 990576640
Cr7 10:07:27 BA 691168958 660707875 1340350 1334181 989691904 989773824
Cr8 10:07:28 AB 648388667 635023583 1297233 1214377 990724096 989626368
Sr0 10:07:30 AB 1333449875 1472255750 4557022 4784526 967131136 970227712
Sr1 10:07:34 BA 1620898458 1382195375 4551469 4795476 975355904 976879616
Sr2 10:07:37 AB 1571538542 1414096584 4748454 4738493 977715200 968589312
Sr3 10:07:41 BA 1420277166 1559346500 4602191 4872596 977403904 975585280
Sr4 10:07:44 AB 1354490916 1279679458 4570528 4332976 974897152 969883648
Sr5 10:07:47 BA 1294553375 1325598959 4396145 4662846 975011840 971341824
Sr6 10:07:50 AB 1337385042 1349896792 4583643 4755648 972881920 970178560
Sr7 10:07:54 BA 1297375875 1323271125 4361485 4426260 973733888 969064448
Sr8 10:07:57 AB 1445618250 1675481500 4816283 4823068 978059264 967098368
```

## Independent checks on the fitted source

Run both probes on each row with
`"$BUILD/high_rate" "$DIR" "$STATE" "$SITES" "$COUNT" "$MODE" "$OFFSET"`.
Shadow uses a joint floor. Audit starts each sampled ranked window with
1,024 unfiltered entries and the 8/4/4 limits from the diagnostic.
A complete 320,000-row panel uses the hierarchy. Fixed walks were checked
against production floors. The sampled ranked windows assume a fully
funded scan. They do not reproduce the heaps carried into a late window.

In each process a separate cursor materialized every endpoint, evaluated
conditioned R and used the ordinary unrestricted midpoint scorer on every
row. The filtered arm used an independent reconciliation worker for
survivors. Midpoints, retained R and ascertainment terms had to agree
bit for bit. Each finite R upper bound had to cover ordinary R without
tolerance. Every drop had to miss the sequence floor, incumbent recheck
band and any applicable rank bands with no required flag. Contenders
were evaluated in the ordinary full-tree order before ranking. Traces
cover ordered rechecks and improvements. Ranked digests include retained
scores, stable prefixes and exploration. The middle
window includes one required exploratory row.

| Mode | Sites | Offset | COUNT | Finite R bounds B | Drops B | Rechecks | Sampled drops | Rank / trace SHA-256 prefixes A = B |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| shadow | 1536 | 0 | 174000 | 169436 | 169436 | 0 | 42 | — / 4237fd7cde1f |
| audit | 1536 | 0 | 321024 | 317837 | 317738 | 0 | 78 | c79ac0b79066 / 4b16ace1bd49 |
| audit | 120 | 0 | 321024 | 317837 | 317667 | 0 | 78 | 93c5f2968300 / 4f0bc3c3d443 |
| audit | 120 | 199745000 | 20003 | 18476 | 17016 | 0 | 5 | 5b83a43e35dd / a39ab4921374 |
| audit | 120 | 399500000 | 20003 | 18482 | 13842 | 0 | 4 | d7aba3b0448a / 4078d9af8fc8 |
| audit | 16 | 0 | 20003 | 18475 | 0 | 4 | 0 | 6830a8cbe621 / 4ab353affe5d |
| audit | 24 | 0 | 20003 | 18475 | 18468 | 4 | 5 | 20e4c5ae6a73 / 133c90f616c3 |
| audit | 32 | 0 | 20003 | 18475 | 18464 | 2 | 5 | bcb090dc1eda / 8bbc60f9c591 |
| audit | 48 | 0 | 20003 | 18475 | 18469 | 0 | 5 | 20b44cfb6975 / 303128027576 |

All 9/9 pairs completed. A admitted none, B admitted all. Across 936,066
visits including overlapping windows, 915,968 rows had finite R bounds.
All 891,100 drops passed. No rank, exploration or recheck loss was found.
The single-block 16-site case dropped nothing. Additional 24/32/48-site
windows tested rechecks with active drops. The first drop and every
4,096th thereafter in each window also received a full sequence
evaluation. All 222 stayed below their floors. Maximum absolute
midpoint versus full discrepancy was 2.1420419216156006e-8. These
sample checks do not constitute full-tree recomputation of every drop.

## Native and development verification

The [boundary regressions](../../tests/unit/spr_boundary_tests.cpp) cover
100 and its next representable successor, the saved high mixture, a
mismatched workspace, malformed rates and normalization, a zero edge,
a half-only tiny transition, forced full and fused row-sum violations
and a last-block −∞ that must reach ordinary scoring. On 8,192 tips
the eight-worker active joint prefix and unsafe half-edge fallback match
seven-worker ordinary scoring. Cancellation preserves the charged prefix.
Three 18,323-row ranked passes exercise changes in D/L, fitted positions,
exploration and a tie across the fourth R slot. Successive full stable
sorts verify all three ordered prefixes. With A's gate and core, adapting
only the signature to ignore the workspace pointer, the new test fails
at `Wrong extended rate boundary`.

Use the specified development modules on PYTHONPATH, disabled Python
bytecode writes and a separate SAN scratch directory.

```sh
ctest --test-dir "$BUILD" --parallel 3 --output-on-failure
cmake -S . -B "$BUILD" -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
cmake --build "$BUILD" --parallel 4 --target aioi aioi_history_tests
ctest --test-dir "$BUILD" --parallel 2 --output-on-failure \
  -R '^(free_rate_independent|aa_cli_independent|document_contract|native_history|model_transfer|representative_derivation|x1_exact)_reference$'
cmake -S . -B "$SAN" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_ENABLE_SANITIZERS=ON -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"
cmake --build "$SAN" --parallel 4 --target aioi_spr_boundary_tests \
  aioi_parallel_spr_reconciliation_tests aioi_sequence_candidate_tests
UBSAN_OPTIONS=halt_on_error=1 ctest --test-dir "$SAN" --parallel 3 --output-on-failure \
  -R '^(spr_boundary|parallel_spr_reconciliation|sequence_candidate_correctness)$'
```

Native Release passed 86/86 in 70.62 s on the final run. Selected
development references passed 7/7 in 7.93 s including all 21 preserved
bundle files. ASan and UBSan passed 3/3 in 175.96 s. After adding the
rate boundary and explicit −∞ assertions, rebuilding the sanitizer
boundary target and rerunning with `-R '^spr_boundary$'` passed in
108.03 s. Both high_rate self-tests passed. Building clade_hierarchy.cpp
with the same link command on B and running `--self-test` passed 6,007 positions with
4,884 drops. Builds retained existing warnings. Some correctness checks
overlapped, so their times describe test execution only.

## Limits and integration

These are local fixed-state prefixes and component audits. They establish
neither full-neighborhood speed nor ordinary ML convergence. Binding wall
deadlines can change the reached prefix. High-rate protein and high-rate
trees with zeros remain on ordinary scoring. No saturation shortcut,
parameter estimation change, ThreadSanitizer or leak study is included.
The parent run owns independent Linux eight-core validation, full ordinary
ML, the standing five-method comparison on the integrated binary and
the implementation-status update.
