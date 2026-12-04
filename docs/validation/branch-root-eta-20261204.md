# Branch rescoring, whole-tree root scans and DTLX eta fitting

GTR+R4 and LG+R4 partition eligible dirty sequence rows after a branch-length edit across reused workers. Each worker traverses the same branch-to-root path, reads its own site range, and writes that range into the shared workspace. A repeat whose representative belongs to another range is recalculated using the same operands. The caller keeps the original weighted site reduction. Existing native support, pattern count, path length and memory eligibility bound this work.

Large GTR+R4 and other eligible four-state FreeRate undated DTL searches can compute each directed edge's inside likelihood once per full root scan. The scorer keeps the existing root candidate order and sends roots close to the incumbent through ordinary scoring. Each vector is released after its last use. A full scan must fit the remaining evaluation count. The search discards an incomplete table at a deadline. Explicit analysis memory limits select the per-root evaluator.

The fixed-work comparisons use three crossover allocations per model with eight distinct physical Shirokane cores. Each pair uses identical inputs, settings and physical core affinity, and the arm order alternates. The 10,000-copy simulation has 1,000 species and 768 DNA or 256 amino-acid sites. Kew locus 4471 has 10,000 species and 1,416 nucleotide or 472 amino-acid sites. [Execution commands, source patches, archive digests, individual timings and scientific records](branch-root-eta-20261204.json.gz)

## Native branch-score comparisons

Both alphabets returned identical branch lengths, fitted models, likelihood components, work counts and accepted-search trace in all six fixed-work simulation pairs. The median paired process wall reduction was 18.5% on DNA and 13.2% on protein, and the branch-verification phase fell by 53.1% and 65.6%. Median CPU time rose 1.6% and 4.4%. Two of three protein searches were faster, and the remaining protein run used 288.88 versus 234.65 seconds. Peak RSS changed by less than 2 MiB at the paired medians.

At Kew, both builds finished the first full topology round with matching results in all six pairs. The median branch-verification wall reduction was 12.3% for DNA and 12.8% for protein. The process took 5.4% less elapsed time for DNA and 2.3% more for protein at the paired medians. The protein process was faster in one pair and slower in two. The shorter Kew scaling comparison ends at 165,000 trials before the full-round endpoint.

| Model | Threads | Pairs | Process wall reduction | Branch verification reduction | CPU change |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 1 | 3 | -0.4% | -1.0% | +0.3% |
| GTR+R4 | 4 | 3 | 12.7% | 18.1% | +3.5% |
| GTR+R4 | 8 | 3 | 12.4% | 18.1% | +4.0% |
| LG+R4 | 1 | 3 | -0.2% | 0.0% | +0.1% |
| LG+R4 | 4 | 3 | 14.2% | 22.0% | +2.7% |
| LG+R4 | 8 | 3 | 15.8% | 23.8% | +3.5% |

The ordered, binary per-coordinate traces were identical across one, four and eight requested threads on 8,522 DNA and 8,014 protein branch updates. The binary trace records the branch ID, trial length, verified sequence likelihood and joint objective. The equal-output checks include those accepted or rejected by the ordinary verifier.

| Model | Host | Evaluations | Process wall, s | Phase wall, s | Peak RSS, MiB | Same endpoint and trace |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| GTR+R4 | node-700f1 | 760,000 / 760,000 | 166.49 → 154.59 | 34.38 → 16.12 | 1942.6 → 1938.0 | Yes |
| GTR+R4 | node-f21d6 | 760,000 / 760,000 | 173.42 → 129.29 | 34.67 → 16.57 | 1939.5 → 1937.9 | Yes |
| GTR+R4 | node-a17f2 | 760,000 / 760,000 | 143.56 → 117.03 | 33.84 → 13.25 | 1939.4 → 1939.1 | Yes |
| LG+R4 | node-324bc | 705,000 / 705,000 | 255.55 → 221.92 | 46.04 → 15.83 | 3158.5 → 3157.9 | Yes |
| LG+R4 | node-96dc3 | 705,000 / 705,000 | 269.27 → 207.31 | 46.49 → 15.88 | 3158.5 → 3157.6 | Yes |
| LG+R4 | node-7d3d7 | 705,000 / 705,000 | 234.65 → 288.88 | 46.25 → 17.95 | 3159.6 → 3160.4 | Yes |

| Model | Host | Evaluations | Process wall, s | Phase wall, s | Peak RSS, MiB | Same endpoint and trace |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| GTR+R4 | node-324bc | 1,318,709 / 1,318,709 | 362.89 → 328.34 | 197.95 → 173.66 | 2857.8 → 2855.0 | Yes |
| GTR+R4 | node-732cd | 1,318,709 / 1,318,709 | 371.19 → 358.87 | 196.57 → 178.86 | 2857.1 → 2856.1 | Yes |
| GTR+R4 | node-257f5 | 1,318,709 / 1,318,709 | 345.31 → 326.55 | 200.39 → 174.63 | 2856.8 → 2854.9 | Yes |
| LG+R4 | node-2f398 | 1,181,013 / 1,181,013 | 643.20 → 657.79 | 278.19 → 242.65 | 4329.1 → 4329.4 | Yes |
| LG+R4 | node-0205f | 1,181,013 / 1,181,013 | 639.90 → 616.27 | 268.06 → 228.56 | 4327.8 → 4328.3 | Yes |
| LG+R4 | node-f0a71 | 1,181,013 / 1,181,013 | 647.68 → 687.97 | 263.30 → 257.80 | 4327.3 → 4327.1 | Yes |

## Directed root likelihoods

On the 10,000-copy input, the directional root table and the ordinary root cursor produced exactly the same 19,997 scores and winning root at each of four fixed transfer propensities. The memory-releasing implementation took 2.41–3.07 seconds for these root tables compared with 4.24–5.32 seconds for a conventional root scan on the same Mac. At transfer propensity 0.001, whole-process peak RSS was 315.1 MiB in the memory-releasing build and 707.6 MiB in the first prototype that retained all directions. The direct expiry check refused an incomplete table.

The Shirokane fixed-work DNA runs of the memory-releasing variant shortened whole-process wall by 13.4% and root scoring by 41.4% at the paired medians. Protein's root phase fell 40.2%, with a 4.1% increase in median process wall in those pairs. The production search enables this scorer for eligible DNA workloads. The receipt also preserves the first root prototype and the broader experimental integration.

| Model | Host | Evaluations | Process wall, s | Phase wall, s | Peak RSS, MiB | Same endpoint and trace |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| GTR+R4 | node-08c0c | 1,050,000 / 1,050,000 | 280.20 → 240.45 | 96.79 → 61.99 | 1976.7 → 1976.2 | Yes |
| GTR+R4 | node-ec424 | 1,050,000 / 1,050,000 | 232.54 → 201.38 | 77.97 → 45.68 | 1974.2 → 1974.9 | Yes |
| GTR+R4 | node-d614e | 1,050,000 / 1,050,000 | 270.53 → 246.65 | 79.31 → 45.80 | 1974.6 → 1975.1 | Yes |
| LG+R4 | node-f0a71 | 1,040,000 / 1,040,000 | 310.39 → 323.09 | 10.63 → 5.95 | 3181.0 → 3183.5 | Yes |
| LG+R4 | node-0df84 | 1,040,000 / 1,040,000 | 269.11 → 237.71 | 9.98 → 5.98 | 3185.9 → 3182.9 | Yes |
| LG+R4 | node-96dc3 | 1,040,000 / 1,040,000 | 276.11 → 302.89 | 9.97 → 5.97 | 3182.8 → 3182.8 | Yes |

The production branch and root changes together reduced the median fixed-work process wall by 25.0% for GTR+R4 and 10.1% for LG+R4. Median CPU changed by −6.1% and +1.2%, respectively. The DNA root phase fell by 43.8%. The branch-verification phase fell by 47.8% for DNA and 53.0% for protein.

| Model | Host | Evaluations | Process wall, s | Phase wall, s | Peak RSS, MiB | Same endpoint and trace |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| GTR+R4 | node-b9efa | 1,050,000 / 1,050,000 | 247.31 → 175.99 | 83.42 → 45.28 | 1975.5 → 1971.9 | Yes |
| GTR+R4 | node-18bd0 | 1,050,000 / 1,050,000 | 229.63 → 188.96 | 77.67 → 44.74 | 1971.2 → 1972.8 | Yes |
| GTR+R4 | node-e9e14 | 1,050,000 / 1,050,000 | 251.69 → 188.88 | 79.39 → 44.64 | 1975.8 → 1973.5 | Yes |
| LG+R4 | node-2f398 | 1,040,000 / 1,040,000 | 350.32 → 292.03 | 11.83 → 10.35 | 3184.7 → 3180.7 | Yes |
| LG+R4 | node-96dc3 | 1,040,000 / 1,040,000 | 276.00 → 248.21 | 9.83 → 9.70 | 3182.4 → 3182.9 | Yes |
| LG+R4 | node-732cd | 1,040,000 / 1,040,000 | 356.28 → 342.88 | 9.73 → 9.79 | 3183.0 → 3178.9 | Yes |

## Thirty-minute search ceilings

Each command uses a 1,800-second search ceiling. Mandatory final verification and output extend elapsed process time. Replicates run in independent eight-core allocations for the branch and final builds. The first root prototype used sequential crossover allocations. The table reports the production branch and root changes. These DTL workloads use fixed eta zero. The separate branch and root experiments remain in the receipt.

| Build | Model | Host | Search stop | Wall, s | Evaluations | Proposals | Objective | RF to truth |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| finaldna-wall / before | GTR+R4 | node-d614e | max-wall-seconds | 1804.57 | 6,122,311 | 1,869,702 | -2738954.226329 | 24 |
| finaldna-wall / finaldna | GTR+R4 | node-e0a17 | max-wall-seconds | 1808.61 | 6,082,201 | 1,829,592 | -2738954.226329 | 24 |
| finaldna-wall / before | GTR+R4 | node-700f1 | max-wall-seconds | 1804.35 | 6,126,248 | 1,873,639 | -2738954.226329 | 24 |
| finaldna-wall / finaldna | GTR+R4 | node-b9efa | max-wall-seconds | 1804.34 | 6,294,508 | 2,041,899 | -2738954.226329 | 24 |
| finaldna-wall / before | LG+R4 | node-0df84 | max-wall-seconds | 1805.99 | 4,309,686 | 2,051,882 | -1308070.241201 | 32 |
| finaldna-wall / finaldna | LG+R4 | node-5dc31 | max-wall-seconds | 1806.40 | 4,364,252 | 2,106,448 | -1308070.241201 | 32 |
| finaldna-wall / before | LG+R4 | node-f0a71 | max-wall-seconds | 1805.34 | 4,307,655 | 2,049,851 | -1308070.241201 | 32 |
| finaldna-wall / finaldna | LG+R4 | node-af65d | max-wall-seconds | 1805.39 | 4,345,196 | 2,087,392 | -1308070.241201 | 32 |

## Triphyophyllum OG0000042

The orthogroup contains 502 copies from 24 species and 1,503 DNA or 501 amino-acid sites. Each alphabet starts at the same IQ-TREE topology and lengths within a pair. These runs use the ordinary adaptive SPR stopping criteria. The production sequence and root changes have their large-tree dispatch above this input.

| Model | Host | Evaluations | Process wall, s | Phase wall, s | Peak RSS, MiB | Same endpoint and trace |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| GTR+R4 | node-d614e | 6,111,697 / 6,111,697 | 202.25 → 275.06 | 35.95 → 36.47 | 566.9 → 567.9 | Yes |
| GTR+R4 | node-c67be | 6,111,697 / 6,111,697 | 244.82 → 232.31 | 34.31 → 34.11 | 569.5 → 569.4 | Yes |
| LG+R4 | node-2565d | 4,630,304 / 4,630,304 | 416.54 → 415.31 | 83.69 → 83.41 | 795.9 → 797.6 | Yes |
| LG+R4 | node-af65d | 4,630,304 / 4,630,304 | 424.88 → 424.14 | 84.04 → 83.52 | 799.3 → 800.0 | Yes |

DTLX evaluates independent fixed positive eta seeds in separate workers on eligible medium DNA FreeRate families. Each worker retains its own reconciliation cache within the current root scan. The optimizer consumes every result in its original order before ordinary Brent refinement, and counts each committed trial once. Allocation and thread scheduling failures return execution to ordinary scoring.

At fixed branches and DTL rates, direct replay covered 1,001 roots at each of two per-root evaluation allowances and in both alphabets. The 41,217 ordered trial records matched exactly in each serial-to-parallel comparison on the Mac and separately under GCC on Shirokane. The shorter full-search trace study reached its registered 420,000-trial limit before eta profiling. Its four verified partial results remain in the receipt.

All eight DTLX runs reached their normal stopping criterion and reproduced the corresponding fitted model, tree, branches, scores and complete trace. DNA retained its eta-zero optimum at −154,189.899263 for the native joint objective. Protein retained eta 0.12801655507303525 and native joint objective −80,195.315157. The DNA trial crossed over 1,178.20 → 1,089.46 seconds and 1,631.41 → 1,563.18 seconds, a median process reduction of 5.9%. The protein comparisons changed from 1,422.07 → 1,363.26 seconds and 1,183.48 → 1,232.17 seconds. The production eta optimization is limited to the measured DNA workload class.

The final production binary also ran the DNA workflow to a fixed 3,200,000-trial cap in two crossovers. The endpoint and accepted trace were identical in each pair. The paired median eta-profile wall reduction was 5.7%, while whole-process wall increased 2.0% in this short prefix.

| Model | Host | Evaluations | Process wall, s | Phase wall, s | Peak RSS, MiB | Same endpoint and trace |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| GTR+R4 | node-f21d6 | 13,952,333 / 13,952,333 | 1178.20 → 1089.46 | 543.84 → 484.18 | 599.4 → 599.4 | Yes |
| GTR+R4 | node-e0a17 | 13,952,333 / 13,952,333 | 1631.41 → 1563.18 | 768.48 → 757.94 | 600.6 → 602.7 | Yes |
| LG+R4 | node-ff307 | 7,110,870 / 7,110,870 | 1422.07 → 1363.26 | 229.68 → 218.99 | 802.5 → 802.9 | Yes |
| LG+R4 | node-96dc3 | 7,110,870 / 7,110,870 | 1183.48 → 1232.17 | 159.65 → 208.11 | 801.6 → 800.6 | Yes |

The final source reproduced the ordinary result at root-profile budgets of 7, 17 and 2,000 evaluations while observing four eta workers. The three caps charged 6, 16 and 1,999 eta trials.

| Model | Host | Evaluations | Process wall, s | Phase wall, s | Peak RSS, MiB | Same endpoint and trace |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| GTR+R4 | node-ff307 | 3,200,000 / 3,200,000 | 188.30 → 194.47 | 8.64 → 8.40 | 536.0 → 535.6 | Yes |
| GTR+R4 | node-e0a17 | 3,200,000 / 3,200,000 | 182.55 → 183.85 | 8.57 → 7.83 | 535.3 → 535.5 | Yes |

## Verification

The Release build passed all 111 reference-enabled tests. Shirokane's GCC Release and focused UBSan tests passed. The Mac ASan/UBSan sequence and allocation tests and the targeted final-source eta replay passed. The Shirokane ASan process hit the scheduler's virtual-memory limit while reserving shadow memory. The standing comparison completed all 560 registered fits and the independent audit checked 1,120 RF values. An earlier standing trial detected a replaced executable and was excluded. The accepted standing run used an immutable copy of the measured binary.

The five-method study uses the one-worker 60-second ceiling and 112 inputs from 20 families. All 336 Aioi fits were measured on December 4 JST. The GeneRax DL and DTL runs use 224 verified measurements from December 2 JST. [Standing comparison](../five_method_comparison.md)

### Coverage and secondary comparisons

All 87/87 registered measurement allocations returned checked archives. There were 16 normally stopped commands and 160 verified budget-limited commands. No registered measurement command failed, went missing or hit the scheduler watchdog. All 176 native endpoints completed fixed-state IQ-TREE checks. The largest absolute sequence-score difference was 5.00e-05, within the output rounding precision. The published Kew tree serves as the empirical reference for RF distance. Simulation RF uses the known generating tree.

The full-round Kew LG test with four maximum branch workers kept the same output as the production dispatch. The paired median elapsed reduction was 2.4%, with changes in both directions, so the measured production dispatch was selected. The first root prototype, the early 420,000-evaluation eta study and the separately clock-matched branch-only and root-only outcomes are in the receipt. The initial Linux ASan setup failure and the standing executable replacement were retained as validation observations.
