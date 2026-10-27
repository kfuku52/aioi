# Native conditional X1 history

This example uses the S, G and fixed rates of the README's pure-X fixture.
It supplies no latent H, event assignments or X blocks to aioi. The native
representative decoder selects those objects.

Run from the repository root with an installed aioi executable:

```sh
aioi evaluate --species-tree examples/reconciliation/native-x1/S.nwk \
  --gene-tree examples/reconciliation/native-x1/G.nwk \
  --mapping examples/reconciliation/native-x1/mapping.tsv \
  --alignment examples/reconciliation/native-x1/cli-required-alignment.fasta \
  --datatype dna --model JC --reconciliation DTLX --dtl-mode undated \
  --species-units topology --parameter-mode fixed \
  --dtl-parameters examples/reconciliation/native-x1/rates.json \
  --x-rate fixed:0.6 --origin crown --default-detection 1 \
  --ascertainment at-least-one --root-support off \
  --traceback-mode viterbi_derivation --prefix /tmp/native-x1

aioi reconcile --run /tmp/native-x1.run.json --prefix /tmp/native-x1-history
```

Use fresh output prefixes, or `--force` to replace a prior output bundle.
The supplied G and rates stay fixed: this is conditional history inference,
not joint ML inference of G and rates from observed biological sequences. The
CLI requires an alignment and substitution branch lengths; the synthetic
eight-site alignment and 0.1 lengths contribute a constant sequence score across
histories at this G and do not select H.

The selected representative is H=((a,b),c), with one X1 block giving
G=((a,c),b). Recorded markers are origin 1, speciation 2 and leaf 3; explicit
D/T/L counts are 0/0/0. Positive rate parameters need not yield a realized event.
The historical display-test D/L pair is not supplied or required.

The decoder uses `partially_marginalized_ordered_derivation_v1`. Unobserved side
histories are integrated in E: the selected object is neither full-R MAP nor
marginal-H MAP, and zero explicit losses does not mean posterior loss support
is zero. The figure's X geometry does not infer event times or establish ILS.
