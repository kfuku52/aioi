# Exact projection reuse in high-rate DNA SPR

24 December 2026 JST · aioi 0.1.61-dev · fd56e5bf with [Stage 1](high-rate-clade-20261224.md) · M4/M6 · AIOI_SPEC v0.3.0 RQ-04, 05, 08–12, 16–18, 20

**Benchmark only.** On the saved X1 B state the trial reduced median
paired search wall time by **8.67%** and CPU by **11.53%** over 174,000
placements. The baseline already screened 169,436 placements. A separate
control that avoided redundant writes while keeping dense arithmetic
saved 9.71% CPU. Keep that control in the Linux comparison.
The unfiltered native scorer matched all 321,024 audited midpoints
in order. All 536,500 rejection checks per arm passed. Paired trees
had zero rooted and unrooted RF distance.

## Which equalities actually held

The fourth GTR+R4 rate was 5197.9006925189688 with weight
8.8229280562661304e-05. No full or half matrix in the census had four
bit-identical parent rows. For example, on this build the first column at
effective length 500 includes both 0.28977926438657070 and
0.28977926438657059. The saved frequency is 0.28977926438657053.
Broadcasting one dot or substituting π would lose information.

The [probe](../../benchmarks/streamed_spr/saturated_projection.cpp)
reconstructed both matrices at each length with the native transition
function. Each count is per edge in one class. Both builds agreed.

| Source | Edges | Identical full and half, each of classes 1–3 | Identical full and half, class 4 |
|---|---:|---:|---:|
| Fitted DNA | 19,998 | 0 | 19,816 (99.09%) |
| Every possible sister fusion | 19,996 | 0 | 19,996 |
| Same DNA tree and generator, ordinary R4 | 19,998 | 0 | 0 |

The [patch](../../benchmarks/streamed_spr/saturated_projection.patch)
changes only native SPR and its boundary test. Copy the
[private header](../../benchmarks/streamed_spr/saturated_projection.hpp)
into the scratch source before applying it. No production file in the
supplied tree changed.

* For unrestricted DNA FreeRate workspaces with at least 4,096 taxa,
  multiple requested workers, no explicit memory plan and fourth rate
  above 100, check the actual stored matrices once per workspace.
  The threshold only selects matrices to inspect. Require all 16 paired
  entries equal bit for bit and each in [minimum normal double, 1].
  Store one byte per node. If allocation fails, continue densely.
* SPR stores the coefficient for a parent and child at
  `4 * child + parent`. On matching edges both inside projections have
  the same input, state order, orientation and exponent. Copy just class
  four from the full projection into the half projection. Keep every
  parent lane. When a cut needs the input again, rebuild that one row
  from the original mask or children with the existing kernel. This
  saves input writes on matching edges. The workspace still reserves
  that buffer. Full-only passes omit the half projection as before.
* On the opposite side of a scored target, test the four actual class
  values **after** the ordinary product and shared scaling. Only four
  positive zero bit patterns qualify. With certified positive finite
  coefficients, all four products per dot and their sums are +0.
  Reuse those zeros for the half projection and any full projection.
  A negative zero, subnormal, NaN or infinity fails this test. All other
  dots, including the other three categories, keep their original order.
  No shortcut changes the join, weights, log, exponent or site reduction.
* Keep the fused edge and changed path updates dense. A source flag
  cannot certify the fused edge. No new transpose, approximation,
  screening threshold, score, cache policy, rank or budget rule is
  introduced. The Stage 1 guard, ordinary rechecks, fitting, NNI,
  reconciliation, public interfaces, CLI and output formats are intact.

## Paired timing

A is the guarded baseline. B uses both shortcuts and reconstructs
sister inputs. C reconstructs those inputs with dense projections.
F is the full-site joint search and U the unfiltered native scorer.
G and LG are negative controls. L crosses a panel boundary with fewer
sites. X stays just below the clade funding threshold.

Each timed run used a fresh process on the same shared host.
No other build or test from this task overlapped the timed series.
F and U used one excluded CBA warm-up followed by all six permutations.
Controls alternated after a BA warm-up. The table gives arm medians in seconds, maximum
measured process peak RSS in MiB and savings of 100 × (1 − median
within-pair B/A). Wins count smaller B values.

| Case | Pairs | Wall A / B | Saving | Wins | CPU A / B | Saving | Wins | Peak A / B |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| F | 6 | 3.189991 / 2.889824 | +8.67% | 5 | 12.099648 / 10.748351 | +11.53% | 6 | 3365.98 / 3364.91 |
| U | 6 | 2.917080 / 2.359331 | +16.78% | 6 | 15.257064 / 13.432496 | +14.10% | 6 | 629.91 / 630.09 |
| G | 4 | 3.035127 / 2.978137 | +2.94% | 3 | 11.198570 / 10.855735 | +4.04% | 3 | 3362.75 / 3361.62 |
| LG | 3 | 13.712839 / 13.738353 | -0.19% | 1 | 42.782643 / 42.820574 | -0.01% | 1 | 6954.20 / 6954.86 |
| L | 4 | 1.035647 / 1.022276 | +1.92% | 3 | 2.919045 / 2.811594 | +3.68% | 3 | 1639.92 / 1645.84 |
| X | 4 | 5.867109 / 5.493779 | +7.44% | 4 | 19.943976 / 18.591694 | +6.87% | 4 | 3229.72 / 3225.02 |

On U the median workspace construction wall time rose from 23.341 to
24.577 ms. CPU went from 23.307 to 24.526 ms. This overhead includes
checking the matrices. The overall U saving includes that cost.

| Case | C wall / CPU seconds | Peak C MiB | C vs A wall / CPU saved | B vs C wall / CPU saved | B vs C wins wall / CPU |
|---|---:|---:|---:|---:|---:|
| F | 3.062828 / 11.080035 | 3366.75 | 2.64% / 9.71% | 6.28% / 2.43% | 4 / 4 |
| U | 2.682263 / 14.465014 | 630.33 | 7.89% / 5.69% | 10.13% / 5.25% | 5 / 6 |

B used less CPU than A in all six F and all six U pairs. The increment
over C is less consistent in F. In particular F3 took longer despite
lower CPU than A. U3 had an unusually long baseline wall time.
Keeping every pair gives the estimates above. Omitting each pair in
turn gives median wall savings of 7.47–9.87% for F and 14.39–19.17%
for U. The paired percentages need not add. The ordinary
GTR control never qualified. Its timing variation suggests caution
with differences of a few percent on this shared host. LG had a 0.19%
wall slowdown and 0.01% CPU slowdown. Neither control establishes a
speed change. The longer cached L prefix had only a 1.92% paired wall
saving. X saved 7.44% with clade screening ineligible.

## Workloads

* F calls `high_rate DIR STATE 1536 174000 joint`. It times all of
  search_nni with preparation, rechecks and teardown. G uses
  `control` with the ordinary X1 B R4 values on the same generator and
  branches. X uses `1536 149999 joint` just below the clade funding
  threshold. L uses `120 482301 joint` to cross a panel boundary with
  a smaller site cache. The DNA probes exclude input parsing, initial
  model and likelihood construction and output. Append `--profile`
  to separate repeats of F, G, L and X for drop counts.
* U calls `sat DIR STATE 174000`. The unfiltered native scorer takes
  the first legal placements without a floor. Timing starts after
  compression and endpoint enumeration. It includes workspace creation,
  full site preparation, all cuts, ordered score extraction and
  destruction. The constructor interval covers matrix creation and
  eligibility checks. The probe hashes endpoints and scores after timing.
  Both probes use steady wall and process CPU clocks and ru_maxrss.
* LG uses the entire X1 A LG+R4 CLI command, including launch, setup,
  final verification and file output. Take `cli_plan_examples["large-x1-a-aa"]`
  in linux.json from the [prior study](clade-linux-20261224.md).
  Replace the binary and set `--max-evaluations 193997`. Keep its exact
  model and profile arguments. Use a fresh directory containing the
  extracted input, empty result directory and aa.json with
  `{"duplication":2.20077,"transfer":0,"loss":1.564}`. Time with
  perf_counter_ns across Popen and wait4, summing child user and
  system CPU and recording child ru_maxrss. Compare within case only.

Searches used eight requested workers, fixed branches, parameters and
root, unrestricted SPR, one round, default caches and a 2,400 s wall
ceiling. No CPU or memory limit was set. Each cap charged one initial
score, 19,996 NNI and the specified SPR count. Each stopped on
max-evaluations. Matched caps here mean equal charges, with different
consumed times. Each search stopped within the first neighborhood.

## Endpoints and scores

The series includes 96 completed processes. One extra launch stopped
at the driver cap described below. Scores and full-precision canonical
Newick matched across arms and repetitions in each DNA case.
The log ascertainment correction was 0.46578758132742448. F differs
from the prior Linux joint by 3.73e-9.
Both F and G profiled pairs dropped 169,436 of 174,000. Separate
untimed profile repeats dropped 469,618 of 482,301 for L and zero of
149,999 for X on both arms. All eight LG commands returned the expected
budget exit 6 and dropped 169,190.
The LG correction was 0.57480936585508624. LG model, Q, score and
search records, reconciliation state digest, gene tree and search
history matched. No case accepted an SPR.

DendroPy 5.0.8 symmetric_difference used one shared taxon namespace
per case and rooting, with underscores preserved. Force-rooted and
force-unrooted RF were **0 / 0 between arms** for each case. Distances
below give rooted / unrooted RF. Hashes are SHA-256 prefixes.

| Case | Charged | NNI accepted | Sequence | Summed reconciliation log | Joint | RF entry | RF truth | Tree / trace |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| F | 193997 | 0 | -6623093.9183686934 | -24982.777682774744 | -6648076.6960514681 | 0 / 0 | 6 / 4 | a11d21b3969f / 4c49bc3cf3f5 |
| X | 169996 | 0 | -6623093.9183686934 | -24982.777682774744 | -6648076.6960514681 | 0 / 0 | 6 / 4 | a11d21b3969f / 4c49bc3cf3f5 |
| G | 193997 | 0 | -6643317.1850728309 | -24982.777682774744 | -6668299.9627556056 | 0 / 0 | 6 / 4 | a11d21b3969f / d7d821ef2136 |
| L | 502298 | 1 | -564341.89982441289 | -24982.777689492494 | -589324.67751390534 | 2 / 2 | 8 / 6 | 671e1e0b7458 / 072e90d78c5e |
| LG | 193997 | 1 | -4343776.2120142477 | -25063.189816477836 | -4368839.4018307254 | 2 / 2 | 120 / 120 | 8b3100197ba8 / 9d4213b69378 |

U matched across all 21 runs on a chained digest over ordered cut IDs,
target IDs and binary64 midpoints. A subsequent request to check
321,024 rows initially hit the standalone driver's 320,000-row input cap
on A before timing. The sole change to the driver extended that check
to `count<=1024+320000` for the seed plus one panel. All three rebuilt
drivers passed self-test and reproduced the census and U digest
in separate checks. A and B also agreed on the full ranked prefix
with `sat DIR STATE 321024`. The following hashes use
[Digest](../../benchmarks/streamed_spr/clade_joint.hpp).

```text
174000 5934a6b4f1ba85486a40b55695f24bc6b2e6c9d8b5a01b5cb2930348eea5c366
321024 d256f9bebc30b8aaccaefd0a8e640493ca505964e97776871db83c87ae579ac5
```

## Verification detail

The standalone test checks 16 masks from 0 through 15 against a parent-major
dot product, with negative zero, positive zero, the smallest subnormal,
the scaling threshold 10⁻⁶⁵ and both neighboring doubles, and one.
It checks a true plateau, an unequal pair at distances 13 and 6.5,
identity, and a one-ulp change in each of the 16 entries. The patched
boundary test also checks nonfinite coefficients and rows, sign bits
and tiny entries. It compares 9,000 ordinary and open-floor placements
between one dense worker and the eight-worker candidate. The 4,096-tip
fixture mixes lengths 0.075, 0.001 and 10⁻⁹⁰, masks 5 and 15, and a
partial final block. The existing 8,192-tip test exercises the 100-rate
boundary and its successor, high-rate full and fused failures, binding
ties, fitted and exploratory ordinals, replay, winning moves, budget
stops and nonfinite fallback.

For independent rejection checks run both builds with
`high_rate DIR STATE SITES COUNT MODE OFFSET`. Each unfiltered cursor
visits every endpoint and evaluates its conditioned reconciliation
and native midpoint. Each drop must fail the floor and incumbent
band and, for ranked panels, all three rank bands. No required row
may drop. Survivors must match exactly. Contenders receive ordinary
tree rechecks. The first and every 4,096th subsequent rejection also
receive a full sequence evaluation. See the
[driver](../../benchmarks/streamed_spr/high_rate.cpp) and
[Stage 1 audit](high-rate-clade-20261224.md#independent-checks-on-the-fitted-source).
Each ranked window seeds fresh 8/4/4 lists with 1,024 placements.
Late windows do not inherit earlier heaps.

| Mode | Sites | Offset | Count | Finite R bounds | Drops | Rechecks | Full samples | Rank / trace SHA-256 prefixes A = B |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| shadow | 1536 | 0 | 174000 | 169436 | 169436 | 0 | 42 | none / 4237fd7cde1f |
| audit | 1536 | 0 | 321024 | 317837 | 317738 | 0 | 78 | c79ac0b79066 / 4b16ace1bd49 |
| audit | 24 | 0 | 20003 | 18475 | 18468 | 4 | 5 | 20e4c5ae6a73 / 133c90f616c3 |
| audit | 120 | 199745000 | 20003 | 18476 | 17016 | 0 | 5 | 5b83a43e35dd / a39ab4921374 |
| audit | 120 | 399500000 | 20003 | 18482 | 13842 | 0 | 4 | d7aba3b0448a / 4078d9af8fc8 |

Across 555,033 visits per arm, including overlapping windows, both arms
passed all 536,500 rejection checks. All 134 sampled full-tree scores
stayed below their floors. The largest absolute midpoint to full
difference was 2.1420419e-08. The middle window included one protected
exploratory visit. Full-tree checks cover a sample. The independent cursor
checked every visit for required rechecks and any applicable ranks.

### Direct check of substituted rows

In an additional untimed arm64 run, a scratch-only check after the
fourth-row copy in the generic `project` recomputed all four classes.
The two counters separate half-edge copies and opposite-side zero rows.
For F, 30,437,376 half-edge copies and 58,526,896 zero rows agreed in all 16
double representations and the exponent. Neither shortcut fired for G.
This verifies 88,964,272 projections in F. The timed builds
omitted these checks.

To reproduce, include `<cstdio>` and insert the following block immediately
after the copy in the non-AVX function. Rebuild the core, relink high_rate,
run F and G with `--profile` and sum stderr columns across worker exits.

```cpp
if constexpr(reuse) {
    struct Count {
        unsigned long halves=0,zeros=0;
        ~Count() {std::fprintf(stderr,"%lu %lu\n",halves,zeros);}
    };
    thread_local Count n;
    if(fourth==inside.values[3]) ++n.zeros;
    else ++n.halves;
    const auto baseline=project(matrix,inside);
    if(out.exponent!=baseline.exponent ||
       std::memcmp(out.values,baseline.values,sizeof(out.values)))
        throw std::runtime_error("Projection mismatch");
}
```

## Reproduction

Shared macOS 27.0.1 (26A434) arm64, AppleClang 21.0.0.21000334,
CMake 3.31.8 Release, C++20, `-O3 -DNDEBUG`, CPU double BEAGLE 4.1.0
at 615c85312953c7febffc0d79b213d060e5302412. No affinity or exclusive
allocation. The host restricted CPU model and RAM queries. Python 3.12.16
handled development tasks only. Run in fresh scratch subdirectories,
including TMPDIR and the module cache. The [Stage 1 inventory](high-rate-clade-20261224.md#reproduction)
gives the verified SHA-256 values for inputs.tar.gz, linux.json,
previous.state, comparison.json and high_rate.cpp. The historical
diagnostic 137076894.1 establishes the round 11 state and 399,526,802
legal placements. Its timings are excluded.

Use Python tarfile with `filter="data"` to extract only regular files
directly below `large-x1-b-dna/` (DIR) and `large-x1-a-aa/`.
Each of the ten extracted files matched the
[input manifest](spr-root-trials-20261223/inputs.sha256). Keep labels
and mapping. STATE names previous.state. Each family has
10,000 gene tips in 1,000 species. For DNA use the saved Newick, π and
all 16 checked Q entries with the same exchangeability scale as Stage 1.
Install the saved rates and weights directly. D and L are
1.8469665432908 and 1.168193297651436. T and η are zero throughout.
Use complete detection, uniform origin, at-least-one conditioning and
zero prior. The objective is sequence log likelihood plus log of the
summed reconciliation likelihood.

A is the supplied guarded copy. B is a fresh copy with the patch. C is
a separate B copy with two substitutions in src/sequence/spr_likelihood.cpp.
Replace `project(edge[id].half,row,active_full[slot].values[3])` with
`project(edge[id].half,row)` and replace the initializer of
`const bool shared=w!=sibling && shared_projection(w)` with `false`.
C keeps the matrix check and input reconstruction. This isolates the
arithmetic change, subject to code generation and timing noise.

BENCH names the supplied benchmarks/streamed_spr directory. Set SRC and
BUILD per arm, BEAGLE to the local pinned source and CM to the CMake bin
directory. Use the first two commands only for B before cloning C.

```sh
cp "$BENCH/saturated_projection.hpp" "$SRC/src/sequence/"
patch -d "$SRC" -p1 -F0 < "$BENCH/saturated_projection.patch"
"$CM/cmake" -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DFETCHCONTENT_FULLY_DISCONNECTED=ON -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
"$CM/cmake" --build "$BUILD" --parallel 4
"$CM/ctest" --test-dir "$BUILD" -j 4 --output-on-failure

for pair in high_rate:high_rate saturated_projection:sat
do
  c++ -std=c++20 -O3 -DNDEBUG -I"$SRC/src/search" -I"$SRC/include" -I"$BENCH" \
    "$BENCH/${pair%:*}.cpp" "$BUILD/libaioi_core.a" -L"$BUILD/lib" \
    -Wl,-rpath,"$BUILD/lib" -lhmsbeagle -pthread -o "$BUILD/${pair#*:}"
  "$BUILD/${pair#*:}" --self-test
done
"$BUILD/sat" "$DIR" "$STATE" census
"$BUILD/sat" "$DIR" "$STATE" 174000
"$BUILD/high_rate" "$DIR" "$STATE" "$SITES" "$COUNT" "$MODE"
```

The full build and CTest commands apply to B. A built targets
`aioi_spr_boundary_tests` and `aioi`. C rebuilt `aioi_spr_boundary_tests`
after the two substitutions. Both probes passed self-test on all three
cores. The new probe printed `violations=0`. The census matched on A, B and C.
The applied B source and test matched the trial byte for byte. The only
warning in the affected translation unit was an existing shadowed
`levels` declaration. All 86 native Release tests passed in 55.66 s.

| File | SHA-256 |
|---|---|
| saturated_projection.patch | 7266d2073ef9fc2a5a4389544cb1e1d70f9c5ba809a8b77f02afb5d90dfebff5 |
| saturated_projection.hpp | e8f49f5161a7aa38d847bd67329b9f29e10a602ee6030b8d5b403e62c687794d |
| saturated_projection.cpp | 35ab745e9aede7e7ac6e95c137ea185ed554891bcce3027a6faa1f7c347a24e8 |
| U driver before cap extension | 8d07999de7e26456a0343a18f84bf20d127ad2efc298762e8bed99187197e736 |
| A spr_likelihood.cpp | c39baa74a39e996360ca2e8e7ab758b1819d71a449033e436833e6772fae980e |
| B spr_likelihood.cpp | 58783d20ec53af790b20a80bf98613d32ff88b2c49ebe6a603d60385d940eb48 |
| A spr_boundary_tests.cpp | dba19df02ef89d101ede56bcf2ea95cd41ae237627c3f6a5945e5b404a87cd1d |
| B spr_boundary_tests.cpp | 8d7bf57e166fa0c98cf12aa76c44183f11c706b969a2ccaa5f5f486a96bcee34 |

## Observations

The first start in each row is JST. Read triples in **A B C** order
regardless of execution order. Each triple gives wall ns, CPU µs and
peak bytes. Times are rounded to these units. Zero is the excluded
warm-up. Fp and Gp are separate profiled runs excluded from timing
summaries. U also lists constructor wall ns and CPU µs in A B C order.
All totals include construction.

```text
ID start    order A                             B                             C
F0  10:27:19 CBA 3326925875 12208119 3527344128 3407712542 11237204 3527688192 2910446667 10348391 3527606272
F1  10:27:30 ABC 3117815667 12204207 3527344128 2884930541 10743585 3526524928 3058080083 11044960 3530293248
F2  10:27:40 BCA 3211718500 12087962 3529490432 2894718375 10778604 3528359936 3339230250 11591056 3527786496
F3  10:27:50 CAB 3111338542 11986806 3527884800 3776645084 11422296 3528179712 3324196583 11115110 3526819840
F4  10:28:01 CBA 3168263792 11902427 3526443008 2833480625 10492392 3526803456 3061522833 10720929 3528261632
F5  10:28:11 ACB 3244745042 12111335 3529015296 3100916333 10753117 3527393280 3047649375 10714924 3528523776
F6  10:28:22 BAC 3468498500 12928542 3528916992 2853046959 10363344 3527409664 3064133125 11325225 3527180288
Fp0 10:28:32 AB  4605742000 13769174 3528540160 3049122041 11025580 3528982528
U0  10:28:41 CBA 2980181792 14970891 659767296 2815345917 13490581 660471808 3240497875 14255605 660193280
U1  10:28:51 ABC 2701053458 15354648 659816448 2332145667 13373523 660520960 2470434667 14040629 660668416
U2  10:28:59 BCA 2952683166 15929344 659767296 2386517125 13491469 659734528 2738603042 15285495 659849216
U3  10:29:08 CAB 4806367792 15520607 660307968 2909112708 13941886 660144128 2811410000 14516013 660111360
U4  10:29:20 CBA 2881476000 15093034 659832832 2689243125 14004199 660127744 3227970542 14513065 660946944
U5  10:29:29 ACB 2669140625 15159481 660504576 2285125083 12711663 660701184 2625922334 14416964 659881984
U6  10:29:38 BAC 2993331917 14775888 660127744 2287940166 12344627 659767296 2470707666 13097683 660422656
G0  10:29:47 BA  2887855166 10843961 3524935680 2879259625 10733443 3524739072
G1  10:29:53 AB  2847649916 10593394 3524919296 2988898542 11053814 3524853760
G2  10:30:00 BA  3059910792 11218844 3524853760 2923602417 10699137 3523772416
G3  10:30:06 AB  3273756000 11908615 3525459968 3007096333 10917476 3523903488
G4  10:30:13 BA  3010343458 11178297 3526098944 2967375500 10793995 3524919296
Gp0 10:30:20 AB  3091198750 11251878 3527458816 3140749500 11392174 3524263936
LG0 10:30:27 BA  14480855500 43448438 7290503168 14547440375 43363303 7292256256
LG1 10:30:56 AB  15326151958 45052514 7292010496 13996077542 43158079 7292698624
LG2 10:31:25 BA  13712839208 42782643 7290585088 13738353208 42820574 7291240448
LG3 10:31:53 AB  13401392834 42459788 7291043840 13556817125 42465599 7290552320
L0  10:34:08 BA  1046288458 2689298 1720745984 1012114333 2721770 1713356800
L1  10:34:10 AB  1072617833 3028949 1715847168 1029047166 2743345 1713471488
L2  10:34:13 BA  1011481792 2809095 1714257920 1059310250 2854264 1725792256
L3  10:34:16 AB  1055901500 2952097 1717125120 1015504584 2842376 1714241536
L4  10:34:18 BA  1015392583 2885993 1719582720 1015338833 2780812 1721548800
X0  10:34:21 BA  5950737959 19856313 3383525376 5620978209 18861966 3378823168
X1  10:34:33 AB  5786717375 19673933 3383296000 5734037875 18987858 3378561024
X2  10:34:45 BA  5827530042 19906407 3383721984 5558801375 18650815 3381673984
X3  10:34:57 AB  5906688500 19981544 3385065472 5299833458 18495091 3379396608
X4  10:35:09 BA  6093616167 20706844 3386605568 5428756417 18532572 3380772864
U constructor
U0 24051500 23948 27204292 25304 24388875 24352
U1 23125917 23121 24785584 24710 24100167 24081
U2 24287500 24256 24306875 24248 24353000 24321
U3 23529500 23513 27193041 26129 25217875 25222
U4 23415375 23348 24368958 24341 27961792 26110
U5 23266041 23266 24887291 24852 25884500 25685
U6 23246042 23199 23660500 23650 24003208 23959
```

## Additional checks

The SPR boundary test passed under AddressSanitizer and
UndefinedBehaviorSanitizer in 96.21 s. The AVX path passed an AppleClang
syntax check targeting x86-64. All runtime evidence here used arm64.
For the separate sanitizer build, repeat the B configure command with a
fresh SAN build directory and `-DAIOI_ENABLE_SANITIZERS=ON`.

```sh
c++ -arch x86_64 -fsyntax-only -O3 -DNDEBUG -std=c++20 \
  -DAIOI_NATIVE_AVX20_ENABLED=1 -I"$SRC/include" "$SRC/src/sequence/spr_likelihood.cpp"
"$CM/cmake" --build "$SAN" --parallel 4 --target aioi_spr_boundary_tests
UBSAN_OPTIONS=halt_on_error=1 "$CM/ctest" --test-dir "$SAN" \
  -R '^spr_boundary$' --output-on-failure
```

## Limits and next run

This isolates high-rate native SPR. Reuse depends on computed coefficient
bits and actual underflows, which can differ with compiler, CPU and
state. Longer scans can retain up to 8 GiB of additional projections.
This can reduce the benefit from fewer input writes. The F
search prefix covers only 0.044% of the legal placements. Neither
convergence nor an optimizer speedup follows. The diagnostic state
supplied fixed inputs only. No parameter inference or full ML trajectory
was attempted.

Before considering integration, repeat A/B/C on paired Linux hardware
with the actual AVX path, rerun the equality census, compare ordered
digests and check longer cached and fitted traffic. The parent will decide on
integration, record implementation status and run the standing
five-method comparison on the actual integrated binary. This local trial excluded
Linux jobs, publication, the five-method comparison, ThreadSanitizer
and the optional Python reference suite.
