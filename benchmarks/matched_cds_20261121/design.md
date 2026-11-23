# One coding alignment per family, three representations

Freeze this comparison before running inference. Take all 120 codon alignments in
the prior rate-mixture study, archive SHA-256
2a36f3b08aff609891dd6265181cd5ef79b3e92f49f7a34e5d177a07be0d81d0.
Use the original 900-nt FASTA bytes in DNA and codon modes. Translate all
300 aligned triplets in order with the standard genetic code for proteins.
Check every sequence, taxon, site and frame, reject unexpected or stop codons,
and keep the same gene-to-species map, species tree and truth in all six arms.
No trimming, resimulation, family selection or model selection.

For the primary comparison, initialize all three searches with the identical
NJ topology, root and lengths computed from the **translated protein** alignment
(the common information available in all three views). Search and refit each
representation separately. As a sensitivity check allow its own alignment-based
NJ for each representation. This duplicates the primary protein arm by design.
The original codon arm is an exact match for the own-NJ sensitivity only.
Reuse prior scientific results in this sensitivity only when archive inventory,
input, model, starting tree, runner and executable hashes match; label the time
source. Record any other exact duplicate input execution across both designs.

Use the existing native NNI search and subsequent fixed-topology ML procedure
with JC+R4, LG+R4 and GY94+F3X4+R4, DTLX, the recorded common working rate
grid, 500000 search evaluations, 180 seconds per native process, single thread,
up to four concurrent cases. Use the same archived setup binary and final-root
binary from the prior study. Within a representation freeze the fitted tree,
lengths, site rates/weights and D/T/L/X parameters; compare reconciliation-only
root support with joint evidence (DNA three-cycle, NQ.PFAM, or fourfold
synonymous cycle). Decode the top midpoint with the same 256 draws, seed 0,
threshold 0.35. Randomize execution order. Run all common-start measurements
afresh; timings sum native search, fit, profile and event decoding wall/CPU,
and take the maximum process RSS. Exclude data conversion and NJ construction.

Report exact root bipartition accuracy and directed T2 micro-F1 (TP, FP, FN),
normalized unrooted RF, real wall, CPU and peak RSS. Compare complete six-arm
families within a design and list all missing/partial/failed/timeout rows.
For both evidence choices compute the three pairwise representation contrasts,
and within each representation the paired change from reconciliation to joint.
Use 4000 paired family bootstrap draws, stratified by history generator, event
regime, and generating process; report percentile 95% intervals (descriptive,
no multiplicity adjustment). Also report the 60 reversible and 60 synonymous
directional families separately. Timing plots use a linear axis, 1.5-IQR
whiskers, no points/fliers; retain every observation for statistics. The study
compares the configured workflows on these coding sequences, with no change of
native code or defaults. The directional generator acts within synonymous boxes,
so this design cannot establish a general ranking across all protein processes.
