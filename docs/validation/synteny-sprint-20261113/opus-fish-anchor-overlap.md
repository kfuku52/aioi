# Fixed teleost panel: component-blocked resampling

## Why fewer components need not widen the intervals
- **The clusters are small.** The anchor graph has 56 components over 65 supported families (largest 3). The conservative graph has 84 components over 120 families (largest 8), so the mean component size is about 1.4.
- **The variance inflation this can cause is bounded.** Its size is about 1 + (m̄−1)ρ, where m̄ is the mean component size and ρ is the within-component correlation.
  - Even at ρ = 0.5 that is only about 1.2 in variance, roughly 10% wider intervals.
  - In the anchor graph it is negligible.
  - The observed changes, about ±0.1–0.4 pp, sit within Monte Carlo noise.
- **What matters is correlated paired differences, not shared loci.** The interval depends on whether DTLX−DTL, DTLX−DL and DTLX−GeneRax differences are correlated within a component.
  - If differences are driven family by family (root or tree choice), sharing physical loci adds no correlation.
  - Many families contribute zero difference whatever the clustering.
  - Pooled micro-F1 is dominated by a few heavy-contribution families. Their resampling variance changes little under blocking unless those families sit in the same component.
- So the near-identical intervals are expected arithmetically. They are not evidence that dependence is absent.

## What physical overlap handles and what it misses
**Handles:**
- direct reuse of the same physical genes across families: shared focal or neighbor windows and overlapping local blocks;
- this prevents double counting of identical neighborhood evidence.

**Misses:**
- **Label-generating dependence at chromosome scale.** The A/B atlas comes from macroscopic synteny, so families on the same ohnologous chromosome pair share the label process even when their windows do not overlap.
- **Adjacent but non-overlapping windows**, and linkage beyond the window size.
- **Homology-level dependence:** paralogous or related gene families with correlated gene-tree errors.
- **Shared lineage- or genome-wide factors:** assembly and annotation quality, lineage rate variation, and the common species tree and alignment pipeline. These make method errors correlate across families.

## Does a future held-out split need component blocking?
- **Yes.** It is about bias, not variance. If any rule or threshold is developed with synteny features, a physical locus appearing in both development and held-out sets leaks information. That biases held-out estimates whatever the bootstrap width.
- **Minimum blocking unit:** the conservative physical component (84 components, largest 8). It costs almost nothing.
- **Better:** block at the label-generating scale, i.e. atlas ohnolog-chromosome pairs or blocks, and additionally by homology clusters of gene families.
- **Report in advance** which blocking was used, and keep the family-level interval as a secondary result.

## Interpretation limits
- These are descriptive agreement differences against a synteny-informed A/B atlas, not accuracy.
- DTLX being below DL (−10.4 pp) is consistent with an atlas that encodes WGD duplication structure favoring D-only readings. That alignment is between label and model and shows no correctness.
- The 720 runs keeping all quartets and using no synteny input shows no leakage into the runs. It does not make the atlas independent truth.
- No inference about transfer causality or candidate precision follows.
