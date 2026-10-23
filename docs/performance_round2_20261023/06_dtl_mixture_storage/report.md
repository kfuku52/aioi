# P06: bounded DTLX mixture ownership storage

Verdict: **recommend retaining P06 for integration**. The original and independent
confirmation panels, added cold control, consistent sanitizer and actual CLI
proposal gates pass. This demonstrates two fewer allocations per uncached
mixture and a reproducible small-DL speedup. It does not establish a general DTLX
or end-to-end inference speedup. The parent has applied the original patch to its
working tree; combined native/reference/sanitizer/ML/five-method validation and
commit remain pending. The lightweight saved-evidence inventory audit remains a
separate pending check. First-series source, binaries, registration and data remain frozen.

The source inspection found two fixed-size heap vectors at each uncached internal
node of the actual optimized DTLX evaluation. The isolated overlay replaces them
with five-element arrays, retaining `shared_ptr` ownership until accumulation
finishes even if raw cache entries are evicted. An active span preserves the exact
base/left/right term sequence. Reference term construction is unchanged; its
existing vector converts to the span helper without changing arithmetic.

The scope, workload matrix, exception/lifetime/equivalence gates and two-series
adoption rules are frozen in [registration.md](registration.md). The
driver uses public optimized evaluation, cache budgets and streamed candidates;
it does not compare against the unrelated slow numerical backend for speed.

The Release first series used the exact frozen compiler, arm64 architecture,
macOS SDK, `-O3 -DNDEBUG -std=c++20` flags and link settings from CMake metadata.
All 49 measured pairs and 112 timing processes completed, with identical hashes
and no failures/timeouts. Allocation counting ran in separate processes and was
disabled in timed blocks. The shared Apple M2 Max host had other user/OS activity.

| Original cell | First paired median candidate/baseline | Allocations saved over registered calls |
|---|---:|---:|
| tiny_dl | 0.92063 | 28000 |
| tiny_dtlx | 0.95945 | 28000 |
| medium_dtlx | 0.99060 | 3780 |
| large_dtlx | 1.00556 | 254 |
| boundary_one | 0.99272 | 3780 |
| warm_dtlx | 1.00385 | 0 |
| root_dtlx | 1.00520 | 312 |

The first kernels lasted only 2–26 milliseconds, so that panel alone establishes
an allocation reduction and a preliminary timing signal. The observed saving is
exactly two allocations per uncached internal
mixture. The fully cached path performs no mixture construction and remains at
zero tracked allocations. All first-series median regressions are below 3%.

The complete successful audit traces match exactly (SHA-256
`e1f87ce4e3719169481cde2cc27627a56d8807d1d0966b018521af0e2b726e12`), including
score bits, bilinear counts, cache and solver statistics. Audits cover the
registered species1–1000 matrix, eta boundaries, duplicate mappings, absent/warm/
evicting caches, candidate/root/rollback, public edits, rate generations,
independent small-case replay and exception contracts. Baseline recovered from
618/618 injected allocation failures; candidate recovered from 582/582 after its
allocations were removed. The candidate frontier, directional root and
reconciliation reuse unit tests pass for both variants (6/6 executions).

The first allocation statistics exposed an interpretation limit: `large_dtlx`
evicts during its first traversal, then retains the complete root for subsequent
calls. Preserve that original behavior. The new
[confirmation amendment](confirmation_amendment.md) registers an additional
cache-disabled `large_cold` cell with its own 14-pair / 32-process denominator;
it does not replace or hide the original seven cells.

The independent confirmation retained the original binaries and all seven cells.
Its fixed multipliers came only from first-series baseline durations. All 49/49
measured pairs and 112/112 processes passed exact hash/work and <=3% median
regression gates. Ratios below are medians of the seven paired ratios, rather
than ratios of the two column medians.

| Original cell | Baseline kernel median (s) | Candidate kernel median (s) | Confirmation paired ratio |
|---|---:|---:|---:|
| tiny_dl | 1.014046 | 0.942616 | 0.92796 |
| tiny_dtlx | 1.021057 | 0.990239 | 0.97476 |
| medium_dtlx | 0.974608 | 0.970675 | 0.99520 |
| large_dtlx | 0.005476 | 0.005438 | 0.99692 |
| boundary_one | 0.992686 | 0.982410 | 0.99405 |
| warm_dtlx | 0.995263 | 0.999013 | 1.00195 |
| root_dtlx | 0.115432 | 0.115086 | 0.99532 |

Small DL improves by 7.20% in confirmation, consistent with its first 7.94%
signal. Other effects are small; adoption relies on the independently verified
allocation reduction and absence of a >3% representative median regression.
The one-second target was not achieved by the original large/root cells because
their retained caches avoid repeated cold work; their actual durations are shown
above. Keep their warm/control interpretation. All individual outliers remain in
the raw data, including a 13.7% warm-cell pair regression; no sample was trimmed.
Median process peak RSS for every original confirmation cell was 9,715,712 bytes
for both variants, so no process-memory reduction is claimed.

The separate `large_cold` control performs a cold optimized traversal on every
call: four calls produce 2,524 joins, zero cache hits and identical score hashes.
Its allocation probe drops from 11,938 to 10,922 allocations, saving 1,016 =
4 * 127 * 2. Initial and independent confirmation each pass 7/7 pairs and 16/16
processes: paired ratios 1.00292 and 0.99783. The latter uses a baseline-derived
58x multiplier and lasts 0.994757/0.995933 seconds (baseline/candidate kernel
medians). This supports no material large-case speedup and no measured regression.
Across both original panels and both cold panels, all 112/112 kernel measured
pairs and 256/256 timing processes complete; none are failed, partial, timed out,
missing or omitted.

Consistent ASan/UBSan builds instrument the entire frozen core and BEAGLE at
`-O1 -g`, retain container-overflow checks and halt on errors. The complete custom
matrix, all 582/582 candidate allocation-failure recoveries, the added cold
control and all five affected native tests pass: candidate DP, root stream,
directional root, reconciliation reuse and model correctness. The isolated source
uses the verified P06 overlay; it does not include P04's separate BEAGLE guard.

Actual completed inference covers all three preregistered models. All 21/21
measured pairs and 48/48 total processes exit successfully with exact scientific
JSON, final tree and search trace; all median wall regression gates pass.

| CLI model | Baseline wall median (s) | Candidate wall median (s) | Paired wall ratio |
|---|---:|---:|---:|
| DL | 0.031971 | 0.032277 | 1.01385 |
| DTL | 0.034960 | 0.034778 | 0.99588 |
| DTLX | 0.032108 | 0.032532 | 0.99780 |

These 32–35 ms processes are startup-sensitive; CPU medians are 0.02 seconds at
the collector's coarse resolution. They establish completion/equivalence and
the registered regression gate, not an end-to-end speedup. Raw wall/CPU/RSS,
commands, binary/input hashes and all output files are preserved. The modest
tradeoff is bounded local stack storage for five owners and term views; cache
limits/accounting, normalization, arithmetic and trial order remain unchanged.

The root-owned continuation completed successfully on 2026-10-23 at
15:47:40–15:51:27 JST. Its recorded command was:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/06_dtl_mixture_storage/continue.py
```

The initial mixed-archive sanitizer approach was retired before
use because another study found inconsistent libc++ container annotations; no
sanitizer check is disabled. The common five-method suite on the actual integrated
binary and combined validation remain parent requirements; this proposal report
does not certify those unrun gates or a commit.

Evidence lives in
`benchmarks/results/performance-round2-20261023/06_dtl_mixture_storage/`:
`first-{summary,raw,allocations,hashes,verification,toolchain}.json`,
`confirmation-{summary,raw,manifest}.json`, `large-cold-*-summary.json`,
`large-cold-allocations.json`, `sanitizer-full-{manifest.json,*.log}`,
`cli-{results,raw,manifest}.json` and each CLI folder's complete outputs.
The final saved-evidence audit command is:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/06_dtl_mixture_storage/final_audit.py
```

It records complete output/source/binary checksum inventories and rechecks raw
denominators, exact work/science, baseline-only multipliers, fault recovery,
instrumentation flags and isolated source scope without rerunning timings.

Production patch: `benchmarks/performance_round2_20261023/06_dtl_mixture_storage/production.patch`.
Complete isolated overlay:
`benchmarks/results/performance-round2-20261023/06_dtl_mixture_storage/candidate-source/src/reconciliation/undated.cpp`.
