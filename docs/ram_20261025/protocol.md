# RAM reduction study, 2026-10-25

Published baseline: `2814e623f442e142275b6ba9ccd88cc2b7c87614` (0.1.6-dev).
The isolated managed worktree excludes pre-existing uncommitted changes in the
primary checkout. Twelve separate subagents assess twelve distinct proposals;
their static estimates are not measured RSS claims.

Selection requires lower measured process peak RSS on an affected fixed workload,
equivalent likelihoods and public outputs, and no demonstrated material runtime
regression. Freeze workloads before measuring candidate outcomes. Run alternating
paired processes, one warmup and five measured repetitions. Record every attempt,
including failures and timeouts. Measure wall seconds and process peak RSS with
macOS `/usr/bin/time -l`; also record user/system CPU and deterministic owned-byte
accounting where available. Host activity outside this study is uncontrolled, so
wall-time observations alone cannot establish a CPU improvement.

Representative fixed-work cells cover DNA JC/GTR+G4+I and AA LG+G4+I, balanced
and ladder trees, unique and repeated patterns, cold compression/context setup,
and complete edge sweeps. Numerical equality is checked against the published
baseline and independent pruning. Large cases are resource stress probes, not
evidence of maximum-scale full-inference completion.

Builds, tests and timing batches use the existing shared performance execution
lock. No product dependency is added. The original specification bundle remains
unchanged. Before publication, run the repository Release CMake/CTest entrypoint,
development mathematical references, Debug ASan/UBSan, installation/version
contracts, and the standing 112-input/20-family five-method comparison using the
actual new binary. Preserve all five methods and all statuses. Shared wall
ceilings do not imply equal consumed time or evaluation counts. Cache reuse, if
any, requires exact identities and verified complete output inventories.

The local Debug sanitizer build uses `-g -O1` with both address/undefined
instrumentation on the core and BEAGLE, full native CTest coverage, container
overflow checks and halt-on-error. macOS leak detection is disabled. This is a
correctness gate, not a performance measurement or a claim about hosted Linux.

## Confirmation refinement, registered before v2 timing

Keep all14 cells and all model/shape/input choices. Reject proposal02 after
its8–20% runtime regression in the first series. For short context/compression
cells, perform the same kernel repeatedly inside each process (counts saved in
cells.json) so CPU timers resolve differences beyond startup/rounding noise.
The recipient implementation keeps direct rows below512 species nodes to avoid
repeated interval checks in small explicit-reference/fallback solves; this has
a fixed upper payload bound below2MiB plus headers. Large contexts retain linear
interval metadata. Both paths enumerate identical ascending NodeIds. The cutoff
is fixed before confirmation, does not depend on accuracy, and changes no model.

The second-stage gradient review supports proposal11's parent/grandparent
last-use rule. Before any gradient measurements, add four explicitly registered
gradient cells (DL ladder128, eta0 with eta derivative balanced128, DTL and
DTLX balanced1000). Native regressions additionally cover disabled eta
derivatives, reversed NodeIds, single/two-tip trees and impossible likelihoods.
All original14 cells remain. The confirmation CPU guard rejects>10% median user
CPU increases where baseline CPU is at least0.2s; shorter cells remain limited
by timer resolution. No whole-inference speed claim follows from kernel results.

## Published-base integration before final timing

While this study waited for the shared slot, main advanced to
`3d825c9b5753b2a47c93d69879f5966c7b5d1ee8` (0.1.7-dev), adding certified
sequence candidate frontiers. Preserve that public API and implementation.
Rebase the four RAM changes onto this fixed commit, advance to0.1.8-dev, and
build a new immutable baseline from this current published source. Final raw
evidence lives under `benchmarks/results/ram-20261025-main-0.1.8/`; initial
0.1.6-based experiments remain under their original directory. No old timing is
silently substituted into the final comparison. The earlier probe inventory
failure occurred before timing and is retained separately; final probes reside
beside the build's `lib/`, matching both their actual RPATH and the published
collector's supported layout.

## Coordinated final integration

The independent speed and accuracy tasks now share one final delivery pass.
The agreed final integration base is published `0ac8c26` (0.1.8-dev); the
coordinator will publish the combined source as 0.1.9-dev after verification.
The RAM-only 3d825c9 comparison below remains a separate adoption experiment.
The RAM task runs `confirm_and_deliver.py --measure-only` under `serial.py`,
then `selection_readout.py`; its native tests and all 18 paired kernel cells
must pass before handing over a locally committed source. No unfinished final
sanitizer or five-method panel is presented as completed evidence. Completed
historical attempts and source/binary inventories remain unchanged.

After merging the selected commits, the coordinator runs native, mathematical
reference, full ASan/UBSan, installed clean-PATH contracts and the standing
five-method panel on the actual final source/binary, followed by independent
audits. To repeat the RAM gate against that final Release core, run:

```sh
python benchmarks/ram_20261025/serial.py python benchmarks/ram_20261025/confirm_integrated.py \
  --build-directory /absolute/final-release-build \
  --before /opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/ram-20261025-main-0.1.8/before/ram_probe_v2 \
  --directory /absolute/new-integrated-ram-results
```

Use the recorded Python 3.14 runtime and a fresh results directory. The driver
does not configure or rebuild the product. It links the unchanged probe against
the final core, freezes the core/BEAGLE/binary identities, repeats all 216
attempts, compares scientific outputs, and applies the original RAM/CPU gates.
Its final-source manifest and actual binary version are saved alongside results.
