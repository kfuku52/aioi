# Coordinating FreeRate and branch scale

24 December 2026 JST · 0.1.61-dev · d7137a9e with feaf16bb production
· M4/M6 · AIOI_SPEC v0.3.0 RQ-04, 05, 08–12, 16–18, 20

**Keep this experimental.** On X1 B, the first SPR broadening score improved
by 22,989.355056 joint units, almost entirely from sequence likelihood.
All four fitted classes found site support in a common GTR control.
RF to truth increased from 4 to 6, evaluations rose by 1,360,970
(+17.67%) and the run used more CPU time. Both 502-tip controls kept
the same scores and trees with ten extra evaluations each.

## Fitted step

The [patch](../../benchmarks/streamed_spr/freerate_scale.patch) adds one
opt-in search direction. Set `AIOI_EXPERIMENTAL_FREERATE_SCALE=1` in the
process environment. The CLI's existing FreeRate line supplies the raw
parameters only for constant undated DTLX ML inference with GTR+R4 or
LG+R4, no invariant class or memory plan. Branch optimization must be on,
with no MAD rooting, local MSC guide or CPU limit. Wall and evaluation
limits remain active. Initial substitution fitting and topology warm-up
use the ordinary path.

After each completed joint parameter fit, before the next branch sweep,
let u and v be the largest and second largest raw rates. Skip a tie or
v = 0. Try moving u toward 2uv/(u+v), halfway in reciprocal rate.
For raw weight w, let L be the current optimizer's lower feasible value,
exp(−16) for a nonanchor or max(other weights)/exp(16) for the anchor.
Move w toward √(wL), halfway in log space. Skip w ≤ L. Interpolate both
raw values linearly with the same step 1, ½, ¼, ⅛ or 1/16. All other
raw coordinates stay fixed until restoring the last rate and weight to one.

Write M = Σwr/Σw before reanchoring. Multiply each nonroot length b by
M′/M. For each slower class, (b M′/M)(r/M′) = br/M. The fast distance
and mixture probabilities can change. All four components remain in
the normalized likelihood. Neither 100 nor any new rate threshold enters
the step. Reject infeasible ratios, out-of-range branches and positive
edges rounded to zero. Zeros remain zero.

The existing same-topology evaluation recomputes full sequence likelihood S
and retains log summed reconciliation R, including copy and conditioning
terms. The trials here have zero prior so J = S + R. The first finite gain
above 10⁻⁸ commits tree, model and score together. Every evaluation is
charged to the ordinary search counter. Count changed edges and reuse
`line-lengths-rates` on acceptance. Restore the incumbent substitution
on loss or interruption. The usual final verification, model bounds,
seeds and output schema are unchanged. Different accepted steps can
change later branch work, topology and counts.

## X1 B from ordinary initialization

X1 B has 10,000 labelled tips and 1,536 distinct DNA sites. The local
baseline reproduces the [earlier Apple fit](freerate-profile-20261224.md).
The [Linux trace](matrix-linux-20261224.md#linux-optimizer-trace) first
crossed 100 at evaluation 3,439,701 and broadened at 7,695,449 with
rate 5197.900693, weight .00008822928, S −6623093.918369,
R −24982.777683, J −6648076.696051. The separate 137076894.1 receipt
confirms this incumbent and 399,526,802 legal SPR placements. These are
historical partial references. A is unpatched and B has the delivered switch on.
The Mac runs shared inputs, build settings and trace protocol. Eight
workers, seed 0, default caches, no explicit CPU or memory budget.
Runs overlapped other builds and searches on a shared host. Each long
arm ran once. Timing differences cannot establish a speed change.
Paired entries are A / B. Wall times in the table are cumulative
trace seconds. The first four rows have identical non-time values.

| Action | Evaluations | S | J | Fast rate / weight | Total length | Wall s |
|---|---:|---:|---:|---|---:|---:|
| Initial | 1 | −7061479.986352 | −7099473.790774 | 2.386294 / .25 | 1499.8500 | 0 |
| Initial GTR and R4 | 315032 | −6663723.760899 | −6701717.565321 | 11.956712 / .039131758 | 2030.6031 | 67.315116 / 244.448305 |
| Round 5 | 3436781 | −6649267.644009 | −6687232.600765 | 11.956712 / .039131758 | 2028.6726 | 439.347873 / 783.146963 |
| Joint refit | 3439070 | −6623142.353808 | −6648125.127492 | 5198.605985 / .0000882984 | 2028.6726 | 541.455464 / 865.397855 |
| B scale step | 3439071 | −6623142.220934 | −6648124.994619 | 4.027415 / 1.79612e−6 | 1097.5570 | 865.861518 |
| A round 6 refit | 4575750 | −6623116.407647 | −6648099.180817 | 5198.913696 / .000088279 | 2028.9850 | 755.558092 |
| B round 6 refit | 4648575 | −6600254.350974 | −6625237.124143 | 2.014066 / .26547308 | 1097.7260 | 986.392552 |
| A broadening | 7703168 | −6623093.919039 | −6648076.696721 | 5199.080721 / .0000882657 | 2028.9761 | 1288.333417 |
| B broadening | 9064138 | −6600104.562280 | −6625087.341666 | 2.014011 / .27729228 | 1097.8532 | 1168.829082 |

The first 3,996 trial and stage rows matched excluding clocks. Both
arms first improved above rate 100 at evaluation 3,438,324. B gained
.132873 by rescaling after the fit. **The larger change came in the
next ordinary refit.** At 4,648,500 a scalar rate trial moved the
formerly fastest raw slot below the others, to .221792 at weight
3.65e−8. At the end of that fit the slowest class had rate .118748
and weight .037783. In round 9 it had rate .118684 and weight .124623.
Retaining the fourth component allowed the optimizer to reuse it.
The first excursion to a high rate and its work are still present.

At round 10 B already had J −6625088.248279 at 8,271,471 evaluations
and 1148.470878 s. First broadening occurred at rounds 10 / 11, with
10 / 11 moves and 159,735 / 218,774 edge updates. R was −24982.777683 /
−24982.779385. A and B had RF 132 / 134 to the start, 4 / 6 to truth
(start 128), 0 / 2 to the saved Linux tree and 2 to each other. RF is
unrooted. Rooted pair RF was also 2. B finished this prefix at rates
(.118684, .420444, .961009, 2.014011) and weights
(.124623, .273834, .324251, .277292). The maximum absolute error in
weight sum or mean rate across 4,492 / 6,468 logged parameter trials
and 39 / 43 stages was 3.34e−16. Slower rates times summed length
changed by at most 1.34e−15 relatively across the accepted scale step.

Each wrapper sent SIGTERM at the first broadening marker, exit −15.
Neither prefix includes a complete SPR scan or a convergence claim.
Process wall seconds were 1290.317795 / 1174.602761, CPU seconds
1812.696192 / 2204.511795 and peak RSS bytes 3664838656 / 3882598400.
Process wall time changed by -8.97% and CPU time by +21.62%.
The arms shared ceilings but differed in work and consumed time.

**Common substitution control.** The stage trace lacks fitted Q.
Use both endpoint trees, lengths and mixtures with the *same* saved
GTR matrix and π, D/L = 1.8469665432908/1.168193297651436 and T = η = 0.
This separately checks the improvement without reconstructing the
full fitted state. S was −6623093.918895 / −6600106.751804, J
−6648076.696578 / −6625089.531190 (gain 22,987.165389). Fresh native,
edge and independent pruning S agreed exactly in double precision on
each arm. The site counts by highest posterior changed from
(611, 498, 427, 0) to (191, 420, 498, 427). The fastest component
went from log₁₀ expected count −2510.261378 to 2.630428. Independent
posterior calculations agreed within 10⁻⁷ at each most favorable site
for the fastest class. Native scoring, support and reference checks
took 20.560940 / 19.820245 s. Separate installed CLI evaluations
agreed on S and J within 2e−9.

**Rejected design.** An earlier trial offered the step immediately after
initial substitution fitting and aimed at the existing lower weight
bound. On the same ordinary X1 B start, evaluation 315,033 improved
S and J by 61.313974, reducing the fast rate from 11.956712 to 3.698221
and weight from .0391317582 to 3.3000866e−8. That gain survived round 5.
The first joint refit then reached S −6648576.273389 and J −6673559.047074
after 3,615,279 evaluations in 620.974374 s. That was 25,433.92 below
baseline and the rate was already 2055.079480. The slow weights remained
near .118/.587/.295 instead of .398/.324/.278. This local optimum is
why the delivered step waits for joint fitting and leaves more room in
weight space. Neither change has been isolated from the other.

An additional installed A / rejected-design comparison used the replay
below with 450,000 evaluations, exit 6 in both. RF to truth stayed 128
and pair RF zero. S was −6659756.074352 / −6659883.214758 and J
−6697749.878775 / −6697877.019181 in 379.847865 / 318.367999 s.
Branch updates differed (28,529 / 47,438). At equal counts even the
initial improvement had reversed. The delivered design leaves this
pre-refit region alone.

The early design later recovered. At broadening in round 12 it had
S −6623093.899869, J −6648076.677552 and RF 4 to truth, zero to A.
It used 10,976,485 evaluations, 247,000 edge updates and 1825.240125 s
(1827.305271 through SIGTERM). The fastest class ended at **19681.195763**
with weight 7.21722e−7. This gain of .019170 over A came after two extra
rounds and a more extreme rate. For that pilot, move the new block after
`trace("initial-DNA-parameters")` instead, return the search result on
interruption and use L directly as target weight. Its two one-round
OG0000042 pairs rejected five trials each. DNA took 44.866278 / 35.000595 s
and 105216 / 105221 evaluations, LG 91.297659 / 86.906638 s and
88782 / 88787, with identical trees and J −159239.723971 / −82140.204614
for DNA / LG respectively.

## Controls

### Direct step and independent checks

The [driver](../../benchmarks/streamed_spr/freerate_scale.cpp) invokes the
same function on both 10,000-tip families with all labels, 1,000 species,
complete detection, T = η = 0 and no prior. B uses all 1,536 DNA columns,
the saved topology, lengths and GTR, D/L = 1.8469665432908/1.168193297651436,
then substitutes just the mild starting R4 vector. A uses all 768 protein
sites, original tree, LG and the [CLI control](clade-linux-20261224.md)
with D/L = 2.20077/1.564. RF is zero across each step. These are exact
conditional steps with one charged likelihood each. Independent initial
and cold verification scores are outside that count and the line timer.

| Start | Fast rate / weight before → after | S before → after | J before → after | Wall s, warm then two repeats |
|---|---|---|---|---|
| Saved B | 5197.900693 / 8.82293e−5 → 4.025362 / 1.98728e−6 | −6623093.918369 → −6623093.785895 | −6648076.696051 → −6648076.563578 | .670191, 1.968345, 2.095243 |
| Mild B | 3.550969 / .14577527 → 3.386070 / 8.72563e−5 | −6643317.185073 → −6643075.305447 | −6668299.962756 → −6668058.083129 | 1.951823, .653086, 1.732329 |
| LG A | 3.277177 / .18463303 → 3.643507 / 9.97149e−5 | −4344173.561063 → −4343961.277966 | −4369236.775710 → −4369024.492612 | 5.971237, 2.066048, 4.609269 |

All nine scores reproduced exactly after workspace release. Largest
absolute normalization and slow-product errors were 3.34e−16 and 2.35e−16
respectively. The saved S and J matched the earlier Linux start within
3.73e−9. The moderate B vector here uses saved π and Q, unlike the
separate fixed controls in comparison.json. Direct application to the
unswept LG start gained 212.283097 units. No complete X1 A search ran.

The fastest normalized rate can increase even when its effective distance
falls. This is a consequence of changing M. The [prior profile](freerate-profile-20261224.md)
found zero fastest-class modal sites on B. A two-tip GTR control instead
has four A/C mismatches on .0001 edges. Independent conditional pruning
gives posterior .8766196185 to the fast class (2728.181818,
weight .0003332223). All five trials lost. S −45.230114734 and
J −48.773715588, parameters and tree were retained.

For constant DNA and protein, the first trial improved S and J. Reconstruct
the line independently in effective distances and relative weights,
normalize and use reference pruning. At steps 10⁻³, 10⁻⁶ and 10⁻⁹ from
the incumbent, absolute ΔS fell through 2.427e−4, 2.427e−7, 2.427e−10
for DNA and 2.751e−4, 2.751e−7, 2.752e−10 for LG. The regression in
`parameter_bounds_correctness` checks a losing endpoint with a winning
half step, all losses, interruptions with zero or one evaluation,
unchanged slow products, branch counts, anchors, restoration and
independent pruning. There is no claim of continuity of discrete
search decisions.

### Installed ML controls

OG0000042 uses 502 labelled genes across 24 represented species,
the full 1,503 nt or 501 aa alignment and floored lengths. Each arm
ran one fixed-root six-round NNI prefix at η = 0 from default
R4 (rates .136954, .476752, 1, 2.386294 and weights .25). The supplied
D/T/L are starting values. ML can subsequently change T and L.

| Family | S start → end | J start → end | Fast rate / weight at end | Evaluations A / B | Wall s A / B |
|---|---|---|---|---|---|
| GTR | −166062.884825 → −156392.236447 | −168792.253014 → −158703.059299 | 2.429366 / .19852908 | 354773 / 354783 | 288.354586 / 105.307266 |
| LG | −80424.734209 → −79335.175432 | −83154.102398 → −81644.157651 | 2.481485 / .12497806 | 295147 / 295157 | 334.913589 / 188.679243 |

The two joint fits per family rejected all five proposals each. Across
both pairs, model and score objects and Newick bytes matched exactly.
Pair RF was zero rooted and unrooted, unrooted RF to start was 12
for both families. Each took six moves and ended at max-rounds, exit 6.
DNA and LG had 24,886 and 23,287 branch updates. Final D/T/L were
19.32524/.58437/20 and 19.32852/.57878/20. Order was A DNA, A LG,
B DNA, B LG under changing load. CPU seconds were 82.048008, 164.810423,
76.958975 and 158.633915. The wall differences greatly exceed CPU
differences. These single pairs cannot support a speed claim.

The five-tip DNA example reached `free-rate-small-continuous-gain`
in both installed CLIs, exit 0. It started at S −127.176538 and
J −145.081672 with default Γ means and equal weights. The first joint
refit ended at evaluation 3,154 with J −121.954142435. The next
evaluation gained .000232771. Two further scale steps passed, after
fits at rates 9930.50 and 9987.99. Final S/J improved from
−112.193445742/−119.134200498 to −112.193204255/−119.133959011.
Unrooted and rooted RF were zero between arms. Both ended at
D = L = 0, T = .1598573765, η = 0. The final fast rate / weight
changed from 10179.9912 / 8.02812e−6 to 1.9997998 / 1.15608e−11.
A zero slow rate and three tiny weights make this an important
boundary check and weak evidence for statistical identification.

Evaluation counts rose from 5,900 to 6,278. After warm-up BA, timed
AB, BA, AB, BA wall seconds were A (.052420, .066859, .047184, .116787)
and B (.088487, .053736, .042487, .075953). Median .059640 → .064844 s
(+8.73%). Within each arm all five models, scores, search objects,
trees and traces matched. Timings include process startup and output.

## Reproduction

Shared Apple M2 Max, macOS 27.0.1 arm64, 12 logical CPUs, 64 GiB,
AppleClang 21.0.0.21000334, C++20 Release, CMake 3.31.8, CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Python 3.12.16 for development
checks, DendroPy 5.0.8 for labelled symmetric split differences.
The [130-file digest](ordinary-root-dispatch-20261223.md#build-and-provenance)
went from `5857c7e3aedcfaf78a767a9dd69a9848bca7b38841c7484010c1fce003afaa3c`
to `73719dab093d253af7783707e2f20d7f4abb0f203e228cc62b84ec21a8d554f6`.
The [adopted interval changes](interval-adoption-20261224.md) are already
present. The original source and preserved specification stayed untouched.

Use P for the supplied copy, W for private scratch, C for CMake, BG for
pinned BEAGLE, PY for the development interpreter with the supplied modules
on PYTHONPATH. ARCHIVE, STATE, COMPARISON and RECEIPT are the approved
inputs.tar.gz, previous.state, comparison.json and linux.json. Their
SHA-256 values matched all four entries in the
[profile receipt](freerate-profile-20261224.md#reproduction-and-checks).

```sh
set -e
cd "$W"
mkdir tmp src
export TMPDIR="$W/tmp" CLANG_MODULE_CACHE_PATH="$W/modules" PYTHONDONTWRITEBYTECODE=1
"$PY" - "$ARCHIVE" <<'PY'
import hashlib, pathlib, sys, tarfile
a = pathlib.Path(sys.argv[1])
assert hashlib.sha256(a.read_bytes()).hexdigest() == "32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8"
with tarfile.open(a) as t:
    assert all(e.isfile() and ".." not in e.name.split("/") and not e.name.startswith("/") for e in t)
    t.extractall("fixtures", filter="data")
PY
cp -R "$P/." src/
patch -F0 -p1 -d src < "$P/benchmarks/streamed_spr/freerate_scale.patch"
"$C" -S src -B build -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=OFF
"$C" --build build --parallel 4
"$C" --install build --prefix "$W/install"
"${C%/*}/ctest" --test-dir build -j4 --output-on-failure
"$C" -S src -B build -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
"$C" --build build --parallel 4
AIOI_EXPERIMENTAL_FREERATE_SCALE=1 "${C%/*}/ctest" --test-dir build -j4 --output-on-failure
c++ -std=c++20 -O3 -DNDEBUG -Isrc/include -Isrc/src/search -Isrc/src/sequence \
  src/benchmarks/streamed_spr/freerate_scale.cpp build/libaioi_core.a \
  -Lbuild/lib -Wl,-rpath,"$W/build/lib" -lhmsbeagle -pthread -o scale
./scale --self-test
D="$W/fixtures/large-x1-b-dna"
./scale "$D" "$STATE"
./scale --lg "$W/fixtures/large-x1-a-aa"
```

### Linux replay on the installed CLI

Run in W with D set as above. Use a new prefix for each process.
For baseline use the unpatched Release or unset the switch. For the
patched trace export the switch before launching the wrapper.
The ordinary Linux plan starts D/T/L at .1/.1/.2 and optimizes on the
η = 0 boundary first. T reaches zero during fitting. Starting at the
saved D/L would change this comparison.

```sh
AIOI_EXPERIMENTAL_FREERATE_SCALE=1 "$W/install/bin/aioi" infer \
  --species-tree "$D/species.nwk" --gene-tree "$D/start.nwk" \
  --mapping "$D/mapping.tsv" --alignment "$D/alignment.fa" --datatype dna \
  --model GTR+R4 --reconciliation DTLX --parameter-mode ml --x-rate auto \
  --root-search all --root-support off --traceback-mode off --topology-moves spr \
  --spr-radius 0 --spr-staging radius4-adaptive --spr-batching on \
  --nni-batching positive-start --nni-prefit off --branch-optimization on \
  --sequence-seed off --threads 8 --seed 0 --max-evaluations 1000000000000 \
  --max-rounds 100000 --max-wall-seconds 169200 --prefix "$W/scaled" \
  --progress-log "$W/scaled.progress" --progress-interval 10
```

To reproduce the local prefixes, apply
`benchmarks/streamed_spr/freerate_profile.patch` to the unmodified and
patched sources in separate scratch copies. In each instrumented
`src/search/nni.cpp`, before writing the stage row to stderr, also write
the following line to recover the endpoint tree.

```cpp
if(action=="spr-broaden") std::cerr<<"tree "<<canonical_newick(result.tree)<<'\n';
```

Build each CLI with testing off and the same Release options. Follow
the [marker wrapper](freerate-profile-20261224.md#reproduction-and-checks)
with `spr-broaden`, without its 1,100 s timer. Read stderr through EOF
after signaling at the marker. Measure elapsed seconds with
`time.monotonic()` across launch and wait. The table uses trace seconds
from search initialization. Read Newick with case and underscores
preserved in one taxon namespace per pair. Require equal distinct label
sets and use `treecompare.symmetric_difference` separately with
`force-rooted` and `force-unrooted`.

For the cold control, take the `tree` row and the following stage's
four rates and four weights for each arm. Save the Newick and use
comma-separated vectors RATES and WEIGHTS. Use D for X1 B and PI from
line 3 of STATE, also comma-separated. The CLI can emit over 2 GB per
evaluation. Consume the full JSON in memory and keep only the scores.

```sh
set -o pipefail
echo '{"duplication":1.8469665432908,"transfer":0,"loss":1.168193297651436}' > "$W/dtl.json"
"$W/install/bin/aioi" evaluate --species-tree "$D/species.nwk" --gene-tree "$TREE" \
  --alignment "$D/alignment.fa" --mapping "$D/mapping.tsv" --datatype dna --model GTR+R4 \
  --reconciliation DTLX --parameter-mode fixed --x-rate fixed:0 --dtl-parameters "$W/dtl.json" \
  --frequencies "$PI" --exchangeabilities .6966250100239938,2.4981597364781081,.85121753300037262,1.042449983557403,1.7933119971357883,1.0000000000079747 \
  --free-rate-rates "$RATES" --free-rate-weights "$WEIGHTS" --threads 1 |
  "$PY" -c 'import json, sys
print(json.load(sys.stdin)["scores"])'
```

In scratch use the setup of `freerate_profile.cpp` with these trees
and mixtures, verify saved Q entrywise, call `support` on the first
root child and `report` on the result. Compare S to
`reference_sequence_log_likelihood` on the full compressed alignment.

For OG0000042 use D = `$W/fixtures/floored-OG0000042-dna` or the
corresponding aa directory. Set TYPE and MODEL to dna and GTR+R4 or aa
and LG+R4. Set OUT separately per arm.

```sh
echo '{"duplication":1.8469665432908,"transfer":0,"loss":1.168193297651436}' > "$W/dtl.json"
AIOI_EXPERIMENTAL_FREERATE_SCALE=1 "$W/install/bin/aioi" infer \
  --species-tree "$D/species.nwk" --gene-tree "$D/start.nwk" \
  --mapping "$D/mapping.tsv" --alignment "$D/alignment.fa" --datatype "$TYPE" \
  --model "$MODEL" --reconciliation DTLX --parameter-mode ml --x-rate fixed:0 \
  --dtl-parameters "$W/dtl.json" --root-search fixed --root-support off \
  --traceback-mode off --topology-moves nni --nni-batching off --branch-optimization on \
  --sequence-seed off --threads 8 --seed 0 --max-evaluations 1000000000 --max-rounds 6 \
  --prefix "$OUT" --progress-log "$OUT.progress" --progress-interval 5
```

For the five-tip CLI test substitute `examples/{species.nwk,initial_gene.nwk,gene_to_species.tsv,family.dna.fasta}`
in the same order, use GTR+R4, 100 rounds and omit the progress options.

## Verification and limits

* The production digest was unchanged. The patch has five hunks in
  four files. Reverse and reapply with zero fuzz restored each source
  tree byte for byte. The installed version contract passed. On the
  example, model, score, search object, tree and trace matched production
  with the switch unset, 0 or yes, and with 1 under a 300 CPU-second
  limit, 2 GiB memory plan, disabled branches, GTR+G4 or fixed R4.
  Both one- and 100-round caps were checked. The fixed run omitted
  `--sequence-seed` and supplied rates .1,.3,.6,1 with weights 1,1,1,1.
* At limits 1,209, 1,210 and 3,154, the capped five-tip CLI outputs
  agreed on the same fields. With 3,155 available, baseline stopped
  at 3,154 since a branch trial reserves verification. The candidate
  used all 3,155 and retained its gain. All eight exits were 6.
  An early trial missed the final branch trace at precisely zero remaining
  budget. The explicit evaluation guard fixed this. A test assumption
  that a branch trial always consumes the last unit was corrected to
  check the exact per-arm counts.
* Development errors corrected before reruns included a missing BEAGLE
  license in the first scratch install, a private test accessor,
  selecting the root as an edge in the driver, an ML-only flag in a
  fixed control, a trace reader that expected the marker to be the last
  row and a wrong return type when moving the step into the
  refit callback. The final driver also ran under ASan and UBSan.
* The cold CLI rejected eight workers for evaluate (exit 3). Retaining
  a second full JSON exhausted scratch space after parsing. The repeat
  used one worker and discarded each full payload after checking scores.

| Configuration | Pass | Elapsed s |
|---|---:|---:|
| Unpatched Release, development targets off | 86/86 | 68.40 |
| Patched Release, development targets on | 91/91 | 165.89 |
| Patched, references and experimental switch on | 116/116 | 159.79 |
| Patched ASan and UBSan, focused | 4/4 | 220.59 |

The two Release builds each emitted 102 compiler warnings with the
same message counts. The direct version contract emitted CMP0054.
CTest logged CMP0054 in the version and MSC contracts. The macOS
reference run reported one platform skip inside the Linux GNU time
collector test. No CTest was omitted. The independent FreeRate check
ran 15 fixed, 9 invalid and 2 ML cases. No external IQ-TREE check.
All builds ran offline. For the sanitizer repeat use a separate
Release build with testing on, references and benchmark targets off,
the same pinned BEAGLE and
`-DAIOI_ENABLE_SANITIZERS=ON -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"`.
Build targets `aioi_{parameter_bounds,model_start,cpu_budget,sequence_branch}_tests`
with four jobs. Run CTest with
`-R '^(parameter_bounds|model_start|cpu_budget|sequence_branch)_correctness$'`,
`-j4 --output-on-failure`, and set both ASAN_OPTIONS and UBSAN_OPTIONS
to `halt_on_error=1`. Link the driver with that build and
`-fsanitize=address,undefined`. Both self-tests reported `violations=0`.

No integrated adoption decision, Linux job, standing five-method
comparison or implementation status edit was made. Replay the installed
candidate on Linux, compare completed searches with the same seeds and
limits, and check other families, starts and RF before integration.
