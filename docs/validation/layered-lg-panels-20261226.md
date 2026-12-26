# Guarded and reusable LG+R4 panels for streamed SPR

26 December 2026 JST · aioi 0.1.65-dev · snapshot `89289708` · M4/M6 ·
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16 ·
RQ-04–06, 08–12, 16–18, 20

**The combined trial reduced CPU time by 42.25% on Mosaic and 33.72%
on Skew** in paired 1,139,997-evaluation replays from the six-hour AA
returns. The four measured gappy pairs also used less wall time and peak
RSS. Skew's warm-up took longer on B. With only two repeats per case,
shared-host scheduling and substantial RSS variation, the magnitude
of the wall and memory changes is uncertain.

On fitted lossless X1-A the 4.96 million-position reader used 11.72%
less CPU, with mixed wall results and about 0.13 GiB more peak RSS.
The short positive-loss control retained its original scoring path and
all 78 counters. Its measured differences do not isolate the funding
check. There is no new full-round, end-to-end ML speed or Linux claim.
The [standalone patch](../../benchmarks/streamed_spr/layered_lg_panels.patch)
is for evaluation. The supplied production source is unchanged.

**Numerical limit.** Both builds exceeded the separate 10⁻⁷ nat
sequence-score tolerance on Mosaic and Skew by the same amounts.
The [independent checks](#independent-numerical-limit) traced this to
transition matrix precision. The paired results establish agreement
with the clean build on these inputs.

## Matched work on macOS

A is clean and B adds just this patch. Each 10,000-gene case has
1,000 species, 768 AA sites and 768 distinct patterns. Darwin 27.3.0
arm64, AppleClang 21.0.0, C++20 Release, eight requested workers,
one OpenMP and one OpenBLAS thread, shared machine without affinity.
Each process ran separately. Wall spans fork through exit on a monotonic
clock. CPU is child user plus system time from `wait4`. Peak RSS is
Darwin `ru_maxrss` bytes divided by 2³⁰. Midpoint is inclusive
`spr_midpoint_scoring` wall time. It overlaps other phases.

Entries are **A / B**. The order column gives launch order. Each case
had one warm-up per arm followed by two measured pairs in opposite
orders. Both gappy A warm-ups preceded the B build. For each gappy
case the B warm-up immediately preceded its measured pairs. Warm-ups
count for equivalence only. Saved is 100 × (1 − median of paired B/A).
Negative means more time or memory. No measured outlier was excluded.

| Case | Order | Wall s | CPU s | Peak GiB | SPR midpoint s |
| --- | --- | ---: | ---: | ---: | ---: |
| Mosaic | warm AB | 94.825 / 73.569 | 208.606 / 117.481 | 14.955 / 11.616 | 53.344 / 15.351 |
| Mosaic | BA | 121.809 / 84.246 | 208.357 / 122.553 | 12.368 / 9.756 | 70.487 / 17.521 |
| Mosaic | AB | 103.400 / 64.156 | 208.973 / 118.468 | 19.568 / 11.616 | 60.178 / 13.234 |
| Skew | warm AB | 87.789 / 106.016 | 230.983 / 145.791 | 17.109 / 11.572 | 45.958 / 31.134 |
| Skew | AB | 145.963 / 63.394 | 224.375 / 149.796 | 13.066 / 11.043 | 74.540 / 18.888 |
| Skew | BA | 125.929 / 63.810 | 228.904 / 150.601 | 12.874 / 11.570 | 66.991 / 17.299 |
| X1-A start | warm BA | 39.597 / 45.103 | 59.560 / 57.486 | 6.757 / 6.757 | 18.146 / 22.443 |
| X1-A start | AB | 30.080 / 28.557 | 59.348 / 57.234 | 6.757 / 6.758 | 15.226 / 14.362 |
| X1-A start | BA | 33.391 / 30.598 | 62.051 / 56.746 | 6.757 / 6.753 | 17.614 / 14.030 |
| X1-A fitted | warm AB | 50.877 / 39.879 | 102.326 / 92.030 | 6.787 / 6.919 | 46.166 / 30.106 |
| X1-A fitted | BA | 47.349 / 30.029 | 104.665 / 91.568 | 6.789 / 6.921 | 43.085 / 26.057 |
| X1-A fitted | AB | 45.157 / 47.093 | 106.037 / 94.451 | 6.790 / 6.914 | 40.131 / 41.939 |

| Case | Wall saved | CPU saved | Peak saved | Midpoint saved |
| --- | ---: | ---: | ---: | ---: |
| Mosaic | +34.40% | +42.25% | +30.88% | +76.58% |
| Skew | +52.95% | +33.72% | +12.81% | +74.42% |
| X1-A start | +6.71% | +6.06% | +0.02% | +13.01% |
| X1-A fitted | +16.15% | +11.72% | -1.89% | +17.51% |

### CLI searches with fixed rates, root and branches

Both gappy prefixes fixed η at zero. Mosaic used T = 0.00832795898
and L = 0.02301787673. Skew used T = 0.00018408011 and L = 0.01643276457.
These figures are rounded for display. The commands used the full
endpoint parameters. X1-A start used η = T = 0 and L = 1.564.

Each gappy prefix used 19,997 evaluations before seven 160,000-position
panels. X1-A start used the same setup and twenty 320,000-position
panels. No internal wall limit applied. Each run accepted one NNI and
zero SPR moves and completed zero neighborhoods. All 18/18 returned
verified, feasible partial results at `max-evaluations` with exit 6.
There were no missing, failed or timed-out processes.

| Case | Charges | Early A / B | Dominated A / B | Sequence calls A / B |
| --- | ---: | ---: | ---: | ---: |
| Mosaic | 1,139,997 | 0 / 961,741 | 1,120,000 / 1,120,000 | 39 / 39 |
| Skew | 1,139,997 | 0 / 940,552 | 1,119,295 / 1,118,700 | 759 / 771 |
| X1-A start | 6,419,997 | 6,283,582 / 6,283,582 | 6,396,199 / 6,396,199 | 32 / 32 |

Early rejections overlap dominated positions. They save no charges.
Skew kept 595 extra placements open under the identity guards and
made 12 more ordinary sequence calls. The gappy runs recorded 3,360,001
generated SPR candidates each because the producer, lookahead and
readout all advance cursors. X1-A start recorded 6,400,001. The budget
denominator is the charged count.

| Case | Joint objective J | Final reconciliation difference | Tree / trace SHA-256 prefixes |
| --- | ---: | ---: | --- |
| Mosaic | −4247386.085968378 | −8.73e−11 | `32e2b0899be3050e` / `c7cd050d74ad5cd3` |
| Skew | −4184098.128546321 | −3.27e−11 | `1908211cebd71e27` / `bb9b6ad49cc8c16c` |
| X1-A start | −4368839.401830725 | 0 | `8b3100197ba8deae` / `5bf669e3cedcc543` |

J adds the sequence log likelihood and log summed reconciliation with
zero prior. Within each case the tree with lengths, full ordered trace
and used quality TSV matched byte for byte. Stdout matched each run
report. Across builds and repeats the parsed reports and diagnostics
matched after accounting for executable and rate-file locations,
runtime seconds, RSS and the owner model's structured solve count.
The latter varied within A too. The atomic group queue in
`SprDtlNeighborhood::Workspace::score_distinct` splits work between the
owner and private worker models. Owner counts ranged from 31,965–33,290
/ 31,971–32,467 on Mosaic and 19,829–21,854 / 19,832–20,850 on Skew.
The solver policies, committed state and verification results matched.
All 78 timing counters matched on X1-A start. The gappy runs differed
in recipient work, tree solves and early LG targets. Skew also differed
in dominated positions, sequence rows and BEAGLE partials.

### Lossless fitted X1-A reader

The fitted tree has T = L = 0, D = 0.8182634200606472 and
η = 0.5456547078172163. The reader takes the first 4,960,000 of
399,516,060 legal moves from a funded ranking with 8/4/4 heaps.
It opens 160,000 seed placements then filters ten panels of 480,000.
This measures ranking with the actual scorer. It omits preceding NNI
work and branch refits. The second through tenth filtered panels
together took 17.315 / 5.672 and 13.356 / 8.904 s in the two measured pairs.
Whole-process wall time changed direction and peak RSS rose by
0.132 and 0.124 GiB.

All 6/6 exited 0. Initial J was −4208431.1803884832. The per-panel
counts, rankings and traces agreed. There were 3,962 finite reconciliation
scores, 4,705,438 early rejections, 4,796,837 total drops, 12 nominees
and no rechecks or improvements. Ranking and trace SHA-256 prefixes
were `772f66c67e370b29` and `f0348ab623a482bb`.

A separate A run saved all 1,120,000 unfiltered midpoints
(SHA-256 prefix `c9d6a857810c4025`). Both filtered readers checked every
entry, including 959,363 strict drops and 160,637 bitwise-equal survivors.
All three returned the same 11 nominees, ranking and trace with no
rechecks or improvements. All three exited 0.

## What the trial changes

The [patch](../../benchmarks/streamed_spr/layered_lg_panels.patch) combines
[wide LG reuse](wide-lg-stream-reuse-20261226.md) and
[gapped LG screening](gapped-transfer-lg-20261226.md) on the current
source with [medium rescue](sparse-conflict-rescue-adoption-20261226.md).
It applies once to clean source. It requires neither earlier patch.
The transfer graft calculations, enumeration order, charging, rechecks,
final verification, DNA dispatch and public CLI stay in place.

### Which scorer runs

The large search paths below require a binary full-pattern unrestricted
LG+R4 scan with 8,192–10,000 tips and at least 128 patterns. The new work
requires eight requested workers after scratch sizing, no CPU limit and
no explicit memory plan. A wall deadline is allowed. A filtered panel
starts region storage at 120,000 moves. A shorter tail can use an
existing bank. The new paths exclude the ordinary site cache and require
at most 8,192 patterns fitting the 128 MiB padded target table.

| Search path | Additional requirements | Sequence work |
| --- | --- | --- |
| Independent lossless ranking | T = L = 0, complete detection, lossless support, compact ranking and refinement. Positive η is allowed. | Retain the independent endpoint mask on isolated zero edges. Singleton masks permit nested regions and path reuse on a funded scan. Impossible reconciliations remain eligible for sequence ranking. |
| Clade boundary | T = η = 0, positive biological extinction and the existing clade and boundary checks, including isolated identities | Keep clade protection and nested regions. Singleton masks permit the new path buffers on a funded scan. |
| Positive transfer | The existing nontriangular neighborhood stream and large screen, η = 0, positive biological extinction and at least 1,000,000 remaining charges | Use the reconciliation score already supplied for each placement. Guard projections and scales per cut and placement. Gaps, ambiguous states and zero chains are allowed. No measured paths or shared outside rows. |
| Medium | Existing 400–999-tip, adaptive, guarded ranking eligibility | Share the matrix and scale validation code. Unbatched DNA at η = 0 and batched LG at positive η retain their existing dispatch, including the replay rule below 500 tips. |

The first two rows retain finite preceding midpoints, the 960,000-charge
certificate threshold and the existing source checks. Path reuse now
also requires enough remaining evaluations for the full neighborhood at
scan entry. This test uses the actual size before allocating path storage or
scanning masks. It preserves certificates on the short positive-loss
control. Evaluation funding cannot predict a wall stop. The third row
still requires a finite incumbent, default inside limits, at least 511
extinction entries and either compact ranking or no ranking.
Active root η profiling, MAD and local MSC exclude it. Positive η grafts cannot select this stream.
Missing detection alone does not cause positive biological extinction.

### Why reuse is safe

* The model, source tree with lengths and compressed alignment are fixed
  for one workspace. Disjoint dense regions and nested sparse regions
  share the existing 256 MiB allowance. A restored root includes its
  exponent and any required path scale. On a sparse measurement each
  lane finishes the postorder and scales for its own sites before the
  barrier.
* A complete measurement supplies the projected fused sibling and changed
  ancestors below the root. Each cut that fits gets a disjoint slice of the
  160 MiB optional bank, indexed by original site offset with room for
  the padded last block. Worker reassignment and reordered blocks can
  read the same rows. A cut that does not fit uses worker scratch.
  Half projections still use the actual changed children.
* Above the suppressed parent the original outside context and unchanged
  sister are common to several cuts. Compute their union parent first
  per exact block. Keep the original sister live even when its cut has
  finished. The two sets of projections each have a 4 MiB row limit.
  The fused sibling is excluded. Unshared, oversized or unavailable
  storage leaves individual propagation in place.
* For transfer, check rounding, gradual underflow, LG exchangeabilities,
  frequencies and weights, and the actual positive full and half matrices.
  Frequencies and class weights must lie in [1e−5, 1]. For positive
  edges every entry must be at least 1e−12 and each diagonal at least
  1e−5. Projection sums must be at most 1.000001 and, for trees without
  zero edges, at least 0.999999. Validate positive fused edges
  separately. Two zero segments fuse to an identity. A positive cut stem or
  positive target can supply state support.
  Two identities stay open, including finite ties and impossible
  joins. Failed projections or accumulated reversal and split slack of
  0.5 or more leave the affected scores open. A site that fails the
  190-bit scale guard protects its entire cut.
* The nonnegative, downward-rounded conditional penalties tighten only
  the existing upper bound. A strict padded comparison is required for
  a drop. All classes enter the residual and exact scores. Open floors,
  exploratory positions, ordered sums and joint, sequence and
  reconciliation cutoffs remain intact. A missing hint table leaves
  ordinary bounds. A sparse pass cannot reconstruct a partial table.
  The transfer panel limits cut penalty rows to 64 MiB. Ordered block
  storage retains the existing 384 MiB guard.
  Cancellation discards panel views. Only readout charges positions.
  Accepted contenders still use the full sequence likelihood plus log
  summed reconciliation under the same model.

### Why separate the paths

The [Linux handoff](handoff-linux-20261225.md) and
[completed endpoints](handoff-endpoints-20261226.md) describe historical
0.1.62-dev builds. The historical label `4001ccfb` is now `d3125649`.
The later six-hour Mosaic and Skew AA returns on
eight Xeon 6966P-C cores stopped at 318,503,584 and 319,689,108 charges.
Midpoint scoring took 9,247.47 and 8,964.07 s. Both final models have
η = 0 with positive transfer and loss. These are final return states.
They do not identify rates at an intermediate round.

The separate GCC 13.2 wide-only receipt `wide26x-summary.json` records
601.94 → 392.98 s and 665.72 → 430.12 s at 400,413,889 evaluations on
fitted X1-A, and 434.21 → 408.29 s at 399,533,855 evaluations on the
positive-loss start. On the 6,419,997-charge start prefix, wall time
increased in all three measured pairs, with a median paired increase of
7.67% and CPU down 0.99%. This motivated the funding check. The numbers
are historical evidence for the individual trial. No Linux measurement
here estimates the combined change.

## Verification and limits

The 62-hunk patch has SHA-256
`20e188b3e828621cdf078a08bf411c0f81e6d8597073e8805c418bc4b19250a8`.
Forward, reverse and forward application at fuzz zero each reproduced
the expected `include`, `src` and `tests` trees byte for byte. No offsets,
rejects, trailing whitespace or backup files remained. All 21 protected
specification files matched the manifest.

| Release checks | Passed | Wall s |
| --- | ---: | ---: |
| Clean `spr_boundary` | 1/1 | 44.76 |
| Patched native selection | 59/59 | 89.32 |
| Independently patched reference selection | 5/5 | 8.73 |

The three builds each emitted the same 100 compiler warnings by file
and message, including 51 sign conversions and 23 shadowed names.
No selected test failed, skipped or emitted a warning. The references
cover model transfer, native directional and codon checks, exact X1,
independent AA and FreeRate.

* The 8,192-tip singleton fixture uses 35 patterns and 120,000 legal
  moves, an isolated identity, an incomplete final block and a reopened
  ancestor and remote target. It observes actual bank requests in both
  funded modes and their absence on a short scan. It denies the measured
  allocation and shared index separately, interrupts after measurement
  and retries against ordinary bitwise scores. Gapped ranked and boundary
  controls also check that they never allocate measured paths.
* The 131-pattern gappy fixture checks 120,000 moves with actual
  positive-transfer reconciliation. It compares each survivor bitwise,
  verifies strict drops and compares all three ordered shortlists before
  and after reopening ties. It covers adjacent zeros, an identity fused
  edge, finite and conflicting identity pairs, both mixed edge directions,
  ambiguity, unsafe projections, WAG, DNA, short data, radius, workers,
  CPU and memory exclusions. Scale and target allocation failures exercise
  retry and ordinary bounds. Simulated stops interrupt validation, dense
  and sparse passes. A search-level stop immediately after measurement
  matches the committed tree, scores, trace and charges of an NNI-only
  budget.
* Medium LG admission was checked at 399, 400, 999 and 1,000 tips.
  At 504 tips both DNA and LG guard against transfer-screen interference.
  Existing candidate checks included 294 finite and two impossible sparse
  DNA rechecks and 13,949 reused partials. All 2,072,343 sequence candidate
  checks passed.

### Deadline and medium checks

* B had a 35 s wall allowance and a 6,419,997 evaluation cap on Mosaic
  in a separate run. It stopped at the wall with exit 6, eight midpoint
  calls and 1,119,906 early targets. Only 1,120,000 dominated placements
  and 1,139,997 total charges reached readout. Its verified tree, trace,
  quality file and scores matched the seven-panel baseline. Verification
  took 8.581 s. The process used 44.038 s wall, 134.547 s CPU and
  9.110 GiB peak RSS. The deadline stops search and leaves time spent
  verifying and reporting outside the search allowance.
* The 408-tip, 24-species gappy ML control has 503 sites and 503
  patterns. One BA pair without a dedicated warm-up returned two feasible
  partial results at seven rounds (exit 6). A / B took 76.678 / 74.988 s
  wall and 168.580 / 167.280 s CPU with peaks of 2.258 / 2.404 GiB.
  This is a dispatch check. Both charged 857,577 evaluations and returned
  J = −59818.082719294005 with zero final reconciliation difference.
  All 78 counters matched, including 554,270 dominated positions, 62,235
  impossible sequences and 94,455 early LG targets. The reports and
  diagnostics agreed except for executable path, elapsed time and RSS.
  The tree, full search trace and used quality file were byte-identical.
* All 21 CLI runs returned the expected budget status and passed
  `schemas/run.schema.json`. Each stdout matched its run report.
  The 10,000-tip reports each had 1,005 warnings and the medium reports
  each had 28, covering search limits, traceback, shortlist selection,
  assumed complete detection and, for the large cases, unused species
  branch lengths. Stderr was empty. No launch failed or timed out.

### Gappy endpoint oracle

I also scored the first 160,000 legal SPR moves directly on each
`deep.nwk` with its fitted LG+R4 model, before any new NNI. I compared
B's ordinary sequence scores with two passes through the same guarded
workspace. To stress ties and reopening, pass p sets the floor to
the exact score at zero-based positions j with `j % 97 == p`, then to
negative infinity on the remaining `j % 89 == p` positions and to zero
elsewhere. These artificial floors test the sequence guard in isolation.

All 640,000 decisions passed. Each pass on each tree had 156,571
strict drops and 3,429 bitwise matches. The second pass reopened
3,392 targets on each tree. Early rejections numbered 156,361 in
each Mosaic pass and 156,341 then 156,340 on Skew. Both processes
exited 0. These checks do not enter the timing comparison.

### Independent numerical limit

**Four of seven additional score checks missed the 10⁻⁷ nat threshold.**
I used `independent` and `fasta` from
[the AA verifier](../../benchmarks/generax/edge_speed_aa_verify.py)
on the returned Newick, alignment and run model. The fitted reader
uses its input endpoint. The stricter absolute threshold here is the
one used in the [matrix investigation](lg-matrix-stability-20261226.md).
The first check stopped at Mosaic. A complete rerun retaining all
failures exited 1. Differences are independent minus reported sequence
log likelihood.

| State | Checked arms | Difference in nats |
| --- | --- | ---: |
| Mosaic | A and B | −1.59256160e−7 on both |
| Skew | A and B | −1.47614628e−7 on both |
| X1-A start control result | B | −2.23517418e−8 |
| X1-A fitted input | Common | −2.65426934e−8 |
| Medium ML result | B | −1.31694833e−9 |

A second scaled, uncompressed pruning calculation reproduced both
gappy SciPy results. For each effective time t, take ν as the largest
exit rate in the reported Q. Weight powers 0 through 31 of I + Q/ν by
the Poisson probabilities with mean νt. The maximum omitted tail was
4.83×10⁻²⁹ or less. The same pruning using A's public
`Substitution::transition(t)` instead differed from the reports by
+2.79×10⁻⁹ and −1.86×10⁻⁹ respectively. The maximum relative difference
on positive matrix entries was 1.40×10⁻⁶ and 4.42×10⁻⁷. These checks
locate a pre-existing transition precision limit. The panel trial
preserves the baseline values and does not repair those matrices.
Retest these two exact states in any separate matrix trial.

### Focused memory checks

Both new LG groups passed with the full aioi core and test driver
built with AddressSanitizer and UndefinedBehaviorSanitizer. The core
build had 100 compiler warnings. The driver build and run emitted
none. CMake disables the ordered Apple transition specialization in
this configuration. The ordinary Release runs above exercised it.

An earlier diagnostic instrumented only the driver and scorer and
linked the ordinary Release core. ASan aborted on vector growth in
`postorder` before scoring. A traversal-only control built the same
way with clean sources reproduced the container overflow. The two
mixed runs emitted 93 and 87 symbolizer warnings respectively.
Both mixed runs failed. No sanitizer check was suppressed.

### Next run

The parent run owns Linux comparison, full-suite verification, the
five-method comparison and implementation status. Follow up with pinned
eight-core pairs on the exact combined patch, including short and full
positive-loss scans, the fitted lossless round, both late gappy prefixes,
and medium and DNA controls. Keep equal wall ceilings separate from
equal evaluation counts. No new inference default is proposed here.

## Reproduction

Use private scratch directories. Set A to the supplied clean snapshot
and B to a disposable copy. Set OUT to empty scratch, CM to the CMake
3.31.8 bin directory, BG to CPU BEAGLE 4.1.0 at
`615c85312953c7febffc0d79b213d060e5302412`, and PY to the development
Python 3.12.16 interpreter with NumPy 2.5.4, SciPy and jsonschema.
Use absolute paths. Build and run outside the supplied source.

```sh
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
patch -d "$B" -p1 -F0 < "$A/benchmarks/streamed_spr/layered_lg_panels.patch"
build_arm() {
    "$CM/cmake" -S "$1" -B "$OUT/$2" -DCMAKE_BUILD_TYPE=Release \
        -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF \
        -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
    "$CM/cmake" --build "$OUT/$2" --parallel 4 --target aioi aioi_spr_boundary_tests
}
build_arm "$A" A
build_arm "$B" B
"$CM/cmake" --build "$OUT/B" --parallel 4
"$CM/ctest" --test-dir "$OUT/A" --output-on-failure --no-tests=error -R '^spr_boundary$'
native='spr|candidate|sequence|memory_budget|cpu_budget|streaming_allocation|progress|timing|aa_correctness|model_correctness|dtl_graft|reconciliation_reuse|tree_workspace|inside_reuse|root_stream|native_workspace|shared_root|optimizer_workspace|native_leaf_projection|recipient_nni|budget_|ml_bounds|analysis_contract|x1_scope|rate_reuse|edge_exact|tree_transfer|dtlx_cache|beagle_mixed|parameter_bounds|cli_contract|zero_length|beagle|leaf_projection|terminal_nni|mad_rooting|model_start|positive_recipients|paired_recipients'
"$CM/ctest" --test-dir "$OUT/B" --parallel 4 --output-on-failure --no-tests=error -R "$native"
"$CM/cmake" -S "$B" -B "$OUT/R" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE="$PY" -DAIOI_BEAGLE_SOURCE_DIR="$BG"
"$CM/cmake" --build "$OUT/R" --parallel 4 --target aioi
"$CM/ctest" --test-dir "$OUT/R" --parallel 4 --output-on-failure --no-tests=error \
    -R '^(model_transfer|native_directional_codon|x1_exact|aa_cli_independent|free_rate_independent)_reference$'
```

### Inputs

Verify SHA-256 before using each file. Validate archive members in
memory, rejecting absolute names, traversal, duplicates, links and
nonregular files. Write only the selected regular files to fresh
case directories with exclusive creation.

| File | SHA-256 |
| --- | --- |
| `inputs.tar.gz` | `fbf3ca08944282f160d585ef0155f7281848c87971eb00c0379b7ba6045211f0` |
| `paired/etahour/plan.json` | `cefd6b746b405487bad4d8ce0a9c9ae7627ad956d23c8a1894f89e4a0f2628f6` |
| `deep-return.tar.gz` | `4009ae3daef0806e86a530a2d43d7d09bab85e70a6adb1c57eff9c422f8184d8` |
| `deep-return.json` | `c22ba6216aff8bf64ad2187b0845cdc4b31103b444c88b9aa681c979a47db16a` |
| `replay.tar.gz` | `071bc2f564739299aa3508928ba8094896da5ca1cbaea7d18133c355c434f311` |
| `final-large-x1-a-aa.json` | `d2e79aca2a7b7694c5d439e17e2220c94e3593d20d8c5eec9df93da461b7f272` |

All 30 inputs matched the [Linux inventory](handoff-linux-20261225.json),
and all 24 replay files matched `replay.sha256`. Use species, mapping
and FASTA from `mosaic-aa`, `skew-aa` and `large-x1-a-aa`. Use
`deep.nwk` and `deep.json` for the two gappy cases. The tree hashes
match `deep26-summary.json` and D/T/L agree with the corresponding
`deep-return.json` model. Write the corresponding `model` object as
`model.json`. X1-A uses the original `start.nwk` for the control and
the verified replay `final.nwk` with its matching endpoint model for
lossless ranking.

### Fixed CLI prefixes

Set DIR to the case directory and BIN to the arm's executable. Run each
process in a fresh empty directory. Use the two gappy cases with the
first block. For the X1-A start substitute the second block. For the
separate Mosaic deadline run set CAP to 6419997 and replace
`set --` with `set -- --max-wall-seconds 35`.

```sh
TREE="$DIR/deep.nwk"
DTL="$DIR/deep.json"
CAP=1139997
RATES=$("$PY" -c 'import json,sys;print(",".join(map(str,json.load(open(sys.argv[1]))["category_rates"])))' "$DIR/model.json")
WEIGHTS=$("$PY" -c 'import json,sys;print(",".join(map(str,json.load(open(sys.argv[1]))["category_weights"])))' "$DIR/model.json")
```

```sh
TREE="$DIR/start.nwk"
DTL="$PWD/rates.json"
printf '%s\n' '{"duplication": 2.20077, "transfer": 0.0, "loss": 1.564}' > "$DTL"
CAP=6419997
RATES=0.13731480773498894,0.4126574221144735,1.207917253961966,3.277176902050291
WEIGHTS=0.3182108545679704,0.31347442231623485,0.18368169164140388,0.18463303147439086
```

```sh
set --
"$BIN" infer --species-tree "$DIR/species.nwk" --gene-tree "$TREE" \
    --mapping "$DIR/mapping.tsv" --alignment "$DIR/alignment.fa" \
    --datatype aa --model LG+R4 --reconciliation DTLX --parameter-mode fixed \
    --threads 8 --seed 0 --branch-optimization off --root-search fixed \
    --root-support off --traceback-mode off --topology-moves spr --spr-radius 0 \
    --spr-staging off --spr-batching off --nni-batching off --x-rate fixed:0 \
    --dtl-parameters "$DTL" --free-rate-rates "$RATES" --free-rate-weights "$WEIGHTS" \
    --max-evaluations "$CAP" --max-rounds 1 --profile-timing timing.json --prefix aioi \
    --progress-log progress.jsonl --progress-interval 10 "$@" > stdout 2> stderr
```

### Fitted ranking and medium control

For A and B set READER to separate executable paths. Generate
`prefix.cpp` in scratch with the
[existing recipe](lg-rescore-integrated-20261226.md#reproduction).
Compile the same reader for each arm, using its source in SRC and
its build in BUILD. DIR contains the X1-A input and replay files.

```sh
clang++ -std=c++20 -O3 -DNDEBUG -ffp-contract=off -fno-access-control \
    -I"$SRC/include" -I"$SRC/src/search" -I"$SRC/src/sequence" \
    -I"$A/benchmarks/streamed_spr" prefix.cpp "$BUILD/libaioi_core.a" \
    -L"$BUILD/lib" -lhmsbeagle -Wl,-rpath,"$BUILD/lib" -pthread -o "$READER"
"$READER" "$DIR" "$DIR/final.nwk" 4960000
```

For the separate exact check, use 1120000 in place of 4960000.
Append `write` on A, then `read` on A and B in the same fresh oracle
directory. For the medium check use the
[aa408 generator and ML invocation](mid-spr-ranking-20261226.md#reproduction)
with 408 tips, 503 sites, AA, LG+R4, batching on, η fixed at 0.4,
seven rounds and a 10¹² evaluation ceiling.

### Additional checks

For the independent CLI score check, use the case's DIR and the
result directory RUN. Repeat on each arm and state in the numerical
table, collecting every failure. For fitted X1-A read `final.nwk`,
`model.json` and the fourth field of the reader's first output line
in place of the CLI tree, model and expected sequence score.

```sh
"$PY" - "$A" "$DIR" "$RUN" <<'PY'
from pathlib import Path
import json, sys
source, case, run = map(Path, sys.argv[1:])
sys.path.insert(0, str(source / "benchmarks/generax"))
from edge_speed_aa_verify import fasta, independent
report = json.loads((run / "aioi.run.json").read_text())
value = independent((run / "aioi.gene_tree.nwk").read_text(),
                    fasta(case / "alignment.fa"), report["model"])
delta = value - report["scores"]["log_sequence"]
print(delta)
assert abs(delta) < 1e-7
PY
```

To reproduce the two fully instrumented regression groups, use the
patched tree and the same Release toolchain.

```sh
"$CM/cmake" -S "$B" -B "$OUT/S" -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON \
    -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_ENABLE_SANITIZERS=ON \
    -DAIOI_BEAGLE_SOURCE_DIR="$BG" -DCMAKE_EXPORT_COMPILE_COMMANDS=ON
"$CM/cmake" --build "$OUT/S" --parallel 4 --target aioi_core
cat > "$OUT/sanitize.cpp" <<'CPP'
#define main spr_boundary_driver
#include "spr_boundary_tests.cpp"
#undef main
int main() {
    const Fixture x(8192);
    wide_lg_stream(x);
    std::cout<<"Wide LG passed"<<std::endl;
    transfer_lg(x);
    std::cout<<"Transfer LG passed"<<std::endl;
}
CPP
clang++ -std=c++20 -O3 -DNDEBUG -fsanitize=address,undefined \
    -fno-omit-frame-pointer -fno-sanitize-recover=all \
    -I"$B/include" -I"$B/src/search" -I"$B/tests/unit" \
    "$OUT/sanitize.cpp" "$OUT/S/libaioi_core.a" -L"$OUT/S/lib" \
    -lhmsbeagle -Wl,-rpath,"$OUT/S/lib" -pthread -o "$OUT/panel-check"
"$OUT/panel-check"
```

<details>
<summary>Reproduce the gappy endpoint oracle on B</summary>

Save this driver as `gappy.cpp` in OUT.

```cpp
#include "spr_clade.hpp"
#include "aioi/timing.hpp"
#include "clade_joint.hpp"
#include <bit>
#include <iostream>
using namespace joint_probe;
using namespace aioi::detail;
int main(int argc,char** argv) {
    check(argc==10,"dir plus rates and weights");
    const std::filesystem::path dir=argv[1];
    const auto tree=parse_newick(read_text(dir/"deep.nwk"),false);
    const auto data=parse_fasta(read_text(dir/"alignment.fa"),"aa");
    const auto patterns=compress_patterns(data);
    SubstitutionParameters p;
    for(int i=2;i<6;++i) {
        p.free_rate_rates.push_back(std::stod(argv[i]));
        p.free_rate_weights.push_back(std::stod(argv[i+4]));
    }
    const auto model=make_substitution(parse_model("LG+R4",Datatype::aa),Datatype::aa,p);
    SprCandidates cursor(tree);
    std::vector<SprMove> moves;
    check(SprClade::append(cursor,moves,160000),"short");
    std::vector<double> exact;
    {
        SprSequenceLikelihood ordinary(tree,patterns,model,0,8);
        exact=ordinary.score_selected(moves).value();
    }
    check(exact.size()==moves.size(),"oracle");
    TimingSession timing(true);
    SprSequenceLikelihood batch(tree,patterns,model,0,8);
    check(batch.enable_transfer_lg_screen(),"dispatch");
    std::vector<bool> dropped(moves.size());
    for(unsigned pass=0;pass<2;++pass) {
        std::vector<double> floors(moves.size(),0.);
        for(std::size_t j=0;j<moves.size();++j) {
            if(j%97==pass) floors[j]=exact[j];
            else if(j%89==pass) floors[j]=-INFINITY;
        }
        const auto scored=batch.filter(moves,floors).value();
        check(scored.size()==moves.size(),"short panel");
        std::size_t drops=0,reopened=0;
        for(std::size_t j=0;j<moves.size();++j) {
            if(scored[j]) {
                check(std::bit_cast<uint64_t>(*scored[j])==std::bit_cast<uint64_t>(exact[j]),"score");
                reopened+=dropped[j];
            } else {
                check(exact[j]<floors[j],"drop");
                dropped[j]=true;
                ++drops;
            }
        }
        const auto early=timing.counters()[static_cast<std::size_t>(TimingCounter::spr_lg_early_targets)];
        std::cout<<dir.filename()<<" "<<pass<<" drops "<<drops<<" kept "<<moves.size()-drops
                 <<" reopened "<<reopened<<" cumulative early "<<early<<std::endl;
        check(drops && (!pass || reopened) && early,"inactive");
    }
}
```

Run the following for each gappy DIR.

```sh
clang++ -std=c++20 -O3 -DNDEBUG -ffp-contract=off -I"$B/include" \
    -I"$B/src/search" -I"$B/src/sequence" -I"$A/benchmarks/streamed_spr" \
    "$OUT/gappy.cpp" "$OUT/B/libaioi_core.a" -L"$OUT/B/lib" \
    -lhmsbeagle -Wl,-rpath,"$OUT/B/lib" -pthread -o "$OUT/gappy"
"$PY" - "$OUT/gappy" "$DIR" <<'PY'
from pathlib import Path
import json,sys,subprocess
m=json.loads((Path(sys.argv[2])/'model.json').read_text())
subprocess.run([*sys.argv[1:],*map(str,m['category_rates']+m['category_weights'])],check=True)
PY
```

</details>
