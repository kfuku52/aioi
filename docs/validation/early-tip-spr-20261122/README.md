# Early tip-guided SPR on large FreeRate trees

After two branch sweeps, the ordinary Release CLI tries up to four pendant branches, longest first. For each it selects the closest other sequence by the site-weighted fraction of unambiguous differences. At least half of the sites must be comparable. Ties use taxon order. An existing sister or inapplicable rooted cut is skipped. A candidate splits the target edge, starts the moved pendant branch at half its observed distance, and must improve the actual configured objective before the search accepts it. Each score consumes the normal budget. The ordinary root and topology search follows. A CPU cutoff returns the best committed state.

This probe applies to default ML starts on GTR+R4 and LG+R4 with at least 1,000 tips, branch optimization, unlimited SPR and the ordinary memory policy. Explicit FreeRate starts, finite SPR radii, NNI-only searches and +I follow their previous path.

## Score and tree accuracy at 10,000 tips

Each cohort has one DNA alignment (768 sites) and one protein alignment (256 sites), each with 1,000 species, a supplied tree, undated DTL and one worker. The reference uses commit 08128571 and 300 search CPU seconds. The final candidate uses 90. Higher joint log likelihood is better. RF is the number of different unrooted splits from the known generating tree.

| Cohort | Model | Reference joint at 300 CPU s | Candidate joint at 90 CPU s | Delta | RF, reference → candidate | Wall s, reference → candidate |
|---|---|---:|---:|---:|---:|---:|
| registered | GTR+R4 | -5,246,670.64 | -5,245,378.38 | +1,292.26 | 44 → 0 | 326.8 → 110.4 |
| registered | LG+R4 | -2,952,569.85 | -2,951,437.42 | +1,132.43 | 44 → 0 | 328.7 → 111.9 |
| heldout | GTR+R4 | -4,419,811.11 | -4,419,439.72 | +371.39 | 114 → 82 | 373.8 → 112.9 |
| heldout | LG+R4 | -2,572,702.11 | -2,572,472.99 | +229.12 | 114 → 82 | 517.2 → 113.2 |

The registered start exchanges two distant singletons. The independently seeded held-out start displaces a singleton, a two-tip clade and a four-tip clade. It includes four site-rate classes and 1% missing observations. The tip probe recovered the generating topology in the registered cohort. The residual split error in the held-out cohort shows the limits of tip-only proposals. All eight fits in the table returned independently verified partial results, with zero failures, missing outputs or wall timeouts. The timing includes startup, independent final verification and output. Wall observations are unreplicated on a shared Apple arm64 host.

At a matched 300-CPU-second ceiling, the development prototype improved joint log likelihood by 1,293.98 (DNA) and 1,229.82 (protein) on the registered cohort, and 539.83 and 458.80 on the held-out cohort. It returned the same four RF distances as the final candidate in the table. The eight 300-second fits all returned verified partial results. The candidate also reproduced the scores and splits of both 1,000-tip correct-start controls at 90 CPU seconds. A converged comparison with external tools requires their completed runs and a common scoring protocol.

## Empirical control

Locus 4527 was the first in lexicographic order with at least 1,000 common labels across both masked alignments, both published ML starting gene trees and the species tree. All 1,022 common taxa were retained. The protein alignment has 444 columns; the DNA alignment has 888 columns from codon positions one and two. Roots were placed on an existing edge for reversible sequence scoring. Split changes are measured from the published gene trees. The true empirical topology is unknown. [1KP study](https://www.nature.com/articles/s41586-019-1693-2) · [Archived alignments and trees](https://doi.org/10.5281/zenodo.3255100)

At the same evaluation ceilings (122,392 for DNA, 65,701 for protein), the final candidate and preceding build gave the same sequence log likelihoods, −150,237.570951 and −143,601.584034, and the same unrooted splits for each model. Relative to the published starting tree, both returned RF 2 for DNA and RF 0 for protein. All four were verified partials. The empirical fitted R4 rates spanned 0.039–3.246 for DNA and 0.057–2.686 for protein in the 90-second screened controls. The six separate CPU-limited empirical runs all produced verified partials. Each used 90 search CPU seconds. Small score differences at that ceiling can reflect different numbers of evaluations.

The Release candidate passed all 78 native CTests, including a weighted-distance test with missing observations and a tied nearest neighbor. The independently audited five-method JC comparison retained the preceding trees, objectives and accuracy metrics on all 560 fits. [Measured scores, first reported threshold crossings, RSS, input and binary checksums](measurements.json) · [Five-method regression](standing.json)

## Reproduction

Build the preceding and candidate single-worker Release executables with the same compiler and BEAGLE source. The registered runs use `benchmarks/cpu_budget_r4/run.py --tier target`. The held-out generator and the public data preparation script require DendroPy. Both scripts require a new output directory.

```sh
python3 docs/validation/early-tip-spr-20261122/prepare_heldout.py --directory "$OUT/heldout"
python3 docs/validation/early-tip-spr-20261122/prepare_onekp.py --directory "$OUT/onekp"
```

For each prepared alignment select its input folder and use the same four files in both arms. The synthetic protocol uses the following options. Substitute LG+R4 and aa for protein, and use 90 or 300 for the CPU cap. Use a distinct prefix per run.

```sh
"$AIOI" infer --species-tree "$DATA/species.nwk" --gene-tree "$DATA/gene.nwk" \
  --mapping "$DATA/mapping.tsv" --alignment "$DATA/alignment.fa" \
  --datatype dna --model GTR+R4 --reconciliation DTL --root-search all \
  --root-support off --threads 1 --max-evaluations 1000000000 --max-rounds 10000 \
  --max-cpu-seconds "$SECONDS_LIMIT" --prefix "$PREFIX" \
  --progress-log "$PREFIX.progress.jsonl" --progress-interval 1 --profile-timing "$PREFIX.timing.json"
```

For 1KP set `--reconciliation none --root-search fixed --topology-moves spr --spr-radius 0`. For the fixed-work comparisons omit the CPU limit and set the corresponding evaluation cap. Exit 6 is the expected partial-result contract at these ceilings.
