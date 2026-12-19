# Rechecking SPR proposals across zero-length edges

## Eligibility and checks

Exactly zero branch length gives an identity transition. A connected
set of these edges must share one state at each site. If a detached
clade has a zero stem and is inserted into a different zero component
on another zero edge, its observations must be compatible with that
component. We intersect ambiguity masks along the zero paths. A
disjoint pair at any positive-weight pattern confirms an infinite
negative sequence log likelihood. This check is only applied to a
proposal which already received that score from the batch kernel.
Other nonfinite results still require a fresh evaluation.

A move within a zero component only reassociates products when the
suppressed parent edge and the split target are both exactly zero.
It can still change the reconciliation. We keep the reconciliation
recheck and reuse the source sequence likelihood only if the two
sequence scores differ by less than 5 × 10⁻⁹ and the resulting joint
score is at most 5 × 10⁻⁹ above the incumbent. A possible improvement
at the 10⁻⁸ acceptance threshold gets the ordinary recheck.

The mask panel is allocated on demand with a 64 MiB cap. Missing
lengths keep their usual positive default. The small-tree tests
compare all SPR proposals with fresh GTR+R4 and LG+R4 likelihoods,
including ambiguous states, a zero rate, missing lengths and short
positive edges. Each new scan uses the current tree and model.

## Shirokane, December 19, 2026

We used [23 inputs and 29 paired allocations](../../benchmarks/streamed_spr/zero_length_20261219.json)
with aioi 0.1.57-dev, GCC 13.2 Release, eight physical cores and a
separate directory for each run. The ten Triphyophyllum orthogroups
use their positive-branch start trees. The three 250-tip simulations
have reference trees. Both arms used DTLX with ML parameter and
branch fitting, all roots, automatic η, screened sequence seeding
and unrestricted adaptive SPR. DNA uses GTR+R4 and protein uses LG+R4.
The ceilings were 21,600 s for real alignments and 6,800 s for
simulated data, 100,000 rounds and 10¹² evaluations per arm.

A is `87c54b33`. B adds the zero-length checks in isolation.
The mainline integration includes the intervening SPR and NNI changes.
Both candidate builds passed 79/79 native tests. Each pair ran one
arm at a time on the same cores. A → B reports actual consumption.
The ratio divides A wall time by B wall time. Other cores estimates
concurrent use on the allocated cores. The last columns show counts of
confirmed impossible and neutral rechecks in B.

### x86-64

Build 136508049 used A `a09026a5101a5515` and B `025da4401188de80`.
Nodes had Intel Xeon 6966P-C or AMD EPYC 9654 CPUs. All nine pairs
stopped normally. OG0000035 had millions of exact zero-length cases,
giving 3.65× for DNA and 4.91× for protein. The other seven pairs
were within 5% of their controls.

| Job | Input | Host | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | Impossible | Neutral |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136508051.6 | OG0000035-aa | EPYC | BA | 8296.29 → 1689.29 | 25721.7 → 5320.3 | 1638.9 → 1644.5 | 2.43 → 2.53 | 4.911× | 2,641,230 | 885,979 |
| 136508050.5 | OG0000035-dna | Xeon | AB | 2332.20 → 639.27 | 6956.7 → 1632.7 | 765.1 → 768.6 | 2.01 → 2.80 | 3.648× | 3,583,361 | 1,210,358 |
| 136508052.2 | OG0000042-aa | Xeon | AB | 562.24 → 546.65 | 2064.8 → 1926.2 | 1291.9 → 1295.2 | 0.85 → 1.30 | 1.029× | 18,657 | 4,643 |
| 136508052.1 | OG0000042-dna | Xeon | AB | 788.39 → 784.62 | 2781.6 → 2768.4 | 894.7 → 903.8 | 0.75 → 0.70 | 1.005× | 7,453 | 1,104 |
| 136508053.12 | OG0000068-aa | EPYC | BA | 878.43 → 840.22 | 2445.0 → 2371.4 | 1665.4 → 1665.1 | 1.72 → 1.57 | 1.045× | 9,556 | 149 |
| 136508053.11 | OG0000068-dna | Xeon | BA | 218.73 → 216.53 | 519.9 → 520.1 | 771.0 → 776.6 | 2.24 → 1.90 | 1.010× | 700 | 30 |
| 136508057.3 | dtl-250-aa | EPYC | AB | 609.67 → 598.75 | 1256.4 → 1201.7 | 576.0 → 572.5 | 2.72 → 2.73 | 1.018× | 54 | 1 |
| 136508054.1 | dtl-250-dna | Xeon | AB | 140.32 → 140.16 | 294.2 → 294.6 | 388.8 → 373.8 | 2.20 → 2.16 | 1.001× | 0 | 0 |
| 136508055.2 | dtl-ils-250-dna | Xeon | BA | 166.15 → 165.97 | 357.2 → 358.3 | 371.8 → 363.4 | 2.12 → 1.91 | 1.001× | 0 | 0 |

### Arm

Build 136508801 used Neoverse-N1, A `fb39626a05779553` and B `60a2b1e841b40b08`.
Of 20 pairs, 16 reached normal stops, with 13 faster
and 3 slower. The completed median speed ratio was
1.031×. The slowest ratio was 0.977×. Large
differences in concurrent CPU usage can dominate small changes,
particularly on inputs with few exact zeros.

| Job | Input | Host | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | Impossible | Neutral |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136508802.5 | OG0000035-dna | N1 | BA | 9702.33 → 1965.70 | 10617.0 → 2886.5 | 771.2 → 781.6 | 1.63 → 1.78 | 4.936× | 3,600,708 | 1,219,348 |
| 136511577.3 | OG0000038-dna | N1 | AB | 4584.11 → 4563.77 | 10520.4 → 10516.4 | 1253.2 → 1270.6 | 1.55 → 1.68 | 1.004× | 3,036 | 3,847 |
| 136508805.2 | OG0000042-aa | N1 | BA | 4306.46 → 4060.18 | 8795.5 → 8613.2 | 1306.9 → 1310.9 | 3.35 → 3.54 | 1.061× | 18,594 | 4,667 |
| 136508805.1 | OG0000042-dna | N1 | BA | 2168.84 → 2099.24 | 8414.1 → 8426.3 | 903.9 → 914.4 | 1.05 → 1.03 | 1.033× | 7,453 | 1,104 |
| 136511582.17 | OG0000043-dna | N1 | BA | 2207.52 → 2214.37 | 4826.8 → 4727.4 | 1022.2 → 1021.9 | 1.50 → 1.21 | 0.997× | 1,733 | 1,101 |
| 136511582.20 | OG0000050-aa | N1 | BA | 4721.12 → 4663.29 | 15883.7 → 15793.0 | 3780.8 → 3780.8 | 0.62 → 0.48 | 1.012× | 669 | 0 |
| 136511582.19 | OG0000050-dna | N1 | BA | 4707.96 → 4723.12 | 4208.1 → 4219.9 | 1608.9 → 1627.1 | 5.65 → 5.65 | 0.997× | 414 | 0 |
| 136511581.15 | OG0000056-dna | N1 | AB | 1296.50 → 1189.99 | 2815.4 → 2733.3 | 1347.9 → 1364.6 | 1.58 → 1.46 | 1.089× | 18,770 | 2,548 |
| 136511579.10 | OG0000057-aa | N1 | AB | 2449.60 → 2094.56 | 6707.9 → 6355.2 | 2091.8 → 2091.6 | 1.60 → 1.52 | 1.170× | 103,433 | 583 |
| 136511579.9 | OG0000057-dna | N1 | AB | 843.84 → 745.88 | 1451.8 → 1372.0 | 752.4 → 754.8 | 1.88 → 2.23 | 1.131× | 55,306 | 828 |
| 136511580.14 | OG0000065-aa | N1 | BA | 2770.98 → 2837.25 | 8914.6 → 8970.6 | 1769.6 → 1769.6 | 1.21 → 1.18 | 0.977× | 5,305 | 74 |
| 136511580.13 | OG0000065-dna | N1 | BA | 963.52 → 931.83 | 2149.2 → 2142.1 | 786.3 → 789.3 | 1.40 → 1.12 | 1.034× | 6,639 | 224 |
| 136511579.8 | OG0000067-aa | N1 | AB | 4912.20 → 4875.40 | 8743.9 → 8715.0 | 1796.9 → 1796.9 | 3.52 → 3.48 | 1.008× | 458 | 18 |
| 136511579.7 | OG0000067-dna | N1 | AB | 4433.27 → 3045.55 | 10110.4 → 7183.9 | 835.6 → 844.1 | 2.40 → 2.10 | 1.456× | 778 | 2 |
| 136511580.12 | OG0000068-aa | N1 | BA | 2481.82 → 2410.68 | 8090.4 → 8063.1 | 1688.2 → 1688.2 | 2.38 → 1.74 | 1.030× | 9,556 | 149 |
| 136511579.11 | OG0000068-dna | N1 | AB | 915.10 → 913.52 | 1138.1 → 1135.7 | 771.7 → 781.3 | 4.13 → 4.14 | 1.002× | 700 | 30 |

## Pending pairs

| Job | Input | Status |
| --- | --- | --- |
| 136508803.6 | OG0000035-aa | A running |
| 136511577.4 | OG0000038-aa | A normal, B running |
| 136511582.18 | OG0000043-aa | B normal, A running |
| 136511581.16 | OG0000056-aa | A normal, B running |

## Output checks

All 25 completed pairs had identical trees including lengths,
fitted parameters and likelihood records (pair RF 0). Independent
full-site replays agreed within 4 × 10⁻⁹. No completed run failed
or timed out. For x86 OG0000042 DNA only, the last two of 161 search
records had evaluation numbers larger by four. Every other field
matched. Listed RF distances are unrooted split counts. Real data
have no known truth. RF to start measures displacement.

### x86-64 states

| Job | Input | Tips | Sites | η | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Stop |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 136508051.6 | OG0000035-aa | 600 | 584 | 1 | -11129.722218 | -3581.970099 | -14711.692317 | 972 | — | two-small-unrestricted-spr-rounds |
| 136508050.5 | OG0000035-dna | 600 | 1752 | 1 | -16806.078415 | -3584.908164 | -20390.986579 | 1050 | — | two-small-unrestricted-spr-rounds |
| 136508052.2 | OG0000042-aa | 502 | 501 | 0.343166 | -77983.326983 | -2275.119498 | -80258.446481 | 544 | — | two-small-unrestricted-spr-rounds |
| 136508052.1 | OG0000042-dna | 502 | 1503 | 0 | -151972.866439 | -2266.113735 | -154238.980173 | 634 | — | two-small-unrestricted-spr-rounds |
| 136508053.12 | OG0000068-aa | 400 | 463 | 0.104088 | -42542.577805 | -1504.690646 | -44047.268451 | 318 | — | two-small-unrestricted-spr-rounds |
| 136508053.11 | OG0000068-dna | 400 | 1389 | 0.128266 | -74073.234271 | -1496.912468 | -75570.146739 | 344 | — | two-small-unrestricted-spr-rounds |
| 136508057.3 | dtl-250-aa | 253 | 256 | 0.00661812 | -77108.433581 | -726.589844 | -77835.023425 | 88 | 24 | two-small-unrestricted-spr-rounds |
| 136508054.1 | dtl-250-dna | 253 | 768 | 0 | -117762.311919 | -720.501206 | -118482.813124 | 60 | 14 | two-small-unrestricted-spr-rounds |
| 136508055.2 | dtl-ils-250-dna | 247 | 768 | 0.0355885 | -79404.637237 | -663.527141 | -80068.164378 | 64 | 38 | two-small-unrestricted-spr-rounds |

### Arm states

| Job | Input | Tips | Sites | η | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth | Stop |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 136508802.5 | OG0000035-dna | 600 | 1752 | 1 | -16805.060719 | -3584.703478 | -20389.764198 | 1056 | — | two-small-unrestricted-spr-rounds |
| 136511577.3 | OG0000038-dna | 524 | 2241 | 1 | -156649.190543 | -2931.802711 | -159580.993253 | 940 | — | two-small-unrestricted-spr-rounds |
| 136508805.2 | OG0000042-aa | 502 | 501 | 0.327089 | -77983.326932 | -2275.375254 | -80258.702186 | 542 | — | two-small-unrestricted-spr-rounds |
| 136508805.1 | OG0000042-dna | 502 | 1503 | 0 | -151972.866387 | -2266.113735 | -154238.980122 | 634 | — | two-small-unrestricted-spr-rounds |
| 136511582.17 | OG0000043-dna | 493 | 1569 | 1 | -99255.162663 | -2911.317938 | -102166.480601 | 824 | — | two-small-unrestricted-spr-rounds |
| 136511582.20 | OG0000050-aa | 457 | 963 | 0.0201807 | -197085.517611 | -2002.261398 | -199087.779010 | 420 | — | two-small-unrestricted-spr-rounds |
| 136511582.19 | OG0000050-dna | 457 | 2889 | 0.16687 | -336883.767483 | -2001.907731 | -338885.675215 | 444 | — | two-small-unrestricted-spr-rounds |
| 136511581.15 | OG0000056-dna | 434 | 2502 | 0.385493 | -201781.268089 | -1940.813500 | -203722.081589 | 514 | — | two-small-unrestricted-spr-rounds |
| 136511579.10 | OG0000057-aa | 431 | 698 | 0.350026 | -48375.084720 | -1479.421860 | -49854.506579 | 188 | — | two-small-unrestricted-spr-rounds |
| 136511579.9 | OG0000057-dna | 431 | 2094 | 0.337751 | -96205.315852 | -1427.990482 | -97633.306333 | 274 | — | free-rate-small-continuous-gain |
| 136511580.14 | OG0000065-aa | 407 | 601 | 1 | -57690.673306 | -2273.429712 | -59964.103018 | 520 | — | two-small-unrestricted-spr-rounds |
| 136511580.13 | OG0000065-dna | 407 | 1803 | 1 | -80782.015020 | -2255.179061 | -83037.194081 | 598 | — | two-small-unrestricted-spr-rounds |
| 136511579.8 | OG0000067-aa | 401 | 500 | 1 | -190355.313362 | -2278.372471 | -192633.685833 | 338 | — | two-small-unrestricted-spr-rounds |
| 136511579.7 | OG0000067-dna | 401 | 1500 | 1 | -270566.056082 | -2281.923035 | -272847.979117 | 430 | — | two-small-unrestricted-spr-rounds |
| 136511580.12 | OG0000068-aa | 400 | 463 | 0.104088 | -42542.577805 | -1504.690646 | -44047.268451 | 316 | — | two-small-unrestricted-spr-rounds |
| 136511579.11 | OG0000068-dna | 400 | 1389 | 0.128266 | -74073.234271 | -1496.912468 | -75570.146739 | 344 | — | two-small-unrestricted-spr-rounds |
