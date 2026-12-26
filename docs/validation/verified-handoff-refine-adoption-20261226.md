# Verified rate refinement at the timed DTLX handoff

26 December 2026 JST · aioi 0.1.62-dev · snapshot `5724fbfc` · M1/M4/M6 ·
[AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§3, 6, 8, 11–13, 15–16 · RQ-05–06, 08–12, 14, 16–18, 20

In the [earlier Linux searches](handoff-linux-20261225.md#one-hour-search),
ten runs reached main search after a timed handoff and none started a joint
fit. The [trial](verified-handoff-refine-20261226.md#what-this-isolates)
uses a short pass over D/T/L and η on the committed tree to improve the
objective before main search. The [dispatch and reporting rules](../file_formats.md#experimental-dtlx-boundary-handoff)
leave runs without a wall limit unchanged. The [six earlier endpoints](handoff-endpoints-20261226.md)
used that schedule and predate this change.

## Matched Linux evidence

The supplied pre-merge Shirokane comparison used Linux GCC 13.2 and
12 fitted restart states at nominal 60, 90 and 180 s limits. J adds the
sequence log likelihood, log of the summed reconciliation likelihood
and any declared penalty.
After one warm-up per case, **J improved in all 28 measured pairs** by
0.90097 to 7.79269 nats, median 4.74208. Each pair had exactly the same
best η-profile J before refinement. Unrooted RF distance to truth was unchanged.
Median paired candidate/baseline ratios were 1.01234 for wall time
(median increase 1.505 s) and 1.02504 for CPU. Wall time includes startup
and finalization. The ceilings allow different amounts of work.

Eight separate one-hour pairs covered both orders. The first run always
had higher J **before** refinement. Each arm won four final comparisons.
These results support a gain on matched starts. They establish neither
end-to-end superiority nor a throughput gain. Integrated controls remain
pending. The supplied baseline labels `f774cb80` and `f7490b23` identify
the same production code.

## Local checks

Applied the [measured patch](../../benchmarks/streamed_spr/verified_handoff_refine.patch)
with `/usr/bin/patch -p1 -F0` without offsets or rejects. All six SHA-256
values matched the supplied targets.

| Adopted file | SHA-256 |
| --- | --- |
| `include/aioi/detail/transfer_handoff.hpp` | `3fee01f907a72cf937953ce59146eb4f855ddb1fee415999cef2ade16eabe0ec` |
| `src/cli/analysis.cpp` | `6369a856b82e03560239cc86e3b426e7da7f57aed5980c9867877c24f549aa7c` |
| `src/reconciliation/undated.cpp` | `8e62cae7e0bd0ef33e6af4fe58cec0d50a8269e54cc5040d9e0a61430b0cd2a5` |
| `src/search/nni.cpp` | `6253a420ab5efd0ff9a66be7634be3db0a87a495e63ba0c8d7104bf3bfe42d96` |
| `tests/unit/dtlx_cache_failure_tests.cpp` | `a00178403585e8b484a6a8a55e0682ba140080569750325e442d46e4825a24ec` |
| `tests/unit/inside_reuse_tests.cpp` | `3b3f72e868cc0594d0167fff98db94b0de53bb83b66894dc97a4f2e7a28ae158` |

The private graph shares ordered dependencies and storage. Each point
rebuilds its solvers and recomputes all numeric rows, including observations
and recipient means. Workers synchronize at each level and join before
reuse or cleanup. Workspace failure stops proposals. Only a fresh scalar
check can commit an improvement. Deadline polls govern starts, so an
evaluation in progress can overrun.

On macOS 27.3.1 arm64 with AppleClang 21 and CMake 3.31.8, the
[trial build](verified-handoff-refine-20261226.md#reproduction) used the
pinned CPU BEAGLE source and `--parallel 4`. Release passed
[27/27 focused tests](verified-handoff-refine-20261226.md#verification-and-limits)
in 192.42 s and 11/11 additional native tests.
Python 3.12.16 with NumPy 2.5.4, SciPy 1.18.1 and jsonschema passed
all four trial references, including AA and FreeRate, plus both MSC
references and the document contract. The Release build matched all
100 baseline compiler warnings by file and message. The version contract
reported one CMake CMP0054 developer warning.

With `-DAIOI_ENABLE_SANITIZERS=ON`, ASan and UBSan passed the same
27/27 Release tests (720.17 s) and 4/4 Debug checks for CPU, memory,
progress and cache failures. Both Release runs made 92,630 inside reuse
checks. The five rate points agreed with fresh dense scores within 10⁻⁸
and had equal ascertainment corrections. Simulated deadline and reserve
stops spent two charges each and kept the original state.

With `-fsanitize=thread -gline-tables-only -fno-omit-frame-pointer`,
`dtlx_cache_failure` passed with 1,131/1,131 allocation recoveries.
A separate eight-worker probe changed D, T and L, then revisited
the initial point. All five scores matched fresh scalar evaluations
exactly. All 77 CTest executions passed with no skips or sanitizer
diagnostics. Race coverage is specific to the macOS worker paths exercised.

The archive, all 30 input files and the etahour plan matched the
[recorded hashes](handoff-linux-20261225.md#audit-and-limits). With the
Mosaic DNA start, eight threads, 256 evaluations, a 180 s limit and
fraction `1e-15`, the ledger charged one boundary evaluation, 20 for η,
10 rate trials, one successful check and 224 main evaluations.
Without a wall limit the baseline and patched builds matched on tree
and trace bytes and ten JSON fields including scores, model, search,
budget and reconciliation state.

Ten additional 4,096-tip DNA checks covered the 199/200 evaluation
threshold, explicit cache options, a CPU limit, zero transfer, retained
zero η, a penalty and a complete sweep. All 13 CLI runs returned feasible
partials at the evaluation limit (exit 6). Schema, stdout, progress totals,
ordered trace, timing, conditional slices and returned state agreed.
The largest absolute final reconciliation difference was 2.18 × 10⁻¹¹.
The three Mosaic runs reported 1,005 warnings each and the ten synthetic
runs 262 each, mostly species detection assumptions. All had empty stderr.
