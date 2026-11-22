# Estimating starting GTR exchangeabilities from sister-pair distances

On the 10,000-tip Kew 4471 and 4757 loci, fitting the starting GTR exchangeabilities in up to eight distance groups improved the final sequence log likelihood at both 15 and 120 search CPU seconds. The improvement relative to direct counts ranged from 177 to 362 log units in the primary trials. On the 1,000-species multicopy simulation, the same refinement gained 1,286 joint log units at 15 seconds and lost 318 at 120 seconds. Both approaches recovered the same topology at each limit.

## Fixed-tree check

Each disjoint pair of sister tips contributes its unambiguous nucleotide observations. The count start estimates five exchangeabilities from substitutions and base frequencies. The pooled and stratified alternatives fit these five exchangeabilities to the pair counts under the current four-category rate mixture. The pooled fit estimates one nuisance distance. The stratified fit groups pairs by the sum of their input branch lengths and estimates up to eight distances. Tied path lengths stay in the same group. Frequencies and mixture parameters are shared across proposals. Every proposed start requires a full-tree likelihood improvement for acceptance.

On seven of 17 fixed-tree/model states, the native stratified start beat the accepted count start by 158–3,704 sequence log units. On the remaining ten states, the incumbent outscored the stratified proposal. Computing the stratified fit from the counts took 0.24–3.73 ms of process CPU. This excludes collecting counts and evaluating the full tree. Native and independent BEAGLE scores on all 34 native pooled/stratified outputs differed by less than 1e-8. A separate SciPy fit provided 68 full-tree checks across four choices and the same 17 states. Its exchangeability estimates can differ from the native fit. The maximum absolute difference between their resulting full-tree scores was 0.89 log units.

## Changing only the GTR start

All timed trials used one requested worker on a shared Apple M2 Max. The simulation used constant undated DTL with all-edge root search. The Kew loci used sequence likelihood with a fixed root. Each difference below is the verified terminal objective for the stratified proposal minus the count proposal. RF is the unrooted split distance to the simulated truth or the supplied empirical tree. Elapsed wall, whole-process CPU, peak RSS, objective components and evaluation counts for every run are in the archive.

| 10,000-tip data | Δ at 15 search CPU s | Δ at 120 search CPU s | RF at 15 / 120 s, both starts | Whole-process CPU s at 120, count → stratified |
|---|---:|---:|---:|---:|
| Asymmetric multicopy | +1,285.62 | −318.08 | 106 / 66 | 148.07 → 148.40 |
| Kew 4471 | +361.66 | +355.68 | 0 / 0 | 121.55 → 121.36 |
| Kew 4757 | +176.77 | +182.98 | 0 / 0 | 120.80 → 120.67 |
| Kew 4691 (TL17) | −43.38 | +8.61 | 0 / 0 | 120.72 → 120.65 |

Six of eight primary comparisons favored the stratified start. In the short reverse-order repeats, the multicopy and 4757 gains were 2,049.99 and 157.37. With a tight CPU limit the arms can perform different numbers of evaluations. The 4757 pair at 120 seconds performed 603,704 and 667,306 evaluations, including branch trials. Every reported terminal score includes the independent final check.

## Interaction with the first SPR

A second experiment added a screen that estimates FreeRate parameters on 32 patterns and scores its proposal on the full tree. The first column compares GTR estimators with the same immediate rate screen and early SPR. The second compares screening after the first branch sweep versus before it, with the same stratified proposal and early SPR in both arms. The LG controls use fixed exchangeabilities, so differences in their first column reflect search progress at the CPU limit.

| Data and model | Search CPU s | Stratified − count, immediate screen and SPR | Deferred − immediate screen, stratified and SPR | RF, deferred / immediate |
|---|---:|---:|---:|---:|
| Asymmetric GTR+R4 | 15 | +1,641.34 | −36,457.80 | 66 / 66 |
| Asymmetric GTR+R4 | 120 | +130.49 | +3,362.06 | 66 / 66 |
| Kew 4757 GTR+R4 | 15 | +164.51 | −2,463.04 | 4 / 4 |
| Kew 4757 GTR+R4 | 120 | +164.14 | −76.66 | 4 / 4 |
| Asymmetric LG+R4 | 15 | +28.21 | −17,482.76 | 66 / 66 |
| Kew TL17 LG+R4 | 15 | −38.40 | −177.47 | 0 / 4 |

In the repeated asymmetric GTR 15-second trial, delaying the screen again lost 37,129 log units at the same RF 66. Moving the tree early recovered many correct splits on this simulation while branch lengths and model parameters still accounted for large score differences. On the empirical loci, RF measures displacement from the supplied tree. Across the two experiments, 107/107 ordinary CLI processes returned verified partial fits. Of these, 90 reached the search CPU limit and 17 reached the evaluation limit. There were zero missing outcomes, unexpected failures or wall timeouts. The runs include contemporaneous executions of 899a80c8 for each timed group. The external optimizers’ terminal scores on 10,000 tips are a separate measurement.

The candidate stays experimental given the reversal on the longer multicopy search. Each isolated prototype passed 83 native CTests. The archive includes both protocols, original commands, binary and input hashes, work counts, final states, RF, recorded time to target, process resources and output inventories. Both source patches apply to 1c027103. [Measurements and protocols](stratified-start-results.json.gz) · [Build commands and patches](stratified-start-sources.json.gz)

The integrated binary used for the interaction experiment also completed the canonical comparison with its ordinary defaults. Each of GeneRax DL, GeneRax DTL, aioi DL, aioi DTL and aioi DTLX completed 112/112 inputs. All 560 rows matched the preceding build on tree, parameters, scores, work and accuracy. The 336 aioi measurements were fresh, and the 224 GeneRax timings were reused from verified same-host executions on November 22. [Method timings and source](../../five_method_comparison.md)
