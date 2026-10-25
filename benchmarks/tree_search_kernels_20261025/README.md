# Tree candidate generation: twelve proposals

[Decisions, evidence and limits](../../docs/tree_search_kernels_20261025/report.md).
The timing harness targets macOS arm64; Python is development-only.

Use immutable Release sources/builds and the existing shared execution gateway:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/tree_search_kernels_20261025/build.py --source BEFORE_SOURCE --build BEFORE_BUILD --candidate-build AFTER_BUILD --directory NEW_KERNELS
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/tree_search_kernels_20261025/measure.py --kernels NEW_KERNELS --directory NEW_MEASUREMENTS
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/tree_search_kernels_20261025/cli_pairs.py --baseline OLD_AIOI --aioi NEW_AIOI --directory NEW_CLI_PAIRS
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/generax/fair_compare.py --aioi NEW_AIOI --suite benchmarks/tree_search_kernels_20261025/five_suite.json --directory NEW_FIVE --cache NEW_CACHE --no-import
```

`measure.py --integrated` tests the combined kernel99. Confirmation accepts
`--calibration OLD_SUMMARY` to fix longer loop counts from baseline times.
All output directories are new. Warmups, failures and planned slots are retained.
Run `audit.py` after timing, with the reference development Python dependencies.
