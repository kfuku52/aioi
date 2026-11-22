# Small-clade SPR in the initial FreeRate search

On eligible GTR+R4 or LG+R4 starts with at least 1,000 gene tips, the search considers moving a two- to eight-tip clade after the existing pendant-tip probes. A candidate stem must exceed three times the upper median among eligible clades. Each of at most four clades is compared with external tips using the site-weighted fraction of unambiguous pairwise mismatches, with at least half of all member–site comparisons observed. The two attachment options are the nearest tip and its parent. The best feasible improvement in the configured objective is applied, with at most two passes. This uses the existing unlimited-SPR and ordinary-memory eligibility checks and the shared evaluation and CPU budgets.

## Equal search CPU budgets

Reference was 1d65af20. All runs used one worker, GTR+R4 or LG+R4, undated DTL and the same starting tree/alignment within each pair. Three synthetic cohorts have 10,000 tips, 1,000 species and 768 DNA or 256 protein sites. The correct-start control has 1,000 tips and 250 species. The original registered case swaps two terminal labels. The first heterogeneous seed displaces groups of 1, 2 and 4 tips. The prospectively selected second seed displaces 2, 5 and 9 tips, including a group beyond the proposal size. Both heterogeneous cohorts include four site-rate classes and 1% missing data. RF is the unrooted split distance from the generating tree. Higher scores are better.

| Cohort | Model | Search CPU limit (s) | Δ sequence | Δ DTL | Δ joint | RF before → after | First SPR CPU s, before → after | Candidate first reaches reference joint (CPU s) | Wall s, before → after | Peak GiB, before → after |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| registered | GTR+R4 | 90 | -0.27 | +0.00 | -0.27 | 0 → 0 | 39.1 → 48.6 | — | 110.4 → 112.5 | 5.80 → 5.30 |
| registered | LG+R4 | 90 | -244.87 | +0.00 | -244.87 | 0 → 0 | 70.1 → 84.9 | — | 111.9 → 114.9 | 8.05 → 7.16 |
| heldout | GTR+R4 | 90 | +635.02 | +14.14 | +649.16 | 82 → 4 | 41.2 → 46.8 | 48.7 | 112.9 → 116.9 | 5.85 → 4.89 |
| heldout | LG+R4 | 90 | +621.52 | +16.23 | +637.76 | 82 → 4 | 71.1 → 83.4 | 84.7 | 113.2 → 118.9 | 7.98 → 7.28 |
| unseen | GTR+R4 | 120 | +590.28 | +15.35 | +605.63 | 118 → 44 | 43.7 → 47.4 | 49.8 | 147.5 → 149.5 | 4.77 → 5.32 |
| unseen | LG+R4 | 120 | +732.82 | +15.35 | +748.17 | 118 → 44 | 85.5 → 76.1 | 79.0 | 152.8 → 150.4 | 8.13 → 5.75 |
| control | GTR+R4 | 90 | +0.00 | +0.00 | +0.00 | 0 → 0 | — → — | 32.8 | 91.5 → 91.5 | 0.67 → 0.66 |
| control | LG+R4 | 90 | +0.00 | +0.00 | +0.00 | 0 → 0 | — → — | 37.4 | 91.5 → 91.6 | 0.85 → 0.91 |

All 16 CPU-limited fits returned a verified partial result (exit 6); none failed, timed out or lacked a result. Wall and whole-process CPU include export and final verification. A dash indicates that no accepted SPR or reference-score snapshot was recorded before the cutoff. Progress sampling can lag an actual model update. Wall and capped-score observations have one replicate per input/arm on a shared Apple arm64 host.

The registered protein run had 244.87 less joint log likelihood at 90 CPU seconds. Before the new clade code ran, the common 504,090 evaluations consumed 84.5 CPU seconds in this run versus 69.7 in the preceding run. Both accepted the same two leaf moves and scored zero additional topology proposals. Replaying the new binary to the same evaluation count reproduced the prior final scores, model search state and tree bytes on registered DNA and protein. Timing noise at a fixed CPU cutoff can therefore affect the degree of model fitting achieved. Both CPU-capped outcomes are retained above.

On the published single-copy plant 1KP locus 4527 (1,022 tips, 888 C12 DNA or 444 protein sites), both sequence-only searches reproduced the previous score and unrooted splits at matched counts of 122,392 and 65,701 evaluations, respectively. The starting gene trees are empirical estimates.

## Reproduction

Use the [initial tip-SPR benchmark commands](../early-tip-spr-20261122/README.md) with the caps in the table. Generate the second held-out dataset using the following command from the repository root. Use the same generator with its default scenario for the first held-out family. The results inventory contains each input hash, binary hashes, separate scores, threshold times, stopping conditions, RF, CPU, wall and RSS. The release passed 78 native CTests. The targeted SPR test also covers stem thresholds, sparse observations, weighted distances and tie handling.

```sh
python3 docs/validation/early-tip-spr-20261122/prepare_heldout.py --scenario clade --directory /tmp/aioi-heldout-clade
```

The standing GeneRax DL/DTL and Aioi DL/DTL/DTLX suite verified all 560 JC runs across 112 inputs and 20 families. All 336 native runs were fresh. The 224 same-host GeneRax timing records were reused on November 22 after exact-key and output-inventory verification. All scientific fields and native evaluation counts reproduced the preceding suite. These jobs used the same nominal wall ceiling; their consumed CPU and evaluation counts depend on the method. [Measurements](measurements.json) · [Five-method readout](../../five_method_comparison.md)
