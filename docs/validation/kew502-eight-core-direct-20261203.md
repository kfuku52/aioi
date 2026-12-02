# Aioi and IQ-TREE on matched eight-core Kew 502-tip searches

Both programs received the same Kew 502-tip locus alignment and the same initial tree and branch lengths in each case. The search used GTR+R4 or LG+R4 without reconciliation. Each program received eight physical cores and a 7,200-second wall ceiling. Aioi used its adaptive radius-four policy. IQ-TREE 3.1.4 used its usual ML search with seed 7 and kept identical sequences. The two programs ran in sequence in each allocation. [Per-process records, search options, source hashes and separate branch re-evaluations](kew502-eight-core-direct-20261203.json.gz)

| Case and starting tree | Program | Wall seconds | Native sequence log likelihood | Common branch refit | Endpoint |
|---|---|---:|---:|---:|---|
| 1 DNA / gene.nwk | aioi | 141.44 | -154091.1194 | -154091.4776 | native stop |
| 1 DNA / gene.nwk | iqtree | — | — | — | no completed archive |
| 2 AA / gene.nwk | iqtree | — | — | — | no completed archive |
| 2 AA / gene.nwk | aioi | — | — | — | no completed archive |
| 3 AA / aa-donor.nwk | aioi | — | — | — | no completed archive |
| 3 AA / aa-donor.nwk | iqtree | — | — | — | no completed archive |
| 4 DNA / dna-donor.nwk | iqtree | — | — | — | no completed archive |
| 4 DNA / dna-donor.nwk | aioi | — | — | — | no completed archive |

1/8 planned programs have a verified native stopping result at this snapshot. The independent IQ-TREE checks completed 3/20 registered fits. The first launch failed its IQ-TREE version check before any included measurement.

The remaining registered comparisons were closed at the December 3 weekly-usage stop (06:36:48 JST). Missing endpoints and interrupted processes carry no final likelihood or convergence claim.
