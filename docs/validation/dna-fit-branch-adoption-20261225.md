# DNA FreeRate fitting, branch verification and the Linux Release guard

25 December 2026 JST · aioi 0.1.61-dev · snapshot `796209ff` · M1/M4/M6

[AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§2, 7–8, 12–13, 15–16 · RQ-08–12, RQ-20

Applied the [DNA patch](../../benchmarks/streamed_spr/dna_fit_branch.patch)
and [include guard](../../benchmarks/streamed_spr/ordered_release_include.patch)
in order with `patch -p1 -F0`. All 62 hunks matched both coordinates.
Reversing in scratch restored the original bytes. Both [LG midpoint files](lg-midpoint-reuse-adoption-20261225.md)
and all 21 specification hashes matched.

| File | Adopted SHA-256 |
|---|---|
| `CMakeLists.txt` | `3f36b60eed311798e5d42e0b6900ce9f7f4a288fadab893197250e26e8752822` |
| `src/sequence/likelihood.cpp` | `042a405c73278281b0cbb13e430f11768ef22ea80bf794471cb7d2786c196cc3` |
| `tests/unit/large_native_workspace_tests.cpp` | `dc53ca6c4b172f4a2acba229555cbce39ca8747f317a82b61feb96742196e278` |

The supplied Shirokane GCC 13.2 results cover six work-matched pairs at
2.4 million evaluations with `CXXFLAGS` cleared in both arms. Joint score,
trace, tree, model and ledger matched in 6/6. Median paired wall savings
were 23.5% and 20.1%. Separately, the inherited include suppressed the
kernel before the [guard change](ordered-release-include-20261225.md).
The original environment then emitted it and passed six Linux tests.
The ML repeat in that environment remains pending.

## Review

* The Linux guard also accepts exactly `-I/usr/local/include` with GCC 13
  and AVX20 enabled. Empty flags keep their previous behavior. GNU Linux,
  Release, exact `-O3 -DNDEBUG` and sanitizers off still gate the profile
  definition. DNA also needs the ordered row kernel. The split and outside
  path check runtime AVX. AppleClang 21 arm64 retains its own ordered builds.
* New scheduling requires shared native roots, eight requested threads,
  ordered floating-point controls and no site blocking, memory or CPU limit.
  Wall deadlines still apply at the existing search and fit polls. Trial
  charges, the reserved verification, acceptance threshold and rollback
  are unchanged.
* At ≥8,192 tips and 512–2,048 patterns the GTR+R4 fit can split a
  postorder prefix from independent work and dependent ancestors. Each
  category has two separate slot pools and transition caches. A parent
  retires only local children. Remote roots stay live until all joins finish.
  Producers publish rows or exceptions before counting down. Consumers
  wait before reading either. Fresh threads start producers first. Reused
  teams dispatch all lanes together. Apple gradient pairs use separate four-worker
  buffers. LG retains its single subtree cut.
* The fit keeps two bands unless there are 1–64 joins and the prefix plus
  dependent work costs ≤56% of the estimate. Allocation failure during DNA
  planning also restores two bands. Every probe resets
  matrix keys. Four-state products retain the scale threshold, zero-rate
  identity and extreme-value log path. Apple can also use the product on
  already grouped category rows without changing the worker count.
* At ≥4,096 tips the dirty GTR+R4 root needs 512–2,048 patterns, a live
  branch scope, eight ordered workers and the actual internal root last.
  Each worker reads its completed slice of 16 partials and four scales per
  pattern. Dispatch waits before exposing the 16 KiB mixture array. The
  caller sums in pattern order from the prior accumulator and rejects NaN
  and positive infinity. The x86 shortcut still requires `FE_INEXACT`.
  Ineligible batches retain the serial fold.
* DNA outside batching needs ≥4,096 tips, 513–2,048 patterns and four positive
  rates and weights. Up to 63 edges need at most 125 steps and 64 pinned observations
  including the final tip. Compact DNA skips the absent dense class table.
  Separate depth buffers and pins survive synchronous dispatch. Failure
  unwinds the workspace before unfinished tokens can be reused. One Apple
  or eight Linux workers follow each site through propagation, projection
  and normalization. `edge_outside` now includes normalization.

## Focused checks

Darwin 27 arm64, AppleClang 21, CMake 3.31.8, CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. Used separate scratch builds
with `CXXFLAGS` unset and the [trial commands](dna-fit-branch-20261225.md#reproduction-and-checks).
Release built all targets. The sanitizer build targeted the nine test
executables with `-DAIOI_ENABLE_SANITIZERS=ON` and
`-DCMAKE_CXX_FLAGS_RELEASE="-O1 -DNDEBUG"`. Both used four build jobs.
Compiler warnings fell from 102 to 100 with no new diagnostics. Three
instances on the dispatch line retain the state-count conversion.

```sh
san='cpu_budget_correctness|edge_exact_regression|(native_workspace|large_native_workspace|shared_root|optimizer_workspace)_correctness|sequence_(transaction|workspace|allocation)_recovery'
rel="$san|memory_budget_(contract|correctness)|streaming_allocation_recovery|native_leaf_projection_exact|sequence_(compact|preparation|branch|candidate|specialization)_correctness|(parameter_bounds|model_start|model|aa|timing)_correctness|spr_(boundary|stream_correctness|public_compatibility)"
ctest --test-dir "$RELEASE" -V --output-on-failure --no-tests=error -j4 -R "^($rel)$"
ASAN_OPTIONS=halt_on_error=1 UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1 \
  ctest --test-dir "$ASAN" -V --output-on-failure --no-tests=error -j2 -R "^($san)$"
```

* **Release 26/26** in 37.03 s and **ASan/UBSan 9/9** in 223.07 s,
  no skips or runtime warnings. The new tests compare one and eight workers
  on 4,096 tips × 520 patterns for branches and an uneven 8,192 × 521
  initial fit and refit with seven evaluations each.
* All 11 CMake assertions and **528/528** generated guard checks passed
  across 66 cases, two arms and four configurations. Only four simulated
  GCC 13 Release cases gained the definition. No Linux execution locally.
* Temporary probes matched both arms on 15 branch cases at 511, 512, 513,
  2,048 and 2,049 patterns with 63 or 64 edges, including zero rates.
  All 12 simulated branch and 22 fit wall stops matched. One and eight
  workers also agreed on refits at both pattern boundaries, immediately
  outside them and with an 80-edge ladder forcing two bands. Injecting
  allocation failure in either planning map gave the same fit as normal
  planning and the CPU-limited control.
* Direct checks covered 20 root folds and 64 outside cases with impossible
  categories, compact tips and eight-way slices. **53,221,344 doubles**
  matched bitwise in each of Release, ASan/UBSan and ThreadSanitizer.
  ThreadSanitizer also
  passed the ordered forest and four branch cases with both fresh workers
  and `AIOI_FIT_REUSE=1`. These probes compiled the likelihood unit with
  `-O3 -DNDEBUG -DAIOI_ORDERED_APPLE_TRANSITION=1` and the respective
  sanitizer flags. The normal sanitizer build disables ordered scheduling.

**Forced sanitizer configuration**

Forcing the Apple definition under ASan/UBSan failed the serial versus
parallel LG tree comparison in **both** sources.
With worker reuse, five lengths differed at each of 129 and 513 patterns
by at most 5.56 × 10⁻¹⁶ and 1.03 × 10⁻¹⁵ respectively. Scores, traces and
charges agreed. Each worker count's tree hashes matched across sources.
DNA passed throughout. Keep the sanitizer exclusion. No new production
defect was identified.

## Local sequence replay

Python 3.12.16 and NumPy 2.3.5 regenerated the [fixtures](complex-inputs-20261225.md).
All four metadata and 20 input hashes matched. A used the snapshot and B
both patches. The [replay driver](dna-fit-branch-20261225.md#replay-driver)
ran `32768 96` in fresh processes with eight workers, `OMP_NUM_THREADS=1`
and `OPENBLAS_NUM_THREADS=1` on 10,000 tips, 1,536 sites and 1,536
patterns per DNA input. Each block ran mosaic then
skew. One AB warm-up preceded BA, AB, BA, AB, BA. All **12/12** pairs
matched bytewise on results including lengths, scores, trace and parameters.
All 76 counters and 82 phase call and unwind counts matched per phase file.
Branch updates were 1,537 and 1,544. Each refit used 96 evaluations.

Values are arm medians in seconds and median paired savings
`100 × (1 − B/A)` over five measured pairs per input. RSS is peak MiB.

| Input | Branch wall A/B | Saved | Refit CPU A/B | Saved | Process wall A/B | Saved | RSS A/B |
|---|---|---|---|---|---|---|---|
| Mosaic | 1.337/1.001 | 24.10% | 15.723/13.397 | 11.27% | 5.351/4.626 | 9.33% | 2752/2744 |
| Skew | 1.383/1.074 | 22.32% | 15.314/13.445 | 12.16% | 5.201/4.698 | 10.91% | 2754/2753 |

Process wall fell in 9/10 and CPU in 10/10. In the first measured mosaic
pair, wall rose from 5.351 to 6.450 s while branch CPU per wall second
fell from 1.98 to 1.27. The sanitizer build overlapped warm-ups and ended
0.04 s into this pair. The earlier trial also had noisy branch timing.
Shared-host scheduling limits attribution. These capped replays exclude
reconciliation and establish no convergence result.

Independent NumPy pruning rebuilt GTR and normalized FreeRate on all sites.
Direct spectral reconstruction missed the `1e-7` check on skew by yielding
an absolute difference of 1.28 × 10⁻⁷. Using the identity plus the spectral
`expm1` correction to avoid cancellation on short edges gave differences
of 3.73 × 10⁻⁹ and 1.86 × 10⁻⁹ at the same threshold.

Full CTest, the Linux ML repeat, the five-method comparison and integrated
report remain separate follow-up work.
