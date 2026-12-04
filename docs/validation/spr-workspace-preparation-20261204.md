# Large SPR workspace preparation and memory use

The radius-four sequence scorer now prepares disjoint ranges of site patterns in parallel and reconstructs the unprojected sibling row from existing child rows. Workers join before candidate placement scoring. The same arithmetic and site accumulation order apply. The path uses the existing large FreeRate dispatch from 4,096 through 10,000 tips. Protein uses the compiled and runtime AVX path. [Execution receipts, input and executable identities, and all checks](spr-workspace-preparation-20261204.json.gz)

## Fixed work on simulation A

The data contain 10,000 gene copies from 1,000 species, 768 DNA or 256 amino-acid sites. Each pair ran in the registered order on the same eight physical Shirokane cores. Both whole-search arms use DTL, the same adaptive search and a 900-second safety ceiling. DNA finishes at 760,000 evaluations with 128,811 topology proposals. Protein finishes at 705,000 evaluations with 134,604 topology proposals. Wall times below include initialization and independent final verification. The midpoint time is the instrumented phase elapsed time.

| Model | Host | Process wall, s | SPR midpoint phase, s | Peak RSS, MiB | Verified same output |
| --- | --- | ---: | ---: | ---: | --- |
| GTR+R4 | node-c67be | 252.91 → 238.54 | 35.81 → 12.22 | 1,985.5 → 1,943.8 | Yes |
| GTR+R4 | node-d614e | 178.21 → 170.60 | 18.63 → 9.41 | 1,980.4 → 1,936.9 | Yes |
| GTR+R4 | node-e9e14 | 172.52 → 176.08 | 20.95 → 10.15 | 1,980.6 → 1,938.8 | Yes |
| LG+R4 | node-d614e | 283.85 → 256.79 | 70.68 → 41.13 | 3,256.3 → 3,160.4 | Yes |
| LG+R4 | node-f3eaa | 304.42 → 342.13 | 55.33 → 34.56 | 3,262.2 → 3,163.4 | Yes |
| LG+R4 | node-0e153 | 281.66 → 230.85 | 63.29 → 38.83 | 3,261.0 → 3,163.5 | Yes |

Each returned pair matches the tree, branch lengths, fitted coefficients, accepted trace, work counts and likelihood components. The short candidate replay scores 20,000 proposals per run and compares the ordered double-precision score tables by byte hash.

| Model | 20,000-candidate process wall reduction | Peak RSS reduction | Median paired wall reduction | Median paired CPU change |
| --- | ---: | ---: | ---: | ---: |
| GTR+R4 | 38.4–51.2% | 41.8 MiB | 4.3% | +0.7% |
| LG+R4 | 37.2–43.3% | 97.5 MiB | 9.5% | +4.7% |

The comparison also measures distance-table reuse, saving only the sibling rows for the active batch, recomputing those rows, raising placement workers from four to eight, and parallelizing only the preparation. The production change combines recomputation with parallel preparation. The unadopted variants and the order-reversed pairs remain in the receipt. The timing noise is visible in sequence fitting even when it uses identical inputs and identical trial counts. The first scheduler submission failed at the eight-worker fixture's former four-worker assertion. The subsequent build updated that fixture only for the experimental eight-worker binary and reran all variants.

At fixed topology and branches, the FreeRate pilot split the ordered site patterns at 40%, 50% or 60% and fitted up to 96 evaluations. The corrected split moved both band boundaries and reproduced all fitted values and scores in both alphabets on simulation A and Kew 4471. The extreme alternatives had mixed timings, so the current 50% split remains the dispatch. The initial diagnostic run moved one boundary and returned verification errors or incomplete scores. Its individual exits are preserved.

## Equal-ceiling searches and empirical Kew control

The equal-wall simulation uses independent eight-core allocations. The wall ceiling is 1,800 seconds of search, with final verification and output outside the ceiling. It includes two runs per build and model. Node and affinity details are in the receipt.

| Model / task | Arm | Host | Wall s | Evaluations | Proposals | Objective | RF | Stop |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| GTR+R4 / 1 | before | node-f3eaa | 1,804.94 | 5,481,796 | 1,676,909 | -2,738,993.620294 | 26 | max-wall-seconds |
| GTR+R4 / 2 | combined | node-f0a71 | 1,804.36 | 6,049,927 | 1,797,318 | -2,738,954.226329 | 24 | max-wall-seconds |
| GTR+R4 / 3 | before | node-257f5 | 1,804.42 | 6,109,762 | 1,857,153 | -2,738,954.226329 | 24 | max-wall-seconds |
| GTR+R4 / 4 | combined | node-700f1 | 1,805.00 | 6,129,353 | 1,876,744 | -2,738,954.226329 | 24 | max-wall-seconds |
| LG+R4 / 5 | before | node-f3eaa | 1,806.28 | 4,149,300 | 1,891,496 | -1,308,070.241201 | 32 | max-wall-seconds |
| LG+R4 / 6 | combined | node-af65d | 1,805.61 | 4,316,995 | 2,059,191 | -1,308,070.241201 | 32 | max-wall-seconds |
| LG+R4 / 7 | before | node-0205f | 1,805.61 | 4,227,934 | 1,970,130 | -1,308,070.241201 | 32 | max-wall-seconds |
| LG+R4 / 8 | combined | node-f0a71 | 1,805.72 | 4,229,725 | 1,971,921 | -1,308,070.241201 | 32 | max-wall-seconds |

Kew release 4 locus 4471 uses 10,000 distinct species and sequence-only ML. DNA has 1,416 sites and protein has 472. Both arms use a one-round ceiling, two million evaluations and a 900-second search ceiling within each matched eight-core allocation. RF on Kew is distance to the published starting tree.

| Model / task | Arm | Host | Wall s | Evaluations | Proposals | Objective | RF | Stop |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| GTR+R4 / 1 | before | node-abe13 | 350.19 | 1,318,709 | 259,094 | -1,523,428.971969 | 58 | max-rounds |
| GTR+R4 / 1 | combined | node-abe13 | 347.47 | 1,318,709 | 259,094 | -1,523,428.971969 | 58 | max-rounds |
| GTR+R4 / 2 | combined | node-ec424 | 369.11 | 1,318,709 | 259,094 | -1,523,428.971969 | 58 | max-rounds |
| GTR+R4 / 2 | before | node-ec424 | 353.79 | 1,318,709 | 259,094 | -1,523,428.971969 | 58 | max-rounds |
| LG+R4 / 3 | before | node-7d3d7 | 654.30 | 1,181,013 | 259,142 | -579,729.601227 | 206 | max-rounds |
| LG+R4 / 3 | combined | node-7d3d7 | 622.38 | 1,181,013 | 259,142 | -579,729.601227 | 206 | max-rounds |
| LG+R4 / 4 | combined | node-96dc3 | 595.32 | 1,181,013 | 259,142 | -579,729.601227 | 206 | max-rounds |
| LG+R4 / 4 | before | node-96dc3 | 623.02 | 1,181,013 | 259,142 | -579,729.601227 | 206 | max-rounds |

All 8 simulation runs reached the search-wall ceiling and returned independently verified endpoints. Across all native endpoints the independent IQ-TREE replay matched the fixed sequence likelihood within 4.2e-05 log units. The IQ-TREE check explicitly supplies the native stationary frequencies in both alphabets.

## Triphyophyllum OG0000042

The family has 502 copies across 24 species and 1,503 nucleotide or 501 amino-acid columns. The matched runs start from the same IQ-TREE tree within each alphabet and use eight distinct physical cores. Aioi compares DTL and DTLX, and GeneRax uses its native UndatedDTL SPR stopping rule. Each unrooted endpoint is independently fitted by IQ-TREE under the same FreeRate profile protocol and scored with the same fixed DTL rates at the best root. The common DTL score also describes the DTLX trees when they are evaluated under that common DTL model.

| Model | Tree inferred by | Host | Wall s | Common joint score | Stop |
| --- | --- | --- | ---: | ---: | --- |
| GTR+R4 | before DTLX | node-d614e | 1,158.69 | -154,695.7539 | two-small-unrestricted-spr-rounds |
| GTR+R4 | combined DTLX | node-d614e | 1,106.17 | -154,695.7539 | two-small-unrestricted-spr-rounds |
| LG+R4 | combined DTLX | node-e0a17 | 1,809.32 | -80,689.9377 | two-small-unrestricted-spr-rounds |
| LG+R4 | before DTLX | node-e0a17 | 1,694.65 | -80,689.9377 | two-small-unrestricted-spr-rounds |
| GTR+R4 | before DTL | node-e9e14 | 204.25 | -154,696.2740 | two-small-unrestricted-spr-rounds |
| GTR+R4 | generax DTL | node-e9e14 | 207.38 | -154,699.9223 | radii 1–5 |
| GTR+R4 | combined DTL | node-e9e14 | 200.82 | -154,696.2740 | two-small-unrestricted-spr-rounds |
| LG+R4 | combined DTL | node-e0a17 | 492.91 | -80,689.9373 | two-small-unrestricted-spr-rounds |
| LG+R4 | generax DTL | node-e0a17 | 1,325.02 | -80,717.6166 | radii 1–5 |
| LG+R4 | before DTL | node-e0a17 | 485.58 | -80,689.9373 | two-small-unrestricted-spr-rounds |

The first two GeneRax launches exited during MPI resource-manager setup. The repeated DTL allocations use the previously verified local MPI launcher and stay on the assigned eight physical cores. The first two Aioi pairs and both failed launches remain in the receipt.

## Eight-core orthogroup throughput

The same four registered empirical protein orthogroups have 502, 505, 508 and 1,149 copies. Each batch contains the DTL and DTLX fit of each family. The two allocations reverse the order of worker layouts. The fixed budget is 30,000 evaluations. Every returned workload uses 29,999 or 30,000 evaluations and stops at the evaluation ceiling. At a given family and model, all scores, fitted coefficients, trees and evaluation counts match across the layouts. The peak memory column sums sampled process RSS and can count shared pages in more than one process.

| Simultaneous fits × threads | Batch wall s across two allocations | Fixed-budget fits per hour | Peak combined RSS GiB |
| --- | ---: | ---: | ---: |
| 1 × 8 | 227.36–229.80 | 125.33–126.67 | 2.03–2.03 |
| 2 × 4 | 132.42–134.91 | 213.47–217.50 | 4.06–4.06 |
| 4 × 2 | 82.67–82.83 | 347.71–348.37 | 5.74–5.74 |
| 8 × 1 | 57.72–72.64 | 396.48–498.93 | 7.86–7.88 |

The first throughput trial exposed 1,028 stop symbols in the 1,149-copy alignment. The repeated study uses the same missing-amino-acid normalization as the earlier wide-family benchmark. Results of the first trial are preserved.

## Verification

The Release build passed all 111 reference-enabled tests. The targeted sequence-candidate and allocation-recovery tests both passed with ASan/UBSan and with GCC on Shirokane. The 560 standing fits all completed, with matching scientific records and 1,120 independent RF checks. The large FreeRate results and the standing JC panel are recorded in the same receipt. [Standing five-method comparison](../five_method_comparison.md)
