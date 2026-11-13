# Fixed-root transfer history diagnostics

The [design](design.json) uses the 48 development and 240 confirmation
families from the joint candidate study. It scores the generating rooted G
under four parameter conditions. The confirmation alignments are regenerated
with IQ-TREE 2.4.0 and checked against their registered hashes before fitting.

Run in the existing benchmark Python environment with the aioi 0.1.32-dev
delivery binary and the FreeRate input archive. Use one BLAS thread. The
runner uses a temporary directory per family and writes a family ledger.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
prior=docs/validation/joint-candidate-diagnostics-20261113
for phase in development confirmation; do
  extra=()
  if test "$phase" = development; then extra+=(--development); fi
  python benchmarks/transfer_history_diagnostics/study.py \
    --aioi "$AIOI" --iqtree "$IQTREE" --archive "$FREE_RATE_ARCHIVE" \
    --input "$prior/$phase-rows.jsonl.gz" --output "$WORK/$phase" "${extra[@]}"
done
python benchmarks/transfer_history_diagnostics/readout.py \
  --development "$WORK/development" --confirmation "$WORK/confirmation" \
  --output "$WORK/report"
```

For each target daughter split, the development-only scorer propagates total,
absent, D, S, and individual T2 channels. It runs the same recursion with sum
and max aggregation. The sum closure solves the hidden-history linear system.
The max closure takes the strongest contracting hidden path and keeps one
ordered history. Both scores incorporate the existing extinction and
ascertainment terms. The unmarked scores are checked against the delivery
binary. Selected posterior masses are checked against independently tilted
inside likelihoods. An absent split is absent in the latent history, even
when it occurs in observed G.
