# Why the two DNA searches reached different likelihoods on Kew locus 4471

On 502 plant species from the Kew release 4 D2HGDH alignment (1,416 nt), two IQ-TREE 3.1.4 searches from the published starting topology found trees scoring 129.16 and 239.23 log units above Aioi's tree, even with Aioi's own GTR+R4 coefficients held fixed and all branch lengths reoptimized. Three Aioi runs returned the same topology. This experiment measures the likelihood attained on this alignment. The generating gene tree is unknown. [Inputs, complete commands, digests and independent scores](kew502-likelihood-20261203.json.gz)

## Same-allocation searches

Each pair ran sequentially on the same eight physical cores, with a reversed program order in the second pair. Both IQ-TREE runs requested seed 7 and GTR+FO+R4. Both Aioi variants used the same GTR+R4 search settings, including the original default radius-four SPR and the additional sequence-based start. The Aioi variants differed in their sequence implementation. Native scores include estimated branch lengths and substitution parameters. The common profile independently fitted branch lengths and sequence parameters on each fixed output topology twice, starting with returned branch lengths and again with all branches at 0.1. The table gives the better of the two common fits.

| Node and order | Program | Wall s | Native log likelihood | Common profile |
| --- | --- | ---: | ---: | ---: |
| node-b4530, first | Aioi sequence prototype | 3,461.1 | −154,361.6008 | −154,388.7610 |
| node-b4530, second | IQ-TREE | 342.5 | −154,122.9856 | −154,145.8523 |
| node-bc30b, first | IQ-TREE | 326.8 | −154,231.6316 | −154,250.7582 |
| node-bc30b, second | Aioi baseline | 3,465.7 | −154,361.6008 | −154,388.4599 |

The IQ-TREE trees differ by 86 unrooted RF splits. Their RF distances to the Aioi tree are 172 on node-b4530 and 120 on node-bc30b. A third Aioi baseline run on node-e1ac5 took 3,494.5 seconds and reached the same native score and topology. The two common fits sometimes stopped below the native score. The separate controlled comparisons below reuse the known fitted coefficients and isolate the topology effect. At this snapshot six of 18 registered searches had closed, independently verified inventories. The sixth was the IQ-TREE LG+R4 run, with a native score of −58,288.3705 in 2,746.9 seconds. The other 12 commands had no verified endpoint in this snapshot.

## Fixed-state attribution

Each column below is the better of two independent IQ-TREE branch-length optimizations using the indicated **fixed** coefficient set. The same engine, alignment, substitution parameters and site-rate clock apply to both topologies in each row.

| IQ-TREE search | Fixed model coefficients | Aioi topology | IQ-TREE topology | IQ-TREE topology gain |
| --- | --- | ---: | ---: | ---: |
| node-bc30b | Aioi final | −154,361.6008 | −154,232.4420 | 129.1588 |
| node-bc30b | IQ-TREE checkpoint | −154,366.3175 | −154,232.1355 | 134.1820 |
| node-b4530 | Aioi final | −154,361.6008 | −154,122.3746 | 239.2262 |
| node-b4530 | IQ-TREE checkpoint | −154,365.5162 | −154,124.0703 | 241.4459 |

Holding the returned branch lengths fixed as well, Aioi and IQ-TREE independently evaluated all eight topology/model combinations within 0.000049 log units. IQ-TREE prints four decimal places for these scores. Its stored checkpoint coefficients were rounded and could differ from its native best final fit. For transfer into Aioi, we normalized frequencies and weights, rescaled rates to weighted mean one and divided a positive edge in half to give the IQ-TREE tree a binary root. Every unrooted split and its length were preserved. All 32 controlled evaluations succeeded. The initial transfer attempt had three rejected inputs among 16 commands. The records include each error and both corrected series.

Aioi used 6,120,771 evaluations and 67 rounds on its primary search. The distinct alternate start used another 5,436,021 evaluations, or 47.0% of the 11,576,792 total, without improving the returned objective. The remaining 20,000 evaluations generated and screened that start. These numbers motivate separate trials of the starting-tree filter and the topology moves. They do not establish which individual move or stopping rule caused the final gap.
