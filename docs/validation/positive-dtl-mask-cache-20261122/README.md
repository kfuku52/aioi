# Early DTL fitting and reuse of compact observation rows

The first FreeRate fit on a large default GTR+R4 or LG+R4 ML search now screens three strictly positive (duplication, transfer, loss) starts: (0.25, 0.05, 0.1), (0.4, 0.001, 0.2) and (0.025, 0.025, 0.1). The screen uses the current rooted tree and sequence score. Each trial spends one ordinary evaluation and must pass the native subcriticality check. The best completed exact joint score is retained on a cutoff. The later continuous parameter optimization can move away from these starts. This screen applies to constant undated DTL, at least 1,000 gene tips, ordinary memory policy, and default rate and FreeRate initialization. The alignment and branch lengths do not enter the conditional native DTL likelihood.

A separate change lets the native pruning workspace reuse per-tip observation masks across substitution or branch changes. It tracks the aligned taxon per compact row and invalidates rows when a site block is replaced, a tree tip maps to a new taxon, or the workspace is cleared. Transition matrices continue to follow branch lengths and the substitution model.

## Equal search CPU limits

The reference is 6072e5ba. Each cohort/model pair used the same files, supplied tree, single worker and search CPU limit. The original registered and two independently seeded heterogeneous synthetic families have 10,000 tips across 1,000 species; the correct-start control has 1,000 tips across 250 species. The empirical plant locus has 1,022 single-copy samples. RF is unrooted distance from the generating tree for synthetic data and from the published starting tree for the empirical family. Higher joint and component log likelihoods are better.

| Input | Model | Cap (CPU s) | Δ sequence | Δ DTL | Δ joint | RF, old → new | First SPR CPU s, old → new | New first reaches old joint (CPU s) | Wall s, old → new | Peak GiB, old → new |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| registered | GTR+R4 | 90 | +0.28 | +7258.25 | +7258.53 | 0 → 0 | 48.6 → 39.6 | 41.8 | 112.5 → 112.3 | 5.30 → 5.30 |
| registered | LG+R4 | 90 | +244.87 | +7258.25 | +7503.12 | 0 → 0 | 84.9 → 68.5 | 70.0 | 114.9 → 115.0 | 7.16 → 7.97 |
| heldout | GTR+R4 | 90 | +4.54 | +7257.24 | +7261.78 | 4 → 4 | 46.8 → 42.2 | 46.8 | 116.9 → 112.8 | 4.89 → 5.38 |
| heldout | LG+R4 | 90 | +0.00 | +7257.42 | +7257.42 | 4 → 4 | 83.4 → 74.2 | 78.5 | 118.9 → 114.9 | 7.28 → 7.35 |
| unseen | GTR+R4 | 120 | +0.40 | +7253.37 | +7253.77 | 44 → 44 | 47.4 → 47.3 | 52.2 | 149.5 → 148.8 | 5.32 → 5.37 |
| unseen | LG+R4 | 120 | +55.59 | +7253.37 | +7308.96 | 44 → 44 | 76.1 → 73.5 | 78.4 | 150.4 → 149.1 | 5.75 → 7.41 |
| control | GTR+R4 | 90 | +0.00 | +327.13 | +327.13 | 0 → 0 | — → — | 22.8 | 91.5 → 91.4 | 0.66 → 0.65 |
| control | LG+R4 | 90 | +0.00 | +327.13 | +327.13 | 0 → 0 | — → — | 25.8 | 91.6 → 91.5 | 0.91 → 0.82 |
| empirical | GTR+R4 | 90 | +0.00 | +0.00 | +0.00 | 2 → 2 | — → — | 90.0 | 100.9 → 95.5 | 0.73 → 0.76 |
| empirical | LG+R4 | 90 | +2.27 | +0.00 | +2.27 | 0 → 0 | — → — | 79.3 | 101.6 → 95.9 | 1.51 → 1.56 |

All 20 fits returned independently verified partial results at the search CPU limit (exit 6), with no missing fits, failures or wall timeouts. Wall and process CPU include export and independent verification. Each cell is a single CPU-capped observation on a shared host. Time to reach the reference score refers to the first recorded committed checkpoint; parameter changes can precede a recorded checkpoint. A dash means no such observation before the cutoff. All six 10,000-tip fits selected (0.4, 0.001, 0.2). Their RF distances remained equal within each pair. The two empirical DTL fits retained the supplied default propensities, and the sequence-only empirical checks reproduced the complete fitted model, tree bytes and scores at matched work.

## Isolated pruning CPU cost

To isolate the observation cache, the same single-worker 10,000-tip inference was rerun with and without it on the earlier common tip-SPR implementation (1d65af20). Alternating ABBA/BAAB execution used two runs per arm in each cell. The fixed evaluation counts come from short- and longer-budget fixtures. Each of the 16 fits reproduced the fixed-work reference score, tree bytes, fitted model, topology moves, branch updates and counts. Whole-process CPU and wall are means in seconds. The protein gain at the longer cap is small relative to the between-run timing variation.

| Model | Fixed evaluations | CPU s, old → new | CPU reduction | Wall s, old → new | Peak GiB, old → new |
|---|---:|---:|---:|---:|---:|
| GTR+R4 | 544,702 | 109.1 → 100.7 | 7.8% | 109.9 → 101.5 | 5.72 → 5.82 |
| GTR+R4 | 545,413 | 313.2 → 259.2 | 17.3% | 318.8 → 259.8 | 5.81 → 5.86 |
| LG+R4 | 504,118 | 128.3 → 120.1 | 6.4% | 135.2 → 123.5 | 6.65 → 7.03 |
| LG+R4 | 504,389 | 335.1 → 326.1 | 2.7% | 341.8 → 330.2 | 7.22 → 7.31 |

For the 1KP sequence-only controls in the combined binary, the measured before/after whole-process CPU times were 87.6 → 78.2 seconds at 122,392 evaluations (dna), 89.4 → 79.7 seconds at 65,701 evaluations (aa). Each comparison has one run per arm.

## IQ-TREE fixed-topology checks

IQ-TREE 3.1.4 rescored the native 300-CPU-second registered runs with the exact native model, tree and branch lengths. Signed differences (IQ-TREE minus Aioi) were +0.000017 for GTR+R4 and +0.009797 for LG+R4. With the same topology but fresh default model and branch optimization, IQ-TREE returned sequence scores lower than the native incumbent by 1,039.66 and 4,182.79 respectively. These are fixed-topology local fits. Full default IQ-TREE and GeneRax searches are tracked independently.

## Reproduction and checks

Use the datasets and CPU commands in the [small-clade experiment](../clade-spr-20261122/README.md). To reproduce the cache-only timing comparison set the corresponding fixed evaluation count and omit the CPU limit. The IQ-TREE fixed-state command uses `-te TREE -blfix -blmin 1e-12 -n 0 --keep-ident -T 1` with the exact serialized model in the measurements. The imported Newick used the original 10,000 alphanumeric labels with IQ-TREE-compatible quoting. Native CTests passed 78/78, including the compact-row model/block/relabel recovery check. An additional dense-oracle parameter test verifies the best completed early start for each remaining budget from zero through three.

The registered 112-input, five-method JC suite completed 560/560 fits. All 336 Aioi runs were measured anew. Both GeneRax methods reused their same-day 224 exact-key and inventory-verified runs. All 560 scientific outputs and all 336 native evaluation counts matched 6072e5ba. [Detailed records](measurements.json) · [Five-method comparison](../../five_method_comparison.md)
