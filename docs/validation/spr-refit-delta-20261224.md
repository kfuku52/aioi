# Differential SPR rejection after a refit

24 December 2026 JST · supplied 12df4859, production a75a1723 · aioi 0.1.61-dev
· M4/M6 · AIOI_SPEC v0.3.0 §§8.2–8.5, 12–13, 15.3 · RQ-04, 05, 08–12, 16–18, 20

## Decision

**Keep experimental.** The real reduced ML refit recorded 312,143
rejections and reused none. Including recording, the two SPR passes
cost **13.94% and 21.89% more wall time**. A controlled change in R4 and D/L
on the saved full alignment reused only 104 of 317,736 (0.033%). Updating just
D/L on that alignment preserved 192,231 (60.50%). A new reconciliation bound
is sufficient to let some sequence work survive a refit, but the setup
and loose full-site bounds limit this version. Production is unchanged.

## What survives a refit

The [scratch patch](../../benchmarks/streamed_spr/spr_refit_delta.patch)
connects the two compact ranked passes of one search round. Both must pass
the [boundary and clade gates](clade-screen-production-20261223.md)
again. This experiment requires positive-length DNA R4, 8,192–10,000 tips, depth
≤128, ≤1,536 patterns and site mass ≤1,536. It applies the
[high-rate matrix and scale checks](high-rate-clade-20261224.md)
also at lower rates, disabling optional hint penalties. No CPU limit or
memory plan. LG, zero edges, other models and failed admission retain
ordinary scoring. There is no change to panel generation or the CLI.

* The owner requires the same round-local immutable rooted tree and
  immutable pattern table, NNI prefix and legal stream size. The tree
  fixes labels, children, node IDs and inherited lengths. Fitting changes
  the separate incumbent. Stored fitted trees can have distinct lengths
  and roots. The existing protection opens their SPR ordinals and the
  exploratory ordinals with NNI offset before considering any hit.
* At an actual native rejection retain the partial score plus residual
  site ceiling, native padding and the deducted path slack. Group by
  cut and target ID divided by 64. A bit identifies each covered target.
  Two maxima separate margins above one log unit from narrower margins.
  Retain the first generation's actual full and half matrices, fused
  full matrix per cut, frequencies and weights. Never reuse a likelihood,
  a rank decision or a reconciliation query. Replaying index space is
  bounded by 19,999 × 313 × 32 bytes for regions, plus about 32 MB of
  tables, cut rows and vectors, and a transient 43.5 MB projection slab.
* Rebuild conditioned summed R including ascertainment and copy terms.
  With upper U and prior P, the existing ranked floor requires
  U < R − 10⁻⁶ and uses min(S, min(I,J) − P − U) − 10⁻⁵ with rounded
  comparisons. I protects both original and current incumbents and
  J, S, R are the three filled heap minima. A hit requires a finite
  updated upper below the freshly adjusted floor by another 10⁻⁵.
  It bypasses midpoint blocks after measurement. Needed ancestors still
  propagate outside rows. Ambiguous or nonfinite bounds, missing bits
  and ties take the usual path. The panel fallback discards speculative
  state. The original cursor alone charges candidates, including drops.

## Bounding sequence change

Compare like-numbered classes. For each unaltered projected subtree v,
regenerate both scaled rows with the scorer's DNA preparation routine
and the two stored matrix tables, once at replay startup. For each site
take the log maximum new/old component ratio across all states and
classes, adding the binary exponent difference times log 2. Sum with
pattern weights to get C(v). Reject a nonfinite ratio or absolute log
change ≥100. Let M(F) be site mass times log maximum entry ratio for a
matrix or vector. These bounds apply to the actual nonnegative sum
of products, including mixture weights and root frequencies.

Start with C of both root children plus M(π) and M(weights). Opening an
edge v replaces C(v) by the sum of its children's C and M(full v).
Empty sums are zero. Accumulate the positive part of this difference
on both root paths. A shared edge can be charged twice, safely. For cut
u with parent p and sister s, open through the grandparent, then replace
C(p) by C(u), the children's sum at s and M(actual fused edge).
For target v open through its parent and replace C(v) by its children's
sum plus **twice** M(half v). Require disjoint postorder intervals of
p and v. This covers reversed edges in their stored orientation without
assuming exact detailed balance, exact matrix composition or unchanged
normalization. Adding this increase to the old group maximum bounds S.

Both generations require the native per-site scale test. Additionally
expand the suppressed path all the way to the fused sister's inputs.
Start its peak and path with the sister's K from the
[scale recurrence](clade-zero-20261224.md#sequence-arithmetic-before-any-rejection).
Propagate peak products and the maximum of either child's path times
the other peak. At the root include the projected cut peak. This P₂
covers every exposed product of off-path peaks for the two disjoint
edits. Require W > 2⁻¹⁹⁰ P₂ for every residual site bound W. One failure
disables the cut's differential certificates.

Under the native binary64, gradual-underflow, nearest-rounding and libm
assumptions this leaves midpoint mass above 10⁻⁸⁸ P₂. In particular the
reverse, split and stem factors retain at least exp(−0.5), 10⁻¹⁷/1.000001
and 10⁻¹²/1.000001, respectively. Exposed products have the same scaled
peak lower limits 10⁻⁶⁵ before projection and about 10⁻⁷⁷ after it.
An absolute subnormal error at the three-way join costs at most
10²⁰⁷ units of P₂ per unit error. Earlier two-input products cost less.
Row growth stays below 1.03. Even 10⁵ operations at 5 × 10⁻³²⁴ each
cost less than 10⁻¹¹⁰ P₂. For ratio denominators only, lift vanished or
tiny old entries to 10⁻¹¹⁰ times the row peak. Multilinearity bounds
the added mass by 1.03 × ((1 + 10⁻¹¹⁰)²⁰⁰⁰⁰ − 1) P₂ in real arithmetic,
below 3 × 10⁻¹⁰⁶ P₂. Neither scorer sees these lifted entries.
Pad each site log ratio by 10⁻¹⁰ and each matrix log ratio by 10⁻¹².
The extra 10⁻⁶ per site covers path sums and relative roundoff. At most
256 exposed edges, 1,536 additions per row of magnitude below 100 per
unit weight and binary64 epsilon give a summation allowance below
10⁻⁷ per unit weight. The original residual and block pads still apply.

## Audit

The [driver](../../benchmarks/streamed_spr/spr_refit_delta.cpp) keeps all
10,000 X1 B genes and mapping to 1,000 species. Use previous.state's
root, lengths, π, exact Q, rates and weights, D = 1.8469665432908,
L = 1.168193297651436, T = η = 0. The full-site initial joint was
−6648076.6960514681, within 3.73 × 10⁻⁹ of the supplied Linux
−6648076.696051472. Each window starts empty, seeds 8/4/4 heaps on
1,024 exact moves, then uses 320,000-row hierarchy panels and fixed
groups on shorter tails. Two sentinel rows test protection at relative
SPR ordinals 1,100 (exploration with 19,996 NNI offset) and 1,150
(fitted slot). Both receive real inherited scores. The CLI test below
instead uses the search's own exploration and actual fitted trees.

* **same** changes nothing. **dtl** changes D/L to the actual case C
  fitted values 1.8469456501221166 / 1.1681926644849057.
* **small** adds a controlled R4 change. Substitute the rounded round 6
  fast coordinate from the [Linux trace](matrix-linux-20261224.md#linux-optimizer-trace),
  5197.748006 at weight 0.0000882301, for 5197.900692518969 at
  0.0000882292805626613. **large** instead sets h = 100 at the saved
  weight, following the adverse fixed-length control. In both, scale
  the first three weights together to sum to 1 − w′ and the three
  slower rates together to restore unit mean. These are perturbations
  of the saved fit, with no claim of reconstructing round 6 or the
  unobserved second Linux parameter vector. All four classes remain.

Audit runs compare every move against unfiltered native midpoint scoring
and live summed R on a separate ordered cursor, with ordinary contender
rechecks. Require finite scores, strict loss to all three ranks and the
incumbent on drops, matching bits for survivors, and equal final ordered
rank and decision digests against all candidates. Check every differential
upper directly against the new midpoint. Gap is the smallest ceiling
minus actual midpoint among hits, in log units. Counts include overlapping
windows. Zero hits in the large case reflect failed ratio admission.

| Sites | Offset | Count per pass | Change | Recorded / replay drops | Reused | Min gap |
|---:|---:|---:|---|---:|---:|---:|
| 120 | 0 | 321024 | same | 317665 / 317665 | 314496 | 9.52298 |
| 120 | 0 | 321024 | small | 317665 / 317665 | 106762 | 20.11271 |
| 120 | 0 | 321024 | large | 317665 / 317667 | 0 | — |
| 120 | 199745000 | 20003 | dtl | 17015 / 17015 | 15127 | 0.39553 |
| 48 | 399500000 | 20003 | small | 11145 / 11145 | 10042 | 6.25302 |
| 120 | 0 | 641024 | small | 635472 / 635472 | 245834 | 8.97744 |
| 120 | 0 | 321024 | dtl | 317665 / 317665 | 314496 | 9.52298 |
| 120 | 0 | 1601024 | small | 1588945 / 1588945 | 702899 | 8.97744 |
| 1536 | 0 | 321024 | small | 317736 / 317736 | 104 | 1170.96920 |
| 1536 | 0 | 321024 | dtl | 317736 / 317736 | 192231 | 4.07841 |

**0 false skips in 8,317,420 drops** over 8,416,396 visits, including
1,901,991 verified differential hits. No digest or survivor mismatch.
The single-maximum pilot hit 65,820 on the first reduced small panel.
Separating deep losses improved that to 106,762. The split was developed
on this prefix. Full-site R4 change can accumulate a conservative
increase over all sites even if just a few blocks killed the original
proposal. Hits move exclusion earlier without reducing logical counts.

## Forced case C with actual ML changes

Use the [rank study's C start](clade-rank-reuse-20261224.md#experiment)
on resume-large-x1-b-dna with 64 columns, all labels, GTR+R4, DLX ML,
D/L = 1.84/1.1681 and T = η = 0. The scratch control preserves initial
lengths, retains initial sequence fitting, caps declared and visited SPR
positions at 321,024, and forces the stall path despite gains. Both arms
run the real shortlist, fit, up to eight branch sweeps and NNI plus SPR
rescoring, including three fitted SPR trees. Fixed root, eight workers,
seed zero, K = 8, one round, 20 million evaluations and a 240 s wall
ceiling. The ML CLI verifies the returned incumbent after forced replay.
This isolates matching windows. The continuous gain normally prevents
this exact replay.

The fast class changed from 8.7479676901101353 at 0.038818955459136106
to 27.827929921679086 at 0.012122538374014304. D/L changed to the values
above. Both passes cleared all 17 cut checks. The first recorded
312,143 rejections in 5,003 regions. Replay reused **0/312,143** and the
ordinary screen dropped 312,155. No updated S ceiling cleared its fresh floor. A separate audit with the existing control's unfiltered
cursor verified all 624,298 drops and 17,750 survivors, including seeds.

All runs agreed on 1,847,426 evaluations, 98,142 branch updates, zero
accepted moves, final S −309927.74584555125, R −24982.777682711923
and joint −334910.52352826321. Final reconciliation verification
difference was zero. Ordered pass/rank lines, Newick, search JSONL
and species quality bytes matched. SHA-256 prefixes respectively
`8b0efe9a475c`, `72c6fa70386c`, `8d81394ca49a` and `1e75b6f215d7`.
Model, score, search, budget, warnings and parameter diagnostics matched.

First SPR includes recording. Replay is SPR only. Fit is continuous
optimization between the passes. Launch includes final verification.
Wall times are ns, wait4 user plus system CPU is µs and RSS is bytes.
Execution order was 2B, 2A, 3A, 3B. An earlier one-maximum pilot
and the separate audit are excluded. For these two timed pairs the
SPR sums B/A were 1.13944 and 1.21890. No whole-CLI speed inference
follows from the small fraction spent on SPR.

| Run | First SPR | Fit | Replay SPR | Launch | CPU | RSS |
|---|---:|---:|---:|---:|---:|---:|
| 2B | 520751625 | 24180640041 | 589941375 | 42594554167 | 102809944 | 1196326912 |
| 2A | 424864291 | 23643284458 | 549908459 | 42683563834 | 100451471 | 1118339072 |
| 3A | 422941250 | 24679785375 | 578813500 | 42140940083 | 99642887 | 1132085248 |
| 3B | 581938416 | 25826431500 | 639100584 | 46393813750 | 107735491 | 1200177152 |

## Timing against the supplied core

A uses the supplied Release sources built locally. B uses the patched build. Serial
fresh processes, eight requested workers, same ordered legal windows
and full selected site sets. The end of full-site small AB3 overlapped a
scratch file comparison. It is shown for transparency and excluded from
the medians. AB4 repeats that pair. The remaining pairs ran separately
from builds, test suites and audits from this task. Each time covers workspace creation, clade construction, panel generation,
filtering and canonical readout with live R and rank updates. Parsing,
incumbent evaluation, seek and workspace teardown are outside. B setup
is the part of replay spent attaching and computing the difference
tables. It is paid once, even with five panels. Wall times are steady
clock ns and CPU is summed process µs over both passes. Pair letters
give actual execution order. AB0 is the excluded warm-up. Single pairs
are descriptive. Matching initial scores and ordered rank and trace
digests were required on both passes.

| Sites | Count | Mode | Pair | A scan / replay | B scan / replay | B setup | CPU A / B |
|---:|---:|---|---|---:|---:|---:|---:|
| 120 | 321024 | small | AB0 | 407074417 / 357907417 | 399254917 / 578063834 | 226825083 | 2452380 / 2490920 |
| 120 | 321024 | small | BA1 | 389309542 / 345158833 | 394010958 / 582748584 | 226214084 | 2314518 / 2557674 |
| 120 | 321024 | small | AB2 | 399811000 / 379256916 | 439508041 / 636903125 | 233649583 | 2424271 / 2440247 |
| 120 | 321024 | small | BA3 | 525621917 / 454263667 | 444193583 / 613177125 | 240896292 | 2757307 / 2651405 |
| 120 | 321024 | same | AB1 | 516735750 / 518866250 | 605144333 / 759501791 | 252836125 | 2633598 / 2654293 |
| 120 | 321024 | large | AB1 | 599697917 / 488818500 | 533631166 / 602299417 | 30050333 | 2699333 / 2792858 |
| 120 | 321024 | dtl | AB1 | 585836542 / 679061042 | 903153791 / 660504292 | 267216750 | 2833228 / 2535498 |
| 120 | 1601024 | small | BA1 | 1409929333 / 1656520500 | 1815233375 / 2271009000 | 319510125 | 8774989 / 8197423 |
| 120 | 1601024 | small | AB2 | 1493033125 / 1557594583 | 1575614459 / 1464937834 | 264212584 | 8260837 / 7915924 |
| 120 | 1601024 | small | BA3 | 2193710542 / 1266105750 | 1277446083 / 1389896083 | 239818208 | 8393471 / 8056136 |
| 1536 | 321024 | small | AB1 | 5459600042 / 4228052000 | 4533516959 / 6942391834 | 2787745208 | 31510396 / 33406456 |
| 1536 | 321024 | dtl | BA1 | 5181595292 / 3971160166 | 4270267416 / 5636866709 | 2884221583 | 29741094 / 27775056 |
| 1536 | 321024 | small | BA2 | 4225226750 / 4455838542 | 5501671709 / 7916294709 | 3016611375 | 30021010 / 34166227 |
| 1536 | 321024 | small | AB3 | 4278868291 / 4994312459 | 4850347875 / 8374649792 | 3024543042 | 29844602 / 34066450 |
| 1536 | 321024 | small | AB4 | 4591550375 / 3704215292 | 5251867834 / 7726115542 | 3081354292 | 29825971 / 34114008 |

Peak driver RSS across these runs was 3478863872 / 3648733184 bytes for A / B.

For 120 sites and a small R4 change, the median paired change in
combined scan time was +32.99% on one panel. On five panels
702,899/1,588,945 records were reusable. Wall time changed by −0.33%
at the median across three pairs ranging from −22.91% to +33.26%.
Process CPU changed by −4.18% at the median. The first panel pays the
entire O(nodes × sites) setup. Longer windows spread that work across
more cuts. Measuring the residual and building both R envelopes remain
necessary. The observed wall variation precludes a speedup claim.

At 1,536 sites and a small change, the three retained pairs took
18.46%, 54.57% and 56.44% more combined wall time. Median CPU rose
13.81%. Replay setup alone took a median 3.017 s. With just D/L changed
the one full-site pair took 8.24% more wall time and 6.61% less CPU.
Even many hits can leave little benefit when the native scorer already
drops targets early. Recording also costs work in rounds without replay.

## Reproduction

Shared macOS 27.0.1 arm64, AppleClang 21.0.0, C++20 Release
`-O3 -DNDEBUG`, CMake 3.31.8, CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`, Python 3.12.16 for
development. No affinity. The sandbox denied the CPU brand query.
The [130-file digest](matrix-checks-20261224.md#build-and-verification)
matched production exactly. After applying the patch it was
`73e55b8aad60b320fc3237af6d5d6fa74257f27bf7338c5552806caea39bd709`.
Use CMAKE, CTEST, BEAGLE and PY for the supplied tools and sources.
Use the supplied development PYTHONPATH. F contains the input archive
and Linux receipt, G contains previous.state and comparison.json.
The receipt matched [the repository copy](clade-linux-20261224.json).
The ordinary Linux trace 137076894.1 has the same joint as line 1 of the
saved state and 399,526,802 legal moves. Its diagnostic stop supplies no
completed replay or local timing baseline.

```sh
set -e
export P="$PWD" W="$(mktemp -d)" F G
export TMPDIR="$W" PYTHONDONTWRITEBYTECODE=1 CLANG_MODULE_CACHE_PATH="$W/modules"
X="$P/benchmarks/streamed_spr"
cp -R . "$W/src"
cd "$W"
"$PY" - <<'PY'
from pathlib import Path
import hashlib, os, tarfile
f,g = [Path(os.environ[k]) for k in ('F','G')]
for p,h in [(f/'inputs.tar.gz','32ae06642f4f0d8297f5caaf77430eb75a4cc8230eff56696a295061f107a0b8'),
            (g/'previous.state','edd4b2fe0ad1aadeff56171f62c9f5385e7e1b7fdcbdbdc67972ce78e634f56b'),
            (g/'comparison.json','6b730589b997c63f896a86a15d694ffacd77d5c353cce78ed6525248dd073910')]:
    assert hashlib.sha256(p.read_bytes()).hexdigest()==h
with tarfile.open(f/'inputs.tar.gz') as a:
    assert all(m.isfile() or m.isdir() for m in a)
    a.extractall('inputs',filter='data')
PY
"$CMAKE" -S src -B release -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
"$CMAKE" --build release --parallel 4
cp release/libaioi_core.a before.a
cp release/aioi before
(cd src && patch -p1 -F0 < "$X/spr_refit_delta.patch")
"$CMAKE" -S src -B release -DAIOI_BUILD_BENCHMARKS=ON
"$CMAKE" --build release --parallel 4
"$CTEST" --test-dir release --parallel 3 --output-on-failure
"$CMAKE" -S src -B release -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
"$CMAKE" --build release --parallel 4
"$CTEST" --test-dir release --parallel 3 --output-on-failure
driver() {
  c++ -std=c++20 -O3 -DNDEBUG -I"$1/include" -I"$1/src/search" -I"$1/src/sequence" \
    "$X/spr_refit_delta.cpp" "$2" -Lrelease/lib -lhmsbeagle -Wl,-rpath,"$W/release/lib" \
    -pthread -o "$3" ${4:-}
}
driver "$P" before.a deltaA -DBASELINE
driver src release/libaioi_core.a deltaB
./deltaB --self-test
./deltaB inputs/large-x1-b-dna "$G/previous.state" 120 321024 small audit 0
```

Substitute sites, count, mode and optional offset from the tables.
Use `time` in place of `audit` for both binaries. Every invocation starts
a new pair of scans. For the actual ML experiment use the
[case C recipe](clade-rank-reuse-20261224.md#reproduction) with the
supplied original A and this patched B. Apply only
[the common stall control](../../benchmarks/streamed_spr/clade_rank_control.patch)
afterward to both in scratch. Omit the old rank reuse patch and header.
For B print `refit_delta.records`, `regions`, `hits`, `guarded` and
`seq.current_substitution()`'s last rate and weight just before
`restore_ranked(fitted_spr)`. For the unfiltered audit additionally define
`AIOI_RANK_CHECK_DROPS` and set `AIOI_RANK_AUDIT` to a fresh scratch file.
To reuse the built cores, place control-patched nni.cpp and
clade_hierarchy.hpp under each arm's scratch src/search. Link as follows
with S and LIB the driver's first two arguments. Only the audit adds
the extra definition.

```sh
c++ -std=c++20 -O3 -DNDEBUG -DAIOI_ORDERED_APPLE_TRANSITION=1 \
  -DAIOI_ENABLE_COMPACT_TIPS=1 -DAIOI_NATIVE_AVX20_ENABLED=0 \
  -I"$S/include" -I"$S/src/search" "$ARM/src/search/nni.cpp" \
  release/CMakeFiles/aioi.dir/src/cli/main.cpp.o "$LIB" -Lrelease/lib \
  -lhmsbeagle -Wl,-rpath,"$W/release/lib" -o "$ARM/aioi"
```

## Verification and limits

* Release CTest passed **91/91 native** (75.29 s) and **116/116 with
  references** (140.64 s). One Python subtest for the Linux GNU time
  collector self-skipped on macOS. Checks include 1,812,566 sequence
  comparisons and 10,000 apply/rollback sequences. All 21 preserved
  bundle entries verified. Release installation and installed
  version_contract passed using AIOI_EXPECTED_VERSION=0.1.61-dev.
  Original and sanitizer builds each produced 102 existing warnings.
  The changed units rebuilt with 14 matching diagnostics. CMake also
  reported CMP0054 developer warnings in msc_unknown_contract and
  version_contract.
* The new self-test passed in Release and with sanitizers, 6,007
  positions, 5,993 differential hits and zero violations each. It
  exercises changed transitions, an independent source and pattern
  owner, changed prefix and legal count, CPU budget, invalid weight,
  NaN, rank tie, relaxed cutoff and protected slots. The existing
  high_rate and clade_hierarchy self-tests passed on B. The latter
  checked 11,722 positions including overlap with zero violations.
* ASan/UBSan passed **3/3** (300.35 s). The sanitized driver also
  passed `48 20003 small audit` from zero, 18,417 hits and no
  diagnostic. For reproduction use the same native configuration in
  a separate build with `-DAIOI_ENABLE_SANITIZERS=ON` and
  `-DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"`. Build
  `aioi_spr_boundary_tests aioi_sequence_candidate_tests aioi_parallel_spr_reconciliation_tests`
  and run CTest with
  `-R '^(spr_boundary|sequence_candidate_correctness|parallel_spr_reconciliation)$'`.
  Link the driver to this build with `-O1 -fsanitize=address,undefined -fno-omit-frame-pointer`
  in place of `-O3`. Set both ASAN_OPTIONS and UBSAN_OPTIONS to
  `halt_on_error=1`. Correctness runs overlapped.
* Fixed LG+R4 fallback used the Linux receipt's resume-large-x1-a-aa
  plan, first 128/768 sites, D/T/L = 2.20077/0/1.564, 341,021 evaluations
  and 240 s. One initial command included ML-only sequence-seed and
  exited 3. Removing it reached the intended budget exit 6, which the
  first wrapper treated as a failure. The corrected pair both exited 6
  at 341,021 with joint −714297.4456031282 and byte-identical tree,
  trace and quality files. Launch-to-wait times 14.496349708 /
  16.350619792 s overlapped other checks. This tests exclusion, with
  no claim of LG speed. Both LG and DNA CLI cases emitted 1,005 matching
  warnings each, including 1,000 complete-detection notices.

The experiment excludes different inherited trees, changed root or
pattern owners and nonzero transfer or η. It cannot establish full
neighborhood cost, ordinary replay frequency, ML convergence, Linux
behavior or performance under a binding deadline. ThreadSanitizer was outside this trial. Production, the integrated status record, Linux work and the
standing five-method benchmark remain with the parent.
