# GeneRax and aioi on three views of the same coding alignments

The observational unit is an independently generated family, with a single CDS per tip. Every search in a family receives the same species tree, gene names, gene-to-species map and NJ starting topology, root and lengths. The DNA view is the original 900 nt; the protein view is the 300-aa standard-code translation. Codon inference uses either the original 300 triplets (aioi) or a reversible single-character encoding of the same 61 states (GeneRax). See [design](design.md) and the [prospective expansion](extension.md).

The supplied GeneRax executable accepts a user-defined 61-state exchangeability matrix. For GY94 the exchangeability is zero for codons differing at multiple positions; otherwise it is multiplied by kappa for a transition and by omega for a nonsynonymous change. The stationary frequencies are the F3X4 products normalized over the 61 sense codons. The resulting Q and the free-rate categories are fixed during GeneRax's codon search. An initial sequence-only calibration is included in the timed fitted workflow. aioi obtains F3X4 empirically with a half-count per position/base and fits kappa, omega and the rate mixture. See the [all-state pilot and exact commands](../../docs/validation/generax-matched-cds-20261121/capability.json).

Use the repository's manuscript-confirmation Python environment (including AsymmeTree, msprime, SciPy, NumPy and Matplotlib). The time/RSS collector uses macOS libproc and BSD time. From the repository root, on a clean benchmark output destination, run the following. Original results are protected against replacement.

```sh
mkdir -p docs/validation/generax-matched-cds-20261121
python benchmarks/generax_matched_cds_20261121/panel_input.py
python benchmarks/generax_matched_cds_20261121/search.py /path/to/aioi /path/to/generax
python benchmarks/generax_matched_cds_20261121/extend.py
python benchmarks/generax_matched_cds_20261121/verify.py
python benchmarks/generax_matched_cds_20261121/analyze.py
python benchmarks/generax_matched_cds_20261121/figures.py
python benchmarks/generax_matched_cds_20261121/report.py
```

The original 24 fitted families and 96 additional fitted families are disjoint. Evaluation includes 2,160 controlled and 2,160 fitted rows. Each compressed result row retains command parameters, return status and resources for every stage. Successful rows also retain the selected tree and event signatures. Only successful fits are scored. Summary tables give both the intersection across all 18 combinations and each arm's own completion set. Paired contrasts use the intersection of the two arms and share stratified family bootstrap draws. Each table lists its denominator. Family-level transfer FPR uses families with no true two-sided observable transfer. The separately named observable-loss metric counts sampled-subtree loss boundaries. The X-generating process is a local rearrangement on the copy tree.

Files are under [validation](../../docs/validation/generax-matched-cds-20261121). The compressed input archive contains the entire cohort, including every alignment and initial tree. The result receipts record the compressed inventories and binary identities.
