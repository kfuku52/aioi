# CSUBST implementation transfer experiments

[Completed results](../../docs/csubst_performance_20261026.md): the three generic
trials were rejected. The separately registered AA-only propagation/projection
follow-up was adopted after exact numerical verification and independent timing.
Its complete AA inference control improves7.3–8.7% on one family; JC controls
show median slowdowns up to4.1%. All824 CLI commands,62 functional/reference
tests and four focused sanitizer tests finish successfully. The62 tests include
one repaired validation-fixture retry, with the initial failure retained.

The scripts below archive the original frozen-workspace experiment. They require
its source snapshots and development helpers (including the original
`event_improvement_five_verify.py` and `fig5_pilot_verify.py`); they are not a
standalone reproduction command for a later checkout. The independent publication
validation and its current-main protocol are recorded separately in the report.

The original experiment and follow-up are distinct epochs. Follow
[the AA-only protocol](followup/README.md) for the adopted implementation.

[Source audit](csubst_audit.md) maps ideas from the fixed CSUBST implementation
to aioi. [Registration](registration.json) records the six fixed-work cells,
numerical gates, repetition counts and adoption rules before measurement.
[A premeasurement amendment](registration-amendment-1.json) records two harness
repairs; the workloads and gates are unchanged. The patches are independently
authored C++; CSUBST, Python and BLAS are not product dependencies.

Keep immutable sources and a Release build at
`benchmarks/results/csubst-20261026/baseline-source` and
`build-csubst-baseline-20261026`. The original 536-file manifest includes the
preexisting worktree changes. Never rebuild a historical control from a later
working tree. Preserve prior directories when selecting a new timing epoch.

```sh
python3 benchmarks/csubst_20261026/prepare_contractions.py \
  --source benchmarks/results/csubst-20261026/baseline-source \
  --output benchmarks/results/csubst-20261026/contraction-variants
python3 benchmarks/performance_round2_20261023/run_serial.py \
  python3 benchmarks/csubst_20261026/select_candidates.py
```

Complete edge profiles and likelihood/gradient/Hessian bits are compared for
eight DNA/AA models, balanced/ladder trees, zero/denormal lengths, model changes,
workspace release and cached/uncached execution. Independent pruning and finite
differences provide additional checks. Numerically different variants are not
timed. Baseline-only calibration fixes edit counts; all variants then execute
identical inputs, operation counts and trial lengths.

Selection has seven alternating pairs per cell, one excluded identical warmup
round per fresh process, and cyclic candidate order. Retain every receipt,
transcript, digest, wall/CPU/peak RSS and missing planned slot. Bootstrap intervals
describe repeat-level shared-host timing uncertainty, not biological population
or cross-platform speed guarantees. Confirm each chosen implementation afresh:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py \
  python3 benchmarks/csubst_20261026/experiment.py measure \
  --stage confirmation --variants SELECTED_VARIANT
```

Build and test the integrated product, then run the unchanged standing cohort
with its actual executable. `standing.py` enters the shared gateway itself:

```sh
python3 benchmarks/csubst_20261026/standing.py build-plan --build NEW_BUILD
python3 benchmarks/csubst_20261026/standing.py run --aioi NEW_BUILD/aioi
python3 benchmarks/csubst_20261026/standing.py audit
```

Integrated snapshots must also contain an unchanged copy of
`aioi_codex_spec_v0.3.0/` for the document-contract reference test. The original
snapshot omitted this validation dependency; its61/62 attempt and the identical
22-file support copy are preserved in `validation-support.json`. Only the failed
reference test was rerun. `finish.py` records the first integration attempt;
`finish_remaining.py` continues the remaining stages and retains failed attempts
without overwriting receipts. Both operate under the shared gateway.

The standing panel retains GeneRax DL/DTL and aioi DL/DTL/DTLX on112 common inputs,
20 families and all560 planned runs. Historical reuse is disabled. A common
60-second ceiling differs from matched consumed time, CPU or evaluations. This
regression is separate from local kernel speedup measurements. Run audits after
timing; never overlap builds/tests/audits with a timing series. Preserve and
disclose other users' running jobs.
