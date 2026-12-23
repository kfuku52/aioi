# Fitted AA replay with isolated zero edges

23 December 2026 · supplied main 9faf7367 · aioi 0.1.60-dev · experimental only

**The supplied fitted tree qualifies without changing a length.** The original probe rejected it before timing. The [supplement](../../benchmarks/streamed_spr/spr_balance_zero.cpp) retains its CLI and stdout fields and accepts a conservative subset of fitted trees. On the first 128 AA sites the verifier build used **43.5% less wall time and 8.5% more CPU time** across four paired runs of 319,000 placements. Each arm rechecked two contenders and chose move **159,950** with objective **−713234.19311633357**.

This measures the fixed unrestricted SPR frontier at η = T = 0. It excludes fitting, the NNI prefix, individually refitted exceptions, root moves, commitment and convergence. The fitted Newick supplies topology and lengths. Substitution parameters use the same fresh LG+R4 initialization as [spr_balance](spr_balance-20261223.md). D = 2.20077, L = 1.564, uniform origin, complete detection and at-least-one ascertainment are fixed. No fitted rate state or private search log was loaded.

## Why the ordinary path applies

* In `src/search/spr_candidates.cpp`, the unique binary cursor excludes the cut subtree, original sister and duplicate NNI-equivalent clades independently of lengths. Suppression adds the sibling and parent lengths. The cut keeps its stem and each new half of the target edge gets exactly half its old length. A zero target gives two exact zeros. The probe never changes the source, filters a move by length or floors a length.
* `src/search/nni.cpp` enables `ZeroLengthSpr` for adaptive, batched, eligible R4 scans. A certified impossible midpoint can keep −∞ in place of scalar sequence work. A same-component contender can inherit the incumbent sequence only within the native 5e−9 guards. Neither shortcut removes a logical comparison here. The large screened path needs an eligible reconciliation stream or positive-η grafts. T = 0 excludes the former and η = 0 the latter. Positive loss excludes the lossless skip path. The positive-T control keeps the unscreened allowance at 999,999.
* The fitted tree has **three internal zero edges and one terminal zero edge** (g04436). None share an endpoint. The supplement requires disjoint zero edges and at most one zero tip. There cannot be two conflicting observed tips joined through zero edges. The distinct prune parent and target cannot be in one zero component with both incident lengths zero. This argument still holds if 768 distinct patterns put the mask table above its native 64 MiB limit (19,999 × 768 × 8 bytes). Both arms also check the engine's `impossible` and `same_component` predicates at every ordinal. Connected zeros or several zero tips fail before timing, including some benign cases. Use ordinary search for those trees. This diagnostic makes no claim about their scheduling.
* Native midpoint scores fall back to ordinary sequence evaluation if nonfinite. An unresolved nonfinite objective, invalid correction, cursor discrepancy or scoring failure aborts. Every admitted move gets reconciliation. Contenders within 1e−6 of the source or better receive the normal ordered recheck. A win requires strict improvement above 1e−8. Each pair checks endpoint order, raw midpoint, raw reconciliation and correction, cached flag, final components, objective, recheck flags, incumbent, winner and counts. Binary64 comparisons are bitwise. Native 8/4/4 heaps must agree with one another and their membership with an independent partial sort using stable ordinal tie breaks.
* The trial shares at most eight scoring slots, initially four per component here. At most four reconciliation lanes divide 64 MiB of worker cache and keep separate cursors. Each worker seeks by the canonical deferred iterator. Publication waits for the joins and matches both endpoint streams to the main cursor. Sharing requires T = 0, L > 0, the supported backend, no active memory or clock plan, at least four workers and count and panel at least the node count. Fewer than 1,024 rows per lane use the ordinary path. Clone allocation or launch failure disables sharing and retries the untouched range after joining. Worker scoring exceptions propagate.

## Reproduce

Start in a clean private copy with CMake 3.31.8 on PATH. Set BEAGLE to the local read-only source at 615c85312953c7febffc0d79b213d060e5302412, FIX to the positive-transfer fixture root and FITTED to the fitted `resume-large-x1-a-aa/start.nwk`. Use absolute paths. No downloads or Python are required.

```sh
set -e
S=$(mktemp -d)
cp -R . "$S/work"
mkdir "$S/aa"
cp "$FITTED" "$S/aa/start.nwk"
for file in alignment.fa mapping.tsv species.nwk; do
    cp "$FIX/large-x1-a-aa/$file" "$S/aa/"
done
cd "$S/work"
git apply --whitespace=error benchmarks/streamed_spr/spr_balance.patch
cat >> CMakeLists.txt <<'CMAKE'

add_executable(probe benchmarks/streamed_spr/spr_balance_zero.cpp)
target_link_libraries(probe PRIVATE aioi_core)
CMAKE
B="$S/release"
cmake -S . -B "$B" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
    -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build "$B" -j3 --target probe
"$B/probe" --self-test
"$B/probe" "$S/aa" aa 319000 8 4 128
"$B/probe" "$S/aa" aa 24576 8 2 128 0.000001
"$B/probe" "$FIX/large-x1-b-dna" dna 24576 8 2 64 0 4 20000
"$B/probe" "$FIX/large-x1-b-dna" dna 24576 8 2 64 0 0
```

The fitted start SHA-256 is `4e3940f192caff77b5aa31d9cc841201b42e5f4913c38ecbd6bda3bebad4dd72`. The three AA companion hashes match the [prior table](spr_balance-20261223.md#reproduction). This gives 10,000 tips, 1,000 species and 768 AA sites. The prefix uses the first 128 columns, all distinct patterns.

`probe DIR dna|aa COUNT WORKERS PAIRS [SITES [T [REC_LANES [PANEL]]]]` limits count to 1–1,000,000, workers to 1–8, pairs to 1–20, T to [0,1], lanes to 0–4 below WORKERS and panel to 1–320,000. Defaults are all sites, T = 0, half the workers rounded down and panel 320,000. Explicit sites are limited to 100,000 and the alignment length. The Mac limits are 192 AA or 512 DNA sites. The source must have 4,096–10,000 unique tips, 256–1,024 species, a rooted binary layout, consistent labels, complete patterns (≥128 for AA) and a finite incumbent. COUNT stops readout. At T = 0 native lookahead sees the neighborhood remainder.

## Measurements

macOS 27.0.1 arm64, AppleClang 21.0.0, Release, CPU only, shared host without affinity. Pair 0 warms both arms. Odd pairs start with base and even pairs with trial. Wall and process CPU seconds include lazy batch work, launch, joins, ordered rechecks and ranking. They exclude input, arm setup, teardown and comparison. The fresh checks run between warmup and pair 1. Peak MiB is cumulative for the process. Each row below gives base / trial and paired trial ÷ base.

| AA pair | Wall s | CPU s | Wall ratio | CPU ratio |
|---|---:|---:|---:|---:|
| A1 | 6.406 / 3.114 | 19.879 / 21.605 | 0.486 | 1.087 |
| A2 | 6.607 / 3.108 | 20.385 / 21.638 | 0.470 | 1.061 |
| A3 | 6.627 / 4.518 | 20.409 / 24.164 | 0.682 | 1.184 |
| A4 | 8.249 / 4.508 | 21.894 / 23.926 | 0.547 | 1.093 |
| B1 | 7.844 / 4.411 | 21.842 / 24.091 | 0.562 | 1.103 |
| B2 | 7.528 / 4.561 | 22.111 / 23.942 | 0.606 | 1.083 |
| B3 | 7.663 / 4.345 | 22.093 / 24.009 | 0.567 | 1.087 |
| B4 | 8.816 / 4.703 | 22.665 / 23.885 | 0.533 | 1.054 |

**B is the fresh verifier build.** Median paired wall fell **43.5%** and CPU rose **8.5%**. Median cores were 2.83 / 5.36, setup wall 0.915 / 0.937 s and setup CPU 0.914 / 0.925 s. Sequence took 3.366 / 4.366 s. The baseline spent 4.125 s in caller reconciliation. The trial overlapped a 2.121 s reconciliation span with sequence, sharing six or seven of 16 site blocks. Both arms reached eight active scorers. Private caches increased joins from 5,180,245 to 5,444,360. B overlapped the separate scalar audit process. A used the same scan before adding self-test and optional audit checks. Its median ratios were 0.516 wall and 1.090 CPU. Keep the series separate given load variation. Peak RSS across A and B reached 4,055.5 MiB including audit work.

Both series agreed on 8/8 measured pairs (2,552,000 row comparisons including repeats) and both warmups. Each arm consumed 319,000 / 399,516,058 placements, about 0.080% of the neighborhood. There were 16 cuts, no zero shortcuts, no dropped placements and no launch failures. First joint, sequence and reconciliation ranks were 159,950, 159,950 and 17. No extrapolation to a full search follows.

### Controls and verification

Each control used 24,576 moves, eight workers, a warmup and two reversed pairs. All rows agreed in each pair. Times are median seconds per arm.

| Control | Wall base / trial | CPU base / trial | Paired wall ratios | Trial panels |
|---|---:|---:|---:|---:|
| Fitted AA 128, T = 1e−6 | 3.826 / 3.340 | 19.399 / 18.986 | 0.929, 0.817 | 0 |
| Positive-length DNA 64, panel 20,000 | 0.641 / 0.281 | 1.095 / 1.195 | 0.567, 0.362 | 2 |
| Same DNA and panel, original driver | 0.692 / 0.369 | 1.138 / 1.227 | 0.546, 0.521 | 2 |
| Same DNA, zero companions | 0.692 / 0.743 | 1.133 / 1.091 | 1.523, 0.729 | 0 |

Positive T used the native neighborhood stream on all 24,576 rows per arm, with one recheck and winner 21. The DNA controls retained the incumbent −366887.2952549794 and first ranks 32, 32, 36. The two no-sharing controls demonstrate large timing noise. An initial shorter fitted T = 0 smoke run also matched on 24,576 rows, winner 21, with one measured pair at 1.037 wall and 1.063 CPU. Both prefix lengths pay for a 16-cut fill.

* At warmup the probe checks the source and rebuilds selected trees with `apply_spr`, nonincremental BEAGLE (up to 128 patterns per block) and fresh DTL without inside reuse. It checks sequence, reconciliation, ascertainment and objective within 1e−7 absolute, solely for verification. Diagnostics go to stderr. The AA sample included first and last, the winner and the first occurrence of all four zero targets. The maximum candidate difference was 3.50e−10 or less for T = 0 and 5.83e−10 or less for positive T.
* Standalone `--self-test` uses 4,096 DNA tips, 256 species and 48 sites. The first two placements tied exactly. Move 1 survived 98 rechecks. Both 9,001-row panels and a 321-row ordinary tail matched. All 18,323 ordinary scalar evaluations passed (maximum sequence difference 2.91e−10), as did 11 fresh trees including worker and panel seams. The test rejects two extra sources and verifies actual witnesses with whole-tree likelihoods, one −∞ conflict and one same-component neutral placement. A second-panel launch failure reproduced the entire stream with one fallback. A worker exception propagated. A positive-T run shared no panels.
* The original probe refused the fitted AA input. The supplement rejected 11 invalid numeric or limit combinations, a 193-site Mac AA run and a positive-T request for 1,000,000 moves. The driver passed the warning-enabled syntax check. The core build emitted existing warnings, including signed conversions. Eight selected native tests passed in 69.11 s. The full suite, sanitizers and reference tests were outside this follow-up.

```sh
c++ -std=c++20 -Iinclude -Wall -Wextra -Wpedantic -fsyntax-only benchmarks/streamed_spr/spr_balance_zero.cpp
cmake --build "$B" -j3 --target aioi_spr_stream_tests aioi_spr_compatibility_tests \
    aioi_spr_dtl_neighborhood_tests aioi_parallel_spr_reconciliation_tests \
    aioi_sequence_candidate_tests aioi_candidate_selection_tests aioi_candidate_dp_tests aioi_inside_reuse_tests
ctest --test-dir "$B" --output-on-failure -R 'spr_|sequence_candidate|candidate_selection|candidate_dp|inside_reuse'
```

**All 319,000 fitted AA rows passed a separate scalar replay.** A new cursor and fresh workspaces evaluated each view in order without batched midpoints. Sequence, reconciliation, ascertainment and objective were each within 1e−7 absolute. The maximum sequence difference was 1.16415e−9. These checks never feed rankings. Both paired comparisons in the audit executable agreed bitwise and retained move 159,950. Its extra measured pair (wall ratio 0.596, CPU ratio 1.020) is excluded from A and B.

To repeat that audit and build the unchanged original driver for the DNA control, append the following targets to the disposable build.

```sh
cat >> CMakeLists.txt <<'CMAKE'

add_executable(audit benchmarks/streamed_spr/spr_balance_zero.cpp)
target_link_libraries(audit PRIVATE aioi_core)
target_compile_definitions(audit PRIVATE AIOI_SPR_SCALAR_AUDIT)
add_executable(original_probe benchmarks/streamed_spr/spr_balance.cpp)
target_link_libraries(original_probe PRIVATE aioi_core)
CMAKE
cmake -S . -B "$B" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE"
cmake --build "$B" -j3 --target audit original_probe
"$B/audit" "$S/aa" aa 319000 8 1 128
"$B/original_probe" "$FIX/large-x1-b-dna" dna 24576 8 2 64 0 4 20000
```

## Bounded Linux follow-up

Use the same inputs and build on eight reserved CPU cores. First reproduce the reduced run above. Then run the following full-site comparison on a host provisioned for the unblocked 768-pattern workspace. The local 6 GiB limit was for reduced data. Use a separate scheduler memory limit and record compiler, affinity, peak RSS, return status and incomplete arms. The timeout bounds each command. Exclude warmups and reject incomplete pairs, missing panels in the T = 0 trial, fallbacks or any score disagreement from speed estimates.

```sh
timeout -k 30s 30m "$B/probe" "$S/aa" aa 319000 8 4 0 0 4 320000
timeout -k 30s 30m "$B/probe" "$S/aa" aa 24576 8 2 0 0.000001
```

The supplied snapshot has no Git metadata. Its version definition is 0.1.60-dev. This diagnostic concerns RQ-06, RQ-08–12 and RQ-17, spec §§8.3, 12–13. Exactly two single-space context lines in `spr_balance.patch` and one in `spr_revisit.patch` became empty. Both applied with `git apply --whitespace=error` in separate fresh copies and produced byte-identical trees to their pre-cleanup patches. All 21 bundle hashes passed. Production integration, shared status and the five-method comparison remain with the parent.
