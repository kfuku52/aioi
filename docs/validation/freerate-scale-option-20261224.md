# Opt-in FreeRate scale step

24 December 2026 JST · aioi 0.1.61-dev · supplied 6cf05660, production
6d795836 · M4/M6 · AIOI_SPEC v0.3.0 RQ-04, 05, 08–12, 16–18, 20

**Default off.** The [infer option](../file_formats.md#experimental-freerate-scale-step)
improved both five-tip fits. The old executable, omission and explicit off
agreed exactly on the fitted states, counts and traces. The large local
checks measure one conditional step. They cannot predict full search time
or tree accuracy.

## Search contract

The [experiment](freerate-scale-20261224.md#fitted-step) and its
[patch against feaf16bb](../../benchmarks/streamed_spr/freerate_scale.patch)
remain unchanged. The release uses only `--freerate-scale-step on`.
Search options carry it through the primary, zero-η, main, positive and
alternate joint searches. Sequence seeds, fixed probes, initial model
screening and topology warm-up do no scale fitting. The CLI rejects
incompatible requests, including conversion selection, which bypasses
ordinary joint refits. A resource conflict returns 3 before memory preflight.

On a completed joint refit with work left, before branch sweeps, try
1, ½, ¼, ⅛ and 1/16 of the move to the harmonic mean of the two highest
raw rates and the geometric mean of the fast weight and its feasible floor.
Multiply nonroot lengths by the new-to-old weighted mean ratio before
normalization. The slower products stay fixed. Skip a tie at the top or a
zero second rate. Reject infeasible ratios or edge changes. No new rate cap
applies. Scale and the existing extrapolation share install, commit and
rollback. The first finite improvement above 1e-8 commits the mixture,
lengths, changed-edge count and score together.

The existing same-topology callback recomputes full sequence likelihood,
retains summed reconciliation and any unchanged penalty, and charges each
score once. It polls the current round allowance and deadline on every
trial. An in-flight score may finish. A declined evaluation restores the
incumbent. At zero remaining work the usual branch stop and trace apply.
Final verification stays separate. Scored runs preserve the supplied
arguments and existing schema. The trace action is shared with adaptive
SPR line extensions.

## Five-tip CLI comparison

Run from the project with private scratch S. Use the original Release
binary with no option, then the candidate with no option, off and on.
Use dna/GTR+R4 and aa/LG+R4 with the supplied four-species examples.

```sh
echo '{"duplication":1.8469665432908,"transfer":0,"loss":1.168193297651436}' > "$S/dtl.json"
"$BIN" infer --species-tree examples/species.nwk --gene-tree examples/initial_gene.nwk \
  --mapping examples/gene_to_species.tsv --alignment "examples/family.$TYPE.fasta" \
  --datatype "$TYPE" --model "$MODEL" --reconciliation DTLX --parameter-mode ml \
  --x-rate fixed:0 --dtl-parameters "$S/dtl.json" --root-search fixed --root-support off \
  --traceback-mode off --topology-moves nni --nni-batching off --branch-optimization on \
  --sequence-seed off --threads 1 --seed 0 --max-evaluations 1000000000 --max-rounds 100 \
  --prefix "$S/compare" --force --freerate-scale-step on
```

One warm-up per arm, then four serial blocks rotating the first arm by
one each time. Python `perf_counter_ns` surrounded subprocess launch through
exit with captured streams, including output writes. All 40 runs exited 0
after five rounds. Within each alphabet, all 15 baseline/default/off runs
and separately all five on runs agreed on every parsed field except
`runtime` and `arguments`, and on trace bytes. Saved JSON matched stdout
and each argument vector matched the command.

| Input and arm | Warm-up ns | Four measured walls in ns | Median ms |
|---|---:|---|---:|
| DNA original | 631259083 | 40467875, 39225042, 38344625, 38800583 | 39.012813 |
| DNA absent | 38434458 | 40919958, 39476917, 39013500, 39722166 | 39.599542 |
| DNA off | 38672625 | 41052917, 39083375, 39802417, 38846375 | 39.442896 |
| DNA on | 41658916 | 43496834, 41417666, 41340750, 40809417 | 41.379208 |
| LG original | 49313125 | 49527583, 52755042, 49297000, 49165291 | 49.412292 |
| LG absent | 48988042 | 49546625, 51027458, 49332667, 48243292 | 49.439646 |
| LG off | 49201375 | 49647000, 50602792, 50430083, 49038500 | 50.038542 |
| LG on | 48629708 | 49547541, 50826458, 48399833, 48714792 | 49.131167 |

| Fit | Joint off → on | Evaluations | Branch updates | Accepted at |
|---|---|---|---|---|
| DNA | −119.13420049770758 → −119.13395901101939 | 5900 → 6278 | 145 → 160 | 3155, 4964, 5941 |
| LG | −46.03537335491713 → −46.03534380184462 | 2932 → 2870 | 19 → 11 | 1599 |

All gain was sequence likelihood. Reconciliation remained −6.940754755586401
and −6.63201703564933 respectively. LG on stopped at no improving tested
move. The others stopped at small continuous gain. Median wall on versus
off changed by +4.91% and −1.81%. Startup, shared load and different
work limit speed conclusions.

* Installed CLI, DNA limits 1209, 1210, 3154, 3155. All 12 exits were 6.
  Absent/off/on used 1209, 1209 and 3154 at the first three caps with
  identical states and traces. At 3155 only on used the last unit, gaining
  0.00023277108360. Ordinary branch trials reserve one evaluation for verification. LG's first
  step likewise followed evaluation 1598. The integration test derives
  both boundaries from the trace.
* Wall limits 0.0000001, 0.012, 0.025 and 1 second with on used
  0/2225/4411/6278 DNA and 0/779/1890/2870 LG evaluations. Each first
  receipt was unscored with no argument or tree payload. The next two
  were verified partial fits and the last completed. Counts depend on load.
* For each alphabet, replayed off/on, direct and screened file starts
  with omission/off/on, and on with automatic η or fixed 0.1. Used
  `--write-model` at a one-evaluation cap for importable starts. The
  completed DNA on fit had a zero category and correctly reported
  `zero_category_rate` without exporting a model. All four completed
  off/on run files restored with `reconcile`. Original-binary `evaluate`
  with fixed returned tree, D/T/L, η, rates, weights and applicable DNA
  frequencies and exchangeabilities recovered all 20 S, R and joint scores
  exactly. Automatic η charged 6278+1915+5364 and 2870+1355+2320.
* Also ran the four arms with automatic budgets, automatic η, default
  D/T/L, all roots, SPR radius zero, `--spr-staging radius4-adaptive`,
  `--spr-batching on --nni-batching positive-start` and sequence seed
  off then on. All 16 completed. Stage counts summed to the total and
  baseline equivalence held. Off → on used 18816 → 18634 and 44634 → 47076
  DNA evaluations, 9951 → 9448 and 19426 → 17707 LG. Seeded runs exercised
  probes and alternate fits.

## Conditional checks at 10,000 tips

All four approved SHA-256 values matched the [prior inventory](freerate-profile-20261224.md#reproduction-and-checks).
Used [filtered extraction](freerate-scale-20261224.md#reproduction) into
S/fixtures after checking for duplicate paths, traversal and nonregular files.
The earlier Linux receipt's internal input digest differs from the
supplied archive. Used its LG CLI coordinates only. DendroPy 5.0.8 with
case and underscores preserved confirmed the same 10,000 gene labels in
mapping, alignment, tested tree and truth, 1,000 mapped species matching
the species tree and positive input edges. All sites were retained.

Linked the unchanged [driver](../../benchmarks/streamed_spr/freerate_scale.cpp)
against the new Release core. With eight requested workers, T = η = 0,
complete detection and positive loss, DNA uses 1536 sites, previous.state
and D/L from the command above. Mild DNA substitutes only the R4 vector
from the fixed control. LG uses 768 sites, the original start and
D/L = 2.20077/1.564. Each cell below uses one charged trial. Initial and
fresh verification scores are outside that timer.

| Input | Joint before → after | Step wall seconds, warm then two repeats |
|---|---|---|
| Saved DNA | −6648076.6960514681 → −6648076.5635777833 | 0.338665208, 0.361180625, 0.356194042 |
| Mild DNA | −6668299.9627556056 → −6668058.0831294851 | 0.339102458, 0.351457167, 0.357368709 |
| LG | −4369236.7757097017 → −4369024.4926122492 | 1.203627417, 1.134164083, 1.080410458 |

All nine accepted with unchanged topology and R, identical repeated fits
and zero fresh score difference. Maximum normalization and slow-product
errors were 3.34e−16 and 2.35e−16. Saved DNA started within 3.73e−9 of
137076894.1 with fast rate 5197.900692518969 and weight 0.0000882292805626613.
The two-tip supported fast class control rejected all five trials and
kept joint −48.77371558827592. Both driver self-tests reported zero violations.

## Reproduction and limits

Shared macOS 27.0.1 arm64, 12 logical CPUs, AppleClang 21.0.0, C++20
Release, CMake 3.31.8, pinned CPU BEAGLE 615c85312953c7febffc0d79b213d060e5302412
at BG, Python 3.12.16 at PY with supplied development modules on PYTHONPATH.
STATE denotes the verified previous.state file.
Use private S for TMPDIR, builds, module cache and run files. Disable Python
bytecode writes. Build the original `aioi` target before editing using the
same Release options with benchmark targets off. Compiler flags matched.
The [130-file production digest](ordinary-root-dispatch-20261223.md#build-and-provenance)
changed from `5bd9cee15175a95959cb63885a9b7778ab70e11238da297c724dc1634a3c85c7`
to `cc100add4121171dc25949d9919430ecf32290a37b37b45c003d8a8621b73c4f`.

```sh
R="$S/release"
U="$S/san"
cmake -S . -B "$R" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BUILD_BENCHMARKS=ON -DCMAKE_INSTALL_PREFIX="$S/install"
cmake --build "$R" --parallel 4
cmake --install "$R"
ctest --test-dir "$R" -j4 --output-on-failure
c++ -std=c++20 -O3 -DNDEBUG -Iinclude -Isrc/search -Isrc/sequence \
  benchmarks/streamed_spr/freerate_scale.cpp "$R/libaioi_core.a" \
  -L"$R/lib" -Wl,-rpath,"$R/lib" -lhmsbeagle -pthread -o "$S/scale"
"$S/scale" --self-test
"$S/scale" "$S/fixtures/large-x1-b-dna" "$STATE"
"$S/scale" --lg "$S/fixtures/large-x1-a-aa"
cmake -S . -B "$R" -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY"
cmake --build "$R" --parallel 4
ctest --test-dir "$R" -j4 --output-on-failure
cmake -S . -B "$U" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_ENABLE_SANITIZERS=ON -DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"
cmake --build "$U" --parallel 4 --target aioi_parameter_bounds_tests aioi_model_start_tests \
  aioi_cpu_budget_tests aioi_sequence_branch_tests aioi
ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1 \
  ctest --test-dir "$U" -j4 --output-on-failure \
  -R '^((parameter_bounds|model_start|cpu_budget|sequence_branch)_correctness|(cli|analysis)_contract)$'
```

Native **91/91 in 51.84 s**, reference-enabled **116/116 in 54.79 s**,
focused ASan+UBSan **6/6 in 65.74 s**. No CTest failures or omissions.
One Linux-only GNU time subtest skipped on macOS. The independent FreeRate
oracle covered 15 fixed, 9 invalid and 2 ML cases. The installed version
contract passed. Both Release suites logged existing CMP0054 warnings in
MSC and version contracts. Full builds matched the original 102 compiler
warnings by message. Sanitized driver self-test used U, -O1 and
`-fsanitize=address,undefined -fno-omit-frame-pointer`.

The [prior Linux DNA pair](interval-linux-20261224.md#freerate-diagnosis)
gained 22988.84 joint with 45.39% lower wall and truth RF 4 → 6.
The [independent crosscheck](freerate-scale-crosscheck-20261224.md)
recovered the gain. The supplied later LG completion for 137094762.1
and 137096425.3 gained 9873.48 joint with RF 16 → 14 and wall
29641.40 → 26707.42 s on different nodes. These historical results
motivate opt-in use only. Integrated Linux replays, the fresh standing
five-method comparison and implementation status remain with the parent.
