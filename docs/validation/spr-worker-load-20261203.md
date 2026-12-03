# Parallel DTL SPR scoring and subcritical certificates on 10,000 gene copies

An unrestricted SPR block can contain 8,192 regrafts of the same gene subtree. The DTL scorer already reused the pruned tree and outside likelihood within such a group, but the entire group ran on one worker. The new scorer divides only large groups into contiguous pieces, with a minimum target size of 1,024 candidates per piece. Every piece uses the original common ancestor, changes the same inside path and writes to the original positions in the ordered score stream. Each worker uses its existing private solve workspace. Rejected, interrupted and insufficiently budgeted blocks still use the existing behavior.

## Matched DTL scoring

The shared Apple M2 Max ran three alternating pairs with eight requested workers. Each process read the same 10,000-copy, 1,000-species simulation A tree, used D/T/L propensities 0.4/0.001/0.2, and scored the first 12 unrestricted blocks. The timer includes input, workspace preparation, candidate generation and writing the ordered scores. The block timer measures only the reconciliation scoring calls. All 98,304 candidate positions and printed round-trip double scores were identical in each process.

| Metric | Before | Split large groups |
| --- | ---: | ---: |
| Process wall time, median s | 5.17 | 1.43 |
| Reconciliation block wall time, median s | 4.71 | 0.95 |
| Process CPU time, median s | 5.66 | 7.19 |
| Peak process RSS, median MiB | 274.9 | 283.4 |
| Workers available for each scored block | 1–2 | 8 |

Radius-four and unrestricted one-worker controls returned identical candidate and score streams. The two radius-four wall pairs were 1.64 / 1.62 and 1.61 / 1.60 s. The one-worker unrestricted comparison took 5.63 / 5.55 s. These small timing differences establish no additional speedup.

On Shirokane node-e1ac5 the same kernel used eight physical cores from one allocation. All six matched radius-zero or radius-four comparisons preserved every score and candidate index. At radius zero, median process wall time was 9.11 → 2.90 s, process CPU time 9.89 → 10.53 s, and peak RSS 267.9 → 276.3 MiB. The sum of the block timers was 8.03 → 1.82 s. At radius four median process wall time was 3.09 → 3.08 s and peak RSS was 275.6 → 275.2 MiB. Each build ran three times on the same cores. The Shirokane kernel repeats ran consecutively by build. The Mac repeats alternated build order.

## Eight-core adaptive CLI checks

Both builds ran the same DTL ML command on the registered simulation A with 768 DNA sites or 256 protein sites. Each pair shared eight physical Shirokane cores. The starts, fitted models, branches, scores, counted work and search traces were identical within all four pairs. Each run returned a verified partial result at the same evaluation cap with exit 6. All four pairs used the radius-four phase through the cap. The local cut groups are too small to be divided, so these times measure the control condition.

| Dataset | Host | Evaluation ceiling | Before / split wall s | Before / split process CPU s |
| --- | --- | ---: | ---: | ---: |
| GTR+R4 / 1 | node-08c0c | 760,000 | 371.79 / 378.29 | 638.46 / 639.84 |
| GTR+R4 / 2 | node-2fdb1 | 760,000 | 375.15 / 386.70 | 646.10 / 649.81 |
| LG+R4 / 1 | node-e1ac5 | 705,000 | 363.09 / 373.85 | 778.84 / 773.66 |
| LG+R4 / 2 | node-2fdb1 | 705,000 | 356.78 / 368.59 | 781.20 / 779.89 |

A profile records progress at the last committed tree. The four shorter trials logged 217,603 GTR+R4 or 229,199 LG+R4 SPR candidates. The candidate generation totals were below 0.21 s, while inclusive sequence-likelihood times were 252–277 s. Inclusive profiler time can overlap with other work and workers.

## Unrestricted SPR under the same search-wall ceiling

Job 134181514 directly enabled unrestricted SPR, with branch lengths and the root fixed, ML sequence model fitting enabled, and both starting-tree reseeding and NNI batching disabled. Each run used a 720-second search ceiling and an 84,000-evaluation limit. All eight processes hit the wall ceiling and independently verified their budget-limited result. Within each pair the branches, tree, fitted model, sequence score and DTL score matched. The total work differed.

| Dataset | Host | Before / split process wall s | Before / split logical SPR candidates | Difference |
| --- | --- | ---: | ---: | ---: |
| GTR+R4 / 1 | node-08c0c | 729.38 / 729.82 | 31,470 / 33,708 | +7.1% |
| GTR+R4 / 2 | node-09ae2 | 730.96 / 729.71 | 32,454 / 33,231 | +2.4% |
| LG+R4 / 1 | node-b4530 | 732.12 / 731.29 | 8,193 / 9,628 | +17.5% |
| LG+R4 / 2 | node-e1ac5 | 730.78 / 730.44 | 14,132 / 13,877 | −1.8% |

Logical SPR candidates subtract the 19,996 reported NNIs from the returned topology-candidate count. The generation counter also includes prefetched proposals. Ten-second progress checkpoints put initial sequence parameter fitting at about 448–451 seconds for DNA and 622–627 seconds for the two baseline protein runs. The protein measurements consequently cover less time in unrestricted SPR and vary by allocation. The long adaptive pairs remain running in Shirokane job 134178362, tasks 5 and 6.

## Numerical certificate at large species matrix dimensions

The long GTR+R4 run of the archived cache prototype failed while creating the independent final DTL verifier. It reported that the positive mean-progeny witness could not certify the subcritical margin. The benchmark retains the progress score as a checkpoint without independent endpoint verification. The original archive contains no final rates. Shirokane job 134178324 replays the archived source with read-only diagnostic output at finalization, the original five-hour wall ceiling, and the evaluation count observed at the failure as an additional limit.

A controlled family of dense nonnegative matrices reproduces excessive rounding in the certificate. For example, a 1,999-state matrix with constant row sum and exact spectral gap approximately 1.2×10⁻¹² was rejected by the previous sequential upper bound. The revised calculation uses the ordinary proof when it succeeds and, on failure, bounds each group of 32 products independently before combining the group bounds. All operations remain upward-enclosed. The required 10⁻¹² margin and the independent final likelihood checks remain in effect. At dimension 1,999, gaps of approximately 1.05×10⁻¹², 1.1×10⁻¹² and 1.2×10⁻¹² now certify. A gap of approximately 0.9×10⁻¹² still fails. Of 30 controlled matrices, 11 additional cases certified. All five matrices below the required gap were rejected. The regression tests include a long row with a known constant row sum. In separate fixed-rate tests on the 10,000-copy input, already accepted rates yielded unchanged optimized and independent dense scores. Another near-critical rate tuple remains uncertified with both builds. Replay of the historical inference is required to verify its particular fitted rates.

## Verification

The combined Release build passed 111 reference-enabled checks and 87 Release ASan/UBSan checks locally. A Shirokane GCC 13.2 build of the same source changes passed the two targeted SPR and subcritical-certificate regression tests. The actual combined executable completed all 560 runs in the standing comparison, with 1,120 independent RF checks and no failed, partial, timeout or missing rows. [Standing five-method comparison](../five_method_comparison.md)

The record includes input and executable identities, command arguments, paired measurements, test coverage and missing or running conditions. Two setup attempts failed before inference due to Grid Engine affinity handling and the system Python interface. Corrected jobs use eight physical CPUs selected from the scheduler-supplied environment. An unrestricted CLI configuration rejected an adaptive-only stopping flag before inference, so its corrected batch omits that flag. [Machine-readable evidence](spr-worker-load-20261203.json.gz)
