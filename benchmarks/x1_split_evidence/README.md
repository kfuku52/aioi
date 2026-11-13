# X1 evidence requirement for representative decoding

The [registered design](design.json) tests one fixed rule. At an observed
internal node, for each species entry state, an X1 alternative must have
strictly more than twice the best retaining derivation's DTL weight before
applying the channel factors at that node. The same family-specific rates
are used for both derivations. A state with no eligible replacement retains
the observed split with factor one. A state with eligible replacements uses
the existing X1 factors for those alternatives and the identity. This is a
decision rule for a representative history. Its score has no likelihood
interpretation.

Use the existing benchmark Python environment, IQ-TREE 2.4.0, the FreeRate
archive and the 0.1.32-dev delivery binary. Run from the repository root.

```sh
export OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 OMP_NUM_THREADS=1
for phase in development confirmation; do
  python benchmarks/x1_split_evidence/study.py "$phase" \
    --aioi "$AIOI" --iqtree "$IQTREE" --archive "$FREE_RATE_ARCHIVE" \
    --output "$WORK/$phase"
done
python benchmarks/x1_split_evidence/readout.py \
  --development "$WORK/development" --confirmation "$WORK/confirmation" \
  --output "$WORK/report"
```

The ledgers record the generating rooted G and input hashes, fixed or fitted
rates, native and experimental event calls, work and resource measurements.
T2 uses both daughter clades plus the donor and recipient species branches.
The inherited recipient-clade-only score is retained as a secondary diagnostic.
