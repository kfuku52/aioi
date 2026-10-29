# DTLX speed validation, 2026-10-27

This experiment compares the frozen, initially dirty working source with three
isolated proposals. It does not compare published releases. No historical run is
overwritten. Python is only the development measurement driver.

- A: trust the same live candidate revision during successive eta trials.
- B: hash numeric caches and their separate LRU-age index. Full keys decide hits.
- C: hash numeric caches and keep each age with its owning cache entry, removing
  the second lookup. Insertions roll back their LRU node on allocation failure.

`setup.py` freezes source files and the original-bundle inventory under
`benchmarks/results/dtlx-speed-validation-20261027/`. The source of each proposal
is reconstructible from `initial-source.json`, `baseline-source/` and its saved
patch. Preserve all binaries, dependency inventories and failed attempts.

Run every build, audit and timing series through
`benchmarks/performance_round2_20261023/run_serial.py`; it shares the existing
execution lock. The unrelated long-running 1000-species/10000-gene inference is
left running. This is an M2 Max shared-host experiment, not a quiet-host guarantee.

The eight fixed-work cells and their baseline-only calibration are frozen in
`workloads.json`. Each cell gets one warmup and seven AB/BA measured pairs,
120-second process deadlines, process wall/CPU/peak RSS and exact score,
evaluation-count and cache-counter comparisons. The initial phase profile is
diagnostic and never mixed into speed ratios. Calibration targets 0.4 seconds by
increasing only the number of fresh-model passes, with a cap of 1000 passes.

```sh
python3 benchmarks/dtlx_speed_validation_20261027/setup.py
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/dtlx_speed_validation_20261027/build.py baseline
python3 benchmarks/dtlx_speed_validation_20261027/prepare_candidate.py c
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/dtlx_speed_validation_20261027/build.py c
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/dtlx_speed_validation_20261027/audit.py --directory NEW_AUDIT
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/dtlx_speed_validation_20261027/run.py --candidate build-dtlx-speed-c-20261027/dtlx_speed_driver --directory NEW_KERNEL
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/dtlx_speed_validation_20261027/cli.py --candidate build-dtlx-speed-c-20261027/aioi --directory NEW_CLI
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/dtlx_speed_validation_20261027/cache.py --directory NEW_CACHE_STUDY
```

Use fresh result directories for independent confirmations. `setup.py` refuses
to replace an existing study. The six complete-inference cells are selected by
identifier, size and generating-regime metadata before candidate inference;
accuracy does not select cells. They use DNA JC, DTLX ML, all roots, SPR5/K24,
100 rounds, 500000 total trials, seed 0 and one thread. Complete scientific JSON,
tree, trace and output inventory must match. Only arguments, runtime wall/RSS and
the explicitly reported rate-cache memory accounting are excluded.

Registered performance gates require at least 5% fixed-work geometric-mean wall
reduction, at least 3% complete-inference reduction, no cell median above 1.05,
and peak-RSS medians at most 1.10, with equivalent results. A failed speed gate
does not justify weakening correctness or discarding slow cells. The separate
cache-budget study reports each workload; it never changes defaults or claims
that a bounded candidate workload establishes complete maximum-scale inference.

After adoption, run native/reference/sanitizer checks and refresh the unchanged
112-input/20-family standing suite with the actual final executable using
`fair_compare.py --aioi ACTUAL_BINARY --no-import`, then the existing independent
`benchmarks/dtlx_speed_validation_20261027/verify_five.py` audit. Keep all five
methods and every failed/partial/timeout/missing row. Equal wall ceilings do not
match consumed CPU, elapsed time or likelihood-evaluation counts.

Final decision: A and B fail the fixed-work gate. C passes that gate twice but
its complete-inference wall ratio is 0.988601, failing the 0.97 requirement.
No speed prototype is adopted. Only the minimal allocation-failure rollback
repair to the existing map-based LRU is retained, with its new native regression.
Use `validate.py release` and `validate.py sanitize` under the shared lock for
that final source. `--resume` retains already-passing stages and original failed
logs when completing interrupted validation; development imports require the
existing `.bench-deps/dtlx-python` and `.bench-deps/python` paths.

The study now includes its repository-owned audit driver, budget probe, five-method
auditor and small installed-smoke inputs. `fixture-provenance.json` records the
copies; they remove dependencies on unrelated untracked experiment folders.
The original recorded commands remain historical evidence with their original paths.
