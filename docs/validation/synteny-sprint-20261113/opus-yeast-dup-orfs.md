# Loegler et al. (2025) DUP calls: interpretation for the 100-region gate

**Verdict:** the gate is not met (60 < 100). The shortfall is an operational bound set by this conservative design, not a biological count. Under the pre-registration, stopping here is correct.

## Why 60 is an operational bound, not a biological limit
- **One record type.** Only symbolic DUP records were used. Callers often report dispersed duplications as insertions or breakends, so DUP mostly captures local or tandem gains measured against the reference coordinates.
- **Reference-relative.** Gains of sequence absent from S288C (accessory genes) are excluded by construction.
- **Strict ORF containment.** Partial-gene and junction-truncated gains are dropped.
- **Annotation class.** Only Verified/Uncharacterized ORFs were kept; including dubious ORFs gives 64.
- **Transitive collapse.** Collapsing overlapping intervals is single-linkage, so distinct events with overlapping breakpoints merge into one region. Of the 60, 17 regions already contain several calls.
- **Caller sensitivity.** Long-read SV callers handle collapsed repeats, subtelomeric regions and large gains unevenly. Known yeast CNV hotspots sit exactly there.
- **The regions are not independent events in either direction.**
  - Recurrent calls (36 ORFs in several calls) may be one event inherited by descent, or several independent ones.
  - Separate regions may belong to one complex rearrangement.

## What does and does not establish a copy gain
**Established:**
- An SV caller inferred extra copies of a reference interval in at least one isolate.

**Not established:**
- **The gained copy's own sequence.** The REF and FASTA records are slices of S288C, extracted by the authors' script, so they provide no sequence of the gained copy.
- **Its location and orientation:** whether it is tandem or dispersed.
- **A novel junction:** none is supplied.
- **Integrity of the copy:** whether the contained ORF is intact in the carrier copy or truncated or pseudogenised.
- **Polarity:** "gain in the carrier" relative to S288C is not separated from "loss in the S288C lineage". Telling those apart needs an outgroup such as S. paradoxus.
- **Exclusion of artifacts:** reference misassembly or collapsed repeats have not been ruled out.

**Scope of these events:**
- These are recent, within-species population SVs.
- They are neither event-tree D truth nor WGD truth.
- Near-identical copies give gene trees almost no resolution, so they cannot test cross-species D/T reconciliation.

## Evidence shared with a LOCUSKIT gene-order score
- **Same reference.** Both use the same assembly, the SGD R64-3-1 coordinates, and the same ORF annotation and classification. Region labels come from ORF containment and neighbor windows come from the same ORFs, so annotation errors would appear in both the label and the predictor.
- **Adjacency.** If the caller's DUP evidence comes from reads spanning a tandem junction, the label itself encodes adjacency. That is exactly the signal a gene-order score uses, so scoring tandem adjacency against these labels would be circular.
- **Interval geometry.** The collapse is done in reference coordinates, the same coordinate system as the neighbor windows.
- **Avoiding the overlap needs evidence the current files do not contain:** carrier and outgroup assemblies, with junctions and copy sequences observed directly.

## Conclusion
- Keep the gate and do not inspect carriers or outgroups now. That would only be the next stage if the gate had passed.
- The current data support only "a reference interval was called as gained". They do not support full-copy, polarized, junction-resolved duplications.
- They should not serve as D/WGD event truth.
