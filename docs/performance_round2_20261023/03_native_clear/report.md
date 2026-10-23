# Proposal 3: remove redundant native-pruning clears

The candidate is rejected by the registered first-pass performance gate. No production source or default is changed.

The minimal patch removes the row-wide CLV and scale clears in `SequenceLikelihood::Impl::prepare_native`. Every CLV value and internal scale is assigned before use. Leaf scales retain an explicit positive-zero assignment, including after NodeIds change leaf/internal roles. Arithmetic order, normalization and dependency-key commit points remain unchanged.

The frozen Apple M2 Max baseline and candidate use the absolute CMake compiler, Release flags including `-O3 -DNDEBUG -std=c++20 -arch arm64`, the explicit SDK and warnings, and the same pinned BEAGLE library/link settings. Candidate likelihood object is linked before the unchanged baseline archive. All commands use the shared serial lock. Other user/OS activity remains possible on this host.

| Cell | Baseline native median, s | Candidate native median, s | Paired native ratio | Public edge ratio | Process wall ratio | CPU ratio | RSS ratio | Exact pairs |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| dna-full | 0.075650 | 0.074369 | 0.9813 | 0.9834 | 0.9903 | 0.9855 | 0.9993 | 7/7 |
| dna-incremental | 0.021087 | 0.020699 | 0.9815 | 0.9916 | 0.9965 | 0.9952 | 0.9992 | 7/7 |
| aa-full | 0.062284 | 0.061412 | 0.9836 | 0.9860 | 0.9834 | 0.9826 | 1.0000 | 7/7 |
| aa-incremental | 0.030433 | 0.030577 | 0.9958 | 1.0000 | 1.0003 | 0.9995 | 0.9982 | 7/7 |

Ratios are candidate/baseline medians of paired ratios; process CPU and peak RSS include setup. Public edge timing includes preparation plus one score per preparation; native timing is the affected production phase, measured by existing opt-in instrumentation. The independent scalar reference is used only for correctness, never as a timing baseline. One external warmup pair per cell is discarded; each process also primes its workspace once. All 64 planned processes completed, retaining 28 measured pairs and four warmup pairs; none is dropped. No allocation reduction is claimed.

Before timing, candidate-linked preparation, branch-search and AA tests pass. The allocation-injection test fails identically for both frozen baseline and candidate: 421 injected failures, 168 incorrect recoveries, all in the unchanged BEAGLE evaluation path (`preparation=0`); native preparation has zero incorrect recoveries. Both exit 1 and stdout/stderr are byte-identical. The registered CMake suite passes 57/57 but omits this existing source test. The BEAGLE key transaction defect remains an adoption blocker, with evidence retained in baseline-allocation-defect.json; it is not waived or called passed. Baseline/candidate independent score/profile/derivative digests are bit-identical. The additional deterministic audit covers DNA/AA, cached/full native profiles, BEAGLE/reference comparisons, ambiguous masks, impossible zero masks, zero weights/rates/branches, root/NNI edits and rollback, model updates and workspace recreation. Independent engine comparisons retain their existing numerical tolerance, while before/after output digests require exact bits. The allocation-injection test covers interrupted preparation retry and rollback; its baseline failure is reported separately above.

`sequence_preparation_tests`: Sequence preparation checks=25107; column reconstruction, first occurrence, relabel, NodeId permutations, model invalidation and rollback verified

`sequence_branch_tests`: Sequence branch checks=169; saved preparation rows=48443; frozen transition bits, independent pruning, budgets, public mutation/model/release and private frontier verified

`sequence_allocation_tests`: Injected failures=421; retry checks=421; incorrect recoveries=168

`baseline-allocation`: Injected failures=421; retry checks=421; incorrect recoveries=168

`aa_tests`: 3720 AA checks passed

`baseline-verify`: {"checks":3556,"digest":12276088250444662936}

The registered screen requires at least a 5% median reduction in the affected phase and no representative native cell regression above 3%. This candidate does not satisfy that screen. The second timing series, actual CLI, sanitizer and common all-five candidate suite are explicitly unrun after rejection; these are not claimed as passed.

Registration: [registration.json](registration.json). Minimal patch and reusable drivers: `benchmarks/performance_round2_20261023/03_native_clear/`. Raw samples, provenance, command/binary/source hashes, stdout/stderr, audits and the machine verdict: `benchmarks/results/performance-round2-20261023/03_native_clear/`.

Reproduce in a fresh registered result directory; preserved timing series refuse overwrite. The initial build.py command stops at the retained allocation-test failure. diagnose.py establishes the identical frozen-baseline defect; measure.py then runs the registered observational screen. Actual commands:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/03_native_clear/build.py  # retained exit 1
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/03_native_clear/diagnose.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/03_native_clear/measure.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/performance_round2_20261023/03_native_clear/finalize.py
```
