# Exact pattern work in GTR+R4 and LG+R4 fits

25 December 2026 JST · aioi 0.1.62-dev · 1f448f68 · M1/M4/M6
· [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15 · RQ-08–12

**Fit wall and CPU times fell in all 18 measured fixed-tree pairs on Apple
silicon.** Median paired wall reductions were 24.9–27.8% on DNA
and 17.2–29.5% on protein. All six evaluation-limited CLI pairs returned
the same fitted model, objective and tree. Intel performance is still open.

On Skew AA, fitting fell from 71.91 to 53.34 s. Branch optimization
changed from 52.98 to 52.82 s and final verification from 7.45 to 7.42 s.
On Skew DNA the unchanged branch phase also fell from 21.27 to 19.83 s.
Load variation may explain part of the larger DNA difference. CLI peak
RSS rose in five pairs, by at most 27 MiB.

## What changed

A is the supplied snapshot plus [the transfer and η handoff](../../benchmarks/streamed_spr/transfer_handoff_eta.patch).
B adds only [this trial](../../benchmarks/streamed_spr/fitted_model_work.patch).
Neither arm uses `dtlx_fitted_handoff`. The [Linux study](refine-linux-20261225.md)
already includes grouped projections and DNA forest scheduling. Its timings
do not enter these pairs.

The [earlier stencil experiments](r4-score-trajectories-20261123/free-rate-stencil.md)
changed slopes and sometimes the budgeted endpoint. Changing a FreeRate
weight or rate can change **all** four effective rates through normalization.
Even unchanged rates can accompany a different Q. Repeated categories still
get their own scores and weights. This trial changes the cost of a pruning
pass. It preserves the central differences, line search, scalar refinement,
evaluation charges, deadline polls, incumbent restoration and final check.

* **Class planning** uses a reusable open-addressed table for up to 4,096
  patterns per band. A node ID distinguishes generations. Full tip masks
  or both 32-bit child IDs determine equality, even after a hash collision.
  The first occurrence still assigns each class number. The table holds
  at most 8,192 slots, 192 KiB here. Wider bands and allocation failure
  keep the original map.
* **DNA** combines the two incoming projections in each class, normalizes
  as before and projects that class up its unique parent edge in the
  same loop. Each live buffer now holds the projected value for
  its sole consumer, including across a worker boundary. The root keeps
  ordinary partials. A single observed state selects a column and ambiguous
  masks sum selected columns in order. One product ≥ 2⁻⁶⁴ proves the existing
  deferred-scaling threshold has been met. Other rows retain the maximum test.
  Transition misses above 10⁻⁸ at finite distance reuse the first spectral
  product across four destinations without a heap allocation. Cache keys
  reset per score and worker. Zero and short distances keep the original
  transition routine. Zero rates retain identity pruning. Any log category
  disables projected storage for the entire score.
* **Protein** can divide one full postorder into a forest and its complement
  even without a balanced single subtree. Per-category latches protect the
  dependent ancestors. More than 64 joins, a critical path estimate above
  56%, no join or allocation failure sends that plan back to two site bands.
  Grouped LG projections combine 20 states in five vectors, reducing their
  maximum before the same division and log-scale addition. On ordered GCC
  x86-64 two internal rows reuse each loaded transition column. Each output
  still sums 20 terms in ascending order. Odd tails and masks keep the
  earlier projection. Pattern order at the root is unchanged.

## Dispatch

The compact fitter still requires a supported rooted four-category FreeRate
model without +I, an eligible backend, no site blocking and no explicit
memory budget. These runs used shared native double precision with eight
requested workers. An eight-worker split requires ≥8,192 tips and ≥128
patterns. The forest extension uses the existing ordered Release controls, eight
requested threads, a shared root, no CPU limit and at most 2,048 patterns.
DNA retains the 512-pattern lower bound for the forest. Apple LG also
requires more than 5,120,000 tip × pattern cells. Smaller Apple LG fits
keep the previous admission rules. The new DNA storage needs one band,
parallel pruning, ≥8,191 nodes, ≤2,048 patterns and ordered FP controls.
On x86 it additionally requires an active forest and runtime AVX.
Apple can also use it in the two four-worker gradient replicas.

The targeted Linux build uses GCC 13 Release, AVX enabled at build and run
time, default FP controls and `-ffp-contract=off`. Verify `AIOI_LG_BRANCH_PROFILE_RELEASE=1`
and `AIOI_NATIVE_AVX20_ENABLED=1` on the likelihood compilation. Other builds may use different
kernels. In the target eight-thread Linux configuration the compact eight-worker
workspace scores one model at a time. The independent two-model gradient
dispatch in the DNA runs here is specific to Apple.

A separate instrumented copy of the five-evaluation fixed-tree probe
confirmed projected DNA and grouped LG on all six starts. The table gives
internal class rows per category across the active bands. These counts
refer to `start.nwk`, before CLI branch optimization.

| Input | Rows A / B | B producer nodes | B dependent ancestors |
|---|---:|---:|---:|
| Mosaic DNA | 3,050,598 / 3,050,598 | 10,051 | 7 |
| Skew DNA | 3,126,622 / 3,126,622 | 9,839 | 10 |
| X1-B DNA | 2,502,879 / 2,502,879 | 10,127 | 15 |
| Mosaic AA | 2,834,859 / 2,834,859 | 10,049 | 9 |
| Skew AA | 3,034,965 / 2,819,924 | 9,949 | 12 |
| X1-A AA | 2,263,452 / 2,263,452 | 9,982 | 10 |

Only Skew AA initially used two bands in A. Its 384-pattern halves both
visited 19,998 edges for each rate. B made 79,992 transition requests per
four-rate score instead of 159,984, before cache hits. The standard profile
counts logical edges and cannot measure this duplication.

## CLI at a common evaluation ceiling

One fresh process per arm per case, no CLI warm-up. The first block
ran A on Mosaic DNA, Mosaic AA, X1-B DNA and X1-A AA, then B in the same
order. Some runs overlapped local builds, tests and diagnostic probes.
After the separate fixed-tree series, Skew AA and Skew DNA each ran BA
sequentially. The four earlier pairs show observed costs under varying
load. They cannot isolate an end-to-end speedup.

Wall runs from launch through process exit. CPU is user plus system time.
Peak RSS uses Darwin `wait4` bytes divided by 2²⁰. Values show A / B.
Δ is 100 × (B/A − 1). These are individual observations on a shared host.

| Case | Wall s | Δ wall | CPU s | Δ CPU | Peak MiB |
|---|---:|---:|---:|---:|---:|
| Mosaic DNA | 50.52 / 48.03 | -4.9% | 166.71 / 155.90 | -6.5% | 3449.9 / 3451.9 |
| Skew DNA | 53.92 / 44.40 | -17.6% | 202.60 / 165.66 | -18.2% | 3451.8 / 3469.6 |
| X1-B DNA | 58.96 / 57.01 | -3.3% | 220.94 / 203.45 | -7.9% | 3586.6 / 3613.3 |
| Mosaic AA | 167.14 / 148.45 | -11.2% | 813.45 / 730.47 | -10.2% | 5614.8 / 5632.2 |
| Skew AA | 140.45 / 121.52 | -13.5% | 764.63 / 622.18 | -18.6% | 5634.3 / 5630.9 |
| X1-A AA | 181.57 / 166.05 | -8.5% | 901.67 / 835.60 | -7.3% | 5610.6 / 5616.3 |

Each process reached one `sequence_parameter_fit`. The next table gives
inclusive wall seconds. Gradient and line-search scopes can nest inside
scalar refinement. Calls give gradient builds, line searches and independent
trial dispatches, respectively. A line search can evaluate several points.

| Case | Fit s | Δ fit | Gradient s | Line search s | Scalar s | Calls in each arm |
|---|---:|---:|---:|---:|---:|---:|
| Mosaic DNA | 15.62 / 13.40 | -14.2% | 10.07 / 8.51 | 1.89 / 1.53 | 3.86 / 3.71 | 38 / 38 / 518 |
| Skew DNA | 21.11 / 13.60 | -35.6% | 13.49 / 8.42 | 3.53 / 2.33 | 6.16 / 4.65 | 47 / 47 / 560 |
| X1-B DNA | 21.81 / 18.99 | -12.9% | 16.83 / 14.44 | 1.58 / 1.34 | 5.34 / 5.19 | 78 / 76 / 854 |
| Mosaic AA | 83.44 / 71.06 | -14.8% | 52.96 / 44.88 | 21.17 / 18.28 | 8.56 / 7.60 | 38 / 38 / 0 |
| Skew AA | 71.91 / 53.34 | -25.8% | 47.59 / 35.24 | 14.64 / 11.22 | 9.25 / 6.62 | 34 / 34 / 0 |
| X1-A AA | 90.80 / 76.82 | -15.4% | 72.41 / 61.27 | 9.94 / 8.38 | 8.05 / 6.91 | 61 / 60 / 0 |

All 12 processes returned feasible exit 6 on the evaluation limit.
No failures, missing pairs or wall expirations. The automatic 0.975
boundary deadline was never reached. The boundary used 491,520 evaluations.
Main started but never began a joint refit. The table reports actual
search charges. The CLI separately verified each incumbent once on a fresh
sequence and reconciliation backend with an absolute objective tolerance
of 10⁻⁷. These are partial fits.

All six pairs matched exactly on sequence, reconciliation, joint score,
fitted parameters, search ledger, 78 timing counters and call counts for
82 phases. The length-bearing Newick, ordered trace and species-quality
table matched byte for byte. The run and diagnostics JSON differed only
in path arguments, elapsed times and peak RSS. Each had the same 1,005
warnings as its mate, including the 1,000 complete-detection notices.
J is log sequence plus log summed reconciliation with zero parameter prior.

| Case | Charged | Branch updates | Trace rows | Sequence | Joint | Final reconciliation difference |
|---|---:|---:|---:|---:|---:|---:|
| Mosaic DNA | 655360 | 32705 | 8 | -4955811.720453409 | -4985473.967630158 | -1.82e-11 |
| Skew DNA | 655360 | 32498 | 8 | -4887035.978560730 | -4926210.949368796 | -7.28e-12 |
| X1-B DNA | 655359 | 44491 | 6 | -6658678.811620508 | -6696672.616042985 | 0 |
| Mosaic AA | 655360 | 34231 | 7 | -4267989.894289214 | -4297652.141462999 | -1.09e-11 |
| Skew AA | 655360 | 34312 | 7 | -4195601.421388176 | -4234784.374152482 | -7.28e-12 |
| X1-A AA | 655359 | 48772 | 6 | -4190392.833010650 | -4228513.391855997 | 0 |

## Fixed-tree repeats

The [existing probe](../../benchmarks/cpu_budget_r4/model_fit_probe.cpp)
calls the same initial `ParameterEstimator::fit_sequence` on the supplied
branches with reconciliation off. It measures elapsed and process CPU
seconds inside the fit. Peak RSS covers the whole process including the
independent BEAGLE check. This probe isolates parameter work and uses a
different tree state and budget from the CLI.

Each case ran one AB warm-up pair followed by BA, AB, BA in fresh sequential
processes. Values are arm medians and maximum RSS across measured runs.
Δ uses the median of the three within-pair ratios. Wins count lower B wall
and CPU times out of three. Warm-ups enter correctness checks only. Execution
order was Mosaic DNA, Mosaic AA, X1-B DNA, X1-A AA, Skew DNA and Skew AA.

| Case | Fit wall s | Δ wall | Fit CPU s | Δ CPU | Wins wall / CPU | Peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| Mosaic DNA | 1.843 / 1.293 | -27.8% | 7.297 / 5.802 | -20.5% | 3 / 3 | 6784 / 6792 |
| Skew DNA | 1.810 / 1.326 | -26.5% | 7.309 / 6.085 | -16.7% | 3 / 3 | 6817 / 6785 |
| X1-B DNA | 1.370 / 1.026 | -24.9% | 5.386 / 4.483 | -16.8% | 3 / 3 | 4957 / 4970 |
| Mosaic AA | 2.020 / 1.661 | -17.2% | 12.551 / 11.231 | -10.5% | 3 / 3 | 10630 / 10607 |
| Skew AA | 2.309 / 1.625 | -29.5% | 15.268 / 11.108 | -27.2% | 3 / 3 | 10611 / 10645 |
| X1-A AA | 1.535 / 1.160 | -24.8% | 8.811 / 7.686 | -13.0% | 3 / 3 | 5953 / 5941 |

The 48 processes all passed, including 12 warm-ups. Each reached its
evaluation limit and returned a partial fit with eight workers and classes.
All eight outputs per case matched after removing the two clocks, including
the entire Q, rates, weights, fitted score and independent score. The
verification column shows the absolute difference from fresh BEAGLE on
the fitted parameters. The probe tolerance was 10⁻⁷.

| Case | Sequence | Absolute verification difference | Pair 1 wall s | Pair 2 wall s | Pair 3 wall s |
|---|---:|---:|---:|---:|---:|
| Mosaic DNA | -6577075.325692160 | 9.31e-10 | 1.843 / 1.293 | 1.880 / 1.358 | 1.572 / 1.226 |
| Skew DNA | -6507044.247237925 | 9.31e-10 | 1.979 / 1.489 | 1.810 / 1.312 | 1.806 / 1.326 |
| X1-B DNA | -6936087.007669227 | 0 | 1.370 / 1.019 | 1.357 / 1.026 | 1.372 / 1.030 |
| Mosaic AA | -5356821.611314591 | 0 | 2.020 / 1.759 | 2.005 / 1.661 | 2.031 / 1.645 |
| Skew AA | -5274510.506159201 | 0 | 2.322 / 1.852 | 2.309 / 1.625 | 2.305 / 1.625 |
| X1-A AA | -4352947.325806671 | 9.31e-10 | 1.535 / 1.155 | 1.520 / 1.166 | 1.667 / 1.160 |

## Reproduction

The scratch builds used macOS 27.3.1 arm64, AppleClang 21.0.0,
CMake 3.31.8 and local CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. No core binding.
The six approved inputs have 10,000 tips and 1,000 species, with 1,536
distinct DNA patterns or 768 AA patterns. Mosaic and Skew have about
3.6% gaps. Both X1 controls are ungapped. Verify the archive SHA-256
`fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`
before extraction. The local Python 3.12.16 runner admitted 30 unique regular
files with two-component relative paths and no parent references and used
the tar data filter. Truth files stayed out of inference.

Start with the clean snapshot in A and a fresh destination for B.
`PATCHES` names the supplied benchmark directory. Both trees must give
`bb91932a8414d59e2fd148fc1ceb6ea791f3d6a1ddb9a45f68349e6c54753149`
for `src/search/nni.cpp` and
`9dd73e143e162758942acd5deba37c97c453d9115b5a17f6affa0d9fe26cec01`
for `src/cli/analysis.cpp`.

```sh
set -e
(cd "$A" && patch -p1 -F0 < "$PATCHES/transfer_handoff_eta.patch")
cp -R "$A" "$B"
(cd "$B" && patch -p1 -F0 < "$PATCHES/fitted_model_work.patch")
cmake -S "$SRC" -B "$BUILD" -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
  -DAIOI_BEAGLE_SOURCE_DIR="$BG"
cmake --build "$BUILD" --parallel 4
ctest --test-dir "$BUILD" --output-on-failure --parallel 4
c++ -std=c++20 -O3 -DNDEBUG -I"$SRC/include" \
  "$SRC/benchmarks/cpu_budget_r4/model_fit_probe.cpp" "$BUILD/libaioi_core.a" \
  -Wl,-rpath,"$BUILD/lib" -L"$BUILD/lib" -lhmsbeagle -o "$BUILD/probe"
```

Use each source and its own build directory. The A build targeted `aioi`
and the B build included all native tests. From the extracted input root,
use the default arm of the supplied `etahour` plan with the evaluation ceiling
changed to 655,360 and fresh output paths. Use `dna`, `GTR+R4`, 112 for DNA
and `aa`, `LG+R4`, 18 for protein as TYPE, MODEL and LIMIT respectively.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
rc=0
"$BUILD/aioi" infer --species-tree "$DIR/species.nwk" --gene-tree "$DIR/start.nwk" \
  --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
  --datatype "$TYPE" --model "$MODEL" --reconciliation DTLX --parameter-mode ml \
  --threads 8 --seed 0 --root-search all --root-support off --traceback-mode off \
  --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-batching on --nni-batching positive-start --sequence-seed off --x-rate auto \
  --max-evaluations 655360 --max-rounds 100000 --max-wall-seconds 3600 \
  --profile-timing "$OUT/timing.json" --prefix "$OUT/test.aioi" \
  --progress-log "$OUT/progress.jsonl" --progress-interval 10 \
  --freerate-scale-step off || rc=$?
test "$rc" -eq 6
"$BUILD/probe" "$DIR/alignment.fa" "$DIR/start.nwk" "$TYPE" "$LIMIT" 8 classes
```

## Checks and limits

* The 27-hunk patch has SHA-256
  `b1390cd3da5a3a6a209629cd1622fb091e014bf03f4b5d5ff26a82459377acef`.
  Adding context resolved a reverse-application line shift in the first
  zero-context diff. Forward and reverse application now reproduce all 229
  files under `src`, `include` and `tests` byte for byte in both directions.
* The candidate passed **86/86 native Release CTests**, including allocation
  recovery, budgets and the expanded forest test. Both builds emitted the
  same 100 warning diagnostics. The test compares one and eight workers
  on an uneven 8,192-tip tree for both alphabets. It includes gaps,
  ambiguous masks, zero and short edges, tied and zero rates, two
  seven-evaluation stops and a single-probe stop.
* Scratch comparisons checked all DNA fast transition misses against the
  original routine byte for byte over 32 evaluations on the three starts
  and the Mosaic DNA CLI output tree. Separate ASan/UBSan checks matched
  100 class layouts across 1–5,000 patterns including the 4,096 boundary.
  The initial mixed-instrumentation harness reported a container overflow
  in the baseline postorder vector and 51 symbolizer warnings. Rebuilding
  the traversal, parser and harness together with both sanitizers passed
  without disabling checks.
* Direct checks matched 2,550,240 scalar values per arithmetic variant
  including identity, zero rows, odd tails and both scaling modes. The
  harness used Arm vector operations to exercise the AVX lane arithmetic.
  AppleClang also cross-compiled a scratch x86-64 translation unit with
  the guarded kernels selected. Neither check measures GCC or Xeon speed.
* This is an independent trial. Linux execution on eight physical Xeon
  6966P-C cores, the broader suite, standing five-method refresh and
  implementation status belong to integration. No convergence, matched
  wall-budget or time-to-quality claim follows from these runs.
