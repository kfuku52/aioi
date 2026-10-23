# Proposal 4: transition destination storage

Status: **optimization REJECTED under the registered wall-time gate**. No product
source has been edited. Full original
and optimized likelihood translation units use the common baseline's exact
Apple compiler, optimization, architecture, SDK, warning and link settings.

The isolated patch moves the existing transition arithmetic into a private span
helper. The public vector-returning method remains available. Native per-node
storage and the retained BEAGLE input buffer receive category matrices directly,
eliminating one temporary result-vector allocation and copy per category. The AA
decay-vector allocation is deliberately retained; spectral arithmetic is outside
this proposal. The invariant category clears its destination before writing the
identity, preventing stale off-diagonal values after buffer reuse. Buffers cannot
alias the const substitution fields because all helper callers use independently
owned native/BEAGLE storage or a newly allocated public result vector.

The registered gate, workload sizes, seed and numerical rules are in
`registration.json`. Eight cells cover native and BEAGLE calls, DNA and AA,
many changed matrices with eight sites and a 128-taxon, 256-site representative
alignment with one changed edge. Allocation counts exclude setup and are measured
on warm calls. All raw failures and nonmatching outputs will be retained.

Before timing, allocation counting was moved into a separate untimed complete
workload probe. The likelihood is then rewarmed identically and the digest reset;
counting stays disabled during timed calls. Original/amended protocol and source
hashes are retained. The workload sizes, gates and repetition counts are unchanged.

The first focused run exposed an inherited recovery defect: the frozen baseline
commits BEAGLE partial keys before all transition allocations and backend updates
succeed. Its existing standalone allocation test returned 168 incorrect retries
out of 421 injected failures, and the initial optimized source returned 48 out of
141. A larger failure-index sweep (800 instead of 160) reproduced both totals.
The common 57-test CTest suite did not register this standalone allocation test.
Initial failing sources, binaries, output and command logs remain in
`initial-build`, `allocation-diagnostic.json` and the diagnostic hash inventory.

An independent, minimal `allocation-recovery.patch` now clears partial keys if a
BEAGLE update throws, so a retry recomputes them. Both measurement variants receive
this same correction, and the optimization patch is relative to the corrected
baseline. The correction does not suppress exceptions or change successful-path
arithmetic/order. Corrected baseline recovery passes all 421 injections at both
sweep limits; corrected candidate recovery passes its 141 injections. Full-TU
fixed-work verification matches exactly (21,160 checks; digest
`16068242602573080134`). Preparation, branch, recovery and AA tests pass. The
correction and the allocation-counting amendment were recorded before any timing.

The complete first series contains 128/128 successful processes: eight discarded
warmup pairs and 56 measured pairs. All 64 pairs have identical output digests and
matrix-update counts. Every pair removes exactly five C++ allocations per updated
branch matrix, one for each category of the registered Gamma4+I models.

| Cell | Median paired primary wall ratio, candidate/baseline | Change |
| --- | ---: | ---: |
| Native DNA, matrix stress | 0.82982 | -17.02% |
| Native AA, matrix stress | 1.03257 | +3.26% |
| BEAGLE DNA, matrix stress | 0.73339 | -26.66% |
| BEAGLE AA, matrix stress | 0.97158 | -2.84% |
| Native DNA, representative | 0.93065 | -6.93% |
| Native AA, representative | 0.96566 | -3.43% |
| BEAGLE DNA, representative | 0.91399 | -8.60% |
| BEAGLE AA, representative | 1.12052 | +12.05% |

The representative BEAGLE AA cell is slower in all seven measured pairs and
exceeds the unchanged 3% wall-regression gate. Its CPU ratio is 1.02027, indicating
that shared-host scheduling affects wall measurements, but this does not satisfy
the registered wall gate. Native AA stress also exceeds 3%. The BEAGLE DNA stress
outlier (paired ratio 3.83892) is retained. No outlier, cell, failed check or prior
version was discarded. Peak RSS is approximately unchanged. Phase/kernel results
do not establish a whole-inference speedup.

Consequently there is no second timing series, sanitizer execution, completed CLI
performance run, five-method run or optimization adoption for this rejected
proposal. The independently verified recovery correction remains a separate
correctness finding. The conditional sanitizer/CLI tools and protocols are saved
but **UNRUN**.

Preparation creates only isolated source and a reviewable `candidate.patch`.
Recorded build and first-series commands:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/04_transition_storage/build.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/04_transition_storage/measure.py first
```

The build driver compares fixed-work output digests between separately linked
baseline and candidate tools and runs the existing preparation, branch,
allocation-recovery and AA unit tests. Raw stdout/stderr, per-process wall,
CPU/RSS/allocation/work samples and all paired ratios are preserved in
`measure-first/{raw,pairs,summary}.json`; exact source/object/binary/library/flag
hashes are in `source-hashes.json` and `binary-manifest.json`.

The subagent's first `audit.py` wrapper was cancelled while queued at root's
request to free an agent slot. The parent subsequently completed the saved
aggregation/inventory command under the common lock. It confirms all 128 process
records, 64 exact pairs, per-cell allocation/work/CPU/RSS and hashes, and preserves
both failed cells. Its final status is **REJECTED**, as reported above:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/04_transition_storage/audit.py
```
