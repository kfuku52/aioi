# AA-only longer follow-up

[Completed evidence](../../../docs/csubst_performance_20261026.md) adopts
`02_aa_propagation_projection`: its independent confirmation shortens the two AA
fixed-work cells10.5–11.5%, with complete-AA inference reductions7.3–8.7% on the
registered8-gene/256-site family. Numerical/scientific outputs remain exact.
JC inference controls include median slowdowns up to4.1%; this tradeoff is explicit.

The original three generic layout variants passed numerical equivalence but
failed the registered performance gate. Their126 paired measurements remain in
`benchmarks/results/csubst-20261026`; this follow-up never replaces them.

[Registration](registration.json) fixes two20-state specializations, the same
six DNA/AA cells, a baseline-only1-second calibration target, up to8192 edits,
nine alternating pairs and the unchanged5% benefit/regression gates. The exact
original non20-state bodies remain in both variants. This is an input-dimension
optimization and does not select or substitute a scientific model.

```sh
python3 benchmarks/csubst_20261026/followup/prepare.py \
  --source benchmarks/results/csubst-20261026/baseline-source \
  --output NEW_CANDIDATE_DIRECTORY --patch-directory NEW_PATCH_DIRECTORY
python3 benchmarks/performance_round2_20261023/run_serial.py \
  python3 benchmarks/csubst_20261026/followup/pipeline.py
```

The fixed driver uses
`benchmarks/results/csubst-20261026-followup/candidates` and refuses to
overwrite historical build/measurement directories. Copy the entire study to
a new explicit epoch when reproducing it later.

The baseline binary and replay object are byte-identical copies of the original
experiment; the same immutable core and BEAGLE libraries are linked. Every new
variant must pass the complete IEEE transcript and independent numeric checks
before timing. Selection has108 pairs. If several variants pass all six cells,
choose the smallest geometric mean of the two AA ratios, then lexicalID. That
one variant receives54 fresh confirmation pairs with unchanged gates.

Run the independent audit only after all timing finishes:

```sh
python3 benchmarks/performance_round2_20261023/run_serial.py \
  python3 benchmarks/csubst_20261026/followup/audit.py \
  --output benchmarks/results/csubst-20261026-followup/independent-audit.json
```

Shared-host bootstrap intervals describe timing repeats, not biological
populations. Processwall/CPU/RSS include startup and warmup; inner wall excludes
the warmup. Fixed-work gains require separate real-CLI controls and the standing
five-method regression before any broader inference claim.
