# Starting Aioi with an IQ-TREE model and topology

On Kew D2HGDH DNA (502 species, 1,416 nucleotides), eight physical cores took 141.23 seconds to reach the native stopping rule from an IQ-TREE tree with ordinary model initialization. Supplying the fitted IQ-TREE frequencies, exchanges and four FreeRate categories reduced this to 115.03 seconds on the same cores. Both resulting topologies scored −154,066.6812 when IQ-TREE refitted their branches at the shared coefficients. [Execution records, donor model coefficients and independent scores](kew502-iq-model-starts-20261203.json.gz)

Each of the three original IQ-TREE donor searches was used. Aioi ran a single start with adaptive SPR, a one-log-unit broad-pass stopping threshold and batched moves. Both arms re-estimated model parameters and branch lengths. Each pair used the same donor branches, starting topology, physical cores, search ceilings and executable. Aioi received the normalized checkpoint parameters only in the warm-start arm. The order alternated across the one-core donors. The eight-core donor was selected by archival order.

| IQ-TREE donor | Cores and host | Wall seconds, ordinary / warm | Evaluations, ordinary / warm | Rounds | Native log L, ordinary / warm | Common-profile log L, ordinary / warm | Unrooted RF between fits |
|---|---|---:|---:|---:|---:|---:|---:|
| node-bc30b | 8 on node-2fdb1 | 141.23 / 115.03 | 5,667,947 / 5,347,028 | 22 / 17 | -154,066.1158 / -154,066.0971 | -154,066.6812 / -154,066.6812 | 4 |
| node-bc30b | 1 on node-b4530 | 498.53 / 458.04 | 5,667,947 / 5,347,028 | 22 / 17 | -154,066.1158 / -154,066.0971 | -154,066.6812 / -154,066.6812 | 4 |
| node-b4530 | 1 on node-b4530 | 309.01 / 274.81 | 3,442,391 / 3,223,355 | 13 / 10 | -154,069.4058 / -154,069.3861 | -154,069.8216 / -154,069.8218 | 6 |
| node-e1ac5 | 1 on node-b4530 | 311.24 / 332.79 | 3,448,774 / 4,272,805 | 13 / 10 | -154,063.3980 / -154,063.3750 | -154,064.0982 / -154,064.0985 | 2 |

The same node-bc30b donor had identical fitted parameters, branch lengths, accepted trace, work and likelihood at one and eight cores for each initialization. Across the two dedicated allocations (node-b4530 and node-2fdb1), the observed wall ratios were 3.53× with ordinary initialization and 3.98× with supplied parameters. The comparisons include topology search and verification.

Seven searches stopped after two small unrestricted SPR rounds. The warm node-e1ac5 run stopped on the small continuous-gain criterion. The warm start reduced wall time for two of the three one-core donors and increased it on node-e1ac5. Independent IQ-TREE 3.1.4 checked eight exact fitted states and eight fixed-topology branch fits under one common GTR+R4 model. Every profile preserved the topology. The original IQ-TREE donor-search time is additional. The first eight-core allocation ended before starting a search because the harness expected an exact logical-CPU count. Its replacement selected one allowed logical CPU per physical core and recorded the assigned affinity. [Original IQ-TREE searches and reciprocal-start comparison](kew502-reciprocal-search-20261203.md)
