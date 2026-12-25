# Adopting positive-transfer η profiling at the DTLX handoff

25 December 2026 JST · aioi 0.1.62-dev · `d835a181` with `wide_spr_certificates`

M1/M4/M6 · [AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§3–4, 6, 8, 12–13, 15–16 · RQ-04–06, RQ-09–12, RQ-16–18, RQ-20

The [trial](transfer-handoff-eta-20261225.md#dispatch-and-invariants) shares ordered
raw joins and recipient projections on one committed tree. Reapplying the
[patch](../../benchmarks/streamed_spr/transfer_handoff_eta.patch) in scratch
with `/usr/bin/patch -p1 -F0` reproduced all eight files byte for byte.
All 28 hunks applied without offsets and all eight required SHA-256 values matched.
**Race verification remains open.** See [Worker safety](#worker-safety).

## Supplied Linux results

Shirokane jobs `137172870.1–4` used eight physical cores, 200 evaluations and
`--dtlx-boundary-wall-fraction 1e-15`. They replayed the final trees and D/T/L
from [etahour at 0.975](refine-linux-20261225.md#etahour--3600-s--integrated-probe)
with default substitution starts. Each case had one warm pair followed by
three measured pairs alternating AB and BA. All 12 measured pairs and the
zero-transfer controls (tasks 5 and 6) matched exactly.

| Case | Scalar median s | Adopted median s | Ratio of medians |
| --- | ---: | ---: | ---: |
| Mosaic DNA | 56.525 | 4.815 | 11.74× |
| Skew DNA | 42.568 | 3.243 | 13.13× |
| Mosaic LG | 50.728 | 4.540 | 11.17× |
| Skew LG | 51.262 | 3.876 | 13.23× |

Peak RSS rose by 0.37–0.48 GiB. These times cover the profile phase.
The forced handoff leaves hour-scale search progress and accuracy open.

## Local verification from the interrupted run

macOS 27.3.1 arm64 · AppleClang 21 · CMake 3.31.8 Release · pinned CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412` · `--parallel 4`

The follow-up checked saved logs and file hashes without repeating long tests.

* [Focused native Release](transfer-handoff-eta-20261225.md#repeat-the-checks) passed
  30/30 in 122.95 s with references off. Baseline and candidate emitted
  the same 100 compiler warnings. ASan/UBSan passed `dtlx_cache_failure`
  and `inside_reuse_correctness` in 390.03 s without diagnostics. Both test
  runs recovered 1,131/1,131 allocation faults plus a worker failure
  and completed 92,602 inside reuse checks.
* One [replay pair](transfer-handoff-eta-20261225.md#reproduction) per
  archived starting tree reproduced the four-case stdout digest and work
  counts with zero solver fallbacks. All 70 ordered trials matched exactly on
  η, likelihood, correction, objective and cache accounting. Local timings were excluded.
* With 200 evaluations, fraction `1e-15` and 300 s, Mosaic DNA matched on
  model, scores, ledger, trace and tree. Both charged 1 boundary evaluation,
  19 trials, 1 verification and 179 main evaluations. At 4.5 s the candidate
  stopped after 15 trials and kept η = 0 without a handoff check. X1-A LG
  matched at zero transfer. X1-B DNA at zero transfer and zero loss was
  infeasible on the archived start in both builds (exit 4). The comparison
  failed because it expected a budget stop (exit 6). A separate
  zero-transfer pair with loss 0.2 matched at 200 evaluations. Each CLI run
  reported 1,005 warnings, including 1,000 species detection notices.
* Model transfer and exact X1 through six leaves passed with Python 3.12.16
  and NumPy 2.3.5 (2/5 additional references). CTest exited 8 because FreeRate
  lacked `jsonschema` and both MSC checks lacked SciPy. Rerun those three
  in integration with DendroPy also available.

## Worker safety

Eight private solvers evaluate one charged η at a time. The caller polls
before trials and verification. An active trial can overrun. Only a complete,
independently verified gain replaces the incumbent. A barrier separates
levels and workers finish before cache publication. Allocation or launch
failure retries the charged value serially. Release and ASan/UBSan scratch tests checked deep
trees, active root reuse and warm keys. Three partial launches with injected
allocation failures preserved the scalar score, cache and next trial.

Across 62 parallel trials, a scratch audit found no conflicting accesses
within 5,322 levels. All 4,089,610 dependencies read the intended earlier row.
All 1,190,618 slot reuses followed the last reader. Both 4,096-tip mappings also passed.

**ThreadSanitizer did not pass.** `dtlx_cache_failure` passed in 130.01 s.
`inside_reuse_correctness` timed out at 1,500.04 s (CTest exit 8). A separate
unfinished run logged 442 race warnings, including worker reads in
`join_into` against writes in `evaluate`. A fallback probe stopped after
151 warnings (exit 143). Its repeat matched scalar results but reported
693 race warnings (exit 134).

On this Mac a standalone test with eight writers and readers reported four
warnings in each of three `std::barrier` runs. All three `std::latch` controls
passed. The sanitizer may miss barrier synchronization here. This does
not clear the worker reports. Repeat both focused tests and the barrier
control under an independent ThreadSanitizer runtime and investigate any
remaining conflicts. The full suite, Linux comparisons, five-method benchmark
and implementation status remain with integration.
