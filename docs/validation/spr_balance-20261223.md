# Unrestricted SPR at the zero-transfer X1 boundary

On 319,000 ordered moves from each 10,000-tip tree, sharing the eight workers cut median paired wall time by **52.0% for DNA and 34.7% for protein**. CPU time increased by **10.4% and 6.4%**, respectively. All compared scores and ranks matched. These are reduced-site Mac measurements. Test the full alignments on Linux before adoption.

23 December 2026 · supplied main snapshot 9faf7367, 0.1.60-dev · experimental only. The copy has no Git metadata. CMake identifies 0.1.60. This tests scheduling for RQ-06, RQ-08 through RQ-12 and RQ-17 under spec §§8.3, 12 and 13. No inference defaults changed.

## What runs

At η = T = 0 with L > 0, the unrestricted R4 scan on these rooted binary trees goes through `scan_spr` → `evaluate_spr` → `evaluate_placement` in `src/search/nni.cpp`. The fixed substitution, complete pattern table, default cache policy, worker count and remaining budget qualify for `SprSequenceLikelihood::score`. FreeRate DNA fills eight cuts at once and LG fills sixteen. The engine already distributes extra cuts dynamically above four lanes. Its barrier comes after each site block.

The zero-transfer solver is triangular. `SprDtlNeighborhood::supports` excludes it, the large X1 graft route needs positive η, and the lossless route requires zero loss. The large screened panel is therefore inactive. Each midpoint lookup is followed by ordinary `UndatedDtl::evaluate(view,0)` on the caller. It reuses the previous edit frontier and compact ancestor rows. The next sequence fill waits for that serial work.

The [driver](../../benchmarks/streamed_spr/spr_balance.cpp) runs that fixed-tree frontier with native `SprCandidates`, sequence and reconciliation workspaces. The [patch](../../benchmarks/streamed_spr/spr_balance.patch) adds a sequence ceiling sampled once per site block and permits the worker team to grow between completed dispatches. It keeps the original batch widths, site order, projection cache eligibility and cut arithmetic.

* The trial partitions at most 320,000 consecutive positions into contiguous ranges. Up to four asynchronous workers copy the unmodified cursor, seek with `skip_deferred` and score every view. Each owns a backend and LRU. They share the immutable model context and divide 64 MiB of worker cache bytes, retaining the default 4,096-entry ceiling per worker. The original backend stays available.
* At eight workers, four initially serve reconciliation and four serve sequence, including the coordinator. The last reconciliation worker releases all four slots. The next site block can use eight. Releasing them together avoids an extra incomplete wave on eight cuts. An independent deferred cursor gets midpoint scores while the workers run. A join precedes publication. Replay checks both endpoint streams against the canonical cursor.
* Each placement consumes one logical comparison. As in the search, scores within 1e-6 of the incumbent or better get ordinary sequence verification. A cached positive-transfer score also gets ordinary reconciliation verification. The best move needs a gain above 1e-8. The native stable 8/4/4 joint, sequence and reconciliation prefixes are checked against a separate partial sort. This is a prefix diagnostic with no NNI preamble, fit, root change, branch update, topology commit or second pass.
* Admission requires a positive-length unique binary gene tree, 4,096–10,000 genes, 256–1,024 species, complete patterns (at least 128 for LG), and a finite incumbent. Sharing additionally requires the supported zero-transfer backend, positive loss, at least four workers, no active clock or memory plan, and both count and panel at least the source node count. A tail shorter than 1,024 moves per companion uses ordinary scoring. Ineligible schedules use the baseline. Invalid input and model errors fail explicitly.
* A clone allocation or launch failure disables sharing. Any launched workers join before the unchanged cursor retries. Evaluation errors, failed cursor checks or score discrepancies fail the run. No failed panel is ranked. The comparison stores at most one million rows per arm. Setup, cloned workspaces and the original LRU still take memory beyond the worker cache allowance.

## Reproduction

Run from a private snapshot. Set `CMAKE_BIN` to the CMake 3.31.8 bin directory, `BEAGLE` to the read-only source at 615c85312953c7febffc0d79b213d060e5302412, and `FIX` to the supplied positive-transfer fixture directory. Use absolute paths. The probe has no Python dependency.

```sh
export PATH="$CMAKE_BIN:$PATH" PYTHONDONTWRITEBYTECODE=1
S=$(mktemp -d)
mkdir "$S/check"
cp -R . "$S/check/"
cd "$S/check"
git apply --whitespace=error benchmarks/streamed_spr/spr_balance.patch
printf '\nadd_executable(probe benchmarks/streamed_spr/spr_balance.cpp)\ntarget_link_libraries(probe PRIVATE aioi_core)\n' >> CMakeLists.txt
B="$S/release"
cmake -S . -B "$B" -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build "$B" -j3 --target probe
"$B/probe" --self-test
```

`probe DIR dna|aa COUNT WORKERS PAIRS [SITES [T [REC_LANES [PANEL]]]]` accepts 1–1,000,000 moves, 1–8 workers and 1–20 measured pairs. SITES defaults to zero for the full alignment. A positive value selects the first columns before pattern compression. The Mac guard allows at most 512 DNA or 192 AA sites. T defaults to zero and accepts [0,1] subject to the engine's certificate. REC_LANES defaults to half the workers rounded down, at most four and strictly below WORKERS. Zero disables sharing. PANEL defaults to its cap of 320,000 and must be positive.

These are the full-length Linux commands for the next run on a host with enough memory for the unblocked model. The large native workspace may exceed the Mac pilot's 6 GiB allowance.

```sh
"$B/probe" "$FIX/large-x1-b-dna" dna 200000 8 4
"$B/probe" "$FIX/large-x1-a-aa" aa 200000 8 4
"$B/probe" "$FIX/large-x1-b-dna" dna 319000 8 4
"$B/probe" "$FIX/large-x1-a-aa" aa 319000 8 4
```

Each directory supplies `start.nwk`, `species.nwk`, `alignment.fa` and `mapping.tsv`. Both trees have 10,000 genes and 1,000 species. The driver uses the input tree and lengths, uniform origin, complete detection, at-least-one ascertainment, default native GTR+R4 or LG+R4 initialization and fixed η = 0. DNA uses D = 1.84687 and L = 1.1681. Protein uses D = 2.20077 and L = 1.564. These are fresh starts. Fitted substitution and branch states from earlier production searches were unavailable.

| Input | Large X1 B DNA, 1,536 sites · SHA-256 | Large X1 A AA, 768 sites · SHA-256 |
|---|---|---|
| alignment.fa | `9523d5e9c908f1cae03f1f2fcb011bd3d4760c3555edee9662c4c5428a8b23a2` | `683c599acc1b1ecb5574f047375bbdec0ea1a98c58b7f1353468a3a873899eba` |
| start.nwk | `47562596fe1a3467d014d0b7bdbc09044f76be4f6a3e38349b5a69177270a670` | `9ef41aa2b9d5fa03630139c4f4d1db41b9bc286ac55639e72efd4ec1ecf238fa` |
| mapping.tsv | `9131c8c4d71b2683be8ad2b806fcb489c6d5655687c1fcdf1644857b3c02a6aa` | `1b552933a276afcab5d5a549b9376fdd7b7dc0afa2b9c383dff8d7b0fb2c73e1` |
| species.nwk | `493b1615d010c33db62c3cc21713ed7bf4eea57562b75ab15a2e1b89d00e7f53` | `85f0bd5c320747926865fa51be0e323b66ef0a035ef7e8575b05142c23faecd5` |

## Mac measurements

macOS 27.0.1 arm64, AppleClang 21.0.0, Release, CPU only, shared machine without affinity or exclusive cores. Same executable and input per pair. Pair zero warms both paths and is excluded. Odd pairs run baseline first and even pairs trial first. All times are seconds. `load` covers shared input preparation once. Arm `setup` and `setup_cpu` include incumbent scoring, workspace construction, clones and row allocation. Timed wall and process user + system CPU include lazy projection setup, thread creation, lookahead, joins, rechecks and ranking. They exclude teardown, printing and cross-arm checks. Cores = CPU / wall. Peak MiB is a cumulative process high-water mark.

```sh
"$B/probe" "$FIX/large-x1-b-dna" dna 319000 8 4 512
"$B/probe" "$FIX/large-x1-a-aa" aa 319000 8 4 192
"$B/probe" "$FIX/large-x1-b-dna" dna 24576 8 2 256 0.000001
"$B/probe" "$FIX/large-x1-b-dna" dna 200000 8 2 256 0 4 65536
"$B/probe" "$FIX/large-x1-b-dna" dna 200000 8 2 256 0 1
```

COUNT stops readout on an ordered prefix. At zero transfer the scorer sees the live neighborhood remainder, so the final batch can extend past the measured prefix. Both arms must fill the same number of cuts. The 319,000 positions almost fill 16 cuts in both fixtures, reducing tail waste. The positive control uses a 999,999-evaluation allowance to exercise the existing unscreened `SprNeighborhoodStream` route below the million-position gate.

### Eight-worker pairs

Each cell gives baseline / trial. Ratios divide trial by baseline within each pair. The primary result uses the median of those ratios, which can differ from a ratio of arm medians. The baseline runs in the same patched binary with the sequence ceiling unrestricted.

| Prefix | Wall | CPU | Average cores | Setup wall | Wall ratio | CPU ratio |
|---|---:|---:|---:|---:|---:|---:|
| DNA 1 | 6.036 / 2.929 | 13.396 / 14.357 | 2.219 / 4.903 | 0.230 / 0.218 | 0.485 | 1.072 |
| DNA 2 | 6.481 / 3.075 | 14.248 / 15.695 | 2.199 / 5.104 | 0.221 / 0.229 | 0.474 | 1.102 |
| DNA 3 | 6.342 / 2.963 | 14.177 / 15.685 | 2.235 / 5.294 | 0.232 / 0.212 | 0.467 | 1.106 |
| DNA 4 | 6.570 / 3.244 | 13.507 / 15.706 | 2.056 / 4.841 | 0.214 / 0.245 | 0.494 | 1.163 |
| AA 1 | 12.452 / 7.559 | 30.837 / 33.043 | 2.476 / 4.371 | 1.458 / 1.017 | 0.607 | 1.072 |
| AA 2 | 10.516 / 8.211 | 30.784 / 32.647 | 2.927 / 3.976 | 0.987 / 1.452 | 0.781 | 1.061 |
| AA 3 | 10.055 / 7.023 | 30.932 / 33.023 | 3.076 / 4.702 | 0.940 / 0.865 | 0.699 | 1.068 |
| AA 4 | 12.946 / 6.812 | 31.335 / 32.787 | 2.420 / 4.813 | 0.988 / 1.009 | 0.526 | 1.046 |

**DNA** used 52.0% less wall time and 10.4% more CPU time. Median cores rose from 2.21 to 5.00. **Protein** used 34.7% less wall time and 6.4% more CPU time. Median cores rose from 2.70 to 4.54. Input load took 0.226 and 0.101 seconds respectively. Median setup CPU was 0.224 / 0.223 for DNA and 0.972 / 0.997 for protein. Peak RSS reached 3,535.3 and 2,892.1 MiB respectively.

### Where the time went

| Arm medians | Wall | CPU | Sequence | Caller reconciliation | Parallel reconciliation span | Other |
|---|---:|---:|---:|---:|---:|---:|
| DNA baseline | 6.411 | 13.842 | 2.270 | 3.943 | 0 | 0.168 |
| DNA trial | 3.019 | 15.690 | 2.895 | 0 | 1.846 | 0.119 |
| AA baseline | 11.484 | 30.885 | 6.337 | 4.868 | 0 | 0.194 |
| AA trial | 7.291 | 32.905 | 7.162 | 0 | 2.680 | 0.132 |

`seq` measures batch score calls, including the deferred sequence cursor in a staged panel. `serial_rec` measures caller-side reconciliation calls. `parallel_rec` sums panel launch-to-last-completion spans and overlaps sequence time. Only `wait` after sequence belongs in the additive wall breakdown. That wait was below 0.000004 seconds in every primary measured trial. `other` includes cursor work, dispatch overhead outside the sequence loop, timing calls and ordered ranking. Independently computed medians need not sum.

Both arms reached eight active scorers. DNA shared 28, 32, 32 and 31 of 64 site blocks across the measured pairs. Protein shared 7, 6, 6 and 6 of 24. The remaining blocks had the entire team available. Sequence wall time increased while sharing. The wall gain came from removing the long caller-only reconciliation stretch. Cold private caches cost extra work. The engine recorded 5,269,317 / 5,419,076 joins for DNA and 5,089,851 / 5,277,829 for AA including setup. These physical joins differ even though logical comparisons agree.

### Controls and limitations

All control runs used DNA with 256 sites. Each line gives medians from two reversed pairs. The last column shows both individual wall ratios in order.

| Control | Wall | CPU | Cores | Setup wall | Trial wait | Wall ratios |
|---|---:|---:|---:|---:|---:|---:|
| Positive T, 24,576 moves | 1.416 / 1.389 | 4.382 / 4.394 | 3.10 / 3.18 | 0.520 / 0.519 | 0 | 1.005, 0.955 |
| 65,536-wide panels, 200,000 moves | 6.234 / 2.393 | 8.312 / 8.280 | 1.34 / 3.46 | 0.198 / 0.213 | 0.417 | 0.369, 0.401 |
| One reconciliation lane, 200,000 moves | 5.284 / 4.214 | 8.101 / 8.019 | 1.54 / 1.91 | 0.144 / 0.187 | 2.664 | 0.796, 0.799 |

The first control attempt, `"$B/probe" "$FIX/large-x1-b-dna" dna 24576 8 2 256 0.01`, exited 1 before timing. The engine rejected the mean-progeny certificate (negative sibling pivot). The explicit T = 0.000001 run passed with the same D and L. All 24,576 reconciliations per arm used the existing neighborhood stream. No trial panels ran. Differences between those arms are noise.

Small panels left three concurrent ranges of 65,536 positions and a 3,392-position ordinary tail. Some panels hit already-filled cuts, exposing wait time. With one companion all 32 blocks were restricted and a long serial tail remained. Baseline wall varied even between the two equal-work controls. The AA warmup baseline alone took 16.992 seconds versus 10.055–12.946 measured. Co-load and cache effects preclude choosing an optimal panel or extrapolating speedups to a full scan.

### Coverage and scores

Across 14 measured pairs, 3,401,152 ordered row comparisons passed, including repetitions. All five warmup pairs also agreed. The driver compares endpoints, raw midpoint and reconciliation scores, final sequence and reconciliation, ascertainment, objective and recheck flags. Floating-point comparisons use binary64 bits. It checks winner, number of cuts, fast reconciliation count, rechecks, heap order and retained ranks. No main or control arm lost a position or fell back on a launch failure.

| Fixture | Moves per arm / available | First joint, sequence, reconciliation ranks | Incumbent and final best |
|---|---:|---:|---:|
| DNA 512 | 319,000 / 399,513,396 | 179962, 179962, 80005 | −2384165.550458943 |
| AA 192 | 319,000 / 399,513,858 | 239897, 239897, 80043 | −1041428.4355672703 |
| DNA 256, T positive | 24,576 / 399,513,396 | 1, 1, 36 | −1204801.4280003305 |
| DNA 256, T zero, both controls | 200,000 / 399,513,396 | 139962, 79983, 80005 | −1204801.4205175973 |

Ranks are one-based SPR ordinals. `winner=0` means the incumbent survived. No real prefix triggered an ordinary winner recheck. The generated test below exercises that path.

## Checks

A second disposable copy accepted `git apply --whitespace=error`. Its patched source, includes, driver and target declarations matched those used for timings. The independent Release `--self-test` took 0.98 seconds. It uses 4,096 generated DNA tips, 256 species and 48 sites with seed 197. Both arms consumed 18,323 moves including two 9,001-row panels and a 321-move ordinary tail, rechecked 61 contenders and selected move 1. Eight sampled placements, including a worker boundary and panel boundary, passed `apply_spr` and whole-tree scoring within 1e-7 per component. Injecting a second-panel launch failure after the first worker started recovered the complete bit-exact stream. A scoring exception propagated to the test harness.

All ten selected native Release CTests passed in 129.93 seconds. The driver also passed a warning-enabled syntax check. The four-worker smoke check used one concurrent panel, while the two-worker short prefix used ordinary scoring throughout. They matched on all 20,001 and 1,023 rows respectively. Zero count, zero panel and excessive count, worker, companion or panel requests failed before input loading. All 21 original bundle files matched their SHA-256 manifest.

```sh
cmake --build "$B" -j3 --target aioi_spr_stream_tests aioi_spr_compatibility_tests \
  aioi_spr_dtl_neighborhood_tests aioi_parallel_spr_reconciliation_tests \
  aioi_sequence_candidate_tests aioi_candidate_selection_tests aioi_candidate_dp_tests \
  aioi_inside_reuse_tests aioi_dtlx_cache_failure_tests aioi_dtl_graft_tests
ctest --test-dir "$B" --output-on-failure \
  -R 'spr_|sequence_candidate|candidate_selection|candidate_dp|inside_reuse|dtlx_cache_failure|dtl_graft'
c++ -std=c++20 -Iinclude -Wall -Wextra -Wpedantic -fsyntax-only benchmarks/streamed_spr/spr_balance.cpp
"$B/probe" "$FIX/large-x1-b-dna" dna 20001 4 1 32
"$B/probe" "$FIX/large-x1-b-dna" dna 1023 2 1 32
```

Separate sanitizer builds exercise the generated fixture and failure controls. They are excluded from performance comparisons.

```sh
cmake -S . -B "$S/tsan" -DCMAKE_BUILD_TYPE=Release \
  -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG -fsanitize=thread -fno-omit-frame-pointer" \
  -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build "$S/tsan" -j3 --target probe
"$S/tsan/probe" --self-test
cmake -S . -B "$S/asan" -DCMAKE_BUILD_TYPE=Release -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG" \
  -DAIOI_ENABLE_SANITIZERS=ON -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DAIOI_ENABLE_REFERENCE_TESTS=OFF
cmake --build "$S/asan" -j3 --target probe
"$S/asan/probe" --self-test
```

ThreadSanitizer passed the self-test in 29.31 seconds. AddressSanitizer with UndefinedBehaviorSanitizer passed in 6.02 seconds. Neither emitted a diagnostic. Five further Release repetitions reproduced all 61 rechecks, move 1, the three first ranks and the same winning objective. Tests here cover the selected native paths. The full CTest and mathematical reference suites were outside this scheduling trial.

## Recommendation and next run

For the first Linux trial, start four workers on each component and return the reconciliation workers to sequence scoring at the next site block. Avoid small panels that repeatedly wait on reconciliation between cached sequence lookups. Measure both CPU and wall before selecting a split, particularly on the longer LG alignment where sequence may dominate.

The earlier production averages of roughly 3.2 and 4.8 cores are context only. These prefixes cover about 0.08% of each neighborhood with fewer sites. They cannot establish sustained utilization over 399 million moves, end-to-end speed, or convergence. Run the full-site commands above with paired reversals on eight reserved Linux cores. Check later cuts and a fitted state with frequent rechecks. Before integration, test bounded cancellation, progress and timing attribution, explicit memory policies, fitted-move replay, restart and complete search traces. Keep ordinary scoring available when eligibility or resources fail. Production adoption, shared status updates and the standing five-method comparison belong to the parent integration run.
