# Exact SPR replay after fitting

27 Dec 2026. Aioi 0.1.65-dev, nni.cpp SHA-256 prefix 8fa5b11e739d4097.
M4/M6, RQ-04--06, 08--12, 16--18, 20.
[Standalone patch](../../benchmarks/streamed_spr/lossless_spr_replay_work.patch).

**Keep experimental.** Fixed-model reuse avoided 97.37% of replay filter
positions. None of 24,944,786 ML replay positions qualified. All six
fits changed R4 and the substitution basis. D/T/L/eta were unchanged.
X1-B's printed zero cannot prove identity. LG allows R4 changes on X1-A.
Recording has a [miss cost](spr-refit-delta-20261224.md). Test 10k on
Linux separately.

## Safety

The [old patch](spr-round-replay-20261226.md) fails git apply at
nni.cpp:2031. Preserve both passes. The round's const `current` fixes
topology, root, node order and lengths. Fitting `result.tree` need not
alter inherited proposals. Nothing crosses rounds, stages or restarts.

* Require unrestricted `check_sequence` twice with full evaluation
  headroom. At 10k this needs full-pattern R4, 4+ workers, at least
  128 patterns for LG, compact ranks and lossless DTL (T=L=0, complete
  detection, triangular solve, inside reuse). No parallel DTL or grafts.
  Keep the fixed LG identity guard excluding ranks, refit and replay.
* Require nearest rounding, gradual underflow, no CPU or memory limit.
  Match tree and pattern owners, NNI prefix, workers, active DNA/LG guard,
  states, FreeRate flag and every bit of Q, frequencies, eigensystem,
  empirical table, rates, weights and D/T/L/eta.
* Rebuild seed, reconciliation, heaps and floors. Match sizes, ordinal,
  every ordered cut and target, and protection. Recompute panels with
  fitted replacements. Survivors are exact midpoint scores. Each drop
  proved sequence score below its finite floor. Require a fresh finite
  floor at least that high, protecting all ranks and the recheck band.
  Tighter floors can leave extra survivors. Keep charges, ties, refinement,
  contender and final checks. No PRNG changes.
* Compress rejected postorder runs sharing a floor. Cap records and
  headers at 32 MiB plus vector slack, allocator overhead, inverse
  postorder and model. Poll every 1,024 positions. Never serve clipped,
  invalid, interrupted or partially allocated data.

## Paired controls

A baseline, B patched. AppleClang 21 Release, macOS arm64. Serial pairs
on a busy host. **Concurrent timings are preliminary.** Wall through
wait4, user + system CPU, Darwin RSS, inclusive midpoint. Use
--profile-timing timing.json --progress-log progress.jsonl
--progress-interval 3 --seed 0 --branch-optimization on.

| Run order | Wall s A/B | CPU s A/B | Peak MiB A/B | Midpoint s A/B |
|---|---:|---:|---:|---:|
| First AB | 568.69/376.43 | 215.36/121.13 | 331.44/316.73 | 498.64/306.08 |
| Repeat BA | 772.95/418.94 | 217.34/116.41 | 286.28/292.27 | 678.95/341.21 |
| Cap AB | 447.73/298.51 | 110.64/110.28 | 407.55/405.69 | 429.75/287.53 |
| DNA ML AB | 930.37/1294.04 | 237.84/238.59 | 237.33/212.44 | 289.55/471.00 |
| Restart AB | 650.82/695.33 | 154.63/153.01 | 218.00/223.03 | 218.90/227.32 |

Fixed CPU fell 43.76% and 46.44%. ML CPU changed +0.32% and -1.05%.
J is the joint objective.

### Fixed parameters

Only in scratch controls, lower the large_broad_spr worker minimum
from four to two. Use two threads with the [prior
generator and CLI](spr-round-replay-20261226.md#reproduction)
including A's NNI preparation. Four hashes matched. 4,096 tips,
512 species, 96 DNA patterns, GTR+R4, D=0.8, T=L=eta=0, fixed root.
One round, 300M limit. Each pass has 8,188 NNIs and 66,945,024 SPRs.

B skipped 408/419 replay calls (838 to 430 total), covering 65,185,024
positions with 62,641 restored scores and 65,122,383 rejection proofs.
Seed, six fitted and four unsaved panels ran fresh. Stored 1,984,656
bytes. Both full pairs stopped on no-improving-tested-move.
135,668,451 charges, 133,441,966 dominated, 36 rescues, seven branch
updates, no moves, J = -139297.70293353748. Tree and trace SHA-256
prefixes 940f759c1574 and 853c21495ee0.

First A was reused from a draft pair. Draft B (809.30 wall, 218.09 CPU)
made 838 calls. Four nonfinite panels invalidated 414 good ones. B checks
the active guard and recomputes bad panels.

At 67,544,166 evaluations both stopped on max-evaluations (exit 6),
492,345 SPRs into replay. No reuse, 423 calls each.

### ML fitting

Use infer with GTR+R4 or LG+R4. Add --freerate-restart as noted.

```
--threads 8 --root-search all --root-support off --traceback-mode off
--x-rate auto --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive
--spr-batching on --nni-batching positive-start --sequence-seed off
--parameter-mode ml --reconciliation DTLX --max-evaluations 1000000000000
--max-rounds 100000 --freerate-scale-step off --candidate-refinements 8
```

Wide ML uses two threads as above. Also lower 4,096 tips to N in
large_broad_spr and compact_ranked, and 8,191 nodes to 2N-1 in
can_screen_lossless_spr on both sides. Prior generator, N tips, 256
species, N/256 copies, log2(N) levels, original start tree,
--dtl-parameters dtl.json as initialization, --max-wall-seconds 1800.

DNA N=1,024, 96 sites, no restart. Six scans stored 150 panels
(1,429,440 bytes total). Boundary round 5, main 4 and positive start 12
replayed 4,157,464 SPRs plus 2,044 NNIs each after fit gains 0.00619789,
0.000222249 and 0.000791171. Main branch gain 0.000170730. Zero hits
in 78 panels, 12,472,392 positions. Both stopped on
free-rate-small-continuous-gain, 40,799,552 charges, 234 calls,
J = -34278.61446588089, T=L=eta=0.

Restart requested, same alignment. Seed both with DNA A's tree, D/T/L,
frequencies, exchangeabilities, R4 rates and weights (17 digits).
No split attempted. Main fit gain 1.05107e-6, branch gain 3.63435e-6.
Three scans, 75 panels stored, 78/78 misses (12,472,394 positions).
Same stop, 26,134,534 charges, 156 calls, J = -34278.61423173255.

With original gates, `examples/family.{dna,aa}.fasta` used one worker.
Both settings matched (18,816 DNA, 9,948 LG). No split. Two-thread DNA
pairs with --max-cpu-seconds 600 or --memory-limit 512MiB matched.
Cache allowances track RSS. Adding restart to either limit gave exit 3.

All 11 supported pairs matched scores, model, Q, reconciliation, search,
budget stages, 78 common counters and tree, trace and quality bytes.
Run JSON and diagnostics differed only in argv[0], clocks and RSS-related
fields. Stdout equaled run JSON. Fresh reconciliation differences were zero.
Warnings matched (516 fixed, 260 wide ML, 9 examples). No missing runs,
timeouts or unexpected CLI exits.

## Checks and readout

Apply in fresh B via
`patch -p1 -F0 < benchmarks/streamed_spr/lossless_spr_replay_work.patch`.
CMake/CTest 3.31.8, BG = BEAGLE 615c85312953c7febffc0d79b213d060e5302412.

```sh
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$BUILD" --parallel 2
ctest --test-dir "$BUILD" --parallel 1 --output-on-failure
```

A and B passed 88/88 native tests, zero skips (1387.29/1858.54 s,
build jobs 2/1). Draft also 88/88. Each had the same 100 compiler
warnings and one CMP0054 notice. Restart contract tested acceptance.
Both git apply and patch matched tested files, 17 hunks without offsets
or fuzz. spr_boundary checked 8,192 DNA and two gapped 120,000-position
LG panels against full scores, order, clipping, floors, one-ULP model
changes, nonfinite scores, capacity, CPU, memory and wall interruption.

Mixed ASan/Release builds flagged libc++ containers twice. A baseline
probe found filled moves marked inaccessible before replay.
Consistent Release and ASan/UBSan core builds passed the same audit.
Independent scorers matched 160k seed and 480k panel positions (44,266
scores, 435,734 drops). Changed floors left 21,886 extra scores. All
drops checked against full scores.

Compare phases.spr_midpoint_scoring.calls and inclusive_seconds,
spr_candidates (both cursors) and spr_dominated_bounds. B's
`counters.spr_replay_` totals span stages. scans, stored, bytes and
unsaved track capture.
rescans and invalidated count passes. rate_changes (R4 rates or weights),
basis_changes and dtl_changes (includes eta) can overlap. panels and
positions include seed and misses on replay. Read `hits` as skipped calls,
`avoided` as their positions, `scores` as restored scores. The rest were
screened. fitted, missing and floor_misses count panel misses after
admission. Charges stay intact.
