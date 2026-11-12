# Cuscuta direction-label intake (Yang et al. 2019): independent review

**Verdict:** the gate fails, 0 of 5. From the files read, no disjoint block has both a verified recipient integration and independent, derived donor-sequence evidence.

## Integration
- **Supported:** 180 records spanning 100 reported events carry one recipient contig interval each.
- **Not supported:**
  - An interval alone does not show that the gene sits in the parasite's nuclear genome. That needs a contig carrying native Cuscuta genes on both sides of the transferred gene, i.e. an assembly-spanning junction, and none was shown.
  - Host DNA in haustorial or parasitized tissue, or a chimeric contig, therefore remains open for every event.
- **What the introns show:** intron presence (90 events) argues for transfer at the level of genomic DNA rather than RNA. It does not show integration, because contaminating host DNA would also carry introns.

## Direction
- **The donor column is not independent evidence.** It comes from phylogenomic/BLAST ascertainment, the same CDS-topology signal the gate excludes.
- **Conserved intron positions carry no direction information.** In the ten compared families, positions were largely shared by recipient, donor and vertical relative, so they are ancestral.
- **The one intron-sequence match (Supplementary Fig. 10) cannot count:**
  - It is a single case, against the requirement of 5 disjoint blocks.
  - It was not verified, because the figure could not be examined.
  - It is symmetric in direction: shared intron sequence shows recent common ancestry of the locus, not who gave it to whom. Parasite-to-host transfer is documented too.
  - Polarity would need derived states placed by outgroups on both the donor and recipient sides.

## Strongest alternative for the intron match
- **Host DNA contamination or an assembly chimera.** A host-derived fragment assembled as "parasite" would match the proposed donor's intron exactly and not the vertical relative. That is the same pattern without any transfer. Only a native-flank junction excludes it.
- **Weaker alternatives:**
  - a shared transposable element or low-complexity segment inside the intron;
  - faster intron turnover in the vertical relative.

## Missingness
- **The evidence is missing, not negative.** The 39.5 MB PDF exceeded the cap and the data site timed out. That leaves junctions and polarizing features unexamined. It does not show they are absent.
- **Records without intervals:** 17 records (8 events) have no recipient interval, and why they are missing is unknown.
- **Events are not disjoint blocks.** The 108 events fall into 91 OrthoFinder groups, and several events share an orthogroup.
- **Do not count events as blocks.** Disjointness has to be established per locus before anything is counted.

## Conclusion
- Keep the pre-registered gate unchanged. This intake supplies 0 qualifying blocks.
- Daucus and CYP81Q remain the only positive controls.
- Yang et al. support "HGT candidates with genomic structure", not "independently polarized, integrated blocks".
- A qualifying block would need, from primary data:
  - a native-flank junction in a parasite assembly;
  - plus donor-derived noncoding or structural features placed by an outgroup, independent of the CDS topology and of the neighboring orthogroups being evaluated.
