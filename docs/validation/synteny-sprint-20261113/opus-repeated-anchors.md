# Repeated-anchor intervention: what it shows

## Conclusion for the yeast sample
- **The condition is inert here.** Repeated window–group combinations occurred 80 times in 37 families, yet no link changed. The 78 correct, 730 unlabelled and 160 abstentions are identical.
- **So repeated groups were never the deciding positive support for any call in this sample.** Either other exclusive groups carried the call, or it was already unlabelled or an abstention.
- **This is a null effect in a sample with no labelled errors to remove.** It is neither an improvement nor a refutation.
  - The yeast labels contain 0 wrong links, so error removal cannot be observed there.
  - The labels are synteny-informed, so agreement is not accuracy.

## Why the simulation cannot test this mechanism
- **The trigger never occurs.** Both arms contain zero repeated groups, so the mask was never applied.
- **The generator cannot produce repeated groups.** It assigns group IDs per block and changes all of them abruptly at a block change, so a neighbor window never holds the same group at two loci.
- **The existing errors come from a different mechanism.** All 4 original and 2 degraded false links involve transfer recipients, where flank support is missing because of relocation. The repeated-anchor mask could not touch them by design.
- **The gate was unreachable, not failed on evidence.** Requiring at least 2 simulated families with errors removed records "untestable here", not "falsified".

## Minimal mechanisms a generator needs for an informative test
1. **Tandem arrays of neighbor genes,** with copy-number turnover (birth–death) and gene conversion that homogenises members. This creates the target condition: the same group at several loci in one window, with members that cannot be told apart.
2. **Local segmental duplication of short multi-gene blocks near the focal gene,** plus dispersed duplication of neighbor genes into the other copy's window. The same group then appears on both sides, exercising both the positive mask and the veto.
3. **Differential loss among repeated members across species.** The copy-specific correspondence of a repeated group then differs between species. This is the case where using it as positive support would mis-assign copies.
4. **Repeat-rich or multi-member families near focal loci,** such as subtelomeric or transposon-associated ORFs, which are typical of yeast windows.
5. **Groups built by the same clustering procedure** (DIAMOND plus connected components) applied to simulated sequences, not by assigned IDs. Repeated groups then arise from realistic merging of divergent paralogs, and features are not circular with labels.

The generator should be written separately from LOCUSKIT/aioi, with truth taken only from the event log.

## Precondition for a future test (fixed in advance)
- Before evaluating the mask, check that the baseline rule actually makes errors through repeated-anchor support in the generated data.
- If no such errors occur, the test is again untestable rather than informative.
- This is a power precondition for the existing gate, not a change of threshold.
