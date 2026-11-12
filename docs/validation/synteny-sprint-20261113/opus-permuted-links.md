# Next experiment: dated flank provenance

## Reading the permutation result
- **The stopping rule is confirmed.** Known-correct links fell from 78 to 70, wrong links stayed at 0, and 3 correct families were lost.
- **Removing the p-filter does not rescue it.** The exploratory tally (80 correct, 2 added) is in-sample on synteny-informed truth, so it carries no evidence.
- **These results show a ceiling, not a weak statistic.** Group-ID and adjacency topology cannot carry information beyond what the baseline already uses. §20 showed that reciprocal loss and both transfer directions produce identical inputs.
- **No group-ID or adjacency candidate remains.** Neither carries an independent observable with evaluable truth.

## Does local neutral flanking sequence help?
**Yes in principle, because it is a different observable: time and spatial profile, not topology.**

- **Recent replacement transfer.** Homologous replacement carries donor DNA across the gene and into its flanks. Along the chromosome, donor–recipient divergence should show a contiguous dip with sharp edges:
  - inside the tract it is younger than the species split;
  - outside it returns to the background.
- **Reciprocal loss.** The duplication must predate speciation, so the flanks of the retained copies diverge at or above duplication age. There is no local dip below species-level divergence.
- **Making the comparison relative rather than clock-based:**
  - compare each flank window against adjacent windows on the same chromosome;
  - and against the outgroup–donor and outgroup–recipient pairs (three species).

  Lineage rate differences then cancel, and constraint (low divergence in all pairs) can be told apart from transfer (a dip in the donor–recipient pair only).

**When it fails:**
- **Old transfers.** Mutations accumulated since the transfer make the dip shallow, and recombination erodes the edges. Power is lost, though this should not produce false D calls.
- **Transfers between very close lineages.** There is little contrast between tract and background.
- **Introgression polymorphism or ILS with recombination.** These also produce local discordant tracts. They are told apart from transfer only by depth (ILS is older than the split), and close to the split that separation is weak.
- **Selected or constrained flanks**, or flanks that cannot be aligned (repeats, transposon-rich regions, misassemblies). Missingness is non-random.
- **Gene conversion with the flanks of a distant paralog.**
- **Replacement shortly after speciation.** The dip almost disappears.

## Independent input with evaluable truth
- **Synthetic:** this is feasible with a separately written sequence-level generator — for example, a coalescent with recombination along ordered chromosomes. Truth comes from the event log only, and the generator must not share code or labelling rules with LOCUSKIT or aioi.
  - **Arms:**
    - recent and old replacement transfer
    - reciprocal loss after a pre-speciation duplication
    - ILS with recombination
    - constrained flanks
    - lineage rate variation
    - alignment masking
  - **Test:** with a statistic and decision rule fixed in advance, check whether the three-species local-dip statistic separates replacement from reciprocal loss in every arm. If it fails in any arm, the analysis identifies which assumption breaks.
- **Real data: currently unavailable.**
  - **Bacillus experimental panels:** labels come from tract genotyping, which is the same observable. Circular.
  - **Yeast CNV archive:** no verified derived copy and no branch polarity.
  - **Cuscuta:** labels involve synteny.
  - **What would qualify:** a designed experiment in which transfer events are known from the setup, for example lines with the ancestor and donor genomes sequenced before the transfer.

## Recommendation
- **Stop the synteny-topology family** (group ID, adjacency, quartet contrasts).
- **The only remaining experiment is analytical or synthetic falsification of the flank-dip test.** Even if it passes, it supports no claim about improved independent prediction on real data until a cohort with design-based truth exists.
- **Default ML and existing LOCUSKIT outputs stay unchanged.**
