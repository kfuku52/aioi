# Branch coordinate verification on gapped FreeRate trees

26 December 2026 JST · aioi 0.1.62-dev · supplied snapshot `b83bdcee` · [independent patch](../../benchmarks/streamed_spr/branch_verify_bands.patch) · [specification 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16 · M1/M4/M6 · RQ-08–12, RQ-16–17

**The strongest local result was on LG+R4.** Across four measured pairs per case, median paired coordinate verification time fell 40.76% on Mosaic AA and 22.35% on Skew AA. Process CPU fell 10.40% and 8.23%. Each case won only two of four whole-process wall comparisons. GTR+R4 had mixed results, including a 12.16% paired wall increase on Mosaic DNA. Treat the patch as a candidate for paired Linux testing. All new timings are from the shared Apple host.

**20/20 pairs matched** on scientific results, exact evaluation charges, lengths, trace, stops and RF. All 40 searches returned feasible partials at the evaluation cap, exit 6, with zero missing runs, errors or timeouts. The 32,768 ceiling isolates early branch work. It does not reach SPR or establish a gain over a complete search.

Patch SHA-256 `6d40e40fc6d6be3524cd92aaae675738acbf113a5cd9ed1ec32db7f8c81a96c8`. Local CLI SHA-256 prefixes are `de1a6d05c324` for A and `37659d609c83` for B.

## Matched CLI work

The [stable command](handoff-linux-20261225.md#builds-and-reproduction) used the supplied gapped starts, ML DTLX with automatic η, no guide, radius-four adaptive staging, eight aioi threads and one OpenMP and BLAS thread. I changed the evaluation ceiling to **32,768** and retained 100,000 rounds and a 3,600 s wall ceiling. There are 10,000 genes and 1,000 species per case. Every column is a distinct pattern, 768 for LG+R4 and 1,536 for GTR+R4.

A is the supplied snapshot. B is that snapshot with only this patch applied. The host was shared Darwin 27.3 arm64, AppleClang 21.0.0, CMake 3.31.8 Release, default flags and no affinity binding. There was one fresh process per arm, with no concurrent timing jobs from this experiment. A local Python 3.12.16 parent measured monotonic elapsed time through exit and obtained user plus system time and maximum RSS in bytes from `wait4`. Phase seconds are inclusive wall times from `--profile-timing`. Branch time includes coordinate verification. Whole-process time also includes initialization, independent checks, diagnostics and reporting.

The case order in each block was Mosaic AA, Skew AA, Mosaic DNA, Skew DNA. Within each case the warm-up order was AB for Mosaic and BA for Skew. The four measured blocks reversed the preceding order each time. Only the warm-up times are excluded. The summary tables give medians in seconds and the largest observed peak RSS per arm in GiB. Relative changes use the median of the four **paired** B/A ratios. Positive savings mean less time. Four pairs cannot separate small effects from host load.

There were 32,040 coordinate verifications per arm including warm-ups. All CLI reports contained the same 1,005 warnings within each case, including 1,000 species-specific notices for assumed complete detection. No process wrote to stderr.

| Case | Wall s A / B | Saved · wins | CPU s A / B | Saved · wins | Peak GiB A / B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic AA | 20.53 / 19.91 | +2.45% · 2/4 | 38.25 / 35.27 | +10.40% · 3/4 | 5.435 / 5.449 |
| Skew AA | 24.37 / 23.32 | +4.86% · 2/4 | 39.50 / 36.22 | +8.23% · 4/4 | 5.441 / 5.459 |
| Mosaic DNA | 12.39 / 13.76 | −12.16% · 2/4 | 24.50 / 24.35 | +1.26% · 2/4 | 3.304 / 3.303 |
| Skew DNA | 12.00 / 12.29 | +2.75% · 3/4 | 23.59 / 24.82 | −0.76% · 1/4 | 3.326 / 3.305 |

| Case | Branch s A / B | Branch CPU s A / B | Verify s A / B | Verify saved · wins | All sequence evaluations s A / B |
| --- | ---: | ---: | ---: | ---: | ---: |
| Mosaic AA | 3.425 / 2.685 | 11.196 / 7.718 | 2.260 / 1.465 | +40.76% · 3/4 | 13.611 / 12.563 |
| Skew AA | 6.643 / 4.778 | 12.918 / 9.206 | 5.213 / 3.166 | +22.35% · 3/4 | 16.845 / 15.979 |
| Mosaic DNA | 1.911 / 1.739 | 3.265 / 2.940 | 1.058 / 0.904 | +15.76% · 3/4 | 2.744 / 2.617 |
| Skew DNA | 1.416 / 1.476 | 3.535 / 3.455 | 0.775 / 0.812 | +11.53% · 2/4 | 2.496 / 2.649 |

Verify is `branch_coordinate_verify`. The wider `sequence_evaluate` phase also includes work outside the sweep. Branch CPU is an estimate from process CPU snapshots at `initial` and `branches`, differenced within each of the two stages and added. Process CPU in the first table comes directly from the operating system.

<details>

<summary>All measured pairs in order</summary>

| Block | Case | Order | Wall s A / B | CPU s A / B | RSS GiB A / B | Verify s A / B |
| ---: | --- | --- | ---: | ---: | ---: | ---: |
| 1 | Mosaic AA | BA | 25.04 / 18.72 | 41.79 / 33.63 | 5.435 / 5.449 | 6.737 / 1.325 |
| 1 | Skew AA | AB | 19.78 / 24.69 | 39.28 / 36.69 | 5.439 / 5.459 | 2.643 / 3.648 |
| 1 | Mosaic DNA | BA | 13.04 / 18.32 | 24.22 / 25.47 | 3.304 / 3.303 | 1.529 / 2.087 |
| 1 | Skew DNA | AB | 12.20 / 11.67 | 23.03 / 23.07 | 3.305 / 3.302 | 0.606 / 0.651 |
| 2 | Mosaic AA | AB | 20.79 / 34.34 | 37.75 / 39.14 | 5.435 / 5.444 | 2.285 / 2.999 |
| 2 | Skew AA | BA | 26.30 / 22.61 | 39.72 / 36.19 | 5.440 / 5.450 | 4.199 / 2.684 |
| 2 | Mosaic DNA | AB | 18.12 / 12.82 | 25.92 / 24.33 | 3.303 / 3.303 | 2.217 / 1.270 |
| 2 | Skew DNA | BA | 11.12 / 12.92 | 23.01 / 25.17 | 3.306 / 3.305 | 0.710 / 0.973 |
| 3 | Mosaic AA | BA | 20.26 / 16.82 | 38.74 / 31.14 | 5.435 / 5.444 | 2.186 / 1.019 |
| 3 | Skew AA | AB | 25.69 / 19.88 | 40.02 / 35.40 | 5.441 / 5.458 | 6.863 / 2.359 |
| 3 | Mosaic DNA | BA | 11.74 / 10.89 | 24.77 / 23.03 | 3.303 / 3.303 | 0.560 / 0.538 |
| 3 | Skew DNA | AB | 11.80 / 11.66 | 24.15 / 24.48 | 3.326 / 3.303 | 0.841 / 0.586 |
| 4 | Mosaic AA | AB | 18.82 / 21.10 | 37.38 / 36.91 | 5.433 / 5.445 | 2.235 / 1.605 |
| 4 | Skew AA | BA | 23.05 / 24.04 | 39.22 / 36.25 | 5.440 / 5.451 | 6.227 / 5.690 |
| 4 | Mosaic DNA | AB | 11.17 / 14.70 | 23.53 / 24.38 | 3.303 / 3.302 | 0.586 / 0.424 |
| 4 | Skew DNA | BA | 24.04 / 18.08 | 27.01 / 26.44 | 3.305 / 3.302 | 2.137 / 1.274 |

</details>

### Where the measurements disagree

* **LG** used less estimated branch CPU in all eight measured pairs. Median paired reductions were 34.92% on Mosaic and 28.03% on Skew. Peak RSS increased by about 14 and 18 MiB respectively. The Apple build can now allocate up to 12 MiB of projections. RSS also includes the other search and verification workspaces.
* **Mosaic DNA** used less estimated branch CPU in 4/4 pairs but more process wall time in blocks 1 and 4. In those two pairs wall increased 5.29 and 3.53 s. The unchanged final verification and parameter diagnostics phases together increased 3.69 and 3.22 s. The branch phase itself changed by +0.82 and −0.19 s. This variability prevents attributing the whole-process difference to pruning.
* **Skew DNA** had two faster coordinate checks and two slower ones. The positive paired saving coexists with a higher B median because the ratio is computed within each pair first. Whole-process CPU increased in three pairs. A consistent DNA speed advantage remains unproven.

## Why this path

The production arm of the [Linux handoff](handoff-linux-20261225.md#matched-work) recorded the following inclusive seconds at a 2.4 million evaluation ceiling. These are historical observations from 25 December, one process per case. They locate the cost. The [six completed searches](handoff-endpoints-20261226.md) used different budgets and include substantial SPR work.

| Historical phase | Mosaic AA | Skew AA | Mosaic DNA | Skew DNA |
| --- | ---: | ---: | ---: | ---: |
| Branch optimization | 173.95 | 144.80 | 84.30 | 120.01 |
| Coordinate verification within it | 94.58 | 72.07 | 29.37 | 58.59 |

In `src/search/nni.cpp`, `search_joint` reserves a verification before taking trials. For a changed length it marks the edge and ancestors and calls `evaluate` with the same topology. This keeps the undated reconciliation term and calls `SequenceLikelihood::evaluate` for the candidate tree. On these inputs the CLI requests shared native partials. The branch scope, dependency tokens, pruning rows and worker team already survive adjacent coordinates. A cached edge prediction cannot certify the new incumbent.

In `src/sequence/likelihood.cpp`, a worker prunes each changed row over its band of patterns. Previously, a repeated pattern whose first occurrence belonged to a different worker was computed again at **every** occurrence in the current band. GTR could already integrate the root on the workers. LG still computed its root mixtures on the caller after every verification. AVX protein pruning already cached the unchanged child's transition product.

## What changes

* **Both alphabets** use a 64-entry table per changed row to find a completed local copy when the original representative is remote. A hit requires the same full representative index. A collision loses work savings only. The first local computation retains its global projection index. No worker reads a concurrent output from another band. Local copies include the scales. The temporary index array has room for 2,048 sites, 16 KiB on the tested ABI, plus 512 bytes for the table per worker.
* **LG** accumulates each child product in five vectors of four states before writing the result. On a hit, only the changing child needs a matrix product. A hit requires matching parent, model, repeat classes, child token, length bits and side. Changing sides triggers a fill. A fill writes the worker's own slice. A hit can read an earlier complete projection across bands. Slots die at branch-scope exit. The cache holds at most 32 slots within a 12 MiB projection budget, allowing 25 slots at 768 LG patterns. The ordered Apple path now uses it too. Failure to allocate the table or a projection leaves ordinary pruning available. A failed slot loses its side certificate.
* **LG root integration** uses the finished 80 partials and four scales per pattern in that worker's slice. It retains the ordinary log sum over categories. Only DNA can use the existing guarded x86 log-add shortcut. The caller waits, then multiplies each mixture by its pattern weight and sums in global order. No per-worker likelihood subtotals enter the sum.

The gate requires a dirty shared native branch scope, an internal root, four FreeRate categories, at least 4,096 taxa, eight requested threads, eight actual workers with ordered floating-point controls, no site blocking, no active memory or CPU limit and the actual root output last. GTR uses its existing opt-in at 512–2,048 patterns, including the x86 inexact-flag test. LG requires 513–2,048 patterns, the LG exchangeability table and four positive rates. Short packed protein rows and zero-rate protein mixtures retain the previous path. A wall limit is allowed.

The new dispatch requires the existing `AIOI_ORDERED_R4` build. The target uses the audited GCC 13 Linux x86-64 Release flags with AVX20 and ordered DNA rows. LG also checks AVX at runtime. AppleClang 21 arm64 uses the ordered Apple transition build. The ordinary row scheduler still requires at least five marked nodes and its existing path and pin limits. In particular, the 768-pattern x86 LG case cannot use the short LG exception above 32 marked nodes. Refused teams retain ordinary scoring. The patch leaves model fitting, candidate search, wide SPR, the edge optimizer and the evaluation ledger alone.

The objective, both endpoint trials, the 10⁻⁷ finite verification check, the 10⁻⁸ improvement test, rollback and deadline polls stay in place. `src/cli/analysis.cpp` still releases search storage and independently verifies feasibility and total objective to 10⁻⁷ with a new nonincremental CPU BEAGLE scorer and fresh dense reconciliation. Verification may stream sites in order. The CLI reports the verified score.

## Correctness and dispatch checks

The cap spends three quarters at the η-zero boundary and the remainder in main search. Each arm made two partial branch sweeps, kept η at zero, completed zero topology rounds and stopped on `max-evaluations`. There was one independent final verification per return. The 8,191-charge main stage on Skew AA respects the reserved verification slot. No seed, topology move, model fit, or timed handoff is credited with a saving here.

The audit required stdout to match the saved run and diagnostics, and compared the run objects after removing timing metadata and the binary name. It included model, rates, reconciliation state, scores, search, stage allowances, charges, warnings and stop. Each pair also matched on all timing call counts and counters, the raw ordered search trace, branch-labelled tree and used quality file. I recomputed both unrooted RF distances from nontrivial splits, checking 10,000 unique tips and 9,997 splits per tree. The absolute final reconciliation difference was at most 7.28 × 10⁻¹². The table gives RF to truth then start. Tree and trace columns are SHA-256 prefixes. J is the verified sequence log likelihood plus the log summed reconciliation likelihood, with zero prior.

| Case | Boundary + main | Checks / updates | J | RF | Tree | Trace |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Mosaic AA | 24,576 + 8,192 | 1,656 / 1,656 | −5322794.177503881 | 602 / 0 | `6631e9619d9d` | `6b4d520b187e` |
| Skew AA | 24,576 + 8,191 | 1,624 / 1,624 | −5251779.913582319 | 626 / 0 | `0fb044e60ced` | `91f6234d9c8a` |
| Mosaic DNA | 24,576 + 8,192 | 1,563 / 1,563 | −6530619.049376052 | 602 / 0 | `c6d8a615e2fc` | `d33a639a66fc` |
| Skew DNA | 24,576 + 8,192 | 1,565 / 1,565 | −6470395.891850528 | 626 / 0 | `f756e16eba0b` | `9e6b50eb9588` |

### Direct coordinate check

Separate scratch-only instrumentation printed each native verification score in hexadecimal and counted dispatched rows and local copies. The runs below are fixed-parameter, sequence-only controls. They have no role in the timing comparison. Keep the input files, datatype, model, thread count, seed, root support, traceback, SPR radius, timing, round and wall limits and outputs from the recipe below. Use `--reconciliation none --parameter-mode fixed --root-search fixed --topology-moves spr --max-evaluations 8192 --free-rate-rates .125,.5,1,2.375 --free-rate-weights 1,1,1,1`. Omit staging, both batching options, sequence seed, X rate and FreeRate scale step.

| Case | Exact coordinate scores | Eight-worker root folds | Pruned rows | Projection hits / fills | Remote occurrences | Local copies gained |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Skew AA | 411 / 411 | 411 | 6,970 | 6,568 / 252 | 411,437 | 228,756 |
| Mosaic DNA | 384 / 384 | 384 | 5,757 | 5,255 / 231 | 1,288,673 | 1,039,361 |

Counts of copies refer to row-pattern positions, each covering four categories. All four processes returned verified partials. An earlier instrumentation pass caught a stale scratch object because it reported no new dispatches. Rebuilding the changed source and requiring eight band records per verification resolved it. Two preliminary fixed-mode launches had already exposed missing rates and an ML-only seed flag. Both command errors were corrected before collecting evidence.

A separate fault run threw `std::bad_alloc` once at worker preparation, once at projection table allocation and once at slot growth in the same Skew AA control. All three faults fired. The first check used serial pruning and the other 410 used eight workers. All 411 hexadecimal scores, tree bytes, trace and ledger matched the original control. These were injected exceptions in scratch. Physical memory exhaustion remains untested.

### Regression coverage

The new test extends `large_native_workspace_correctness` with 4,096 tips, 521 patterns in 558 columns, uneven bands, repeated and ambiguous states, gaps, table collisions and starting lengths of 0, 10⁻¹¹ and 10. A synthetic wall clock cuts off the branch sweep. It compares one worker with eight, eight under a CPU budget, four and eight again on the same owner. It requires identical verified likelihoods, trace, lengths, charges and updates, checks the ordinary native root, releases the workspace and rescores with independent BEAGLE in 64-pattern blocks.

The baseline CLI build and complete candidate Release build succeeded with 100 compiler warnings apiece, 33 in the scorer. Both builds emitted the same warnings with the same counts. Patched CTest passed **41/41 native** in 48.01 s and **4/4 reference** in 6.51 s with zero failures, skips or CTest warnings. All 21 specification manifest entries matched. Forward and reverse application with `-p1 -F0` reproduced both files byte for byte with no offsets or fuzz.

For the baseline CLI alone use `--target aioi` on the build command. Run the focused native checks on the patched build, then enable development references with a Python containing NumPy, SciPy and jsonschema. For the local measurements I used the same Release settings as below with the default Apple compiler and no custom flags. Enabling reference tests left the binary hash unchanged.

```sh
checks='^(cpu_budget_correctness|memory_budget_(contract|correctness)|streaming_allocation_recovery|native_leaf_projection_exact|sequence_.*|native_workspace_correctness|large_native_workspace_correctness|shared_root_correctness|edge_exact_regression|optimizer_workspace_correctness|model_start_correctness|aa_correctness|model_correctness|timing_.*|spr_boundary|spr_stream_correctness|spr_public_compatibility|parameter_bounds_correctness|beagle_.*|mad_rooting_correctness|progress_contract|analysis_contract|ml_bounds_contract|rate_reuse_correctness|dtlx_cache_failure)$'
ctest --test-dir "$BUILD_B" --parallel 4 --no-tests=error --output-on-failure -R "$checks"
cmake -S "$SRC_B" -B "$BUILD_B" -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DPython3_EXECUTABLE="$PY"
cmake --build "$BUILD_B" --parallel 4
ctest --test-dir "$BUILD_B" --parallel 4 --no-tests=error --output-on-failure \
  -R '^(aa_cli_independent|free_rate_independent|model_transfer|native_directional_codon)_reference$'
```

## Reproduction on Linux

Use two clean copies of the same snapshot and separate fresh Release build directories. Apply the patch only to B. Set `BEAGLE` to source revision `615c85312953c7febffc0d79b213d060e5302412`. For the target use GCC 13.2 x86-64, default SIMD and eight physical cores on one Xeon 6966P-C. The [Linux build instructions](handoff-linux-20261225.md#builds-and-reproduction) explain the include flag. Check for `AIOI_LG_BRANCH_PROFILE_RELEASE=1`, AVX20 and ordered row support in the build and AVX on the host.

```sh
set -eu
(cd "$SRC_B" && patch -p1 -F0 < "$PATCH")
export CXX=g++ CXXFLAGS=-I/usr/local/include
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
build_arm() {
    cmake -S "$1" -B "$2" -DCMAKE_BUILD_TYPE=Release \
      -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE" -DBUILD_TESTING=ON \
      -DAIOI_ENABLE_REFERENCE_TESTS=OFF
    cmake --build "$2" --parallel 4
}
build_arm "$SRC_A" "$BUILD_A"
build_arm "$SRC_B" "$BUILD_B"
```

Use the four gapped case directories from the [verified inventory](handoff-linux-20261225.json) under `DATA`. Archive SHA-256 is `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0`. Check it before extraction into empty scratch. Reject absolute paths, traversal, duplicate paths, links and nonregular entries and use the Python 3.12 data filter. All 30 input hashes matched locally. `truth.nwk` is for assessment only.

Choose eight allowed CPU IDs on distinct physical cores in `CORES`. Use absolute paths and a fresh output directory for each invocation. Set `OUT` to an existing empty directory. These examples run one warm-up pair per alphabet. For the comparison, run both arms on all four cases in the order above.

```sh
run_branch() {
    bin=$1
    dir="$DATA/$2"
    type=$3
    model=$4
    dst="$OUT/$5"
    mkdir "$dst"
    rc=0
    /usr/bin/time -f '%e %U %S %M' -o "$dst/time" \
      taskset -c "$CORES" "$bin" infer \
      --species-tree "$dir/species.nwk" --gene-tree "$dir/start.nwk" \
      --mapping "$dir/mapping.tsv" --alignment "$dir/alignment.fa" \
      --datatype "$type" --model "$model" --reconciliation DTLX \
      --parameter-mode ml --threads 8 --seed 0 --root-search all \
      --root-support off --traceback-mode off --topology-moves spr \
      --spr-radius 0 --spr-staging radius4-adaptive --spr-batching on \
      --nni-batching positive-start --sequence-seed off --x-rate auto \
      --max-evaluations "${CAP:-32768}" --max-rounds 100000 \
      --max-wall-seconds 3600 --freerate-scale-step off \
      --profile-timing "$dst/timing.json" --prefix "$dst/aioi" \
      --progress-log "$dst/progress.jsonl" --progress-interval 10 \
      > "$dst/stdout.json" 2> "$dst/stderr" || rc=$?
    printf '%s\n' "$rc" > "$dst/exit"
    test "$rc" -eq 6
    cmp "$dst/stdout.json" "$dst/aioi.run.json"
}
run_branch "$BUILD_A/aioi" mosaic-dna dna GTR+R4 warm-A-mosaic-dna
run_branch "$BUILD_B/aioi" mosaic-dna dna GTR+R4 warm-B-mosaic-dna
run_branch "$BUILD_B/aioi" skew-aa aa LG+R4 warm-B-skew-aa
run_branch "$BUILD_A/aioi" skew-aa aa LG+R4 warm-A-skew-aa
```

GNU time reports elapsed, user and system seconds and peak KiB. For the longer follow-up use `CAP=2400000` separately. Retain every result and check the stop, actual stage charges, fitted state, objective, tree with lengths, ordered trace and RF before comparing times. A reached wall limit can change the work. A common ceiling alone cannot establish equal work.

## What I rejected and what remains

An earlier implementation called the outside-message projection helper inside the LG row loop. In a separate run of this protocol with two measured blocks and one warm-up, all 12 pairs matched scientifically. All 24 processes were budget-limited. Whole-process CPU rose in both measured pairs for both protein cases. Median paired increases were 8.08% on Mosaic AA and 18.86% on Skew AA. The Apple object code showed scalar loads and stores for each intermediate state sum. The submitted version uses five four-double accumulators and publishes only completed products. The ordered Apple build rounds the first 16 products separately and fuses the final four. The ordered x86 build keeps multiply and add separate throughout. The two campaigns experienced different host load and are not pooled.

This submission is an independent patch. It does not change production source in this copy. The parent run owns the Linux comparisons, full suite, five-method refresh and implementation status. No Linux speedup, convergence, downstream SPR trajectory or 2.4 million evaluation equivalence is established here. No sanitizer runs were made. The enabled kernels depend on Release flags. The next comparison should retain the four gapped cases and both ungapped X1 controls, use matched physical cores and compare each return against its own unpatched arm.
