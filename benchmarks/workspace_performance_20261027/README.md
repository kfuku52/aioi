# Optimizer and sequence workspace checks

[Completed results and limits](../../docs/workspace_performance_20261027.md).

The benchmark compares an explicit baseline source/build with a candidate.
It measures the remaining BFGS trial/step/gradient buffer allocations and the
four-state scalar pruning path; existing workspace and SIMD improvements are
held common. Models, sum order, search order and stopping rules stay unchanged.

`measure.py` builds independent drivers, checks exact callback/result traces,
append-only analytic gradients and sequence digests, then measures all six
4/12-dimensional quadratic/analytic/curved optimizer cases and five DNA/AA
sequence conditions. Only baseline CPU is used to increase batch lengths to at
least one second. Two independent panels retain one warmup and seven alternating
pairs per condition, with all wall/CPU/RSS/status/work receipts. Allocation probes
are separate from optimizer timing. Sequence allocation probes precede timing.

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 \
  benchmarks/workspace_performance_20261027/measure.py \
  --baseline-source OLD_SOURCE --baseline-build OLD_RELEASE_BUILD \
  --candidate-source NEW_SOURCE --candidate-build NEW_RELEASE_BUILD \
  --directory NEW_OUTPUT
```

`cli_pairs.py --baseline OLD_BINARY --aioi NEW_INSTALLED_BINARY --directory NEW_OUTPUT`
uses the same metadata-selected standing input with DL/DTL/DTLX, one warmup and
seven alternating pairs. Tree bytes, scientific JSON, search trace, work counts
and status must match (floating values atol1e-8/rtol1e-11).

Run `benchmarks/large_aa_full_20261023/delivery.py` for the release, strict Linux
sanitizer and SIMD-OFF phases before timing. Give each phase an absent output
directory and explicit dependency source/version. Reference Python is for
development checks only. Darwin allocator-fault checks also verify real malloc
and aligned-allocation failures; Clang ASan must load before their interposer.
No failed injection is counted as success.

The registered `five_suite.json` retains all five methods on the standing112
inputs/20 families, one worker/repetition,60-second whole-command ceilings and
native totalcap500000. From a data checkout with verified input inventories:

```sh
python3 benchmarks/generax/fair_compare.py --aioi ACTUAL_INSTALLED_BINARY \
  --suite benchmarks/workspace_performance_20261027/five_suite.json \
  --directory NEW_OUTPUT --cache NEW_CACHE --no-import
python3 benchmarks/workspace_performance_20261027/audit.py \
  --directory NEW_OUTPUT --source FROZEN_SOURCE --output NEW_AUDIT_JSON
```

Preserve all planned statuses, budgets, timing dates and reused inventories.
Common ceilings do not mean equal consumed CPU or likelihood evaluations.
Kernel measurements are separate from full inference and maximum-scale
completion. For another run choose fresh output directories and timing epoch.
`readout.py --directory COMPLETED_DELIVERY --output NEW_EVIDENCE_DIRECTORY`
formats completed receipts and refuses to replace another executable's evidence.
