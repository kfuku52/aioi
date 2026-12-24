# Where the extreme FreeRate category came from on X1 B

24 December 2026 JST · aioi 0.1.61-dev · supplied bad5a627, production a75a1723
· M4/M6 diagnostic · AIOI_SPEC v0.3.0 RQ-04, 05, 08–12, 16–18, 20

**Keep the fitted model.** The first improving rate above 100 appeared
in the first joint refit after five topology rounds. A small weight and
a large rate together accounted for about 46% of the unit mean, even
though no column favored that class on the saved tree. Moving the rate
to 100 at fixed weights, unit mean and fixed branches cost 99,056.2422
log units. Rescaling branches to preserve the three slower effective
lengths recovered the score and the ten leading NNI proposals. This is
evidence for a nearly flat direction on this family. It gives no general
basis for clipping, deleting a class or adding a prior.

## Which state was measured

One synthetic family retains all 10,000 gene labels in 1,000 species,
1,536 distinct DNA columns, the original mapping and a rooted binary gene
tree with 19,998 edges. S denotes log sequence likelihood. R denotes log
summed undated reconciliation including copy and ascertainment terms.
The joint ML objective is S + R. Detection is complete, origin uniform
including the stem and conditioning at least one observation. No prior.

* [Earlier Linux audit](spr-root-trials-20261223/rate-audit.json), job
  137001048.3 at 1 h, supplies the fingerprint of the round 11 entry
  with 10 accepted moves and 7,695,449 evaluations. The supplied
  comparison.json for 137076894.1 independently records the same rates,
  weights and scores at a later checkpoint during the scan. Both are
  partial. The later gate recorded 7,735,442 evaluations through the root and NNI preamble
  and found 399,526,802 legal SPR positions. Jobs .2 and .3 were fixed
  controls. All three ended by diagnostic signal. The separate
  [fixed-parameter comparison](clade-linux-20261224.md) uses other
  parameters and cannot date the onset of this rate.
* [Native driver](../../benchmarks/streamed_spr/freerate_profile.cpp)
  verifies the saved state hash, exact Q from the
  [high-rate driver](../../benchmarks/streamed_spr/high_rate.cpp),
  fitted rates and weights, source score and SPR count. D = 1.8469665432908,
  L = 1.168193297651436, T = η = 0. Local S = −6623093.9183686934,
  R = −24982.777682774744 and joint = −6648076.6960514681. Absolute
  differences from the Linux entry are 3.73e−9, 0 and 3.73e−9.
  The [screen](high-rate-clade-20261224.md) and [saturation experiment](saturated-projection-20261224.md)
  do not supply scores to this diagnostic.

## From ordinary initialization to unrestricted SPR

The [trace patch](../../benchmarks/streamed_spr/freerate_profile.patch)
observes the real CLI optimizer in scratch. The following is a fresh
Apple run from start.nwk. DTLX with automatic η first searches the
η = 0 boundary. D/T/L start at 0.1/0.1/0.2 and remain fixed during
warm-up. The saved-state T = 0 restriction applies to the profiles
below. Imposing it from the first evaluation would change the replay.

Each row follows a committed action. Length is the sum over non-root
edges. The last column measures elapsed seconds from the initial search
trace. Branch sweeps and topology changes retain the last fitted mixture.

| Action | Evaluations | Length | S | Joint | Fast rate | Weight | Mean share | Wall s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Input | 1 | 1499.8500 | −7061479.986352 | −7099473.790774 | 2.386294 | .25 | .596574 | 0.000132 |
| First sweep | 312899 | 2030.6031 | −6802155.315265 | −6840149.119687 | 2.386294 | .25 | .596574 | 17.293202 |
| Initial GTR and R4 | 315032 | 2030.6031 | −6663723.760899 | −6701717.565321 | 11.956712 | .0391317582 | .467887 | 47.647515 |
| Second sweep | 603154 | 2032.2159 | −6655650.442618 | −6693644.247040 | 11.956712 | .0391317582 | .467887 | 64.482956 |
| After rounds 1–5 | 3436781 | 2028.6726 | −6649267.644009 | −6687232.600765 | 11.956712 | .0391317582 | .467887 | 214.674994 |
| First joint refit | 3439070 | 2028.6726 | −6623142.353808 | −6648125.127492 | 5198.605985 | .000088298375 | .459028 | 270.240209 |
| Two sweeps | 3959602 | 2028.9904 | −6623133.060846 | −6648115.834530 | 5198.605985 | .000088298375 | .459028 | 304.991818 |
| Round 6 SPR | 4575390 | 2028.9850 | −6623116.411752 | −6648099.184922 | 5198.605985 | .000088298375 | .459028 | 316.275015 |
| Round 6 refit | 4575750 | 2028.9850 | −6623116.407647 | −6648099.180817 | 5198.913696 | .000088278966 | .458955 | 323.427420 |
| Round 9 NNI | 6856408 | 2028.9737 | −6623094.733722 | −6648077.509360 | 5198.913696 | .000088278966 | .458955 | 386.599659 |
| Round 9 refit | 6856768 | 2028.9737 | −6623094.732955 | −6648077.508593 | 5199.080721 | .000088265670 | .458900 | 394.747550 |
| Round 10 after branches | 7703168 | 2028.9761 | −6623093.919039 | −6648076.696721 | 5199.080721 | .000088265670 | .458900 | 437.671651 |

Four SPR batches and an NNI preceded the first joint refit. R improved
by 12,982.183071 in that refit and S by 26,125.290201. GTR and all
mixture coordinates could move, so this gain cannot be assigned to a
single class. Rounds 7–10 accepted one NNI each. Branch lengths began
at .075 throughout. Their range after one sweep was 0–.7310439, at
the first joint refit 0–.6829940 and at broadening .00245315–.68564875.
There was no accepted line extension. The [adaptive schedule](../../src/search/nni.cpp)
activates refitting before round 6, then after the round 6 move because
the counter already includes warm-up, then every third improving round.

The local prefix reached 10 accepted actions and 159,735 branch updates,
against 10 and 152,051 in the Linux receipt. Local joint was lower by
0.000669907 and the fastest rate higher by 1.180028. This reproduces
the extreme category and approximate scale. The exact intermediate Linux
path is unavailable. Architecture, numeric kernels and search history
can matter. Equal final R does not establish identical topologies.

### First crossing and normalization

[Initialization](../../src/sequence/likelihood.cpp) uses four conditional
Gamma means at shape one with equal weights. Both narrower starts lost
on the first swept tree. The initial vector fit reached 8.176177.
A scalar log weight ratio probe at evaluation **314855** gave 194.974450
with weight 3.1525e−9, share 6.15e−7 and S −7354129.409716. It lost.
The first completed substitution fit ended at 11.956712.

The following improving samples occurred on identical branches and
topology between rounds 5 and 6. The improvement flag compares with
the best sampled value so far in the current optimizer step. A finite
difference can set that record independently of line search acceptance.

| Evaluation | Fast rate | Weight | Mean share | Raw fast ratio | S |
|---:|---:|---:|---:|---:|---:|
| 3438313 | 92.701421 | .00494139273 | .458074 | 178.19185 | −6623150.080159 |
| **3438324** | **112.047067** | .00411222427 | .460763 | 215.28875 | −6623149.176907 |
| 3438528 | 1469.806228 | .00031208446 | .458704 | 2826.12572 | −6623142.706441 |
| 3438586 | 4658.996622 | .00009856364 | .459208 | 8960.49073 | −6623142.378304 |
| 3438618 | 5177.572889 | .00008868039 | .459149 | 9957.55975 | −6623142.359280 |
| 3438880 | 5198.648548 | .00008832251 | .459158 | 9997.05259 | −6623142.355442 |
| 3439068 | 5198.605985 | .00008829837 | .459028 | 9997.05259 | −6623142.353808 |

[Parameter fitting](../../src/search/parameters.cpp) fixes the last raw
rate and weight at one. It uses projected quasi-Newton steps with finite
differences on GTR, log1p rate ratios and log weight ratios, then bounded
scalar refinements and a joint weight pass when enabled. The rate ratio
limit is 10,000 and the log weight ratio bounds are ±16. Installed classes
are sorted by rate. Weights sum to one and rates are divided by their
weighted mean. Branches stay fixed during a substitution fit.

The first raw slot became fastest. At the initial fit the anchored slot
ranked third by rate. At the first joint refit it ranked second. Raw
rates there were (9997.05259, .337173, 2.095500, 1). The fast ratio
later reached 9998.19729. An exact 10,000 probe at 3438615 lost.
Thus the trajectory approached the coordinate ceiling without establishing
a boundary optimum. The saved normalized ratio r4/r2 is 9993.48817.
The saved file omits raw ordering, so that ratio alone cannot establish
the Linux anchor. The value 100 in the earlier screen was an eligibility
threshold, never an estimation bound.

## Site support and the rate profile

For column i and category k the driver reconstructs log(weight × likelihood)
from the native inside and outside vectors on a root child, the actual
transition matrix at b × r and the stored log scale. Subtracting log-sum-exp
across classes gives log posterior mass. A second log-sum-exp across
patterns with multiplicities gives log expected site count. Keeping this
quantity in log space distinguishes tiny positive support from zero.
No column here has a gap or ambiguity. All patterns have weight one.
Site IDs are one-based in FASTA order.

* Before fitting on start.nwk, S = −7061479.9863519231. Expected counts
  were 267.2473, 668.0850, 600.6677 and 1.80e−14. The fastest class
  had no modal site even with weight .25. Site 1532 had its largest
  log10 posterior, −13.7666. The slot with the highest rate changed
  during fitting, so these measurements compare ranks across fits.
* On the saved tree the fitted rates were .1753501946, .5201287682,
  1.0899824096 and 5197.900692519. Weights were .3976894256,
  .3242125805, .2780097646 and .00008822928056. The mean contributions
  were .069735, .168632, .303026 and **.458607**. Multiplying the
  last weight by 1,536 gives .135520 sites before conditioning on data.
  Posterior expected counts for classes 1–3 were 611, 498 and 427 to
  displayed precision, also their modal counts. The fourth class won
  0/1,536. Its log10 expected count was −2510.263. The largest three
  log10 posteriors were −2510.263 at 1218, −2562.522 at 689 and
  −2569.785 at 44. Even the strongest column offers negligible support.
  That column had 4527 A, 1286 C, 2626 G and 1561 T across all tips.

Let r and w be the saved fastest rate and weight. For target h, set
c = (1 − wr)/(1 − wh), divide each of the three slower rates by c and
set the fourth rate to h. Both arms retain all weights, GTR, the tree
topology, R and unit mean. The fixed arm keeps b. The adjusted arm uses
cb, preserving all slow products to within 1.62e−16 absolute. These
are conditional slices without refitting. Distances below are the
minimum, median and maximum fastest effective edge lengths. ΔS also
equals Δjoint to numerical precision.

| h | Branch multiplier | ΔS | Fast distances | log10 expected fast count | Modal counts 1/2/3/4 |
|---:|---:|---:|---|---:|---|
| 5197.900693 | 1 | 0 | 12.74752 / 439.91179 / 3563.05638 | −2510.263 | 611/498/427/0 |
| 1000 | 1 | −109254.296751 | 2.45244 / 84.63259 / 685.47989 | −2483.710 | 993/543/0/0 |
| 1000 | .5937819124 | 0 | 1.45621 / 50.25330 / 407.02556 | −2510.263 | 611/498/427/0 |
| 100 | 1 | −99056.242225 | .24524 / 8.46326 / 68.54799 | −2497.255 | 1108/428/0/0 |
| 100 | .5462121520 | 0 | .13396 / 4.62273 / 37.44174 | −2505.541 | 611/498/427/0 |
| 10 | 1 | −98310.264184 | .02452 / .84633 / 6.85480 | −1885.428 | 1109/427/0/0 |
| 10 | .5418710504 | 0 | .01329 / .45860 / 3.71442 | −1106.574 | 611/498/427/0 |
| 3 | 1 | −98255.822374 | .00736 / .25390 / 2.05644 | −397.381 | 1109/427/0/0 |
| 3 | .5415362995 | 0 | .00398 / .13749 / 1.11364 | −46.822 | 611/498/427/0 |

At 100 the slow rates scale by 1.83079. Their effective lengths change
substantially at fixed branches. At adjusted h = 3 the expected fast
count was still only 1.51e−47. The zero score differences are observed
binary64 results. They do not imply identical class probabilities or
exactly stationary transition matrices.

As a separate weight check, multiply w by f and scale slow weights by
a = (1 − fw)/(1 − w). Compute the new weighted mean of the old rates,
multiply lengths by that mean and divide all rates by it. This holds
all four sets of effective distances fixed up to rounding. For an empty
fourth class the change approaches 1536 log(a).

| f | Branch multiplier | New fast rate | Observed ΔS | Empty-class limit |
|---:|---:|---:|---:|---:|
| .5 | .77072037 | 6744.210897 | +.067764573 | +.067764572 |
| 2 | 1.45855927 | 3563.722646 | −.135538115 | −.135538113 |

The small gain from reducing the weight is consistent with allocating
less probability to an unsupported component. The slow lengths can
remain almost unchanged as its rate grows and its weight falls. This
does not identify a unique cause or show that the optimizer can follow
that rescaling at fixed lengths.

## Matched topology scores

Use the same 19,996 rooted NNI moves in native postorder at each grid
point, with the same inherited lengths within that arm. Compute R once
per move with UndatedDtl at η = 0 and reuse it because only substitution
lengths and rates vary. Compute S with nni_sequence_likelihoods over all
sites, no screening. Rank S + R in descending order with stable cursor
ties. The table reports the best proposal excluding the source, its
change from that arm's source and the maximum absolute shift in relative
joint gain across the whole panel versus the saved arm. Ordinals start
at zero. Improvements must exceed 1e−5 for this diagnostic count.

| Arm | Best ordinal | ΔS | ΔR | Δjoint | Max shift | Improving |
|---|---:|---:|---:|---:|---:|---:|
| Saved | 19036 | −.409125175 | −.001702544 | −.410827720 | 0 | 0 |
| Fixed 1000 | 19036 | +.373236781 | −.001702544 | +.371534237 | 51.267043 | 1 |
| Fixed 100 | 1001 | −.331215269 | +.000092919 | −.331122350 | 57.040735 | 0 |
| Fixed 10 | 1001 | −.328379286 | +.000092919 | −.328286368 | 54.356928 | 0 |
| Fixed 3 | 1001 | −.328189530 | +.000092919 | −.328096612 | 54.148853 | 0 |
| All four adjusted arms | 19036 | −.409125175 | −.001702544 | −.410827720 | ≤1.863e−9 | 0 each |

Across 179,964 proposal scores, the sequence and joint winners coincided
within each arm. Each adjusted arm preserved the ordered top ten.
The fixed 100 arm changed the top three from 19036/1001/18184 to
1001/18184/19036. Only fixed 1000 reversed an improvement decision.
Direct materialized winner checks differed by at most 9.32e−10 per
component. Unrooted RF uses exact label splits, oriented away from
the first label, with trivial splits omitted and the root duplicate
collapsed. RF to truth was 4/19,994 for the saved tree and 6/19,994
for every best alternative, all at RF 2 from the source. The source
would therefore remain best at RF 4 except for fixed 1000. These are
one-step comparisons. The panel committed no topology changes and
performed no per-move branch optimization or SPR scoring.

An independent DendroPy 5.0.8 check rebuilt moves 19036 and 1001 from
the saved Newick. For ordinal i, use non-root internal node floor(i/2)
in postorder and swap child i mod 2 with its parent's other child.
With a shared taxon namespace and unrooted symmetric difference, RF
between these alternatives was 4. RF to truth was 128 at input,
4 at the saved state and 6 for each alternative.

## Starting conditions and timing

The mild mixture uses the control values from high_rate.cpp.

```sh
--free-rate-rates .14820763201446555,.4483963152962584,1.308584851521291,3.5509692814022684 \
--free-rate-weights .3387205763312944,.28182823445599237,.23367591484876238,.1457752743639509
```

Initial fits alone are sensitive to starting conditions. The ordinary
adaptive run and the mild start both used start.nwk, default GTR and
one branch sweep. Explicit rates also disable the default start screen
and distant-tip probes. The two-sweep control instead kept default R4
and set `--spr-staging off --spr-batching off --nni-batching on`.

For a closer comparison start both fixed-tree fits with line 2 of
previous.state as gene tree, line 3 as comma-separated `--frequencies` and
`--exchangeabilities .6966250100239938,2.4981597364781081,.85121753300037262,1.042449983557403,1.7933119971357883,1.0000000000079747`.
Use the saved D/T/L in a duplication, transfer, loss JSON object via
`--dtl-parameters`. Set `--topology-moves nni --spr-staging off --spr-batching off --nni-batching off --branch-optimization off`.
Supply lines 5 and 6 as comma-separated rates and weights for one,
the mild values above for the other. Both optimize GTR and R4 only up
to the first fit marker. The CLI anchors on the supplied maximum, so
an exported sorted mixture can use a different raw coordinate system.

| Initial fit | Evaluation | S before fit | S after fit | Fast rate | Weight | Mean share |
|---|---:|---:|---:|---:|---:|---:|
| One sweep, default | 315032 | −6802155.315265 | −6663723.760899 | 11.956712 | .03913176 | .467887 |
| One sweep, mild | 319446 | −6810048.274591 | −6633125.009709 | 1.258999 | .55321923 | .696503 |
| Two sweeps, default | 595037 | −6789173.221580 | −6655174.010016 | 25.488393 | .02023824 | .515840 |
| Fixed tree, saved | 228 | −6623093.918369 | −6623093.918369 | 5197.900693 | .00008822928 | .458607 |
| Fixed tree, mild | 2020 | −6643317.185073 | −6623140.029960 | 15.936728 | .02901926 | .462472 |

The saved restart kept its initial score through 227 trials. The mild
restart finished 46.111591 lower despite a similar fast mean share.
A 190 s external limit interrupted the first mild fixed-tree attempt
at evaluation 1433. All 1,432 trial records matched the completed
initial fit byte for byte on retry with a 600 s limit. These are
single-fit results. No alternative start was searched to convergence.

Times measure each process in seconds from launch through wait using
Python's monotonic clock, including parsing and trace output.
CPU sums child user and system time. Peak is ru_maxrss in bytes.
Some builds, tests and controls overlapped on this shared machine.
The two final profiles check reproducibility. No warm-up was discarded
and these timings do not estimate speed differences. All CLI prefixes
were externally stopped (−15). The two-sweep control stopped after
its fit marker during subsequent work. Its cost exceeds the 64.527448 s
to that marker. The other markers were immediate stop triggers.

| Run | Wall | CPU | Peak bytes |
|---|---:|---:|---:|
| Adaptive through spr-broaden | 439.242764 | 1546.373173 | 3984752640 |
| Two sweeps | 79.904674 | 283.436826 | 2998583296 |
| Mild start on input | 155.247019 | 430.628727 | 2956197888 |
| Fixed tree, saved | 57.430763 | 62.694989 | 9092857856 |
| Fixed tree, mild, 190 s timeout | 190.151587 | 425.245882 | 9092513792 |
| Fixed tree, mild, retry | 301.557721 | 594.850602 | 8901869568 |
| Final profile 1, concurrent work | 30.899964 | 39.795195 | 3066953728 |
| Final profile 2, no other work from this task | 10.230633 | 31.833904 | 3091513344 |

Each profile includes shared setup, nine panels, weight slices and
the input check. Both exited 0 with `violations=0`. All scientific
output was byte-identical after removing each suffix beginning with
` wall=` including CPU and peak fields and retaining newlines, SHA-256
`ace3cd89db6dcfb827e5d86ff71a553b68cb0a58a01d6420129053bb7c468805`.
Per-panel clocks include model installation, source score, support,
full pruning of the leading site, scoring, recheck and RF. The R table
is built once before those clocks.

## Reproduction and checks

Shared Apple M2 Max, arm64, 12 CPUs, 64 GiB, macOS 27.0.1 (26A434),
AppleClang 21.0.0.21000334, C++20 Release `-O3 -DNDEBUG`, CMake
3.31.8, pinned CPU BEAGLE 615c85312953c7febffc0d79b213d060e5302412,
Python 3.12.16 for scratch orchestration and reference checks. The
profile used aioi-native-double-shared. Eight workers requested, default
caches, no affinity, CPU cap or memory plan. No hardware speed inference
is intended. Set CM, BEAGLE and PY to these local tools and sources,
ARCHIVE and STATE to the read-only fixtures and W to fresh temporary
scratch. Run from the supplied project. The local profile and trace
CLI executable SHA-256 prefixes were `c2bb8418a0779ebc` and
`391744019d0e8369`. Scratch library paths can affect executable hashes.

Verified SHA-256 inputs in order of archive, previous.state,
comparison.json and the earlier linux.json CLI receipt.

```text
32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8
edd4b2fe0ad1aadeff56171f62c9f5385e7e1b7fdcbdbdc67972ce78e634f56b
6b730589b997c63f896a86a15d694ffacd77d5c353cce78ed6525248dd073910
d08d36db23b7f044990496736f9d4ad3c99ac6d55e0535465e8f97d8df9d0330
```

```sh
export TMPDIR="$W/" CLANG_MODULE_CACHE_PATH="$W/modules" PYTHONDONTWRITEBYTECODE=1
"$PY" - "$ARCHIVE" "$W" <<'PY'
import hashlib, pathlib, sys, tarfile
src = pathlib.Path(sys.argv[1])
assert hashlib.sha256(src.read_bytes()).hexdigest() == "32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8"
with tarfile.open(src) as t:
    for name in ("alignment.fa", "mapping.tsv", "start.nwk", "truth.nwk", "species.nwk"):
        f = t.getmember("large-x1-b-dna/" + name)
        assert f.isfile() and 0 < f.size < 32000000
        t.extract(f, sys.argv[2], filter="data")
PY
D="$W/large-x1-b-dna"
B="$W/build"
cat > "$W/driver.cmake" <<'CMAKE'
add_executable(freerate_profile EXCLUDE_FROM_ALL benchmarks/streamed_spr/freerate_profile.cpp)
target_link_libraries(freerate_profile PRIVATE aioi_core)
set_target_properties(freerate_profile PROPERTIES CXX_EXTENSIONS OFF)
CMAKE
"$CM" -S . -B "$B" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DCMAKE_PROJECT_aioi_INCLUDE="$W/driver.cmake"
"$CM" --build "$B" --parallel 4 --target freerate_profile aioi aioi_model_start_tests \
  aioi_model_tests aioi_parameter_bounds_tests aioi_sequence_branch_tests aioi_sequence_candidate_tests
"$B/freerate_profile" --self-test
"$B/freerate_profile" "$D" "$STATE" > "$W/grid"
"${CM%/*}/ctest" --test-dir "$B" --output-on-failure \
  -R '^(model_start_correctness|model_correctness|sequence_branch_correctness|sequence_candidate_correctness|analysis_contract|parameter_bounds_correctness)$'
mkdir "$W/trace"
cp -R CMakeLists.txt src include cmake tests dependencies.lock.json "$W/trace/"
patch -F0 -p1 -d "$W/trace" < benchmarks/streamed_spr/freerate_profile.patch
"$CM" -S "$W/trace" -B "$W/tbuild" -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DBUILD_TESTING=OFF -DAIOI_ENABLE_REFERENCE_TESTS=OFF
"$CM" --build "$W/tbuild" --parallel 4 --target aioi
```

The following bounded wrapper reproduces the adaptive trace. The marker
is the trigger for external termination. Do not leave the CLI running
into a full SPR scan. For initial-fit controls replace the marker with
`initial-DNA-parameters`, use fresh output names and change the flags
as specified above.

```sh
"$PY" - "$W/adaptive.trace" spr-broaden "$W/tbuild/aioi" infer \
  --species-tree "$D/species.nwk" --gene-tree "$D/start.nwk" \
  --mapping "$D/mapping.tsv" --alignment "$D/alignment.fa" --datatype dna \
  --model GTR+R4 --reconciliation DTLX --parameter-mode ml --x-rate auto \
  --root-search all --root-support off --traceback-mode off --topology-moves spr \
  --spr-radius 0 --spr-staging radius4-adaptive --spr-batching on \
  --nni-batching positive-start --nni-prefit off --branch-optimization on \
  --sequence-seed off --threads 8 --seed 0 --max-evaluations 1000000000000 \
  --max-rounds 100000 --max-wall-seconds 169200 --prefix "$W/adaptive" \
  --progress-log "$W/adaptive.progress" --progress-interval 10 <<'PY'
import subprocess, sys, threading
with open(sys.argv[1], "x") as out:
    p = subprocess.Popen(sys.argv[3:], stderr=subprocess.PIPE, text=True)
    limit = threading.Timer(1100, p.terminate)
    limit.start()
    try:
        for row in p.stderr:
            out.write(row)
            if row.startswith("stage " + sys.argv[2] + " "):
                p.terminate()
                break
        else:
            raise RuntimeError("Marker missing")
    finally:
        limit.cancel()
        p.wait()
PY
```

Stage fields after the action are round, evaluation, accepted actions,
branch updates, S, R, joint, minimum, sum and maximum length, rates,
weights, elapsed wall and cumulative process CPU seconds. Trial fields
after the step are evaluation, improvement flag, S, joint, normalized
rates and weights, then raw rates and weights in optimizer order. Each
vector contains four values. To locate the first improving crossing,
select trial rows with field 4 equal to 1 and field 10 above 100.
For the adaptive prefix, 4,492 trials and 38 stage records gave maximum
absolute weight sum or mean rate error 3.34e−16 or less. Dropping the
two clock fields from stage rows and keeping single spaces and final
newlines gave SHA-256
`07bb52fea5b1bbd86219cc0cc2b4ec96834c1f67175fad3ad8dce368134db5ee`.

* Clean patch with zero fuzz, only two src/search files in scratch.
  No production edit, extra likelihood call or charge in the trace.
  A paired CLI check on copies of the five-tip DNA example used the
  adaptive flags with 100 rounds, 2,000,000 evaluations and no wall
  ceiling or progress log. Both exited normally after 18,816 evaluations
  at −117.69960917909744. Model, scores and search JSON objects matched
  and gene tree and search trace files were byte-identical.
* Native CTest passed 6/6 in 39.26 s. Reconfiguring B with
  `-DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"`
  and the supplied development modules on PYTHONPATH passed
  `ctest --test-dir "$B" -R '^free_rate_independent_reference$' --output-on-failure`
  in 6.17 s, covering 15 fixed, 9 invalid and 2 ML cases. No external
  IQ-TREE comparison. Release and a separate Release build with
  `-DAIOI_ENABLE_SANITIZERS=ON` both printed `violations=0` for the
  self-test. It checks repeated patterns, ambiguous DNA, log tails,
  both scaling choices and all class posteriors against full pruning.
  Supplying start.nwk as the state returned 1 as expected.
* For the full profile, site totals differed from native S by at most
  9.32e−10. Independent full pruning checked all four log posteriors
  for the strongest fast site at each point and at initialization
  within 1e−7. Maximum absolute error for its fast log posterior was
  2.73e−12 or less. The first development attempt used a reconciliation
  table unavailable for the triangular solver and stopped before grid
  scoring. The final driver uses actual cursor evaluations throughout.

## Limits for the next run

The diagnostic and patch stay outside the normal build. This study
covers one family, a local ML prefix, fixed-state slices and one full
inherited-length NNI neighborhood. It does not establish statistical
identifiability, recovery of generating classes, cross-platform bit
equality, a performance gain or convergence. The exact Linux crossing
would require the trace on that platform. No complete SPR sweep, Linux
job, independent multi-round NNI comparison or standing five-method
benchmark ran here. Those integrated checks and the implementation
status update belong to the parent task.
