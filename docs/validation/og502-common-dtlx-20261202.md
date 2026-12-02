# Common DTLX scores for 502-copy DNA and protein endpoints

The DNA tree from strict DTL search scored about 0.05 joint log units above the DTLX endpoint under each common parameter setting. On protein, the ordering depended on the rates. The DTLX endpoint scored 1.46 log units above the strict DTL tree under its own fitted DTLX parameters. The strict DTL tree scored 0.65–4.29 units higher under the three fixed-rate settings. Both Aioi endpoints scored above GeneRax's tree in each comparison. [Per-tree scores, fitted rates, input hashes and C++ evaluator](og502-common-dtlx-20261202.json.gz)

## Gains relative to the supplied IQ-TREE tree

All methods used the same Triphyophyllum OG0000042 input and starting gene tree within each alphabet. Each value is a difference in natural-log units relative to that alphabet's IQ-TREE 3.1.4 starting tree, scored with the same model. The sequence column uses the better of two independent IQ-TREE 2.4.0 fixed-topology optimizations. The first three joint columns add the best root likelihood with duplication 0.1, transfer 0.1 and loss 0.2. In the last column, all methods use the D, T, L and η fitted at the Aioi DTLX endpoint. That column measures sensitivity to one fitted model. [Sequence fitting and stopping protocols](free-rate-empirical-search-20261202.md)

| Alphabet and inference endpoint | Sequence | Joint, η = 0 | Joint, η = 0.15 | Joint, η = 0.30 | Joint, DTLX-fitted rates and η |
| --- | ---: | ---: | ---: | ---: | ---: |
| DNA, Aioi practical DTL | −3.7599 | +30.3317 | +28.1485 | +27.0058 | +31.7035 |
| DNA, Aioi strict DTL | −3.6473 | +30.4443 | +28.2611 | +27.1184 | +31.8161 |
| DNA, Aioi DTLX | −3.6992 | +30.3924 | +28.2095 | +27.0686 | +31.7642 |
| DNA, GeneRax DTL | −10.1510 | +21.1706 | +17.7741 | +16.4633 | +17.1174 |
| Protein, Aioi practical DTL | +36.1888 | +94.2518 | +92.1931 | +92.2971 | +94.6026 |
| Protein, Aioi strict DTL | +36.1893 | +94.2523 | +92.1936 | +92.2976 | +94.6031 |
| Protein, Aioi DTLX | +39.4996 | +89.9661 | +90.1734 | +91.6493 | +96.0590 |
| Protein, GeneRax DTL | +9.0258 | +66.9402 | +60.9866 | +58.4212 | +55.8836 |

The DNA DTLX fit estimated D = 19.4052, T = 0.58994, L = 20 and η = 0.010492. The protein fit estimated D = 19.4441, T = 0.59339, L = 20 and η = 0.325848. Loss reached its fitted upper bound on both. The DTLX endpoints came from full adaptive searches with the explicit one-unit practical stop. The DNA endpoint used 7,592,410 evaluations over 38 rounds and the protein endpoint used 6,910,478 evaluations over 32 rounds. These comparisons measure model fit on a family whose biological gene tree is unknown.

Each of the ten topologies was scored under four parameter sets. All 40 scans covered all 1,001 unrooted edges. Every rooted score was checked using the uncached dense solver with explicit transfer recipients. The largest absolute difference was 1.82 × 10⁻¹² across 40,040 edge comparisons. The supplied and winning roots received 80 further checks. At η = 0 the maxima reproduced the independent fixed-DTL benchmark. At the two DTLX-fitted parameter sets the supplied rooted endpoints reproduced their own native reconciliation scores.
