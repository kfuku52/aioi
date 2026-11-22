# Early SPR and 10,000-tip quartet accuracy

Giving the search one opportunity to move a subtree before the first whole-tree branch sweep reduced exact quartet error on all three simulated families in this pilot. Each fit used a 15-second search CPU ceiling on macOS with one worker. All four families had 10,000 tips. The three simulations used 1,000 species. The Kew locus had one sampled sequence per species. The control and the experimental arms used the same initial tree, substitution model and early FreeRate screen. The ordinary joint score determined acceptance. The simulations used undated DTL with unlimited SPR radius. The Kew sequence-only runs used the default radius of four. Each condition was run once.

| Family and model | RF, control → early SPR | Quartet error, control → early SPR | Relative error reduction | Change in terminal objective |
|---|---:|---:|---:|---:|
| Asymmetric, LG+R4 | 106 → 66 | 0.40053% → 0.35847% | 10.50% | +114.27 |
| Displaced clade, GTR+R4 | 118 → 78 | 0.32715% → 0.28153% | 13.95% | +5.59 |
| Skewed, LG+R4 | 122 → 78 | 0.22888% → 0.20604% | 9.98% | +273.57 |
| Kew 4471, GTR+R4 | 0 → 8 | 0% → 0.000000848% | — | +11.60 |

The first three rows measure error against the simulated genealogy. The Kew row measures displacement from the deposited tree. Its four lost reference splits changed exactly 3,530,476 of 416,416,712,497,500 quartets. A panel of two million random quartets happened to see zero of those changes. Split counts and quartet counts measure different aspects of a local rearrangement.

Polishing up to five neighboring edges after the chosen SPR returned the same unrooted topology as early SPR alone in all four families. Relative to the same control, the polished terminal objective changed by +171.31, −101.86, +185.10 and +9.81 in table order. All 12 runs returned verified partial results at the CPU limit. These are early-search comparisons with an experimental binary. Each dataset has one start and one execution per arm. The full IQ-TREE and GeneRax searches use different termination rules.

## Reproduce the accuracy counts

The archive includes the reference and the three returned topologies for each family. Branch lengths are omitted because quartet and RF distances depend only on topology. The measurement file contains hashes of both archived and original trees, input and binary hashes, commands, timings, score components, error counts in both directions, and the separate standing five-method audit. [Topologies](topologies.tar.gz) · [Measurements](measurements.json)

From the repository root with DendroPy installed, extract the topologies to a new directory.

```sh
mkdir quartet-pilot
tar -xzf docs/validation/early-spr-quartets-20261123/topologies.tar.gz -C quartet-pilot
python3 benchmarks/cpu_budget_r4/compare_quartets.py \
  --reference quartet-pilot/asym/reference.nwk \
  --control quartet-pilot/asym/none.nwk \
  --candidate quartet-pilot/asym/move.nwk
```

The counter collapses common pendant subtrees, then enumerates all remaining weighted quartets. Distances matched direct enumeration on 25 small-tree comparisons, a separate rerooting check and a second implementation on all 12 full-size trees. The second implementation used ancestor-depth queries on the original trees. The two-million-quartet sample used a fixed seed and the same draws in all arms.
