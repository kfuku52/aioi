# Why the two DNA searches reached different likelihoods on Kew locus 4471

On 502 plant species from the Kew release 4 D2HGDH alignment (1,416 nt), three IQ-TREE 3.1.4 searches from the published start found trees scoring 129.16, 239.23 and 265.24 log units above the original radius-four Aioi tree under Aioi's own GTR+R4 coefficients and independent branch-length fits. Six Aioi runs returned exactly the same tree and branch lengths. This experiment measures the likelihood attained on this alignment. The generating gene tree is unknown. [Inputs, complete commands, digests and independent scores](kew502-likelihood-20261203.json.gz)

## Same-allocation searches

One IQ-TREE and two Aioi searches ran sequentially in each of three rotated eight-physical-core allocations. All nine native searches reached their stopping criteria. All 18 independent fixed-topology IQ-TREE refits completed. The common profile uses the better of two joint model and branch refits, one from the returned lengths and one from uniform 0.1. The two Aioi executables differed in sequence implementation. Both used radius-four SPR and a second starting tree. The table preserves the order within each allocation.

| Host | Order | Program | Native wall s | Native log L | Common profile |
| --- | ---: | --- | ---: | ---: | ---: |
| node-e1ac5 | 1 | Aioi baseline | 3,494.47 | −154,361.6008 | −154,388.6680 |
| node-e1ac5 | 2 | Aioi sequence prototype | 3,487.74 | −154,361.6008 | −154,388.4599 |
| node-e1ac5 | 3 | IQ-TREE | 451.51 | −154,095.1793 | −154,115.8814 |
| node-b4530 | 1 | Aioi sequence prototype | 3,461.06 | −154,361.6008 | −154,388.7610 |
| node-b4530 | 2 | IQ-TREE | 342.46 | −154,122.9856 | −154,145.8523 |
| node-b4530 | 3 | Aioi baseline | 3,446.75 | −154,361.6008 | −154,388.4675 |
| node-bc30b | 1 | IQ-TREE | 326.84 | −154,231.6316 | −154,250.7582 |
| node-bc30b | 2 | Aioi baseline | 3,465.68 | −154,361.6008 | −154,388.4599 |
| node-bc30b | 3 | Aioi sequence prototype | 3,447.37 | −154,361.6008 | −154,388.7508 |

The median paired wall-time ratio for the Aioi baseline relative to IQ-TREE was 10.07. All processes requested eight threads. The Aioi baseline consumed roughly 1.03 CPU seconds per elapsed second across the command, while IQ-TREE consumed about 7.95. IQ-TREE used GTR+FO+R4 and seed 7 and stopped after 519, 370 and 355 iterations on node-e1ac5, node-b4530 and node-bc30b. Its three trees differ by 68–88 unrooted RF splits. RF from the Aioi tree was 152, 172 and 120, respectively. Some common model refits stopped below the native likelihood, which motivated the controlled transfer below. The separate protein runs have their own stopping and resource limits. [All registered alphabets and completion states](large-freerate-workers-20261202.md)

## Fixed-state attribution

Each column below is the better of two independent IQ-TREE branch-length optimizations using the indicated **fixed** coefficient set. The same engine, alignment, substitution parameters and site-rate clock apply to both topologies in each row.

| IQ-TREE search | Fixed model coefficients | Aioi topology | IQ-TREE topology | IQ-TREE topology gain |
| --- | --- | ---: | ---: | ---: |
| node-bc30b | Aioi final | −154,361.6008 | −154,232.4420 | 129.1588 |
| node-bc30b | IQ-TREE checkpoint | −154,366.3175 | −154,232.1355 | 134.1820 |
| node-b4530 | Aioi final | −154,361.6008 | −154,122.3746 | 239.2262 |
| node-b4530 | IQ-TREE checkpoint | −154,365.5162 | −154,124.0703 | 241.4459 |
| node-e1ac5 | Aioi final | −154,361.6008 | −154,096.3558 | 265.2450 |
| node-e1ac5 | IQ-TREE checkpoint | −154,365.9339 | −154,095.2023 | 270.7316 |

Holding the returned branch lengths fixed as well, Aioi and IQ-TREE independently evaluated all 12 topology/model combinations within 0.000049 log units. IQ-TREE prints four decimal places for these scores. Its stored checkpoint coefficients were rounded and could differ from its native best final fit. For transfer into Aioi, we normalized frequencies and weights, rescaled rates to weighted mean one and divided a positive edge in half to give the IQ-TREE tree a binary root. Every unrooted split and its length were preserved. All 48 controlled evaluations succeeded. Another 24 evaluations used the rounded terminal coefficients printed in each native IQ-TREE report rather than its search checkpoint. On each of the three returned IQ-TREE trees, the terminal coefficients and native branches reproduced the printed native likelihood to four decimal places in IQ-TREE. Aioi and IQ-TREE agreed within 0.000051 on all six terminal fixed-state combinations. The initial transfer attempt had three rejected inputs among 16 commands. The records include each error and both corrected series.

Aioi used 6,120,771 evaluations and 67 rounds on its primary search. The distinct alternate start used another 5,436,021 evaluations, or 47.0% of the 11,576,792 total, without improving the returned objective. The remaining 20,000 evaluations generated and screened that start. These numbers motivate separate trials of the starting-tree filter and the topology moves. They do not establish which individual move or stopping rule caused the final gap.
