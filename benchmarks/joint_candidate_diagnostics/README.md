# Joint candidate diagnostics

The [registered design](design.json) compares three sequence models and five
candidate selection rules. Each family has its own D/T/L/η fit from ordinary
aioi DTLX. The comparison holds those parameters fixed and compares every
root of each unrooted candidate. IQ-TREE refits branch lengths and sequence
parameters for each candidate. The ordinary DTLX result is also scored directly.

Run from the repository root with the existing benchmark Python environment,
IQ-TREE 2.4.0 with AliSim, and the aioi 0.1.32-dev delivery binary. The archive
must contain the input tree and alignment files sealed by the FreeRate study.
The plant arm reads the tracked plant archives.

```sh
for phase in development confirmation plant; do
  python benchmarks/joint_candidate_diagnostics/study.py "$phase" \
    --aioi "$AIOI" --iqtree "$IQTREE" --archive "$FREE_RATE_ARCHIVE" \
    --output "$WORK/$phase"
done
python benchmarks/joint_candidate_diagnostics/readout.py \
  --development "$WORK/development" --confirmation "$WORK/confirmation" \
  --plant "$WORK/plant" --output "$WORK/report"
python benchmarks/joint_candidate_diagnostics/root_refit.py \
  --aioi "$AIOI" --archive "$FREE_RATE_ARCHIVE" \
  --development "$WORK/development" --output "$WORK/report/root-refit.json.gz"
```

A family ledger retains every attempted process and scored candidate. Temporary
candidate files are scoped to one family. Branch weights apply to rankings on a
shared set. The site resampling fraction is conditional on the candidate set
and the full-alignment parameter estimates. IQ-TREE exports rounded site
likelihoods, so weighted ranking uses totals from its report and site resampling
uses the exported differences. The comparison treats a zero reconciliation
probability as log likelihood minus infinity. If every sequence-supported
candidate has zero probability, the branch rule uses the ordinary joint rank.

AliSim generates new protein alignments for the two confirmation cohorts.
The natural check uses the two registered Cuscuta protein families. Alloteropsis
inputs in the registered plant panel are DNA. For the starting native scan,
a zero-probability input root triggers a check of alternate root positions
until the conditional root scan can run or all roots have been tested.
