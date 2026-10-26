# Rejected twenty-state transition trial

The rejected proposal shares `eigenvector[i,k] * exp(eigenvalue[k] * length)`
across columns in the 20-state transition matrix. Multiplication and accumulation
order within each entry remain unchanged. Two fixed-size stack arrays replace
the nonzero AA transition's temporary decay allocation.

The measured AA full-inference wall differences were below 0.6%, failing the
registered 5% gate in all four AA model/series combinations. The proposal and
its extra regression test are preserved in `proposal.patch`; this publication
keeps both unapplied. [Results and scope](../../docs/aa_transition_optimization_20261026.md).

For the measured source, use an isolated checkout of
`989f37b2968d18d1ba234b8561191229efc58194`, copy this benchmark directory
into it, and apply `trial-version.patch` with `git apply --unidiff-zero`, followed by
`git apply proposal.patch`. The first
patch supplies the unpublished trial's 0.1.17-dev metadata; the second contains
the rejected implementation and regression. This source scope is distinct from
subsequent main updates.
`delivery.py` invokes the existing release delivery entrypoint (native tests,
installed-version contract and development reference tests), scalar delivery,
and every native sanitizer test. Apple ASan runs with `detect_leaks=0`; the
strict Linux LeakSanitizer result is a separate platform scope.

The timing control compiles the complete likelihood translation unit with just
the new 17-line branch removed, using the release target's exact flags. It links
that object before the same native archive, main object and libraries. A link map
proves the archive's candidate likelihood object was not selected. The dynamic
CPU plugin receives an additional explicit inventory.
The output's `lib` link exposes the exact same build libraries to the collector
for a control executable outside the build tree; loader environment variables
are unchanged.

`cli_pairs.py` registers two series of seven alternating pairs, plus one warmup
pair per series. Inputs are selected by metadata: the largest 100-site standing
input under all three aioi methods, and the smallest preserved AA fixture under
explicit LG+G4+I and WAG DL fits. This schedules 160 commands, including warmups.
Scientific JSON, tree, trace and counted work must match exactly. Adoption gates
are registered before execution: each AA wall ratio median at most .95, each DNA
wall ratio at most 1.05, and every peak-RSS ratio at most 1.10, in both series.

The unchanged standing 112-input/20-family comparison then runs all five methods
with the actual new binary, fresh cache and timing epoch. No methods are selected
by accuracy. Both controls use one worker, a 60-second whole-command ceiling and
500000 counted aioi evaluations. Equal ceilings do not imply equal consumed time
or evaluations. Failures, partial outputs, timeouts and missing rows remain in
the denominator. Audits run after all timed commands.

The timing wrapper uses the validated macOS collector. Use a clean checkout with the proposal applied and
an absent output directory. `ASSETS` must contain the
preserved standing and AA input manifests/data; the driver copies only input
files and verifies their hashes. `PYTHONPATH` requires the development NumPy,
SciPy, jsonschema and DendroPy dependencies. Use the shared execution gateway of
the data checkout so concurrent studies share the same lock:

```sh
PYTHONPATH="$ASSETS/.bench-deps/dtlx-python:$ASSETS/.bench-deps/python" \
  "$PYTHON" "$ASSETS/benchmarks/performance_round2_20261023/run_serial.py" \
  "$PYTHON" benchmarks/aa_transition_20261026/delivery.py \
  --assets "$ASSETS" --output .validation/aa-transition-NEW \
  --beagle "$BEAGLE_SOURCE" --generax "$GENERAX" \
  --cmake "$CMAKE" --ctest "$CTEST"
```

These reused performance fixtures and the standing regression are not new
independent accuracy cohorts. Small AA results do not establish maximum-scale
convergence or a general speedup for every model/platform.

For another source integration in the same checkout, `--reuse-inputs` accepts
only byte-identical prepared inputs. `--resume-controls` is restricted to a
pre-timing fixture repair after every check has passed: it verifies the complete
source inventory, validated binary hashes and original control compile/link
commands, preserves the prior receipt, and refuses an existing timing directory.

For publication preparation, `--require-current-main` also stops when the remote
main advances. Historical local reproduction can run without that option. A
failed performance gate produces a rejection receipt and a nonzero exit; the
readout still exports every measurement and audit.
