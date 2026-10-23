# Performance round2 push validation, 2026-10-23

Publish the three selected changes from local commit `397957664062d0cd15260304968378da99998ab7` on top of remote main `41d856ada6c819c54025641c26eb06ae231f63c2`. The development version advances from 0.1.5-dev to **0.1.6-dev**. The original study and rejected experiment fixtures remain historical evidence.

The remote native workspace, subtree-pattern reuse and shared root/edge partial implementations are retained. Its broader `Impl::FailureGuard` supersedes the local inner catch that only cleared BEAGLE keys. The new allocation-interruption regression remains and passes. No other production changes are introduced by integration.

An earlier delivery attempt used remote `f6254edb5f14cc09ed0d1cae24decd635dd3c62a` and version 0.1.5-dev. Native/reference/install gates passed, but the sanitizer run was interrupted after discovering newer remote source and version changes. That superseded attempt is retained separately; it is not evidence for this source.

The first audit import failed because the driver applied development dependency paths only to subprocesses. The corrected driver also applies them to its in-process import. The first audit-only resume then stopped at an already-created integrity symlink; the final resume validates its exact target and retains it. Both failed setup attempts are preserved. No scientific audit rows had run in either failed attempt, and successful build/test/timing stages were retained unchanged.

## Delivery checks

| Gate | Actual result |
|---|---|
| Native Release, references off | 55/55 pass |
| Release with development Python references | 68/68 pass |
| Full Debug ASan + UBSan, native core and BEAGLE | 55/55 pass |
| Installed executable | Version, help, JSON, history/document and trace version contracts pass without Python/loader overrides |

Builds and tests use the repository CMake/CTest entrypoint, at most two build/test workers, and the shared execution lock. Native builds remain independent of Python. Release core flags: `-O3 -DNDEBUG -std=c++20 -arch arm64 -isysroot /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk -Wall -Wextra -Wpedantic -Wconversion -Wshadow`. Debug sanitizer core flags: `-g -std=c++20 -arch arm64 -isysroot /Library/Developer/CommandLineTools/SDKs/MacOSX.sdk -Wall -Wextra -Wpedantic -Wconversion -Wshadow -fsanitize=address,undefined -fno-omit-frame-pointer`. macOS leak detection is disabled; container-overflow checks and halt-on-error are enabled. Hosted Ubuntu checks, including leak detection, run after push and are not claimed here.

Frozen source: 1965 files. Actual Release binary SHA-256: `c71b31e725a79d1e2ef4281f2c6481ccb9deac84fcf4089b6ddd1601bd1525d5`. The installed executable SHA-256 is recorded separately in [push_evidence.json](push_evidence.json). All original bundle files retain their manifest hashes.

## Fresh five-method comparison

Both explicitly registered scopes retain all five methods. All timings are new on 2026-10-23; reused/imported rows are zero. Each method/input has one repetition, a 60-second wall ceiling and seed 0; aioi also has a 500,000 counted-evaluation ceiling. Equal wall ceilings do not imply equal consumed wall/CPU time or evaluation work. These measurements describe the integrated binary, without asserting a speedup over the older local study.

### standing: 112 inputs / 20 families

Scheduled 560 rows; statuses `{"success": 560}`. Common output pairs 112; all-success pairs 112. Accuracy/resource summary uses the protocol's family-balanced common set. All-attempt resource medians, including truncated attempts, are separate in the evidence JSON.

| Method | Success / scheduled | Partial / timeout / failed / missing / other | Common normalized RF | Mean wall seconds | Mean peak RSS MiB |
|---|---:|---|---:|---:|---:|
| GeneRax_DL | 112 / 112 | 0 / 0 / 0 / 0 / 0 | 0.129993 | 0.178711 | 11.275391 |
| GeneRax_DTL | 112 / 112 | 0 / 0 / 0 / 0 / 0 | 0.098071 | 0.184259 | 11.323047 |
| aioi_DL | 112 / 112 | 0 / 0 / 0 / 0 / 0 | 0.133551 | 0.318619 | 6.768066 |
| aioi_DTL | 112 / 112 | 0 / 0 / 0 / 0 / 0 | 0.104577 | 0.322796 | 6.792285 |
| aioi_DTLX | 112 / 112 | 0 / 0 / 0 / 0 / 0 | 0.086614 | 0.957658 | 8.339551 |


### aa: 2 inputs / 2 families

Scheduled 10 rows; statuses `{"success": 9, "timeout": 1}`. Common output pairs 1; all-success pairs 1. Accuracy/resource summary uses the protocol's family-balanced common set. All-attempt resource medians, including truncated attempts, are separate in the evidence JSON.

| Method | Success / scheduled | Partial / timeout / failed / missing / other | Common normalized RF | Mean wall seconds | Mean peak RSS MiB |
|---|---:|---|---:|---:|---:|
| GeneRax_DL | 2 / 2 | 0 / 0 / 0 / 0 / 0 | 0.000000 | 7.590472 | 16.609375 |
| GeneRax_DTL | 2 / 2 | 0 / 0 / 0 / 0 / 0 | 0.000000 | 7.345639 | 16.515625 |
| aioi_DL | 2 / 2 | 0 / 0 / 0 / 0 / 0 | 0.000000 | 15.380414 | 39.921875 |
| aioi_DTL | 2 / 2 | 0 / 0 / 0 / 0 / 0 | 0.000000 | 15.678219 | 37.968750 |
| aioi_DTLX | 1 / 2 | 0 / 1 / 0 / 0 / 0 | 0.000000 | 33.035027 | 40.125000 |

Non-success row: `fresh-aa-adoption:AA-16` / `aioi_DTLX` / repetition 0: **timeout**. The row, key, observed resources and limits are retained in the evidence; it is excluded from the common all-method output set when no output is available.

## Independent audit

Every scheduled execution key and output inventory is verified. Independent rooted/unrooted RF, JC/AA pruning, gamma/invariant semantics, schema/budgets/trace monotonicity, final reconciliation and fresh fixed-state replays pass for all eligible completed native rows. Exact check denominators and maximum absolute errors:

```json
{
  "checks": {
    "exact_keys_complete_inventories": 570,
    "independent_RF": 1138,
    "GeneRax_saved_model_rate_contract": 228,
    "native_schema_budget_trace_final_DTL": 341,
    "independent_JC": 336,
    "fresh_fixed_final_state": 341,
    "independent_AA": 5,
    "independent_gamma_I": 5
  },
  "maximum_absolute_errors": {
    "independent_JC": 1.1823431123048067e-11,
    "independent_AA": 2.9103830456733704e-11,
    "fresh_state": 1.8189894035458565e-12
  }
}
```

Commands, source and binary identities, suite configurations, host identities, all 570 row keys/statuses, summaries, failed/truncated rows and audit hashes are retained in [push_evidence.json](push_evidence.json). Raw logs, caches, immutable sources and replay artifacts remain under `benchmarks/results/performance-round2-20261023/push-v2/`. Existing uncommitted work is preserved separately and is not included in the push.
