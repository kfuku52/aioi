# Proposal 10 rejected: scalar DenseLu access changes

Neither implementation passed the preregistered exact numerical gate. No kernel
or inference timing was run and no product source was changed. There is no speed,
allocation or memory improvement claim.

The first candidate kept each substitution row in a scalar local and grouped four
independent residual rows. Release audits found 344 differing returned-bit records
(338 solves and 6 positive witnesses) among 1,026 native transcript records. Its
complete source, build commands, binaries and logs are preserved in
`benchmarks/results/performance-round2-20261023/10_dense_scalar/attempt01_bit_mismatch/`.

The source expressions retained each row's coefficient order, but the actual Apple
clang 21 arm64 assembly changed. Original backward substitution uses fused scalar
`fmsub`; the local accumulator enabled eight-wide `fmul` products followed by
ordered scalar `fadd`, changing rounding from n=9 onwards. The baseline residual
similarly uses an unfused eight-element prefix and fused tail, whereas four-row
residuals use fused `fmadd` throughout. Assembly and diagnosis commands are retained
with the failed attempt. No compiler/fast-math/FP-mode workaround was attempted.

The second implementation, preregistered in amendment 02 before timing, retained
`substitute` byte-for-byte and changed only residual grouping. General Release
audits matched exactly under both normal allocation and the separate instrumented
allocator: 924 matrix/RHS cases (834 accepted, 90 numerical rejections), 14 pivot/shape
boundary inputs, 6 RHS-size cases and 80 witness cases. The probe adds 4 allocation-failure
recovery cases. Successful finite general solves also passed independent
long-double residual checks and small well-conditioned independent solves; native
long double has 53 mantissa bits here and adds no precision.

The additional preregistered cancellation-sensitive residual corpus then rejected
that redesign. Of 11,776 cases, 949 changed acceptance: 915 were rejected by baseline but
accepted by candidate; 34 changed in the reverse direction. For example, Hilbert n=8,
reference=false, exponent=9, trial=1 was rejected by baseline with numerical exit 4
`Branching-process linear solve residual exceeds tolerance`, while the candidate
accepted it. Trial 18 at that same n/exponent changed in the opposite direction.
Both directions violate the contract regardless of which residual is numerically
closer. The RHS is `1+ldexp(integer/51,-exponent)` with seeded mt19937_64 as registered.

The entire second attempt is preserved in
`benchmarks/results/performance-round2-20261023/10_dense_scalar/attempt02_residual_boundary_mismatch/`.
`failure_summary.json` records counts, exact examples and transcript SHA256s.
Premeasurement sources/hashes and both methodology amendments remain available.
Both attempted builds used the actual common Release compiler, flags, SDK,
architecture and include paths from CMake. Timed binaries would use the normal
allocator; instrumentation was confined to separate probe binaries.

| Registered timing policy | Dimensions | Initial paired cells | Independent confirmation |
| --- | --- | --- | --- |
| reference=false | 1, 7, 15, 31, 63, 127, 255, 511 | 0/8 run: numerical gate failed | 0/8 run |
| reference=true | 1, 7, 15, 31, 63, 127, 255, 511 | 0/8 run: numerical gate failed | 0/8 run |

No workload or failing case was dropped. The Decimal 80 oracle, standalone allocation
count probe, ASan/UBSan, CLI and common five-method suite were not run for these
rejected candidates because the strict gate had already failed. Main-product
integration and adoption are not recommended. The existing scalar implementation
preserves the registered behavior.

Reproduction from repository root (all executable work remains serialized):

```
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/10_dense_scalar/failure_audit.py
python3 benchmarks/performance_round2_20261023/run_serial.py benchmarks/results/performance-round2-20261023/10_dense_scalar/attempt02_residual_boundary_mismatch/baseline boundary
python3 benchmarks/performance_round2_20261023/run_serial.py benchmarks/results/performance-round2-20261023/10_dense_scalar/attempt02_residual_boundary_mismatch/candidate boundary
```

The frozen attempt-specific drivers/headers/source hashes allow rebuilds without
replacing historical binaries or evidence. Run in a fresh result directory if a
future investigation changes this rejected proposal.
