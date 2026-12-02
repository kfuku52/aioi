# Distant SPR moves on 502 Kew plant species

On locus 4471 (D2HGDH, 1,416 nt), one SPR move from Aioi's original GTR+R4 radius-four endpoint gained **138.65 log-likelihood units**. Continuing from that endpoint with Aioi's existing adaptive SPR search gained **282.34 units** in 13 rounds. Starting the same adaptive search directly from the published tree and default model initialization gave −154,091.1350. IQ-TREE independently scored the returned branches and model at −154,091.1350. These are sequence-only fits. [Designs, executable and input digests, diagnostic source, fitted Newicks, commands and independent scores](kew502-distant-spr-20261203.json.gz)

## Diagnosis at fixed model coefficients

We scored every native NNI and every unique native rooted SPR proposal from four starting trees, holding the original Aioi GTR+R4 coefficients fixed. For NNI we ranked central-edge lengths on a grid, then optimized up to five neighboring lengths in one sweep. We fitted all 1,000 NNIs on the Aioi tree and the top 96 on each other tree. For SPR we ranked by midpoint regrafting likelihood, fitted up to six nearby lengths on the top 192 or 96 moves, and rescored every contender on its materialized tree. The distance is measured from the former parent of the detached clade to the target edge's child in the starting tree.

| Starting tree | Best fitted NNI gain | Unique SPR candidates | Full-tree spot checks | Best fitted SPR gain |
| --- | ---: | ---: | ---: | ---: |
| Aioi endpoint | +0.0170 | 979,750 | 475 | +138.6457 |
| IQ-TREE node-b4530 | +0.2318 | 979,102 | 475 | +31.4161 |
| IQ-TREE node-bc30b | +0.2330 | 979,062 | 475 | +108.1933 |
| Published tree | +98.0820 | 981,584 | 476 | +177.0015 |

The largest discrepancy between batched midpoint scores and the 1,901 independently materialized spot checks was 6.12 × 10⁻¹⁰. On the Aioi tree, the only fitted NNI gain above 10⁻⁶ ranked 66th with the original lengths and 49th on the central-edge grid. The best SPR moved a tip across distance 14. Regrafting alone gained 103.9607 units, and fitting nearby lengths raised the gain to 138.6457. IQ-TREE reproduced the fitted score at −154,222.9551 with the branches and coefficients fixed.

## Full native searches and independent topology comparison

Both arms used eight local threads, adaptive radius-four staging followed by unrestricted SPR, a one-log-unit stopping threshold for broad passes, batched SPR, and a single input tree. The sampled arm additionally screened distant moves on sampled sites and verified shortlisted candidates on the full alignment. The endpoint restart also reused the original fitted coefficients. The published-tree runs estimated the model from its ordinary initialization. Each of the four processes reached a native stopping criterion within its one-hour ceiling. Times below are from a shared Apple Silicon host. The earlier IQ-TREE runs used separate eight-core Shirokane allocations.

| Initial state | Distant candidate screen | Rounds | Evaluations | Wall s | Native log L | IQ-TREE branch fit, common coefficients |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Published tree | Existing adaptive search | 22 | 4,537,166 | 276.4 | −154,091.1350 | −154,091.4776 |
| Published tree | Additional sampled-site screen | 34 | 11,766,539 | 358.5 | −154,093.3227 | −154,093.6170 |
| Earlier radius-four endpoint | Existing adaptive search | 13 | 4,311,378 | 217.3 | −154,079.2642 | −154,079.7409 |
| Earlier radius-four endpoint | Additional sampled-site screen | 12 | 8,229,051 | 220.5 | −154,079.2584 | −154,079.7399 |

Across the three completed IQ-TREE searches, the best common-coefficient branch fit was −154,096.3558 (node-e1ac5). The other two scored −154,122.3746 and −154,232.4420. The existing adaptive search from the published tree exceeded the best IQ-TREE tree by 4.8782 units under the same coefficients. The restart exceeded it by 16.6149 units and required an earlier radius-four search that took over 3,400 seconds. All 18 independent IQ-TREE evaluations for the four native searches and one-move check completed. The observed improvements apply to this locus and these starts. Establishing practical speed on Shirokane requires paired native runs on the same allocation. [Earlier same-node IQ-TREE comparison and model-transfer controls](kew502-likelihood-20261203.md)

## Cost of shortlisting distant moves

Thirty-two sampling runs crossed four input trees, four site counts and two random seeds. On the radius-four endpoint, 128 or 256 sampled sites recovered the +138.65 move with either seed. At 64 sites the two seeds gained 124.93 and 0.11. At 32 sites they gained 138.65 and 0.00. The shorter screens sometimes discarded moves with large full-alignment gains.

In a separate 35-case experiment, scanning all reachable targets for 32 stratified cut branches on the same tree examined 31,676 proposals in 0.129 seconds of kernel time. Screening all cuts with the same 128 sites examined 979,750 proposals in 3.040 seconds. Both recovered the same full-alignment gain. The other cases comprise 18 further 502-tip controls and 16 sequence-only operator trials on 10,000 tips. The archive includes every row. Selection by branch length and clade size changes the proposal set, and joint DTL can change its ranking. Full native searches and replication on other loci are required before changing the default settings.

## Independent checks of the locally optimized moves

Forty fixed-topology evaluations tested the best NNI and SPR from each of the four starts. With both branches and coefficients frozen, Aioi and IQ-TREE agreed to 0.000049 log units in all eight pairs. On the earlier Aioi endpoint, fitting all lengths in IQ-TREE with the same coefficients gave −154,361.4716 after the NNI and −154,222.2383 after the SPR. The SPR retained a 139.2333-unit advantage after this independent whole-tree branch fit. The archive also records IQ-TREE's ordinary joint refits of the substitution model and branch lengths from both the native lengths and uniform 0.1 lengths. Those independent optimizer starts sometimes returned a lower likelihood than a supplied fitted state.

Restricting the distant screen to selected cut branches gave −154,087.8970 in 603.30 shared-host seconds from the published tree. IQ-TREE reproduced that score to four decimals and independently fitted the topology to −154,088.2050 at the common coefficients. The existing adaptive search scored −154,091.4776 in that comparison and took 276.36 seconds. The restricted screen gained 3.2726 common log units at 2.18 times the elapsed time on this start. From the radius-four endpoint, the restricted screen took 235.65 seconds and reached −154,079.7399 at common coefficients, close to the existing adaptive search's −154,079.7409. All eight registered cross-checks of the restricted screen completed. [Full move and independent optimizer records](kew502-distant-spr-20261203.json.gz)
