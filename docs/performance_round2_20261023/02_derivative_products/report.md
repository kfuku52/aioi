# Proposal 2: hoist category/eigenvalue derivative products

**Rejected: the actual candidate fails the registered bit-identity gate.**
No production source was changed and no performance measurements were run.

The candidate calculates `eigenvalues[k] * rates[cat]` once per invocation,
appending these values to the existing decay vector. It retains one allocation,
recomputes products after public model mutations, and leaves the written
`exp(eigenvalue * length * rate)` and `v * lambda * lambda` expressions and sums
in their original order. The patch is retained only as a rejected experiment in
`benchmarks/performance_round2_20261023/02_derivative_products/production.patch`.
The registration and its pre-timing methodology amendments are in
[registration.md](registration.md).

Two initial extracted-helper checks failed before timing. Instrumentation located
the first mismatch between the actual frozen baseline and the extracted candidate.
The failed harnesses, binaries, commands and logs remain under
`benchmarks/results/performance-round2-20261023/02_derivative_products/failures/attempt01`
and `attempt02`. This comparison alone could not establish the actual candidate's
behavior, so the final verification uses separate actual-method transcripts.

Both actual drivers build successfully with the frozen baseline's Apple Clang
21.0.0, C++20, Release `-O3 -DNDEBUG`, arm64 and explicit macOS SDK flags. The
baseline links the unchanged frozen archive. The candidate compiles the complete
isolated patched `likelihood.cpp` before that same archive; the archive does not
select its original likelihood object. Both use the identical pinned CPU BEAGLE.
All builds and verification ran under the common serialization lock.

Each driver produces 879 ordered records: 2,628 returned double bit patterns plus
three invalid-length exception records. Local validation, including all seven
allocation-failure injection points and subsequent recovery, completes in each
driver. The sampled GTR+G4+I derivative call retains seven allocations: **7 → 7**.
Local `status: passed` in `verification.json` describes completion of those local
checks; the authoritative cross-binary result is **failed** in
`actual-equivalence.json`.

The first actual mismatch is record 434: LG, uncached mixture, full preparation,
invariant fraction zero, and `denorm_min` trial length (double bits `1`).

| Returned field | Frozen baseline bits | Candidate bits | Difference |
| --- | ---: | ---: | ---: |
| log likelihood | 13880077417929849008 | 13880077417929849008 | identical |
| gradient | 4659806917840510958 | 4659806917840510950 | 8 ULP |
| Hessian | 13922068052362727679 | 13922068052362727645 | 34 ULP |

This confirms the earlier discrepancy in the actual replacement translation unit.
The source expressions retain their written order, but the compiled behavior does
not satisfy the required exact result. No numerical tolerance was substituted.

The two complete transcripts are `baseline-actual-bits.jsonl` and
`candidate-actual-bits.jsonl` in the numbered result directory, alongside actual
build/verification commands, logs, executables and the first-difference record.
The parent's `actual_audit.py` reruns both retained executables into fresh
transcripts and reproduces both original transcripts byte-for-byte. The audit
verifies source hashes, records binary/transcript inventories and finds 216
different records among 879, with the same first mismatch at 434 and 8/34 ULP
differences. `actual-audit.json` reports `pass-audit-of-rejection`; the candidate's
equivalence gate remains failed.

All **6/6 registered timing cells and 42/42 measured pairs remain unrun** because
verification failed first. There are no wall/CPU/RSS speedup observations, second
series, actual-CLI confirmation, sanitizer run, or five-method result for this
candidate. No performance or whole-inference improvement is claimed. The shared
Apple M2 Max host remains a limitation for any future measurement.

Reproduce the strict failed verification from the repository root:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/02_derivative_products/run.py --verify-only
```

The expected outcome is exit 1 with `actual baseline/candidate returned-bit or
exception transcript differs; no timing`. Keep this patch out of integration.
