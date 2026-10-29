# Three efficiency proposals, 2026-10-28

This development-only study compares exact baseline `57670f94` with isolated
streaming-subtree retention, selective recipient means, and observed-use RAM
reallocation. Product sources are unchanged until a proposal passes the gates.
The [registered protocol](protocol.json) defines inputs, limits and acceptance.
The [complete-memory-pressure amendment](complete-pressure-amendment.json)
adds the original random AA8/256 control while retaining the new hierarchical
control, which compresses to81 patterns and does not require streaming.
The [DNA phase-coverage amendment](dna50-coverage-amendment.json) adds the
existing50-species/100-gene/100-site JC control,128MiB,10^9 evaluation ceiling,
for root/rate/eta optimization coverage. Keep its results separate from AA.

All source snapshots, CMake builds and raw outputs live in the local data
checkout's ignored `benchmarks/results/efficiency-three-20261028/`. Initial
measurements run locally. Shirokane environment checks and any longer follow-up
are recorded separately; keep persistent files compressed and do build/unpack
work in node-local scratch. The three previously archived Intel directories are
not dependencies. Native inference gains no Python dependency.

The helpers currently record this Mac's absolute data/runtime paths. Use the
same frozen data checkout and pinned BEAGLE dependency to reproduce the study;
inspect `protocol.json` and command receipts before relocation. Serialize builds,
tests and measurements with the existing shared `run_serial.py` lock.

```sh
python3 benchmarks/efficiency_three_20261028/setup.py
python3 benchmarks/efficiency_three_20261028/prepare.py
python3 /opt/benchmark/user/repos/aioi/benchmarks/performance_round2_20261023/run_serial.py \
  python3 benchmarks/efficiency_three_20261028/build.py
```

`setup.py` refuses to replace frozen inputs/source snapshots. `prepare.py`
changes only the isolated experimental snapshot, producing a reviewable patch.
Compile definitions select one proposal per ordinary CMake build. The adaptive
v2 source keeps library requests opt-in, preserving custom cache ceilings; the
CLI enables adaptation only when cache ceilings were not explicitly supplied.
Its `checks.py` exercises31 quota/ownership/nested-scope invariants.

`probe.py` verifies complete profile/derivative bits against an unblocked
reference and compares identical fixed work. Preserve v1/v2 diagnostics: mean
workloads were initially too short for meaningful process wall comparisons.
The v3 repeat counts use only the v1 baseline to target0.4s, cap1000 passes.
All cells and failed runner setup attempts remain visible.

`measure.py` separates complete ML, bounded40-evaluation prefixes, censored
scale attempts, and sequence-only2000×5000 evaluation. Every run includes wall,
external peak RSS, output inventories and exact scientific/trace comparison.
`five.py` refreshes all five standing methods for each actual binary, with
strict exact-key/inventory reuse only within the new common timing epoch.
It uses the existing physical data checkout's validated loader collector and
records/copies the actual helper. Never mix those DNA cohort times with AA
controls or treat equal watchdogs as equal optimizer work.

`postchecks.py` builds independent-reference and combined-sanitizer trees in new
directories, leaving every measured executable/library immutable. It also
injects allocation faults into active streaming-subtree retention.
`audit.py` independently checks schemas, raw science, cache inventories, actual
loader paths, budget observations, source hashes and the original bundle.

The original three proposals did not pass the common adoption gates. Streaming
retention helps the split random AA8/256 control, but increases peak RAM too much
in a larger prefix; selective means has no consistent complete-inference gain;
adaptive redistribution regresses the root/rate DNA control. Keep these as
experimental snapshots, rather than enabling them in the product.

`gc_followup.py` registers a separate small fix: expanded cache policy must
recognize both bytes and entries. `gc_verify.py` repeats the DNA result in a fresh
confirmation epoch, checks the AA controls and larger fixed-work cases, runs
independent references/sanitizers, and refreshes all five standing methods.
`product_check.py` then checks the identical core from the actual worktree with
additional entry-only budget and rollback regressions. Normal builds still have
no Python runtime dependency. These helpers do not publish or push changes.

The remote 192MiB and amended256MiB attempts retain every RAM-monitor failure
and600s timeout. `remote.py` unpacks/builds/runs only in scheduler `TMPDIR` and
cleans scratch on exit. `compact_remote.py` waits for this study's own jobs to
finish, validates an archive, recovers and verifies it locally, then removes only
its unchanged original files. The remote study is left with `evidence.tar.gz`
and `evidence.json` (two files); unrelated directories/jobs are untouched.

After all runs finish, execute `freeze_helpers.py`, then run `audit_remote.py`
and `audit.py` under the serial lock before `readout.py`. Audits compare exact
scientific output/search traces, independently recompute standing-panel JC
likelihoods and RF distances, verify source/binary/dependency inventories, and
preserve all censored/failing rows. Profiling runs have separate inventories and
are excluded from performance aggregates. Full raw histories stay in the data
checkout; the repository stores compact audit receipts and reviewable helpers.

`fair_compare_used.py.gz` is a deterministic compressed copy of the exact
42,290-byte physical-checkout helper used for standing runs (uncompressed
SHA-256 `fca614965f8733d22b9a743d871b1d123a4467af82d8f2e5cdb6cfa224978ccc`).
The auditor verifies both this saved source and the actual imported helper.
`gc-large-coverage-amendment.json` and `scale_gc.py` add one fresh paired
64-tip/1000-AA complete-ML attempt per model after diagnosing the small fix;
censored baselines must never produce invented completion-time ratios.
`finalize.py` waits for all serial workflows to finish before auditing and
rendering the report; it holds no benchmark lock while waiting.

The final audit found that the original three prototypes emit two unregistered
memory diagnostics. Their raw output therefore fails the unchanged production
memory schema. Preserve that finding as an additional adoption blocker; validate
the exact diagnostic names/types separately and validate only the remaining
common-contract projection against the production schema. Never count those
raw outputs as production-schema successes. Baseline/gc/product outputs use the
strict unchanged production schema; the standing native runs also validate
strictly. The initial stopped audit remains in `finalization-v1/`.
