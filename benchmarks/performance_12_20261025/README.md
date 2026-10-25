# Twelve runtime proposals, 2026-10-25

See [protocol](../../docs/performance_12_20261025/protocol.md) for registered
workloads and gates, and [report](../../docs/performance_12_20261025/report.md)
for all twelve decisions, historical measurements and final-validation status.

`setup.py`, `build.py`, `confirm.py`, `integration.py`, `delivery.py`,
`inference_pairs.py`, `finalize.py` and `readout.py` preserve the original
0.1.6 screening and superseded0.1.7 integration workflow. Their historical
receipts and binaries remain under the old study worktree; do not rerun those
entrypoints against existing output directories or treat their expected
four-proposal/23-cell panel as the current three-proposal addition.

The coordinated final source adds P02/P11/P12 to published0ac8c26. P10 is
already upstream. Use `shared_kernel_check.py` for the17-cell actual-library
comparison, through `run_serial.py` and the bundled development Python.
The helper requires fresh output and records commands, flags, identities,
exact-work results, failures and the independent audit. It does not run or
claim the common final CTest, install or five-method checks. The accuracy
coordinator runs those once on the final shared source and updates the public
implementation/five-method readouts before the single0.1.9-dev push.

Timing drivers are compiled without replacement `operator new`. Separate
untimed binaries count C++ allocation requests; they do not count all malloc
calls or establish RSS savings. `p11/verification.cpp` and
`optimizer_verification/` preserve API/error/ownership and callback-retry
comparisons supporting adoption. Original benchmark failures and initially
regressing cells are retained.
