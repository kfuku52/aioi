# FreeRate sweep adoption on 10,000 tips

26 December 2026 JST · aioi 0.1.62-dev · snapshot `8b63e57c` · M1/M4/M6 ·
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§7–8, 12–13, 15–16 · RQ-08–12

**The Linux trial saved wall time in 17/18 measured pairs and CPU in 18/18.**
The [trial](freerate-sweep-work-20261226.md#change-and-dispatch) batches
scale updates and reuses LG projections during fitting. The gradient
stencil, acceptance rules and evaluation charges stay unchanged.

## Matched Linux prefixes

Shirokane array `137310324` compared `f7490b23` (equivalent to `f774cb80`)
with and without the [patch](../../benchmarks/streamed_spr/freerate_sweep_work.patch).
Both GCC 13.2 Release builds used eight bound cores, AMD EPYC 9654 for
task 1 and Intel Xeon 6966P-C for tasks 2–6. The supplied median paired
savings cover three pairs per task after one warm-up pair.

| Task | DTLX ML search | Wall saved | CPU saved |
| --- | --- | --- | --- |
| 1 | Mosaic GTR+R4 | 2.355% | 6.337% |
| 2 | Skew GTR+R4 | 4.309% | 6.800% |
| 3 | Mosaic LG+R4 | 7.985% | 19.693% |
| 4 | Skew LG+R4 | 8.461% | 20.048% |
| 5 | X1-B GTR+R4 | 14.496% | 18.784% |
| 6 | X1-A LG+R4 | 24.724% | 23.635% |

All 24 pairs including warm-ups matched on J, all scores, RF, final tree,
trace, model, rates and reported search counters. All 48 runs returned
partial results at 1,200,000 evaluations (exit 6). None failed, timed out
or went missing. Both arms predate the [timed handoff refinement](verified-handoff-refine-adoption-20261226.md)
in `8b63e57c`. Equal-time accuracy and convergence remain open. The
[earlier endpoints](handoff-endpoints-20261226.md) and later 8M trials
are separate comparisons.

## Local checks

`/usr/bin/patch -p1 -F0` applied all 14 hunks without offsets. Reversal
in scratch restored both originals byte for byte.

| Adopted file | SHA-256 |
| --- | --- |
| `src/sequence/likelihood.cpp` | `8759f578df1c10adf5497c7164177d8d99149776478dbf6be27bfbd249a1f501` |
| `tests/unit/large_native_workspace_tests.cpp` | `1c59fb6e7f019d14b9c6d3be7ba4e3ebb836511478f8963faa6bc646d5a3e2ab` |

macOS arm64 · AppleClang 21 · CMake 3.31.8 · pinned CPU BEAGLE · `--parallel 4`.
All builds retained the same 100 compiler warnings.

| Focused CTests | Passed | Elapsed s |
| --- | --- | --- |
| Release, references off | 27/27 | 61.37 |
| Release, large workspace with `AIOI_FIT_REUSE=1` | 1/1 | 82.77 |
| Release, [references on](freerate-sweep-work-20261226.md#checks-and-limits) | 4/4 | 87.93 |
| Debug ASan/UBSan, `-g0 -O1`, references off | 27/27 | 2,498.88 |

No failures, skips, timeouts or sanitizer findings. The Debug workspace
test took 2,273.31 s with `--timeout 3600`. All 18 Gamma+I profile digests
differed between Release and Debug. Each matched its own pre-patch control.
The FreeRate oracle covered 15 fixed cases including `+I` (maximum error
1.88 × 10⁻⁹), nine invalid cases and two ML fits.

The [archive, plan and 30 files](handoff-linux-20261225.md#audit-and-limits)
passed hash checks. All 12 [fixed-tree fits](../../benchmarks/cpu_budget_r4/model_fit_probe.cpp)
with eight workers and pattern classes reached their caps (112 DNA, 24 AA).
All six pairs matched exactly on scores, parameters, Q, rates, weights,
charges, 167 logged gradient components and 59 line-search trials. Fresh
BEAGLE scores agreed within 9.32 × 10⁻¹⁰. Local timings overlapped other tests.

* Forcing forest allocation failure on both Skew inputs produced two-band
  retries matching serial and eight-worker fits after seven charges.
* Simulated CPU, wall and handoff deadlines stopped both Mosaic models
  after five charges. Restored scores matched across builds. Fresh checks
  agreed within 1.87 × 10⁻⁹. Each build rejected 32 invalid inputs and
  retained the incumbent in six nonfinite gradient controls.

## Ordered kernels and worker safety

For eligible zero rates both workers bypass the latch. Only the consumer
writes the root column from intersected tip masks. Tied zeros keep separate
weights. Explicit `+I` bypasses this path. Coverage on 8,192 tips confirmed
3 DNA and 13 LG shortcut calls, both scaling modes, LG spectral fills and
log-space fallback.

CMake disables ordered dispatch under sanitizers. Separate builds enabled
`AIOI_ORDERED_APPLE_TRANSITION` at `-O3 -DNDEBUG`. Both forest fixtures
passed ASan/UBSan and TSan, the latter with fresh and reused workers.
Extracted kernels matched 1,185,708 doubles bitwise in Release and under
ASan/UBSan across tile tails, threshold neighbors, sentinels and 2,048 LG
distances. The local Arm runs could not exercise AVX-512F.

The separate [Mosaic and Skew LG matrix precision checks](weekend-first-20261226.md#freerate-fit-limits)
remain unresolved at 10⁻⁷. BEAGLE shares the production matrix convention.
