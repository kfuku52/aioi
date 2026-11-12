# Physical tandem adjacency as positive evidence for duplication (D)

## Reading the new results
- **§20 shows topology-level synteny cannot carry the decision.** With byte-identical inputs and outputs across reciprocal-loss duplication, D→R transfer and R→D transfer, no hard rule can work. Probabilistic enrichment is possible only through prior rates, which come from outside the data.
- **§21 (coverage filter): stopping is correct.** Group IDs were reproduced, links were lost 78→76, nothing new became correct, and 10 more links went unlabelled. Stricter clustering removes information without adding any distinction.

## Is tandem adjacency usable?
**Mechanistically, yes, but only partly.**
- Tandem duplication, typically by unequal crossing-over, puts the new copy next to its source.
- A dispersed transfer usually inserts elsewhere.
- When both copies are retained in one genome and are physically adjacent, the likelihood ratio P(adjacent | D) / P(adjacent | T) can favour D.

**What limits the evidence:**
- **Its size rests on P(adjacent | T),** which no data at hand can estimate. Several realistic processes give that probability a substantial value:
  - **Insertion next to an existing homolog.** In prokaryotes, single-crossover (Campbell-type) integration of a molecule carrying a homologous segment leaves the foreign copy directly beside the native one. That is exactly the tandem signature.
  - **Differential loss and turnover within arrays.** Birth–death and gene conversion homogenise array members, so the cross-species correspondence of copies is lost. Adjacency then says nothing about which event produced which copy.
  - **Undetectable labels.** Near-identical tandem copies are often collapsed in assemblies, and divergent ones fall below the DIAMOND thresholds. Missingness is therefore correlated with age and mechanism.
  - **Tandem rearrangement.** Inversions, segmental tandem duplication and translocation scatter array members, so absence of adjacency is not evidence against D.
- **It is silent where the hard case lies.** Reciprocal loss leaves no pair inside one genome, which is the §20 situation.
- **Simulators that always place duplicates next to the source** make the ratio infinite by construction, so their success is circular.
- **There is no independent calibration.** About five independently supported plant HGT blocks cannot pin down P(adjacent | T). The yeast reference is synteny-derived (YGOB-type), so it is circular as well.

## One mechanism, and what to test first
**Mechanism:** a per-family likelihood-ratio annotation computed only for pairs where both copies are in the same genome. Use the observed physical distance (contiguous / within the array / dispersed) as evidence, kept separate from the reconciliation score. Do not feed it into ordinary search.

**First test: an independently generated counterexample benchmark.** Before any search change, do the following:
- **Simulator:** use a genome simulator whose code and logic are independent of the D/T labelling rules. Gene order evolves through generic operations. Truth is taken only from the event log.
- **Insertion positions:** fix the distributions per mechanism in advance:
  - for D, a mixture of tandem and dispersed placement;
  - for T, random sites plus homology-guided single-crossover integration.
- **Challenge arms:** include all four realistic challenges named above (homolog-adjacent insertion, differential loss/turnover, undetectable labels, tandem rearrangement).
- **Sweep:** vary P(adjacent | T) across a range set in advance, as a sensitivity sweep rather than a tuning step.

**Decision criterion (fixed before running):**
- **Stop:** if, within the plausible range, the likelihood ratio's sign or ranking flips depending on P(adjacent | T), the evidence is a prior assumption, not a measurement.
- **Continue:** only if adjacency raises D precision in every arm without losing true transfers. Even then, add it only as an opt-in annotation. Existing LOCUSKIT outputs and the default ML stay unchanged.

**My expectation:** in the homolog-adjacent integration arm, adjacency loses its discriminating power. Unless independently located transfer insertion sites become available, I recommend stopping this direction as a precision mechanism.
