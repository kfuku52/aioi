# Screening unrestricted SPR before reconciliation

23 December 2026 JST · supplied main snapshot `0dacff59` · aioi 0.1.61-dev

**Pre-adoption experiment.** For 174,000 unrestricted placements on
10,000-tip X1 starts, median paired wall savings were **49.8% DNA and
52.8% AA** for joint-only search and **40.1% DNA and 20.1% AA** for
compact ranking. The tests used eight workers and 120 DNA or 144 AA
sites. All paired scientific digests matched. Replaying 1,950,540
rejected placements found zero false drops. The longer DNA scan used more memory. The fitted AA
tree had four zero edges and stayed on the existing scorer.

[Probe](../../benchmarks/streamed_spr/clade_search.cpp) ·
[Disposable patch](../../benchmarks/streamed_spr/clade_search.patch) ·
[Reconciliation bound and numerical assumptions](clade_rec-20261223.md) ·
[4+4 reference](parallel-boundary-spr-20261223.md)

The supplied snapshot has no Git metadata. Its unmodified `src/search/nni.cpp`
has SHA-256 `1e07165e04a32045ec3ec6a45d6f322a1124bb779e6b35f138a82cfd5fb9f811`.
The patch depends on the supplied
[clade_rec.hpp](../../benchmarks/streamed_spr/clade_rec.hpp)
(`dde1e65db0ad6dd9611fa9e941c4ca4a434a0615d243e881081a1f3315925e72`).
It leaves that file out of the diff. It does not use `CladeSeqBound`.
No production files or defaults were changed in the project copy.

The relevant contracts are AIOI_SPEC v0.3.0 §§3.2–3.5, 4.2, 8.3, 8.5, 12–13
and 15.3, covering aspects of RQ-04, 05, 08–12, 16–18 and 20.
These checks concern fixed-model move selection and execution.

## What ran

Each process runs `search_nni` → `search_joint` twice with fresh likelihood
objects, first joint-only, then ranked. Both include the starting score,
NNI scan, unrestricted SPR cursor, native midpoint scoring, rechecks and
commit. The wall limit is 3,600 seconds per pass. The fixed root, fixed
branches, one round and default substitution follow `boundary_profile.cpp`.
DNA uses GTR+R4 with D = 1.84687 and L = 1.1681. AA uses LG+R4 with
D = 2.20077 and L = 1.564. Both use T = η = 0, full detection, uniform
origin and at-least-one conditioning. Fitted inputs use the supplied
branch lengths with the same starting substitutions and rates.

* **Base** keeps the original scoring algorithm. On these large inputs
  `SprBoundary` starts four reconciliation workers and allows four
  sequence workers while they run. The sequence team can grow to eight
  after the companions finish.
* **Trial** uses a test-only thread-local hook in the probe. The new path
  requires successful boundary admission, so the original workspace,
  worker and budget checks also apply. It uses up to eight native sequence
  workers and computes ordinary R on the owner at ordered readout only
  for survivors. No boundary worker starts on a screened panel.
* **Ranked** uses the same diagnostic override on both arms. A capped
  fixed-branch search normally discards the rankings. The probe retains
  the NNI prefix and runs the real compact SPR heaps, exploratory selection
  and improving-move list as for the adaptive 8/4/4 shortlist. The nominal
  exploration span is the NNI prefix plus COUNT. The hook snapshots the
  SPR heaps before the next failed budget check, or before restoration
  on a complete scan. This tests ranking on that exact prefix. It does
  not perform an adaptive branch fit, a second parameter generation
  or a full 10,000-tip neighborhood.

On 10,000 tips the search charged 1 + 19,996 + COUNT. With COUNT = 174,000
that is 193,997 evaluations. The longer window used 482,301 placements
and 502,298 evaluations. The extra attempted proposal brings the candidate
count to the same number as the evaluation count. Each pass reported
`max-evaluations`, zero complete neighborhoods, one accepted NNI and
eight workers used. All large ranked passes retained three exploratory SPR
positions. The fourth exploratory ordinal belongs to the NNI prefix.

## Screen and fallbacks

The experiment requires an unrestricted immutable rooted binary scan
with full-pattern FreeRate R4, 4,096–10,000 tips, DNA or LG (at least 128
patterns for LG), a finite incumbent, eight requested workers, default
inside/root caches, no CPU or memory plan, and 511–2,047 species nodes.
Local, filtered, MAD, local MSC and root-η profiling contexts are excluded.
The factory checks the current optimized triangular undated backend,
inside reuse, observation probabilities, unit exposures, uniform origin,
conditioning and rates. This trial additionally requires positive D, L,
mixture rates, weights, frequencies and non-root lengths. A missing length
uses the ordinary 0.1. A single zero edge disables the experiment for
that scan. The original model stays in use for all actual scores.

The lookahead cursor appends legal ordered placements in chunks of at
most 1,024, clipped to the remaining evaluation and neighborhood budgets.
Panels hold at most 320,000 placements. A reverse walk accepts a target
subtree only if all its edges, including the stem, are present in the
panel under one cut, in consecutive source postorder, and each passes
`CladeRecBound::eligible`. Accepted groups are disjoint and contain at
most 64 edges. Smaller complete subclades and leaf singletons can survive
a gap. Incomplete stems, excluded moves and nonfinite bounds receive
no floor. All such inherited placements receive full scoring.

The bound is rebuilt per scan. Its U_R already incorporates the copy and
ascertainment corrections. For joint-only scoring the sequence floor is
`incumbent − prior − U_R − 1e−5`, with the original round score as
incumbent. Ranked scans first score up to 1,024 consecutive proposals
exactly. Use the actual `shortlist_limits` and the weakest scores J, S, R
of the three full heaps. All must be finite. Set a floor only when
`U_R < R − 1e−6`.

```text
floor = min(S, min(incumbent, J) − prior − U_R) − 1e−5
```

These cutoffs can only rise within the generation. This leaves the ordinary
recheck band, ties and possible greedy improvements available. Exploratory
positions and fitted ordinals have open floors. Replay evaluates stored
trees at their original indices. The native `SprSequenceLikelihood::filter`
keeps its matrix checks, numerical padding and original summation order
for survivors. The bound never enters a candidate score.

Only the canonical cursor counts proposals. It compares readout endpoints,
skips dropped runs in chunks no longer than 1,024, stops before stored
trees and charges each logical evaluation. Group construction and panel
generation poll the clock. Interrupted panels cannot charge a speculative
prefix. An unavailable bound leaves the placement for full scoring. Allocation failure or worker
unavailability during filtering discards lookahead and rebuilds the ordinary
batch at the same canonical proposal. The probe's `boundary` count measures
placements passed to the 4+4 scorer. `owner_joins` excludes worker clones.

## Measurements

Shared macOS arm64 host (Darwin 27.0.0), AppleClang 21.0.0.21000334,
CMake 3.31.8, C++20 Release, local BEAGLE source
`615c85312953c7febffc0d79b213d060e5302412`. All 10,000-tip site prefixes
had distinct patterns. The timed series ran 23:34:45–23:38:46 JST
with 24 measured pass pairs and 10 warm-up pass pairs. Long DNA starts
at the same X1 DNA ordinal zero. The eight-worker setting is a concurrency
limit. The process was not pinned to physical cores.

The timed interval includes the search call, workspace construction and
teardown. Parsing, initial likelihood object construction, SHA-256 and
shadow replay are outside it. Peak RSS is the process high-water mark
through each pass, so the ranked value can include the preceding joint
pass. No concurrent build, test or second benchmark was launched by
this task during the timing series. One trial-first warm-up pair per
input was excluded. Measured pairs alternate base-first and trial-first,
starting base-first. Each arm runs in a fresh process.

Numbers are base / trial. Wall and process CPU are seconds. The saving
is the median of paired `100 × (1 − trial/base)` wall percentages.
RSS shows the largest measured peak in MiB.

| Input | Pass | Wall in pair order | Median wall | Saved | Median CPU | Peak RSS |
|---|---|---|---|---:|---|---|
| X1 DNA | joint | 1.467/0.722, 1.474/0.904, 1.354/0.680 | 1.467 / 0.722 | +49.8% | 5.198 / 1.404 | 945 / 944 |
| X1 DNA | ranked | 1.548/0.927, 1.625/1.023, 1.539/0.879 | 1.548 / 0.927 | +40.1% | 5.236 / 1.886 | 976 / 997 |
| X1 AA | joint | 6.332/3.305, 6.495/3.007, 6.312/2.978 | 6.332 / 3.007 | +52.8% | 20.708 / 8.505 | 2917 / 2916 |
| X1 AA | ranked | 7.267/4.920, 6.677/5.332, 6.363/5.274 | 6.677 / 5.274 | +20.1% | 21.725 / 12.466 | 2932 / 2931 |
| Fitted DNA | joint | 1.579/0.763, 1.461/0.646 | 1.520 / 0.704 | +53.7% | 5.306 / 1.375 | 943 / 942 |
| Fitted DNA | ranked | 1.892/0.939, 1.556/0.892 | 1.724 / 0.916 | +46.5% | 5.271 / 1.791 | 974 / 969 |
| Fitted AA | joint | 6.441/6.473, 6.340/6.138 | 6.391 / 6.305 | +1.4% | 20.831 / 21.063 | 2915 / 2913 |
| Fitted AA | ranked | 6.770/6.805, 7.119/6.815 | 6.944 / 6.810 | +1.9% | 21.745 / 21.425 | 2935 / 2942 |
| Long DNA | joint | 3.552/1.168, 3.184/1.056 | 3.368 / 1.112 | +67.0% | 12.769 / 3.064 | 980 / 1638 |
| Long DNA | ranked | 3.679/1.342, 3.322/1.433 | 3.501 / 1.387 | +60.2% | 13.056 / 3.310 | 1002 / 1671 |

The trial saved time in every measured pair with screening. For X1 it
avoided ordinary reconciliation on 96.6–97.4% of the prefix. Native
sequence setup still has to run. In particular, the initial ranked
panel belongs to a single cut here, which limits parallelism. The AA
ranked saving varied from about 17% to 32% across three pairs.
The fitted AA timing difference changed sign across repetitions. Both
arms sent all 174,000 placements to the same boundary path, so that
difference is noise.

On long DNA the second large filtered panel admits the native projection
cache. Maximum measured RSS increased by about 660–670 MiB. The original
native scorer can reserve up to 8 GiB for this cache on repeated large
panels. The trial adds no sequence clade table. Short windows cannot
establish peak memory for a full scan.

### Screening and independent replay

Counts below are per pass, excluding NNI. Covered counts placements with
a finite group bound. The floor count excludes protected positions and
any group still eligible on R. The final column counts improvements retained for
batching on ranked passes. Joint-only passes do not construct that list.

| Input | Pass | Panels | Groups | Covered | Floors | Pruned | Survivors | Improving |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| X1 DNA | joint | 1 | 4,617 | 169,397 | 169,397 | 169,397 | 4,603 | 0 |
| X1 DNA | ranked | 2 | 4,587 | 168,401 | 168,359 | 168,326 | 5,674 | 0 |
| X1 AA | joint | 1 | 4,820 | 169,190 | 169,190 | 169,190 | 4,810 | 0 |
| X1 AA | ranked | 2 | 4,788 | 168,194 | 168,032 | 168,010 | 5,990 | 0 |
| Fitted DNA | joint | 1 | 4,588 | 169,436 | 169,436 | 169,436 | 4,564 | 0 |
| Fitted DNA | ranked | 2 | 4,556 | 168,436 | 168,325 | 168,300 | 5,700 | 1 |
| Fitted AA | joint | 0 | 0 | 0 | 0 | 0 | 174,000 | 0 |
| Fitted AA | ranked | 0 | 0 | 0 | 0 | 0 | 174,000 | 1 |
| Long DNA | joint | 2 | 12,814 | 469,528 | 469,528 | 469,527 | 12,774 | 0 |
| Long DNA | ranked | 3 | 12,786 | 468,530 | 468,448 | 468,354 | 13,947 | 1 |

The shadow runs used a new unfiltered native sequence workspace and a
fresh exact reconciliation clone. An independent SPR cursor materialized
moves in order and checked each recorded drop's ordinal and endpoints.
For every drop the unfiltered score was strictly below the floor and the
actual R was at most U_R with zero test tolerance. Each joint score missed
the incumbent recheck band. Ranked drops also lost by more than 1e−6 on
all three final thresholds. Of 2,008,602 placements on the screened
path, 1,950,540 were rejected and audited. These counts include both
passes and the overlap between the two DNA windows.
The checks use production arithmetic and the bound's documented
floating-point assumptions.

### Scientific identity

The digest serializes hexadecimal floating-point components, ordered
topology and branch lengths, the complete trace, budget, stop and logical
counts. Ranked digests add all three ordered prefixes with ordinals,
endpoints and scores, exploratory entries and the ordered improvement
list. Physical counters, elapsed time and memory are excluded. The two
passes have separate digests. Base, trial, repeats, warm-ups and applicable
shadow runs agreed within each row.

| Input | Start | Sequence | Conditioned R | Ascertainment term in R | Final objective |
|---|---:|---:|---:|---:|---:|
| X1 DNA | -627639.94336174789 | -602585.80699452211 | -25009.226327623623 | 0.46576210216630382 | -627595.0333221457 |
| X1 AA | -811251.58871702454 | -786104.9130469315 | -25063.215242325201 | 0.57480936585508624 | -811168.12828925671 |
| Fitted DNA | -604142.08817476023 | -579152.25843966741 | -24982.77768232489 | 0.46576210216630382 | -604135.03612199228 |
| Fitted AA | -782512.24775336869 | -757472.17726029828 | -25033.988932057775 | 0.57480936585508624 | -782506.16619235603 |
| Long DNA | -627639.94336174789 | -602585.80699452211 | -25009.226327623623 | 0.46576210216630382 | -627595.0333221457 |

| Input | Pass | SHA-256 |
|---|---|---|
| X1 DNA | joint | `252e710c8161c33ee82be946daf9442e56af6f006753eb9ee2a4306988b15e7a` |
| X1 DNA | ranked | `1b723ac70096d04a23c747b38a501b916eac4938a2938773dbf230c94dc6fe8a` |
| X1 AA | joint | `dd2cfb14b58b7f311df79a363d7a20ef139b44ee5eeaa242888ab5d77ad633cd` |
| X1 AA | ranked | `b239e765a9a115200c1d78d57db63acb23438e12b1a64d881b04201bb3518a43` |
| Fitted DNA | joint | `9d0159b4f2957b0025a6396f91ede53dfae71392b27811c05825d4c04737e1dc` |
| Fitted DNA | ranked | `620278f1134074ed4c90607d0d5c7ce0d9e963b50bfcd207c29c040767bfe1f1` |
| Fitted AA | joint | `5278c91f5f6c0c024a3b47e0e20a238b1d46435e15caa7ff99e2a4b0b6d1e096` |
| Fitted AA | ranked | `dd5bd78768e7d6d271eec8629f069b5c05e331b0ca5114585fc707f831959e8a` |
| Long DNA | joint | `90138532fb0d1050eebc9dded14524fcda7f56c1e810effd521e510a95f5c71c` |
| Long DNA | ranked | `8096ab0c7b7ba8e55aa6ae25b52094a37cbcc8a1c97f7f412709166bde2242cb` |

As a separate check, I built the original `boundary_profile.cpp` on
the untouched snapshot. A disposable joint-only probe used its exact
fingerprint fields and 300-second cap. At COUNT = 174,000, the original
binary and both patched arms matched on the original fingerprint for
each X1 input. The shorter field list gives different hashes from the
expanded probe above.

* DNA at 120 sites gave `ff905964dd9fe73c4a2c2ab7b6d075a1de1f5e9b4fb70ee400706f9e3a22dff1`.
* AA at 144 sites gave `cb3d9433ab240434e3c8302618f14cfa25a276fd711a1c9fd31c47cb9d34c523`.

## Checks and reproduction

Use a fresh disposable copy that includes the supplied bound header.
Set `BEAGLE` to the audited source directory and `DATA` and `REVISIT`
to the supplied fixture roots. Use the local CMake bin on PATH.

```sh
set -eu
git apply --check --whitespace=error benchmarks/streamed_spr/clade_search.patch
git apply --whitespace=error benchmarks/streamed_spr/clade_search.patch
cat >> CMakeLists.txt <<'CMAKE'

add_executable(probe benchmarks/streamed_spr/clade_search.cpp)
target_link_libraries(probe PRIVATE aioi_core)
CMAKE
cmake -S . -B release -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build release --target probe aioi_spr_boundary_tests \
  aioi_parallel_spr_reconciliation_tests aioi_sequence_candidate_tests \
  aioi_spr_stream_tests aioi_spr_compatibility_tests aioi_spr_dtl_neighborhood_tests -j3
ctest --test-dir release --output-on-failure \
  -R '^(sequence_candidate_correctness|spr_stream_correctness|spr_public_compatibility|spr_boundary|parallel_spr_reconciliation|spr_dtl_neighborhood)$'
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
release/probe --self-test
```

All six selected CTests passed. The probe self-test passed on an improving
4,096-tip DNA case with 18,323 SPR placements. It required the original
4+4 path, active trial drops and exact survivors, equal identities, correct
candidate timing counters and one accepted SPR. Shadow replay checked
16,985 joint and 8,863 ranked drops. The real ranked path retained
61 potential improvements. An injected allocation failure on panel two
recovered the same ranking after 1,024 exact rows, with 17,299 original
boundary placements. A synthetic wall deadline expired after panel creation
before the first charge. Other guards covered an explicit CPU limit,
crown origin, missing conditioning, nonunit exposure, incomplete detection
and a zero edge. A complete 32-tip control ran all 3,292 legal SPR proposals
and 60 NNIs in both modes and both passes, with 3,353 evaluations and one
completed neighborhood. This small control exercises the ordinary fallback.

A second Release build passed `--self-test` under AddressSanitizer and
UndefinedBehaviorSanitizer. All 11 printed self-test digests also matched
the ordinary Release build. Two additional 502-tip OG0000042 controls
matched both digests per case. On DNA with eight sites, both arms scored
all 1,000 NNIs and 977,772 SPR placements, stopped at `max-rounds` with
978,773 evaluations, and accepted one SPR at −2741.5334477852166.
The ranked list of improvements contained 66,930 placements. The AA
control omitted SITES and used all 501 sites for a 17-placement prefix.
Both controls used the original small-tree scoring paths. Their runs
overlapped the sanitizer checks and are excluded from timing comparisons.
Zero, negative and out-of-range counts, an invalid mode and an excessive
site request were rejected.

```sh
cmake -S . -B sanitized -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_ENABLE_SANITIZERS=ON
cmake --build sanitized --target probe -j3
UBSAN_OPTIONS=halt_on_error=1 sanitized/probe --self-test
for mode in base trial; do
  release/probe "$DATA/floored-OG0000042-dna" dna 977772 "$mode" 8
  release/probe "$DATA/floored-OG0000042-aa" aa 17 "$mode"
done
```

The driver accepts `probe DIR dna|aa COUNT base|trial [SITES]`. Omitting
SITES or using zero selects all sites. Each invocation prints one joint
and one ranked `sha256=` line. Run the following with a POSIX shell to
reproduce the timed order.

```sh
D="$DATA/large-x1-b-dna"
A="$DATA/large-x1-a-aa"
RD="$REVISIT/resume-large-x1-b-dna"
RA="$REVISIT/resume-large-x1-a-aa"
pair() {
  release/probe "$1" "$2" "$3" "$first" "$4"
  release/probe "$1" "$2" "$3" "$second" "$4"
}
for round in 0 1 2 3; do
  case "$round" in
    1|3) first=base second=trial ;;
    *) first=trial second=base ;;
  esac
  pair "$D" dna 174000 120
  pair "$A" aa 174000 144
  if test "$round" -lt 3; then
    pair "$RD" dna 174000 120
    pair "$RA" aa 174000 144
    pair "$D" dna 482301 120
  fi
done
```

For the separate untimed replay, use the probe-only environment variable.

```sh
export AIOI_TEST_CLADE_SHADOW=1
release/probe "$D" dna 174000 trial 120
release/probe "$A" aa 174000 trial 144
release/probe "$RD" dna 174000 trial 120
release/probe "$D" dna 482301 trial 120
```

## Remaining validation

Linux, full-site 10,000-tip comparisons, independent integration, the
standing five-method run and adoption decision belong to the parent
experiment. Before adoption, check complete large ranked neighborhoods,
fitted-ordinal replay through a real refit, larger memory footprints and
the effects of longer alignments on screening. No speedup is inferred
for zero-edge trees, other models, other worker counts or full inference.
The full native and development-only mathematical reference suites
and ThreadSanitizer were outside this component run.
