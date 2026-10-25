# P12 optimizer correctness comparator

The two complete optimizer translation units differ only in the four private
iteration vectors from proposal 12. The baseline is published main `2814e62`,
already including the prior finite-difference gradient scratch improvement.
Neither source is linked into the installed product from this directory.

`verification_driver.cpp` retains the historical 720 full observable-trace cases
from `performance_round2_20261023/09_optimizer_scratch/driver.cpp` and expands
its allocation-failure sweep to finite/analytic gradients with 0/3 iterations.
This reaches the reused work vectors, unlike the original zero-iteration sweep.

Run under the common execution lock:

```sh
python3 benchmarks/performance_12_20261025/run_serial.py \
  python3 benchmarks/performance_12_20261025/optimizer_verification/verify_optimizer.py
```

The script reads the actual frozen baseline CMake flags, snapshots its sources
and header, then compiles/runs separate Release and ASan+UBSan comparators. Every
attempt is retained under ignored `benchmarks/results/performance-12-20261025/optimizer-verification/`.
Commands, flags, source/binary hashes and stdout/stderr
are saved. No performance measurements or core edits are performed here.

The first attempt, `attempt-1792903030043910000`, passed:

| Build | Exact baseline/candidate trace cases | Allocation failures and clean retries |
|---|---:|---:|
| Release, `-O3 -DNDEBUG` | 720/720 | 156/156 |
| ASan+UBSan, `-O1 -g -DNDEBUG` | 720/720 | 156/156 |

All four compile/run commands exited 0. Sanitizers used
`detect_leaks=0:detect_container_overflow=1:halt_on_error=1` and
`UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1`. This is Mac memory/undefined
behavior coverage, not leak-detection evidence.

Release digest: `9c1475684d3bdb4f`; sanitizer digest: `b3e5aa3935b14cdf`.
The two build modes have different aggregate digests. Each comparator verifies
the candidate against its same-build baseline exactly; cross-build bit identity
is not claimed. The report's result JSON records this distinction explicitly.

This comparator establishes neither a runtime benefit nor complete-inference
correctness. The parent study's timing, native/reference tests, inference
controls and five-method refresh remain separate gates.
