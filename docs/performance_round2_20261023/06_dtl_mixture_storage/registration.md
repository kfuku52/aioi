# P06: bounded DTLX mixture ownership storage

Registered 2026-10-23 before candidate compilation or timing. The baseline is the
frozen `benchmarks/results/performance-round2-20261023/baseline-source`, using
the shared Release baseline build. This proposal concerns the actual optimized
`UndatedDtl::evaluate_optimized` path with `reuse_inside=true`, rather than the
uncached independent numerical backend.

Replace the two `reserve(5)` vectors at an uncached internal gene node by five
stack-owned shared pointers and five borrowed term views, passing the active
prefix as a span. Binary gene nodes have at most two eligible children, each
contributing two reversed terms, plus the original term: 1 + 2 * 2 = 5.
Do not change term order, the base term at eta=1, shared ownership lifetime,
arithmetic, cache keys/accounting/eviction, traversal, public interfaces or the
independent/reference path's construction.

Verification freezes these gates:

- Bit identity of all three score fields and equal bilinear counts and all
  cache/solver statistics in identical successful traces, baseline vs candidate.
  Record floating-point bits in the trace; compare the complete JSON output.
- Species sizes 1, 2, 4, 16, 32, 64, 128 and 1000, balanced trees, duplicated
  species mappings, DL and DTL transfer rates, eta=0, .37, 1 and repeat .37.
  Use absent, default and severely evicting caches. Large species1000 audit uses
  64 genes to keep the frozen adverse fixture tractable.
- Candidate NNI/SPR/root traversal with skipped views/rollback, public branch
  mutation and label mutation/restore, parameter generation and parent lifetime,
  plus independent batched replay for small fixtures (absolute error <=1e-9,
  separate from baseline/candidate bit-identity gate).
- Invalid eta and nonbinary-tree exception type/message/exit code, full `Inside`
  leaf/join values/counts/log-scale, and injected `bad_alloc` at every allocation
  of a small cold evaluation, followed by successful reuse and score recovery.
  Allocation sweep paths have different allocation counts by construction;
  compare successful recovery scores rather than failure indices/counter totals.
- Run existing candidate, root reuse and reconciliation reuse unit tests for
  both variants; run ASan/UBSan on the driver if the candidate survives.

Timed cells (all use optimized numerical execution):

| Cell | Species / genes | Rates d,t,l | Eta | Cache | Calls |
|---|---:|---|---:|---|---:|
| tiny_dl | 4 / 8 | .02,0,.3 | 0 | disabled | 2000 |
| tiny_dtlx | 4 / 8 | .02,.01,.3 | .37 | disabled | 2000 |
| medium_dtlx | 32 / 64 | .02,.01,.3 | .37 | disabled | 30 |
| large_dtlx | 128 / 128 | .02,.01,.3 | .37 | 8192 bytes / 3 entries | 4 |
| boundary_one | 32 / 64 | .02,.01,.3 | 1 | disabled | 30 |
| warm_dtlx | 32 / 64 | .02,.01,.3 | .37 | default, prewarmed | 20000 |
| root_dtlx | 32 / 64 | .02,.01,.3 | .37 | default + root reuse | 4 scans of first 64 roots |

Allocation counts use separate invocations so counting overhead does not alter
timing. Each timed cell has one warmup pair and seven alternating paired repeats;
save process/kernel/setup wall and CPU, peak RSS, exit status, command, output
hash, source and binary hashes. No seed-dependent decisions; balanced fixture
construction is deterministic. First series needs >=5% affected-path median
wall reduction or at least one allocation saved per hot call, with no measured
representative cell regression >3%. Confirm with a second independent series.
No adoption on a noisy/incomplete series. Setup and kernel time stay separate.

Before the first pipeline obtained the execution lock, register a duration rule
for the independent confirmation: use the same seven cells and the exact same
binaries; multiply each cell's fixed call count by
`max(1, ceil(1.0 / first-series baseline median kernel seconds))`, derived only
from baseline duration. Freeze those integer multipliers before confirmation.
This targets at least one second of baseline kernel work per process without
selecting workloads based on candidate effects. Keep one warmup and seven
alternating pairs and the original numerical/allocation/regression gates.

All builds, audits, tests and timing series must be launched through the common
`run_serial.py`, without nested locks, using at most two compile jobs. The host
is a shared Apple M2 Max; other user/OS activity is not controlled. Whole CLI
inference, native/reference tests, integrated sanitizer coverage and the common
five-method suite remain parent integration gates, not claims from this harness.
