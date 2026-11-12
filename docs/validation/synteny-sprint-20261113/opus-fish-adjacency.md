# Fish §17 spot-check: can conserved blocks tell D from false T?

## What the new result shows
- **Observability is low.** Of 72 comparable same-species pairs, strict direct evidence of double retention against gar (unique mutual-best hits, consistent order and strand, at least one match on each side) holds for only 7 pairs in 5 of 35 families, about 10%.
- **The evidence lands where no transfer needed adjudicating.** All 7 supported pairs were already split by S in ordinary DTLX, and by D after the no-T refit.
  - The only T-split pairs (2 pairs, 1 family) have no gar support.
  - The gate (5 families where a T split becomes a D split with gar support) is met by zero families, not merely missed.
- **Gar double retention constrains positions, not events.**
  - It shows that both copies still sit in their post-WGD blocks.
  - That contradicts a transfer that relocated either copy's lineage to a new locus.
  - It is still compatible with an in-place replacement transfer and with D.
  - The pair's S/D/T label is a function of the whole history. So "supported S → D" does not refute the DTLX transfers, which may lie elsewhere on the paths.
- **Conclusion:** more conserved blocks can at most rule out relocation-type T. They cannot separate D from in-place replacement T, and at this strictness they are rarely observable. Adding blocks of the same kind would not change identifiability.

## The "donor-like core with recipient-like outer flanks" contrast is not identifiable
That pattern is a mosaic signature, not a transfer signature. The same pattern arises from:
- **Segmental duplication or a WGD ohnolog block.** The "donor" is the other copy in the same genome or a sister genome, so the core looks donor-like while the flanks are the recipient's own.
- **Relocation of a block within the genome** (transposition or translocation), with recipient flanks at the new junction.
- **Gene conversion between ohnologs.** An in-place core tract copied from the paralog, which is common after teleost WGD.

Separating transfer from these requires the core to be closer to a foreign lineage than to every recipient paralog, at an age younger than the WGD. That is a gene-tree and age criterion; the synteny would only localize the boundaries. It therefore cannot protect true block transfers from being reassigned to WGD without reintroducing sequence evidence we already know is weak.

## One hypothesis: derived shared adjacency
- **Mechanism:** an additive or block transfer creates adjacencies (gene–neighbor junctions) that the recipient shares only with the donor lineage. Those adjacencies are absent from the recipient's sister species and from gar.
  - Under WGD or segmental D, both copies keep ancestral adjacencies whose presence pattern follows S, with the ancestral state in gar.
  - This is positive evidence attached to the transfer's own insertion junction, not to the separation label of a pair.
  - It uses only adjacencies around this family's genes across species, with no pooling across families.
- **Explicit limit:** in-place replacement keeps ancestral adjacencies, so it stays unidentifiable.

## Quickest decisive counterexample, before any ordinary search
- **Reciprocal or lineage-specific ohnolog retention after WGD,** including lineage-specific rediploidization. If species X keeps block A and species Y keeps block B, the adjacency presence pattern is non-S without any transfer. That is hidden paralogy at the level of adjacencies.
- **Test:**
  - Use an independently implemented genome simulator in which gene order evolves through generic operations (inversion, translocation, segmental and whole-genome D/T/L) and truth comes only from the event log. ZOMBI-type or ALF-type designs qualify.
  - Do not use our earlier generator with abrupt D/T-specific group replacements, and do not just change seeds.
  - Cross WGD + reciprocal retention + no transfer against additive and block transfers.
- **Stop rule:** if the transfer-free reciprocal-retention arm produces derived shared adjacencies at a rate comparable to the transfer arms, adjacency evidence cannot separate the two. Stop, with no change to ordinary search.

## Label circularity
- The fish atlas is synteny-assisted, so it can only be reported as agreement, never as accuracy.
- The 5 plant blocks (Alloteropsis, Cuscuta) were themselves established with synteny and phylogenies, and there are too few of them. Use them only as a qualitative sanity check, not as a gate.
- Existing LOCUSKIT outputs and methods stay unchanged. Adjacency-presence calls would be an added output.

**Bottom line:** current evidence does not justify any D-vs-false-T distinction from conserved blocks. The adjacency hypothesis is worth testing only if it survives the reciprocal-retention counterexample on an independent simulator.
