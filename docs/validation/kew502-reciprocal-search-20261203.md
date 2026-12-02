# Reciprocal starts on Kew D2HGDH

Starting from the same IQ-TREE tree, radius-four Aioi gained 0.39 log units after independent branch fitting. Allowing distant SPR moves gained 165.76. Both Aioi searches reached their own stopping rules. This experiment uses sequence-only GTR+R4 and LG+R4 fits on 502 single-copy species. [Frozen trees, native records, execution plans, independent fits and pairwise RF distances](kew502-reciprocal-search-20261203.json.gz)

## DNA, 1,416 nucleotides

| Start and search | Machine | Wall s | Native log L | Common coefficients, fitted branches | Refitted model and branches | RF to published tree |
|---|---|---:|---:|---:|---:|---:|
| Published → Aioi radius four | Shirokane node-e1ac5 | 3,494.5 | -154,361.6008 | -154,361.6008 | -154,388.5923 | 246 |
| Published → IQ-TREE node-bc30b | Shirokane node-bc30b | 326.8 | -154,231.6316 | -154,232.4420 | -154,250.7536 | 298 |
| IQ-TREE node-bc30b → Aioi radius four | shared Mac | 1,953.2 | -154,230.6239 | -154,232.0527 | -154,251.1308 | 298 |
| IQ-TREE node-bc30b → Aioi adaptive | shared Mac | 411.9 | -154,066.1159 | -154,066.6812 | -154,090.4371 | 324 |
| IQ-TREE node-bc30b → Aioi adaptive, NNI prefit | shared Mac | 327.9 | -154,066.1581 | -154,066.7256 | -154,090.5749 | 328 |
| Aioi radius four → IQ-TREE | shared Mac | 10,585.6 | -154,195.9240 | -154,195.1223 | -154,217.1001 | 284 |
| Published → Aioi adaptive, NNI prefit | shared Mac | 340.2 | -154,104.2867 | -154,104.7329 | -154,130.4484 | 292 |

The IQ-TREE donor was the node-bc30b replicate. Both reciprocal Aioi arms used one starting tree and their ordinary coefficient initialization. The adaptive arm enabled batched SPR and stopped after two unrestricted rounds with less than one log unit of gain. The best of the three original IQ-TREE trees scored −154,096.3558 under these coefficients. The adaptive restart scoring -154,066.6812 exceeded that value by 29.67 units. The reciprocal IQ-TREE restart hit its external watchdog after 7,440.0 seconds, resumed from its checkpoint, then completed in another 3,145.6 seconds. The table includes both invocations. A restart also requires the donor search shown separately. [Original three IQ-TREE replicates and published-tree controls](kew502-distant-spr-20261203.md)

## Protein, 472 amino acids

| Start and search | Machine | Wall s | Native log L | Common coefficients, fitted branches | Refitted model and branches | RF to published tree |
|---|---|---:|---:|---:|---:|---:|
| Aioi radius four | Shirokane node-08c0c | 7,200.3 | -58,458.6269 | -58,458.6269 | -58,458.9029 | 352 |
| Aioi adaptive | shared Mac | 1,558.2 | -58,253.3587 | -58,250.1666 | -58,249.9850 | 400 |
| Aioi adaptive, sampled distant moves | shared Mac | 2,957.5 | -58,242.2099 | -58,241.9355 | -58,241.9521 | 422 |
| Aioi adaptive, sampled moves within selected cuts | shared Mac | 2,030.3 | -58,247.1665 | -58,246.0781 | -58,246.0508 | 406 |
| IQ-TREE node-b4530 | Shirokane node-b4530 | 1,040.7 | -58,294.6852 | -58,295.1479 | -58,294.7583 | 462 |
| IQ-TREE node-2fdb1 | Shirokane node-2fdb1 | 2,746.9 | -58,288.3705 | -58,289.1539 | -58,288.5422 | 460 |
| IQ-TREE node-08c0c | Shirokane node-08c0c | 1,592.4 | -58,288.3688 | -58,289.1539 | -58,288.5430 | 460 |

The protein radius-four run reached its 7,200-second ceiling. All three adaptive Aioi fits reached the two-small-unrestricted-SPR-rounds stopping rule. The existing adaptive search scored 38.99 units above the best of the three IQ-TREE topologies. Each program used the same published starting topology. The RF column measures unrooted distance from that start. The true gene topology is unknown.

## Comparison conditions

For each alphabet, the independent IQ-TREE 3.1.4 evaluations used the fitted radius-four Aioi coefficients for the common-model column. Each topology was evaluated with branch lengths initialized from the search output. Eleven additional fits initialized every unrooted edge at 0.1. The table reports the higher available common-model fit per tree. The next column starts a fresh fixed-topology IQ-TREE fit of GTR+FO+R4 or LG+R4. It re-estimates branch lengths and free model parameters from the program’s own initialization. On DNA it can settle below the fit initialized from supplied coefficients. Fixed-state checks reproduce native Aioi scores to the precision of IQ-TREE’s printed output. All completed profiles preserved the input bipartitions.

Fixed-topology profiles completed in 26/26 DNA, 25/25 protein and 12/12 flat branch starts. Whole-search times include eight requested workers. Shirokane provided eight physical cores per allocation. Local Mac timings include contention and the reciprocal restarts used different machines from the original Shirokane searches. Timing ratios between these placements have no same-hardware interpretation. The default radius is four.

The third protein IQ-TREE replicate ran for 1,592.36 seconds on node-08c0c. Its topology scored -58,289.1539 at common coefficients. The original rotated-order comparison finished all nine protein searches and both independent branch fits on every returned topology. All six default Aioi runs reached the two-hour limit. [All 18 original DNA and protein searches with their physical resource records](large-freerate-workers-20261202.md)
