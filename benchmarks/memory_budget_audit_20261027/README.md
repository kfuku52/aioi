# RAM-budget audit and reusable site-block workspaces (2026-10-27–28)

The source baseline is the recorded merge of published `0a9274d8`, the RAM feature,
and the four existing local cache-recovery/benchmark commits. It is preserved in
`benchmarks/results/memory-budget-audit-20261027/baseline-source` with its commit.
The candidate preserves published optimizations; it does not restore the older,
unpublished native worktree. Only intended feature, bug fix, validation history
and software-version changes enter the publication checkout.

Use the repository CMake/CTest gates in `validate.py` for Release native tests,
reference tests, sanitizer tests and installed empty-PATH contracts. macOS LSan
is unavailable, so the sanitizer run claims ASan/UBSan only. Compiler/test inputs
are hashed in the source manifest. Build both ordinary CMake libraries from their
own frozen sources with the same Release compiler/options and BEAGLE source.
The installed candidate must be the executable passed to every measurement.

All builds/tests/timings/audits use the shared `run_serial.py` lock. The separate
long-lived one-CPU inference is preserved. Record that host contention when
interpreting small timing differences. New runs require fresh output directories.

`measure.py` registers all rows before execution and retains errors/timeouts.
It uses `suite.json` (known DNA fixtures and three deterministic synthetic AA
memory controls); `prepare_inputs.py` restores AA files only when absent and
checks every registered SHA-256. DNA and standing-cohort artifacts must already
be available under the selected data root. These are existing regression/performance
inputs, not new biological accuracy data.

- DNA default/2GiB: seven inputs × DTL/DTLX × before/after × warmup1 + repeats3.
- AA: 8 sequences ×256 sites, LG+G4+I ML,48MiB, DTL/DTLX, warmup1 + repeats3.
- Bounded prefix: 64 sequences ×1024 sites, fixed rates,128MiB,40 evaluations,
  one round, repeats3. Exit6 remains partial and is not a completion-time ratio.
- Large evaluation: 2000 sequences ×5000 AA, LG+G4+I, no reconciliation,2GiB,
  repeats2. This does not establish full DTL/DTLX ML at that size.

Whole-command watchdogs are120s (large180s), with one CPU and fixed seed. Scientific
JSON, parameters, search work/decisions, trees and traces must match exactly after
removing only explicit build/version, memory policy, runtime/backend and enumerated
numerical cache/solve counters. The version change is checked separately through
the installed version contract. Raw metadata and output inventories remain saved.
Observed peak RSS must fit every requested memory budget.

`probe.py` links the same fixed-work root/edge transcript against both native
libraries, checks all bits and saves timing counters. It also reproduces the old
SIZE_MAX planner overflow and verifies the repaired limit. This probe is distinct
from whole-inference timing and supports no complete-inference speedup claim.

`pipeline.py` runs paired panels, ASan/UBSan and the unchanged112-input/20-family
standing suite with GeneRax DL/DTL and aioi DL/DTL/DTLX, fresh keys and no imports.
`audit.py` independently checks inventories, typed schemas, scientific equality,
DNA JC scores, budgets, engine/library/source fingerprints and delivery receipts.
Matched wall ceilings differ from matched consumed time/CPU/evaluation counts.

Example after building the two recorded sources (development Python only):

```sh
python3 benchmarks/memory_budget_audit_20261027/prepare_inputs.py --data-root /path/to/data-root
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/memory_budget_audit_20261027/build.py --data-root /path/to/data-root --directory /path/to/fresh-results --variant baseline
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/memory_budget_audit_20261027/build.py --data-root /path/to/data-root --directory /path/to/fresh-results --variant release
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/memory_budget_audit_20261027/validate.py --data-root /path/to/data-root --directory /path/to/fresh-results --phase release
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/memory_budget_audit_20261027/pipeline.py --data-root /path/to/data-root --directory /path/to/fresh-results
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/memory_budget_audit_20261027/probe.py --directory /path/to/fresh-results
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/memory_budget_audit_20261027/audit.py --data-root /path/to/data-root --directory /path/to/fresh-results
```

These helpers are development-only and add no native runtime dependencies.


The initial candidate was measured and independently audited before the tail
finding. `tail_followup.py` is its historical adoption driver: replay from
`350ae38` (native source of `f16ee60d` plus the CI collector fix), not from an
already balanced final source. It waits for the initial pipeline/probe/CI checks,
seals their report and source, then applies the equal-shape planner and validates
it in a separate `uniform-tail/` epoch. The final AA panel repeats every before/
after process; it does not reuse old timing. Final normal/reference/sanitizer,
installation, all-five and independent audits run again for the changed binary.
`tail_readout.py --directory /path/to/results` publishes that separate final
readout. To benchmark the final published source directly, use the ordinary
build/validate/measure helpers without invoking the historical mutating driver.

Epoch directory names retain the registration date. The final compact evidence
records observed raw-output write windows in UTC; these are completion-output
file timestamps, not instrumented execution start/end timestamps. No timing is
reused between the initial and final candidate measurements.

The final auxiliary probe originally omitted the SDK and failed to find standard
headers. Its logs remain in `uniform-tail/probe/`. The corrected `probe.py` takes
the SDK from each ordinary CMake cache. `--epoch sdk` preserves the successful
rerun separately; `audit.py --probe-epoch sdk` selects it explicitly. The initial
inference and native checks did not fail. `probe-repair.json` records this repair.
