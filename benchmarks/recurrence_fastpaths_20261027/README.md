# Recurrence fast paths and multiple RHS experiment (2026-10-27)

Four separately measured changes follow the rejected recipient-mean cache:

* A: omit recipient aggregation in the exact zero-transfer optimized join.
  The analytic transfer derivative and independent reference keep their operators.
* B: at exact eta zero, transfer the already normalized single raw result into
  its distinct F owner. Preserve raw/F token chronology, cache keys and logical
  operation counts; do not classify small positive eta as zero.
* C: process up to eight independent RHS lanes in the structured tree solver.
  Keep each lane's recurrence, original-double residual, norm and tolerance.
* D: when every terminal detection probability is exactly one, reuse the observed
  extinction vector for biological extinction. Other quality inputs and the
  independent dense reference retain both computations.

Use isolated snapshots/overlays. Do not adopt an optimization solely because it
reduces allocations. Compile overlays with the baseline CMake compile commands
and link the same pinned native libraries. A selected combination must receive a
fresh ordinary CMake build, native/reference/sanitizer tests, complete-inference
pairs and the unchanged 112-input/20-family/all-five regression before adoption.
No user branch, public file format, model, stopping rule or resource default is
changed by this study. The concurrent DTLX study owns its cache fault repair;
the new baseline preserves that repair and its existing tests.

Serialize builds, tests and whole timing series with
`benchmarks/performance_round2_20261023/run_serial.py`. Preserve the unrelated
long-running one-CPU inference on the shared Apple M2 Max host.

Before candidate timing, calibrate fixed pass counts from baseline-only profiles,
freeze `workloads.json`, then use one warmup and seven alternating AB/BA measured
pairs per cell. Keep 8--1000-species balanced/comb, positive/zero transfer,
positive/zero eta, complete/partial detection, root/NNI/SPR, warm and cold controls.
Require exact differential value/gradient transcripts and independent small dense
agreement. A/B/D targets require >=3% geometric-mean benefit, no >5% representative
cell regression, and independent confirmation. Complete CLI benefit is reported
separately from fixed work, with scientific outputs and counted work checked.

C first requires identical scalar/batched returned bits and acceptance decisions,
including signed/extreme RHS and residual-boundary cases. If that gate fails,
retain every failure and do not time/adopt C or integrate it into candidate DP.
If it passes, require >=5% measured benefit for 4/8 RHS before integrating a DP
scheduler and validating complete inference. Do not alter FP mode or weaken
residual acceptance to rescue a failed prototype.

Development scripts are not native product dependencies. Saved raw outputs and
all incomplete/failed/timeout/unrun slots remain under
`benchmarks/results/recurrence-fastpaths-20261027/`.

## Reproduction and evidence

The scripts write new directories and refuse to replace earlier epochs. Run from
this repository root. `setup.py` freezes the existing unpublished native sources,
status and bundle hashes. `build.py baseline` creates the baseline. Use
`prepare.py` for A/B/C/D/ABD, then `prepare_ci.py`, `prepare_ci2.py`,
`prepare_ci3.py` and `prepare_ci4.py` to reproduce the recorded lineage.
`validate.py` precedes timing; `run.py` / `run_ci.py` use the frozen baseline pass
counts. `batch.py` and `batch_owned.py` reserve scalar result storage and verify
strict returned bits and acceptance before timing.

The final product code is `abcd4-source`; `final_build.py prepare --variant abcd4
--epoch v4` creates an ordinary CMake source project with native boundary tests
and development-only reference fixtures. Run `final_build.py release --epoch v4`
through the shared serial wrapper. Historical test repairs are separately logged
by `repair_copy_test.py` and `repair_uniform_test.py`; the current test template
already includes both corrections and retains the failing uniform RHS case in
scalar/batch acceptance checks. `finish.py` records this historical final pipeline
and requires the passed `final-v4c-release` receipt before continuing.

`full_cli.py` preserves the original seven-pair CLI epochs. `full_cli_long.py`
uses the prospective `long-series-amendment.json` (35 pairs if the original
baseline median is below0.25s, otherwise7). Both fresh final series use exactly the
same15 input/model cells, with one warmup and identical original3% speed /5% wall
regression /10% RSS gates. There is no timing outlier removal or input reselection.
The explicit standing `five_suite.json` keeps112 inputs/20 families/allfive
methods and a new timing epoch. `finish.py` uses the actual ordinary Release
binary, no imported timing, and runs the independent standing audit and a separate
ASan/UBSan build. `audit.py` rereads inventories, signatures, paired ratios,
source hashes and test receipts before `readout.py` appends owned sections to docs.

Example entrypoints (all expensive work uses the same wrapper):

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/recurrence_fastpaths_20261027/final_build.py release --epoch v4
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/recurrence_fastpaths_20261027/full_cli_long.py --variant abcd4 --candidate /opt/benchmark/user/repos/aioi/build-recurrence-release-v4-20261027/aioi --directory benchmarks/results/recurrence-fastpaths-20261027/new-cli-series
python3 benchmarks/performance_round2_20261023/run_serial.py python3 benchmarks/recurrence_fastpaths_20261027/audit.py
```

Raw results remain in the ignored results directory. Compact audited summaries,
source manifests, the final prototype patch and complete failure/test logs are
saved under `docs/validation/recurrence-fastpaths-20261027/`. No production source
is replaced by the experiment scripts. Adoption requires a separate check of all
registered gates; allocation reductions alone do not qualify.
