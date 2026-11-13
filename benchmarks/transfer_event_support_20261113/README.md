# Transfer existence and direction support

For an ordinary DTL or DTLX run, enable the conditional event stage with
`--traceback-mode viterbi_derivation --event-inference conditional --event-draws 1024`.
The native JSON includes split counts and directed event counts. The reporting
script accepts any supported number of draws.

```sh
python benchmarks/transfer_event_support_20261113/calls.py FAMILY.run.json \
  --existence .5 --direction .5
```

The thresholds above reproduce the DTL rule selected in this study's
development set. See [design.json](design.json) for the complete protocol and
the criteria for independent confirmation.

Run the study from the repository root with the same Python environment used
for the earlier rare-transfer gate benchmark, including its simulation
dependencies. The three phases each create a new output directory.

```sh
python benchmarks/transfer_event_support_20261113/study.py development WORK/development \
  --aioi AIOI --generax GENERAX
python benchmarks/transfer_event_support_20261113/study.py confirmation WORK/confirmation \
  --aioi AIOI --generax GENERAX --lock WORK/development/threshold-lock.json
python benchmarks/transfer_event_support_20261113/study.py plant WORK/plant \
  --aioi AIOI --generax GENERAX --lock WORK/development/threshold-lock.json
python benchmarks/transfer_event_support_20261113/readout.py WORK EVIDENCE
```

Simulation compares strict directional T2 and unordered daughter splits
against known histories. Plant evaluation uses pre-existing positive blocks
and vertical controls. The comparison counts an unresolved event as a T2
call for false-positive assessment. Any-transfer counts from the ordinary
and family-gate histories include one-observed-daughter transfers.
