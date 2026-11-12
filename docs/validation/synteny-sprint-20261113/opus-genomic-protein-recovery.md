# §32: blank zebrafish neighbors and the case for a new-reference audit

## What §32 shows
- **The acquisition pipeline is sound.** All 60 hidden neighbors were reproduced exactly, on both strands and across multi-exon models, with no coordinate mismatches.
- **The blanks are not unannotated-but-intact genes.**
  - 41 of the 42 have a unique CDS model, but none passes the fixed criterion.
  - 6 are shorter than 40 aa, and 36 contain nonstandard characters (the two groups overlap).
- **What the blanks most likely are:** low-quality models, meaning fragments, assembly ambiguity (N → X) or internal stops.
  - These are "unobserved", not "absent". The decision to treat no hit as unobserved is correct.
- **Technical gaps and real copy differences are still indistinguishable.** Pseudogenisation and assembly or annotation errors produce the same record.

## Would a new zebrafish reference help?
Only for one subset, and only under tight control.

**What would confound an audit:**
- **Individuals differ.** GRCz11 is a clone-tiled mosaic of several Tübingen individuals, and zebrafish strains carry abundant presence/absence and structural variation. A difference in a new assembly may be real polymorphism, not a technical correction.
- **Orthology can change.** Annotation-based liftover can land on a paralog. Region identity has to come from whole-region alignment with uniquely mapped, collinear anchors on both sides, not from gene IDs.
- **Annotation models differ.** A different model can change the CDS boundaries. That counts as model disagreement, not evidence, so short (<40 aa) fragments are not decided by re-annotation.

**What the audit can credibly decide:**
- **N-runs in GRCz11 that the new assembly resolves** into an intact ORF of at least 40 aa, with both flanking anchors collinear.
  - This shows the gene is present in another individual of the species, i.e. the GRCz11 blank was technical.
  - It is still not evidence about the GRCz11 haplotype, and it is not event truth.
- **Persistent internal stops or frameshifts:** not decidable without reads from the same source DNA.
- **Structural differences:** not decidable.

## One zero-cost pre-check before any new data
Classify the 36 nonstandard-character cases using the genomic intervals already acquired:
- X from N-runs (assembly gaps);
- internal stop or frameshift;
- other.

**Decision rule, fixed in advance:**
- **If N-runs are a small minority:** a new reference cannot credibly resolve these cases. Stop this branch.
- **If N-runs dominate:** a target audit restricted to those cases is justified, under these conditions:
  - whole-region anchored alignment;
  - results recorded in a separate observability state, "present in an independent assembly";
  - never spliced into GRCz11 neighbor windows, which would create chimeric neighborhoods across individuals.

## Scope
Even a successful audit only turns some "unobserved" slots into "present in another individual". It provides no D/T event truth and should not be expected to improve link precision. Existing LOCUSKIT outputs and the acceptance threshold stay unchanged.
