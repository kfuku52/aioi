# Independent likelihood checks on fitted 10,000-tip trees

Aioi and IQ-TREE 3.1.4 scored ten supplied tree/model combinations on the paired Kew 4471 and asymmetric multicopy families. The replay fixes the alignment, topology, branch lengths, substitution frequencies and exchangeabilities, and all four FreeRate categories. All 20 evaluations completed. The largest absolute difference in total sequence log likelihood was 0.000045, within the rounding of the IQ-TREE text report to four decimal places.

| Family | Model | Tree/model combinations | Largest absolute log-likelihood difference |
|---|---|---:|---:|
| Kew 4471, 10,000 species | GTR+R4 | 4 | 0.0000450 |
| Kew 4471 | LG+R4 | 1 | 0.0000091 |
| Asymmetric, 1,000 species and 10,000 gene tips | GTR+R4 | 4 | 0.0000412 |
| Asymmetric | LG+R4 | 1 | 0.0000033 |

## Matching empirical protein frequencies

The two LG implementations have identical exchangeability ratios to within 7.2 × 10⁻¹⁵. Their normalized stationary frequencies differ by up to 5.74 × 10⁻⁹. On two 10,000-tip TL17 trees, requesting IQ-TREE's built-in LG frequencies produced total log-likelihood differences of 0.000145 and 0.000156. Supplying all 20 frequencies from the aioi fit reduced these to 0.000045 and 0.000044. Supplying the entire native matrix independently reproduced both IQ-TREE scores. The replay now passes the fitted frequencies explicitly. [IQ-TREE 3.1.4 protein models](https://github.com/iqtree/iqtree3/blob/v3.1.4/model/modelprotein.cpp) · [Fixed-model measurements](matched-lg.json)

## Source of the improvement on DNA

The DNA fits used the ordinary start and a prototype that proposes initial GTR frequencies and exchangeabilities from sister-tip observations. Both searches ran on Linux AArch64 with 120 search CPU seconds per fit. Tree 0 and model 0 came from the ordinary start, tree 1 and model 1 from the prototype. The scorer crossed the two fitted models with both returned trees and their lengths. Along the path from state (0,0) to (0,1) to (1,1), most of the increase came from the fitted substitution and site-rate parameters.

| Family | Change from switching model on tree 0 | Further change from switching tree and lengths at model 1 | Total sequence gain |
|---|---:|---:|---:|
| Kew 4471 | +55,000.57 | +231.54 | +55,232.10 |
| Asymmetric | +125,948.88 | +373.34 | +126,322.22 |

These contributions depend on the order of the two changes. Kew used sequence-only inference with fixed root and SPR radius four. The asymmetric family used constant undated DTL with all-edge root search and unlimited SPR radius. Both asymmetric GTR searches returned unrooted RF 66 against the planted tree. The protein controls used one returned state per family, at 160,000 evaluations on Kew and 481,325 on the asymmetric family. The cross-engine measurements cover the sequence term. Estimating search convergence or comparing recovery against a completed IQ-TREE or GeneRax search requires separate runs.

## Replay

The panel contains the six fitted Newick trees with full branch lengths, numeric model parameters, source hashes, original score readings, CPU time, wall time and peak RSS. Simple taxon identifiers in the exported Newick files have their quoting removed for IQ-TREE. Input preparation preserves identical sequences. IQ-TREE uses fixed branches and a minimum length of 1e-12. The number of branches below that floor is recorded for each tree. Both programs use one thread.

Prepare the two registered input directories, then replay from the repository root. The asymmetric input generator uses IQ-TREE 3.1.4 and DendroPy 5.1.3. Existing directories with the registered inputs can be supplied directly.

```sh
python3 benchmarks/cpu_budget_r4/kew_control.py --source-cache /tmp/kew-downloads --directory /tmp/kew4471
python3 benchmarks/cpu_budget_r4/asymmetric_control.py --iqtree /path/to/iqtree3 --directory /tmp/asymmetric
python3 benchmarks/cpu_budget_r4/compare_fixed_states.py \
  --aioi /path/to/aioi --iqtree /path/to/iqtree3 \
  --kew /tmp/kew4471 --asymmetric /tmp/asymmetric --directory /tmp/fixed-r4-replay
```

The replay checks the alignment, species tree, mapping and fitted tree hashes. It writes a row for each tree/model pair and checks both the archived score and direct agreement between engines. The historical process measurements, including executable digests, are in [panel.json](panel.json). The Kew and simulated input protocols describe the original samples. [Kew input](../kew-4471-10k-20261122/README.md) · [Asymmetric suite](../../../benchmarks/cpu_budget_r4/asymmetric_suite.json)

A fresh replay using the bounded tip-observation build `fa77fc78` and IQ-TREE 3.1.4 reproduced all ten registered states. All 20 processes exited successfully. [Replay measurements](replay.json)

To include the TL17 tree on which the named-LG comparison exceeded the 0.0001 tolerance, prepare the held-out input and add `--kew-4691 /tmp/kew4691` to the replay command above. This adds one fixed state and two scoring processes. [Input registration](../../../benchmarks/cpu_budget_r4/kew_4691_suite.json)

```sh
python3 benchmarks/cpu_budget_r4/kew_control.py --locus 4691 --source-cache /tmp/kew-downloads --directory /tmp/kew4691
```

## Independent Kew locus 4757

On a further 10,000-species empirical locus, 32 CPU-limited searches compared FreeRate initializations under GTR+R4 and LG+R4. Aioi and IQ-TREE also scored 44 combinations of the returned branch lengths and model coefficients. The 32-pattern sampler gained 435.58 log units over the earlier 64-pattern sampler for 15-second GTR fits and lost 414.39 at 120 seconds. [Full outcomes, crossed scores and replay](kew-4757.md)

## Fixed models with an exact zero rate

In fixed-tree comparisons, a zero-rate category has identity transitions on every branch. Its likelihood at a site is the stationary mass of the states compatible with every tip. Giving IQ-TREE 3.1.4 the literal four-class model at that boundary produced a different score on the 10,000-tip loci below. The replay driver now encodes the combined weight of all zero-rate categories as an explicit invariant proportion. It normalizes the remaining class proportions and mean rate conditional on variable sites. When only one positive class remains, two identical variable classes enforce the requested rate and proportion. On TL17, a bare invariant-plus-single-rate specification instead reported an invariant proportion of zero.

| Data and fixed model | Zero categories | Aioi log L | IQ-TREE literal R4 | IQ-TREE explicit invariant |
|---|---:|---:|---:|---:|
| K4757 GTR | 1 | -771,945.9374 | -770,889.9107 | -771,945.9374 |
| K4757 GTR | 2 | -842,394.4967 | -826,237.1588 | -842,394.4967 |
| K4757 GTR | 3 | -881,874.8311 | -855,286.0922 | -881,874.8311 |
| TL17 LG | 1 | -206,272.2063 | -206,163.2755 | -206,272.2063 |
| TL17 LG | 2 | -224,695.0469 | -221,345.6751 | -224,695.0469 |
| TL17 LG | 3 | -235,303.7307 | -229,231.4728 | -235,303.7307 |

All 10 corrected comparisons, including permuted and strictly positive controls on both loci, agreed within 0.000040 log units. All 23 archived positive-rate model states retained their original commands for both engines. On the Kew exact-zero example, independent scaled pruning over all 585 sites using the supplied GTR matrix and analytical identity category gave -771,945.93741822; the literal IQ-TREE log likelihood was -770,889.9107. The positive control also matched the independent pruning calculation. The IQ-TREE safe kernel reproduced the same literal discrepancy. A strictly positive rate of approximately 1e−12 still produced a difference of 1.65 log units on this locus. The benchmark preserves strictly positive rates. [All ten comparisons, normalized model specifications, failed alternatives, per-site reconstruction and safe-kernel controls](zero-rate-boundary.json.gz)
