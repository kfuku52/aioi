# Unrestricted SPR screening with a clade reconciliation bound

December 24, 2026 JST · supplied main `0dacff59` · aioi 0.1.61-dev · local production candidate

On 10,000-tip X1 starts, the median paired wall saving over the first
174,000 unrestricted SPR placements was **47.6% for DNA** and **58.0%
for protein**. With the previously fitted DNA tree it was **58.8%**.
These are eight-worker, fixed-branch searches with 120 or 144 sites.
Across all 45 search pairs the objectives and tree fingerprints matched.
Rooted and unrooted RF were both zero. The fitted protein tree had four
zero edges and stayed on the existing scorer.
Longer DNA scans used more memory. Branch-optimized ranked timings
varied too much to establish a gain.

## What changed

This implements part of M4/M6, RQ-04, 05, 08–12, 16–18 and 20 under
AIOI_SPEC v0.3.0 §§3.2–3.5, 4.2, 8.2–8.5, 12–13 and 15.3.
The [sparse DL proof](clade_rec-20261223.md) and
[combined experiment](clade_search-20261223.md) supply the recurrence,
error budget and screening design. The installed target uses the
[production bound](../../include/aioi/detail/clade_rec_bound.hpp),
[panel logic](../../src/search/spr_clade.hpp) and existing
[native sequence filter](../../src/sequence/spr_likelihood.cpp).
The [old include](../../benchmarks/streamed_spr/clade_rec.hpp) forwards to the
new header. No production include reaches into benchmarks.

The [prototype patch](../../benchmarks/streamed_spr/clade_search.patch)
is a historical pre-adoption artifact for the **original** snapshot and
its original standalone header. Only one blank context line lost its space
marker. A byte comparison confirmed that single deletion. In the untouched
source copy, `git apply --check --whitespace=error-all` accepted the normalized
patch. Its diagnostic switches, quota overrides and audit storage are absent
from production. There is no CLI, model, public signature or version change.

### When search can skip a placement

* Start with [existing boundary admission](parallel-boundary-spr-20261223.md).
  Require an immutable unrestricted binary scan, complete unblocked FreeRate
  R4 patterns, DNA or LG (at least 128 protein patterns), exactly eight
  requested SPR workers, default root and inside caches and no explicit
  memory plan or CPU budget. A wall deadline is allowed. Local, filtered,
  learning, MAD, local MSC and root-η profiling passes stay outside this path.
  Restrict screening to **8,192–10,000 tips** and at least **150,000**
  placements funded at scan entry. The old four-plus-four scorer remains
  available for shorter eligible scans and zero-edge trees.
* Check the active optimized, inside-reusing triangular undated backend
  (511–2,047 species nodes) for D, L > 0, T = η = 0, complete detection,
  unit exposures, uniform origin including the stem and at-least-one
  conditioning. Every scan, including fitted replay, rebuilds its bound
  using that generation's certificate, extinction iterate and normalization.
* Require nearest rounding with gradual underflow, positive non-root
  lengths ≤ 10 (missing means 0.1), slowest half-edge distance ≥ 10⁻¹⁰,
  probabilities in [10⁻⁵, 1] for weights and frequencies, rates in
  [10⁻⁴, 100] and absolute generator entries in [10⁻⁸, 100]. These
  conservative numerical limits narrow the tested domain. An unsafe
  sparse setup or an observed nonfinite midpoint in the preceding scan
  leaves screening off. A nonfinite filtered survivor discards the
  speculative panel and resumes ordinary scoring at the current proposal.
* The owner builds at most 320,000 endpoints at a time. Reverse grouping
  accepts complete ordered eligible target intervals under one cut, up to
  64 edges including the stem. Partial groups may yield smaller groups.
  The nonnegative join propagates componentwise maxima over alternative
  grafts of **summed** inside rows. The absolute log upper bound U already
  includes the copy factor and ascertainment correction. An uncertain
  group has no floor. Survivors use the real model and normal rechecks.

Let I be the lower of the original recheck reference and current best,
and P the parameter prior. Joint-only filtering uses I − P − U − 10⁻⁵.
Compact ranking seeds up to 1,024 exact placements per panel until the
actual three heaps fill. With finite weakest entries J, S, R, require
U < R − 10⁻⁶ and use

```text
floor = min(S, min(I, J) − P − U) − 10⁻⁵
```

The rounded ceiling must still miss the joint recheck band, and a ranked
floor must miss the sequence band. Nonfinite thresholds leave the floor
open. All rankings can only improve during a generation. Fitted and
exploratory ordinals stay open, with the NNI offset applied only to
exploration. This preserves eligibility for ties, the improving-move
list and ordinary acceptance. No bound becomes a candidate score.

The canonical cursor alone accounts for proposals. It validates endpoints,
charges drops in runs of at most 1,024 and stops before stored trees.
Lookahead polls the deadline and cannot spend the evaluation allowance.
Allocation or worker resource failure during panel preparation discards
lookahead and rebuilds the ordinary workspace. The boundary clones are
available but launch no scoring threads on a screened panel. Physical
work, memory and progress reached under a binding deadline can change.

## Real search comparison

The two Release cores came from the supplied copy before and after the
edits. There is no Git history here. The baseline production digest matches
the [previous delivery record](main-delivery-061-20261223.json).
The [machine-readable record](clade-screen-production-20261223.json) gives
source, executable and input SHA-256 values, warm-ups, repeats, scientific
digests and the verification receipt. For production sources use the
[sorted relative path recipe](ordinary-root-dispatch-20261223.md#build-and-provenance)
with the supplied CMake file, excluding scratch targets. Both cores used
`-std=c++20` and the same ordered Apple transition setting for `nni.cpp`.
The scratch driver self-tests passed on both revisions.

| Artifact | SHA-256 |
|---|---|
| Production sources at 0dacff59 | `3b5a9438416c5a1da75782c7d6da39b2720004dd6ba92b739b1630eb6594ee0e` |
| Candidate production sources | `d59d23570f8e643441bb9922ff0173e4ec8c637ede3229a98db713f719b2461f` |
| Installed candidate used for all five-method aioi fits | `da9939a7ce547b01fbfa5fc8e5151c1bec7afc2e6faf2d0e1348f7703aca3eee` |

The [boundary driver](../../benchmarks/streamed_spr/boundary_profile.cpp)
calls `search_nni` → `search_joint` with fixed root, fixed branches, one
round, a 180 s wall ceiling and 1 + 19,996 + COUNT evaluations. It includes
the incumbent, NNI preamble, SPR, setup, rechecks, commit and teardown.
Input parsing, construction of the initial likelihood objects, digest and
tree output are outside the clock. Each fresh process uses eight workers
on the same shared Apple M2 Max without affinity. No other build, test or
benchmark was launched by this task during paired timings.

The X1 B DNA and X1 A protein starts have 10,000 tips and 1,000 species.
The first 120 DNA and 144 AA columns each gave distinct patterns.
Native starting GTR+R4 uses D = 1.84687, L = 1.1681. LG+R4 uses
D = 2.20077, L = 1.564. T = η = 0, detection is one, origin is uniform
and ascertainment is at least one. The fitted cases replace only the
tree with its supplied previously fitted counterpart. Fitted AA has four
zero edges. The other inputs have none.

One candidate-first warm-up pair per case was excluded. Measured order
alternated baseline-first and candidate-first starting baseline-first.
The table gives baseline / candidate seconds, largest measured process
peak RSS in MiB and median paired wall savings, 100 × (1 − candidate/base).
The fixed-parameter timings used profiling off. Drop counts come from
separate profiled repetitions.

| Case | Pairs | Candidate drops / SPR | Median wall s | Paired saving | Median CPU s | Max RSS MiB |
|---|---:|---:|---:|---:|---:|---:|
| DNA | 3 | 169,397 / 174,000 | 1.987 / 1.191 | 47.6% | 5.776 / 1.590 | 947.2 / 941.1 |
| AA | 3 | 169,190 / 174,000 | 9.321 / 3.855 | 58.0% | 21.112 / 9.378 | 2920.6 / 2917.3 |
| Fitted DNA | 2 | 169,436 / 174,000 | 1.929 / 0.794 | 58.8% | 5.337 / 1.504 | 950.3 / 942.2 |
| Fitted AA | 2 | 0 / 174,000 | 9.730 / 7.771 | 20.1% | 21.260 / 21.774 | 2923.7 / 2925.1 |
| Long DNA | 2 | 469,527 / 482,301 | 4.342 / 1.416 | 67.4% | 13.908 / 3.074 | 988.3 / 1629.5 |
| Short DNA | 2 | 0 / 149,999 | 1.892 / 2.141 | -19.1% | 4.784 / 4.758 | 924.4 / 921.2 |

The main series ran on December 24 from 00:01:58 to 00:06:14 JST.
All ten measured pairs in the four active cases took less wall and CPU
time. The longer DNA case spans two panels and uses about **641 MiB
more** peak RSS at the measured maxima. It begins at the same ordinal
as the shorter DNA cases. The 150,000 admission threshold is conservative.
These runs do not locate the crossover point.

The controls took the old path in both builds. The short DNA pairs
took 1.675 / 2.869 and 2.108 / 1.413 seconds. To investigate that
spread, the controls ran again with fresh warm-ups between 00:06:22
and 00:08:30, alternating order as before. In six more short pairs the
paired median was 3.4% slower (1.0% more CPU), with three wins per arm.
In two more fitted AA pairs it was 6.1% slower (3.8% more CPU), with
one win per arm. Fallback owner join counts and profile drop counts
matched. Owner counts exclude worker clones. The shared-host variation
precludes attributing the control differences to screening.

The two revisions shared these scores. R includes the correction.

| Case | Evaluations | Sequence | R | Correction | Objective |
|---|---:|---:|---:|---:|---:|
| DNA | 193,997 | -602585.806994522 | -25009.226327624 | 0.465762102 | -627595.033322145697 |
| AA | 193,997 | -786104.913046931 | -25063.215242325 | 0.574809366 | -811168.128289256711 |
| Fitted DNA | 193,997 | -579152.258439667 | -24982.777682325 | 0.465762102 | -604135.036121992278 |
| Fitted AA | 193,997 | -757472.177260298 | -25033.988932058 | 0.574809366 | -782506.166192356031 |
| Long DNA | 502,298 | -602585.806994522 | -25009.226327624 | 0.465762102 | -627595.033322145697 |
| Short DNA | 169,996 | -602585.806994522 | -25009.226327624 | 0.465762102 | -627595.033322145697 |

In each fixed-parameter pair the ordinary SHA-256 serialization matched
including the ordered tree and binary64 lengths, score components,
complete trace, logical counts, rounds and stopping reason. Every such
run accepted one NNI, charged exactly the requested prefix, attempted one
further proposal and stopped at `max-evaluations` with zero completed
neighborhoods. Both builds used eight workers.

For an independent topology check, parse the emitted canonical Newicks
using the repository's `trees.py`. For each tree verify the unique sorted
leaf labels, binary shape and exactly n − 2 internal non-root clades.
Represent clades by leaf bit sets. For unrooted splits discard terminal
edges and store the smaller integer of each complementary pair, giving
n − 3 splits. The symmetric differences were **0 rooted and 0 unrooted**
for all 43 pairs in the main, repeat and profile series (including
warm-ups and the generated ranked control). Four-leaf alternatives
returned 4 / 2 for a changed split and 2 / 0 for a reroot.

## Additional validation

### Real compact ranking

A scratch driver used ordinary `search_nni` with branch optimization,
fixed root, one round, eight workers, K = 8, the normal 32/8/8 heaps,
profiling enabled and a 500,000,000 evaluation allowance. This funds
the full neighborhood and enables the normal compact ranking path.
To compare the same prefix without a production switch, the supplied
wall clock returns zero until `spr_candidates` exceeds 321,024 and then
3,601 against a 3,600 s limit. An independent monotonic clock times the
search. Both revisions stop at `max-wall-seconds` on proposal 321,025.
This exercises the seed and one full panel. It does not reach the final
restoration of a complete large ranked neighborhood.

The positive control uses 8,192 balanced gene tips, 512 balanced species
and 16 adjacent genes per species. Edge lengths are 0.018 and 1,
respectively. Generate 160 DNA sites from all A at the root with
`std::mt19937(197)`. Descend left subtree first. On every edge change one
site per consecutive 32-site block using `rng()%32` for the offset and
`1u<<(rng()%4)` until the base differs. All 160 patterns are distinct.
Use the same DNA substitution and DL rates as above. Both builds returned
−464569.66280364257, 32,693 branch updates, 840,201 evaluations and one
acceptance. The candidate dropped 313,394 of 321,024 placements. The
baseline dropped none.

| Series | Measured wall s, baseline / candidate | Median CPU s | Max RSS MiB |
|---|---|---:|---:|
| Initial | 7.774 / 12.377, 11.280 / 17.356, 11.888 / 12.996 | 15.558 / 13.248 | 1413.1 / 729.7 |
| Repeat | 12.655 / 9.205, 5.729 / 5.441 | 14.194 / 10.242 | 1415.7 / 724.9 |

The first three pairs were slower by a paired median of 53.9%.
The repeat added branch phase readout and was faster by 16.1%.
Branch optimization alone took 10.828 / 8.551 and 4.616 / 4.828 s
in those two pairs. The remaining times were 1.827 / 0.655 and
1.113 / 0.613 s. Each series excluded one warm-up. Timing variance in
the dominant branch phase limits what can be inferred from these totals.

The branch-optimizing driver also ran on the real DNA and AA starts
and their respective models as a separate correctness check. Each ran
once per build without warm-up. DNA ran baseline first, AA candidate
first. The resulting trees had 816 and 605 zero edges. Both arms recorded
zero drops. Both fingerprints matched across builds, as did the scores,
ordered trees, branch updates and stop conditions. Rooted and unrooted
RF were both zero for both pairs, bringing the total to **45 matched
pairs**. These two extra pairs provide no speed estimate.

| Real start | Evaluations | Branch updates | Objective | Wall s, baseline / candidate |
|---|---:|---:|---:|---:|
| DNA | 800,482 | 39,328 | −594735.13144104113 | 7.115 / 7.146 |
| AA | 803,859 | 39,413 | −773969.5585561936 | 35.017 / 29.132 |

A scratch-only allocation check linked the candidate to a driver that
threw `std::bad_alloc` once for the 320,000-endpoint reservation on
proposal 1,025. The ordinary scorer resumed after the seed. There were
no drops. The digest, topology and logical counts matched the original
generated ranked control. The installed binary contains no fault injector.

### Independent placement checks

A scratch replay on the final core read each panel through the production
helper and filter. A separate materializing cursor checked every endpoint
in order, scored every move with the unfiltered native midpoint scorer
and evaluated ordinary conditioned R. It required finite S, R, correction
and joint, identical survivor bits, and for every rejection a finite floor,
S strictly below it and S + R strictly below the incumbent minus 10⁻⁶.
The prior is zero here. The table gives the smallest positive gap on
rejected moves. Counts include overlap between the two DNA windows.

| Case | Scored | Finite floors | Dropped | Exact survivors | Min floor − S | Min I − (S + R) |
|---|---:|---:|---:|---:|---:|---:|
| DNA | 174,000 | 169,397 | 169,397 | 4,603 | 12.20511 | 12.20512 |
| AA | 174,000 | 169,190 | 169,190 | 4,810 | 20.25184 | 20.25185 |
| Fitted DNA | 174,000 | 169,436 | 169,436 | 4,564 | 9.83298 | 9.83299 |
| Long DNA | 482,301 | 469,528 | 469,527 | 12,774 | 11.35662 | 11.35663 |

All 1,004,301 rows passed, including 977,550 drops and 26,751 survivors.
The gaps are rounded down. The standalone reconciliation self-test via
the forwarding header checked 11,959 finite grouped positions without
a violation. It includes deep copy, loss, repeated-species and dense-solve
comparisons described in the original numerical note.

Standalone checks also compared the unmodified probe's complete groups
against exact reconciliation in the first 482,301 DNA, 174,000 AA and
174,000 fitted DNA positions. All 808,081 grouped positions had finite
bounds and none violated the bound. The standalone grouping differs
from the reverse walk over production panels.

A second scratch replay scored the same windows with compact ranking
from positive starts. It used 1,024 exact seed moves, then at most 320,000
per panel. The exploratory mask used quarter points of 19,996 + COUNT,
including the NNI offset. Three stored-tree substitutions set the pruned
branch to 0.030, 0.003 and 0.030 at zero-based SPR ordinals 1,027, 12,001
and COUNT − 1. All six protected SPR positions per case survived. Both
rechecks in the joint band used ordinary sequence scoring. The reference
sorted all SPR positions stably by joint, then sequence, then R. The
filtered heaps matched all 32/8/8 ordered ordinals in every case. The
ranked replay rejected 971,591 placements. Every rejected move had
finite scores and missed the incumbent and all three frozen cutoffs by
more than 10⁻⁶. The table gives minimum component gaps to six decimals.
This checks component order separately from the timed search and uses
the supplied branch lengths before initial optimization.

| Case | Checked | Ranked drops | Min J gap | Min S gap | Min R gap |
|---|---:|---:|---:|---:|---:|
| DNA | 174,000 | 168,127 | 10.750502 | 26.222713 | 3.848029 |
| AA | 174,000 | 167,765 | 15.367221 | 100.463673 | 6.401824 |
| Fitted DNA | 174,000 | 167,853 | 5.626435 | 19.018163 | 3.122208 |
| Long DNA | 482,301 | 467,846 | 6.205973 | 15.338712 | 0.001135 |

The [expanded boundary test](../../tests/unit/spr_boundary_tests.cpp)
uses a generated 8,192-tip case with an improving SPR. It requires both
drops and survivors at 150,000 moves, full result identity against an
independent seven-worker unfiltered search, and the four-way boundary
fallback at 149,999 and on a zero edge. It checks the timing counters and
stops before charging the first panel and after a dropped run. The
4,096-tip component replay independently checks 18,323 positions in each
of three D/L generations (original, 0.37/0.53, original), including a
nonzero prior, fitted tree substitutions, exploration, midpoint identity
and the three stable heaps. Additional controls cover interval gaps,
mask offsets, cutoff ties, nonfinite scores, underflow extremes and
unsupported model contexts.

## Build, verification and reproduction

Shared macOS 27.0.1 arm64, AppleClang 21.0.0.21000334, CMake 3.31.8,
C++20, Release `-O3 -DNDEBUG`, Python 3.12.16 for development checks and
BEAGLE CPU 4.1.0 from `615c85312953c7febffc0d79b213d060e5302412`.
The installed executable reports `0.1.61-dev commit=unversioned`.
The installed version contract and all 21 preserved specification hashes
passed. The Release build with benchmarks and references passed **116/116**
CTests in 85.66 s (91 native, 25 references). An independent Release build with
references off and benchmarks on passed 91/91 in 53.11 s. The direct
version check emitted the existing CMake CMP0054 developer warning.

A separate reference-disabled Release build with `-O1 -DNDEBUG` and
`AIOI_ENABLE_SANITIZERS=ON` passed `spr_boundary` and
`parallel_spr_reconciliation` under ASan and UBSan in 74.32 s.
The instrumented reconciliation self-test passed, as did the 10,000-tip
DNA window at offset 19,900, count 1,024 (992 grouped, no violations).
The reference-enabled and sanitizer suites overlapped. Their elapsed
times are check durations only. Both the baseline core build and the
separate native Release build emitted 102 compiler warnings. The
Linux-only GNU time check does not run on macOS.

Use private scratch S with the stated toolchain on PATH. BEAGLE points
to the pinned source and PY to the specified Python. The two local
development dependency directories are on PYTHONPATH. P is the supplied
project copy.

```sh
export PYTHONDONTWRITEBYTECODE=1
cmake -S "$P" -B "$S/release" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DPython3_EXECUTABLE="$PY" \
  -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build "$S/release" -j4
cmake --install "$S/release"
ctest --test-dir "$S/release" -j4 --output-on-failure
(cd "$S" && cmake -DAIOI_EXECUTABLE="$S/install/bin/aioi" \
  -DAIOI_EXPECTED_VERSION=0.1.61-dev -P "$P/tests/integration/version_contract.cmake")
cmake -S "$P" -B "$S/sanitize" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" -DAIOI_ENABLE_SANITIZERS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$S/sanitize" --target aioi_spr_boundary_tests \
  aioi_parallel_spr_reconciliation_tests -j4
UBSAN_OPTIONS=halt_on_error=1 ctest --test-dir "$S/sanitize" --output-on-failure \
  -R '^(spr_boundary|parallel_spr_reconciliation)$'
```

Build the clean core in another scratch directory with the same toolchain,
`BUILD_TESTING=OFF`, and no changes to its production sources. For each
revision copy the driver to scratch, insert the following single line
immediately before `if(profile) std::cout<<timing.json();`, and link it
against that revision's core. This outputs the topology after measurement
for independent RF checks. The same recipe works without that line for
the built-in result fingerprint.

```cpp
    std::cout<<"tree="<<canonical_newick(r.tree,false)<<std::endl;
```

```sh
c++ -std=gnu++20 -O3 -DNDEBUG -I"$SRC/include" -Wl,-rpath,"$B/lib" \
  "$S/tree_probe.cpp" -o "$B/tree_probe" "$B/libaioi_core.a" "$B/lib/libhmsbeagle.1.dylib"
"$B/tree_probe" --self-test
D="$FIX/large-x1-b-dna"
A="$FIX/large-x1-a-aa"
"$B/tree_probe" "$D" dna 174000 8 120 180
"$B/tree_probe" "$A" aa 174000 8 144 180
"$B/tree_probe" "$D" dna 174000 8 120 180 "$REVISIT/resume-large-x1-b-dna/start.nwk"
"$B/tree_probe" "$A" aa 174000 8 144 180 "$REVISIT/resume-large-x1-a-aa/start.nwk"
"$B/tree_probe" "$D" dna 482301 8 120 180
"$B/tree_probe" "$D" dna 149999 8 120 180
```

Alternate arms **within** each condition. Cycle through these six cases
and then the ranked control in each round, omitting finished cases.
For separate counter checks append `--profile` to each real-input invocation.
Compile `benchmarks/streamed_spr/clade_rec.cpp` the same way against the
candidate and run `--self-test`. For the instrumented variant use
`-std=c++20 -O1 -DNDEBUG -fsanitize=address,undefined -fno-omit-frame-pointer`
and the sanitizer build's libraries with `UBSAN_OPTIONS=halt_on_error=1`.
The standalone windows use `rec_check DIR dna|aa OFFSET COUNT`, with
the fitted DNA directory supplying its own tree, mapping and species
files. Scratch drivers and audit binaries were never installed.

## Standing five-method comparison

On December 24, 2026, 00:10:34–00:13:54 JST, the installed candidate and
GeneRax 2.1.3 completed **560/560 fresh fits** in 199.37 s. Missing,
unavailable, failed, partial, timed out, late, output error, cache error,
resource fallback, imported and reused rows were each 0/560. All 112
pairs of dataset and repetition were complete across all five methods.
The normalized unrooted RF means matched the [December 23 delivery](../five_method_comparison.md)
to four decimals.

| Method | Success | Mean RF | Mean wall s | Mean peak RSS MiB | Max peak RSS MiB | Counted evaluations |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 112/112 | 0.1300 | 0.2321 | 11.2839 | 12.20 | unavailable |
| GeneRax DTL | 112/112 | 0.0981 | 0.2307 | 11.3337 | 12.34 | unavailable |
| aioi DL | 112/112 | 0.1336 | 0.2767 | 7.5829 | 12.14 | 19,450–208,389 |
| aioi DTL | 112/112 | 0.1046 | 0.2578 | 7.8604 | 12.16 | 19,781–170,953 |
| aioi DTLX | 112/112 | 0.0866 | 0.6304 | 9.7255 | 15.30 | 42,007–272,374 |

The [independent verifier](../../benchmarks/generax/fair_compare_verify.py)
ran 00:13:56–00:14:22 JST (25.29 s), session
`20261224T001034-78de84cb`. It checked 560 full inventories, commands
and process peaks, 224 GeneRax model and rate contracts, 336 native
schema, budget and trace records, 1,120 RF distances and five means.
I also checked that all 560 keys were distinct, the installed executable
hash matched the protocol and all 336 native runs and their traces
identified 0.1.61-dev. The JSON preserves the verifier fields at top
level and hashes its original unextended output as `verify.json`.

The [registered comparison protocol](../../benchmarks/generax/README.md#reusable-five-method-report)
used the unchanged relocated suite. All five methods ran once in cyclic
order on every case. There are 104 inside-reuse cases and eight archived
DL cases, comprising 32 pure X1, 64 DTLX, eight MSC and eight DL cases
across 20 families. Within each case the JC DNA alignment, mapping, species
tree, NJ start and initial propensities were shared. D = 0.1, L = 0.2,
T = 0.1 (zero in DL), seed 0, nominal SPR radius five, one worker and a
60 s wall ceiling. GeneRax 2.1.3 used native stopping and omitted history
reconstruction. aioi disabled root support and allowed 100 rounds, K = 24
and 500,000 evaluations including 29 reserved. Actual consumed time and
evaluation counts differ. GeneRax has no equivalent evaluation counter.
The family means average within family first and then give each family
equal weight. This single-worker regression cannot measure the new screen.

The scratch runner used byte-identical `fair_compare.py`, `conditions_metrics.py`
and `trees.py` under `runner/benchmarks/generax`. Only the two frozen input
directories `inside-reuse-heldout` and `generax-ml-heldout` were linked
under `runner/benchmarks/results` so that archived manifests resolved.
GX is the supplied optimized GeneRax and SUITE the supplied
`fair-current-relocated-suite.json`. The cache started empty. During preflight the sandbox denied the CPU
identity query. The authorized local runner obtained it before measurement.
No preflight fit or historical timing entered the comparison.

```sh
"$PY" -B "$S/runner/benchmarks/generax/fair_compare.py" --aioi "$S/install/bin/aioi" \
  --generax "$GX" --suite "$SUITE" --directory "$S/standing" --cache "$S/cache" --no-import
"$PY" -B "$P/benchmarks/generax/fair_compare_verify.py" --directory "$S/standing" \
  --cache "$S/cache" --output "$S/verify.json"
```

## Limits and next run

Screening inherits the [native filter's numerical assumptions](spr-bounds-20261216.md)
and the sparse bound's binary64 and libm assumptions. The guards and
independent replays provide empirical checks, with no universal guarantee
for class underflow or arbitrary floating-point environments. The largest
real window covers about 0.12% of one neighborhood. Longer filtered scans
can admit the existing projection cache of up to 8 GiB. A fixed wall limit
can change the reached prefix. The tests establish neither full-site
speed nor end-to-end ML performance or convergence.

The parent will decide adoption after independent Linux testing.
Full-site 10,000-tip scans, complete large compact neighborhoods,
end-to-end branch-fitted replay through a changed model, ThreadSanitizer
and leak checks remain unverified here. Separate joint-bound and cache
experiments are outside this candidate.
