# §31 single-neighbor masking: acquisition priorities

## What this intervention shows
- **The rule rests on very thin evidence.** Masking one neighbor locus cost 1,028 links across the masks. Most links depend on one or two neighbor groups.
- **The rule is non-monotone: removing information created calls.** The mask-induced additions (4 links under 1 mask, 2 agreeing with the reference and 2 unlabelled) show that an unobserved slot was read as absence.
  - Masking a group that was shared non-specifically made the remaining groups look copy-specific.
  - No labelled error resulted here, but the mechanism produces specificity from missingness. This is a precision risk in principle.
- **The completeness guard confirms how thin it is.** Requiring every neighbor to be nonblank blocks the additions but keeps only 30/78 known links without a mask. Most correct links already sit on incomplete windows.
- **Limits:** the labels are synteny-informed and the masks are not independent families. The results show robustness and representation problems, not biological accuracy. The earlier topology/flank equivalence counterexamples still apply.

**Acquisition priority:** the bottleneck is not more neighbors. It is the representation, which conflates "absent" with "unobserved." A blank group currently mixes several states:
- unannotated but present;
- below the hit threshold;
- an assembly gap or contig end;
- verified absence.

## The other options are not warranted now
- **Copy authenticity (long-read spanning, intact ORF):** this is independent evidence, but it targets artifact copies. The observed failures are fragility and non-monotonicity, and there are no labelled errors to remove.
- **Annotation-version concordance:** the versions share assemblies, so they are only partly independent, and evaluating it against synteny labels would be circular.

## One test: explicit observability states from targeted genomic search
- **What to collect:** for each blank neighbor slot, search the counterpart genomic DNA directly (not the annotation, not the DIAMOND group graph). Classify each slot as:
  - present but unannotated,
  - verified absent (region assembled, no hit), or
  - unobservable (gap or contig end).
- **How the rule uses it:**
  - Only verified absence counts as evidence of absence.
  - Unobservable slots are neutral.
  - Present-but-unannotated slots become positive matches.
- **Prediction, falsifiable and fixed in advance:**
  1. Re-run the §31 masking. Mask-induced additions must go to zero without the completeness guard, because a masked slot becomes "unobservable" rather than "absent."
  2. At baseline, more than the guard's 30/78 known links must be retained.
  3. A meaningful share of the 1,028 masking losses must be restored by recovered present-unannotated neighbors.
- **Stop condition:** if blanks are mostly verified absences (few recoveries), or (1) and (2) are not both met, this acquisition has no value. Stop.

## Scope of any success
- Even a pass supports only a representation fix that blocks missingness-driven specificity. It addresses one precision failure mode.
- It does not touch transfer-vs-duplication confusion. Relocation creates genuine absences, so the equivalence counterexamples remain.
- It cannot demonstrate biological precision. Concordance with synteny-informed labels counts as agreement only. Any precision claim needs a cohort whose truth comes from outside synteny.
- Existing LOCUSKIT outputs stay unchanged; the observability state would be an added column.
