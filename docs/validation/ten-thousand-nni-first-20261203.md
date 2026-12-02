# Fitting compatible NNIs before screening distant SPR moves

With a capped 10,000-copy search, the experimental policy improved the native objective on all six tested alignments. For the simulated protein alignment held out from choosing the policy, it gained 231.70 joint log units, reduced unrooted RF from 186 to 150 and used 1,220 versus 2,127 shared-host seconds. On the real protein alignment the 19.12-unit native gain nearly vanished after independent branch fitting at shared LG+R4 coefficients. [Trees, native trajectories, input hashes and independent checks](ten-thousand-nni-first-20261203.json.gz)

The prototype verifies compatible NNIs together after a complete root scan when applicable. If the accepted batch contains at least the square root of the tip count, it refits immediately. Otherwise it screens eight stratified distant cuts, scores nominees on the complete data and refits after choosing a move. The rule was developed on B DNA, C DNA and Kew DNA. A protein and Kew protein were held out from threshold selection. The experiments used the explicitly selected adaptive radius-four to unrestricted search.

## Complete native processes under search ceilings

| Panel | Previous / candidate wall s | Previous / candidate evaluations | Native objective gain | Previous / candidate RF | Previous / candidate stop |
|---|---:|---:|---:|---:|---|
| Kew DNA | 1505.71 / 1213.49 | 1,837,333 / 2,000,000 | +27.8539 | 1020 / 1028 | wall / evaluations |
| C DNA | 893.81 / 548.09 | 1,250,000 / 1,250,000 | +591.8487 | 112 / 78 | evaluations / evaluations |
| B DNA | 930.58 / 590.49 | 1,250,000 / 1,250,000 | +433.8282 | 104 / 62 | evaluations / evaluations |
| Kew AA | 1822.54 / 1811.99 | 821,127 / 834,369 | +19.1163 | 812 / 812 | wall / wall |
| A AA | 2127.16 / 1220.48 | 1,277,655 / 1,300,000 | +231.6984 | 186 / 150 | wall / evaluations |
| A DNA | 697.45 / 588.67 | 1,250,000 / 1,250,000 | +416.5348 | 96 / 60 | evaluations / evaluations |

Simulations have 1,000 species and 10,000 gene copies with GTR+R4 or LG+R4 and DTL. Kew uses 10,000 real sequences and the sequence likelihood alone. RF measures distance to the generating tree in simulations and to the published starting tree for Kew. The true Kew gene tree is unknown. Unless stopped by elapsed time, both arms used the same evaluation ceiling. C DNA had 1,200- and 1,800-second wall ceilings and both reached the evaluation limit earlier. The Mac was shared, and all processes requested eight workers. These endpoints are limited searches.

## Independent IQ-TREE 3.1.4 checks

For each endpoint, the protocol evaluates the Aioi sequence state, evaluates its topology and branches at a common coefficient set, then optimizes branch lengths at that common set. The independent evaluations keep the input topology fixed. 21/21 registered profiles finished, including 7 native-state checks. The maximum fixed-state discrepancy was 0.000047 log units.

| Panel | Previous / candidate common sequence log likelihood | Gain after branch fitting |
|---|---:|---:|
| Kew DNA | -1522012.7503 / -1521927.7064 | +85.0439 |
| C DNA | -2885486.1810 / -2884896.6076 | +589.5734 |
| B DNA | -2791949.4306 / -2791536.7910 | +412.6396 |
| Kew AA | -579409.6512 / -579409.6502 | +0.0010 |
| A AA | -1285298.9076 / -1285090.7941 | +208.1135 |
| A DNA | -2716002.7687 / -2715604.6266 | +398.1421 |

The table includes pairs with the same alignment, coefficient fingerprint and donor tree. A joint likelihood can also improve through its reconciliation component. The follow-up suite registers both remaining simulated protein panels and four independent Kew 502-species searches from published and IQ-TREE starting trees. Its completed endpoints, where available, are recorded separately in the archive. [Previous distant-cut experiments](ten-thousand-distant-cuts-20261203.md)

## Two-core held-out searches

Each case ran the two programs in sequence on the same two physical Shirokane cores, with the same per-case limits. Sequence-only Kew runs used either the published tree or an IQ-TREE starting tree. For Kew, RF measures displacement from the published starting topology. In the simulated families RF measures the distance to the generating genealogy.

| Input / start | Original / NNI-first elapsed s | Change in native objective | Original / NNI-first RF | Stop |
|---|---:|---:|---:|---|
| Kew502 DNA / dna-donor.nwk | 277.93 / 227.50 | -0.0313 | 328 / 324 | two-small-unrestricted-spr-rounds |
| Kew502 AA / aa-donor.nwk | 386.46 / 400.40 | +0.0104 | 474 / 474 | two-small-unrestricted-spr-rounds |
| B AA / gene.nwk | 574.66 / 534.71 | +404.2608 | 230 / 0 | max-evaluations |
| C AA / gene.nwk | 643.81 / 595.49 | +404.9733 | 212 / 180 | max-evaluations |
| Kew502 DNA / gene.nwk | 234.85 / 291.41 | +1.7379 | 286 / 282 | two-small-unrestricted-spr-rounds |
| Kew502 AA / gene.nwk | — | — | — | 1/2 completed archives |

11/12 held-out process archives verified. The two added simulations extend the comparison to previously untested LG+R4/DTL alignments. The Kew cases illustrate the dependence on starting tree and locus. A positive change is an improvement in the native objective.

The remaining registered comparisons were closed at the December 3 weekly-usage stop (06:36:48 JST). Missing endpoints and interrupted processes carry no final likelihood or convergence claim.
