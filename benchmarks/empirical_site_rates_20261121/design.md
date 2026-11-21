# Empirical matched coding alignments and among-site rate variation

Freeze before viewing any factorial search outcomes. The sealed real-CDS input
bundle SHA-256 is b7a3761e99d685e927a2df3cee41ce2a2adec1854575809c2423bb6ee42cefed.
Select every matched family, preserving all sequences, alignment columns, gene
labels, species mappings, species trees and common translated NJ starting trees.
The 100 post-WGD yeast families have independent POInT synteny-track assignments.
Two grass positives have independently supported natural transfer direction and
seven grass controls are proxy vertical families. Exclude only the previously
declared nonmatched stratum. Verify each translation, identical DNA/codon bytes
and the equality of the three starting trees before searching. GeneRax's 61-state
alphabet has one missing state. Encode every ambiguous, nongap triplet as NNN,
X and ? across the matched views of both engines. Preserve whole-codon gaps.
Record all changes and prove round-trip agreement on observed codons.

Run one ordinary search per family × DNA (JC), protein (LG), codon (GY94+F3X4)
× equal, +I, +G4, +G4+I, +R4, +R4+I × GeneRax DL, DTL and aioi DL, DLX, DTL,
DTLX. No conditioning on the reference tree. Inherit radius-two SPR, all-root
aioi search, native per-family ML fitting, starting rates, seed 0 and equal-DNA
DTLX terminal NNI off from the simulated site-rate suite. GeneRax codon search
receives GY94 and the site mixture calibrated on the common starting tree by
aioi as in the simulation. Charge both stages to the same wall allowance.
These are deployable pipelines with different optimisation strategies.
Compare elapsed time end-to-end on one Mac, at most eight simultaneous
single-thread jobs, 180 s per cell and 500,000 aioi search evaluations. Use
the same binaries throughout. Freeze command sources and input/binary hashes;
store every key and result in one SQLite file with atomic per-cell checkpoints.
Random order, seed 658113. No repeated scientific failures. Recollect only
interrupted, uncommitted or demonstrably technical runs with documented cause.
Qualify sequence score transport on an independent fixture for all 18 settings
before running study cells. No historical timing reuse.

Primary endpoint: whether the root of the emitted gene tree exactly separates
the two POInT tracks, conditional on a successful full search. Also score
presence of the bipartition on the unrooted gene tree, and whether a representative
duplication has the two exact track sets as its children. The former is a proxy
for tree accuracy, the latter tests a reconciliation event. Grass positive
direction requires the predefined donor, recipient and carried genes among
two-sided transfers of the representative reconciliation. Vertical-control FPR
is the fraction of completed control families with any two-sided transfer.
DL and DLX are structurally unable to emit transfer; label this explicitly.
The grass sample does not support a precise directional-effect estimate.

Report each numerator/denominator, completion out of all scheduled and
best/worst-case bounds for unscored families. Show matched within-method,
within-type changes vs equal rates on shared successes with paired 95% percentile
intervals from 4,000 family resamples. Compare types or methods on their
respective shared successes and give their n. Label paired contrasts descriptive
(unadjusted). Do not rank raw likelihoods across representations. Report wall,
CPU and peak RSS, retaining non-success measurements separately and all statuses
including missing. Use a six-method figure with labelled direction, linear wall
scale, and boxplots without points or outliers with whisker-based limits.
No default selection. Previous DTLX-only root-weight experiment is a separate study.
