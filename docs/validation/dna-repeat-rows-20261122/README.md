# Copying repeated DNA partials across rate classes

In the scalar shared-root pruning path, a repeated DNA site now copies its four conditional likelihoods across all rate classes in one contiguous block, then copies the corresponding log scales. The representative comes from the same node and precedes the current site. The operation uses the existing buffers and site equivalence classes. The fast path requires a four-state FreeRate model, at least 64 patterns and ordinary unblocked memory. The dedicated x86 fixed-row kernel has a separate loop.

## Matched-work inference at 10,000 tips

Each fit used one worker on an Apple M2 Max, macOS 27.0.1, Apple clang 21 Release. The reference was the inference code at 6d9720bd. The registered and independently generated heterogeneous families have 1,000 species, 10,000 tips, and a fitted DTL model with all-edge root search. Kew locus 4471 has 10,000 species, a fixed root and sequence-only scoring. Registered and heterogeneous fits used counterbalanced four-run orders per input. Each Kew cell has one measurement per version. Values are arithmetic means. Search work, fitted models including Q, score components and complete Newick bytes were identical in every matched comparison.

| Data | Model | Fits per version | Evaluations | CPU s before → after | CPU change | Wall s before → after | Peak GiB before → after |
|---|---|---:|---:|---:|---:|---:|---:|
| Kew | LG+R4 | 1 | 255,963 | 133.10 → 124.36 | -6.6% | 155.99 → 137.25 | 7.41 → 9.17 |
| Kew | GTR+R4 | 1 | 587,894 | 154.68 → 108.18 | -30.1% | 447.75 → 110.10 | 2.51 → 9.95 |
| Registered | LG+R4 | 2 | 504,102 | 144.83 → 143.68 | -0.8% | 351.90 → 384.21 | 2.40 → 2.35 |
| Registered | GTR+R4 | 2 | 544,691 | 118.43 → 101.59 | -14.2% | 152.66 → 137.20 | 3.32 → 4.63 |
| Heterogeneous | LG+R4 | 2 | 500,782 | 160.71 → 160.68 | -0.0% | 232.54 → 223.99 | 5.05 → 4.88 |
| Heterogeneous | GTR+R4 | 2 | 547,168 | 165.63 → 141.61 | -14.5% | 335.81 → 314.53 | 2.68 → 2.92 |

All 20 scheduled fits returned independently verified evaluation-limited partials (exit 6). No fit timed out under its 1,600-second wall ceiling. One additional interrupted Kew DNA attempt reached a checkpoint at 495,865 evaluations without a final run record. The same cell was then rerun from its input. Whole-process CPU includes initialization and final verification. Other workloads ran on the host, including across the Kew harness restart. Kew wall time and RSS varied substantially, including DNA peak RSS of 2.51 and 9.95 GiB before and after. Treat the single Kew pair as descriptive. LG exercises the existing protein path. This experiment measures time to identical retained states at the stated cutoffs. Convergence and agreement with the final IQ-TREE or GeneRax search require separate comparisons.

## Warm fixed-tree model trials

Each of 32 processes warmed its workspace, perturbed one FreeRate coefficient six times, and independently verified its last score with BEAGLE. Each input had four runs per executable, in counterbalanced order. All six scores matched between versions in every run.

| Data | Model | Six trials, mean CPU s before → after | Speed ratio |
|---|---|---:|---:|
| Kew | LG+R4 | 6.144 → 5.986 | 1.03× |
| Kew | GTR+R4 | 2.375 → 1.452 | 1.64× |
| Heterogeneous | LG+R4 | 3.677 → 3.713 | 0.99× |
| Heterogeneous | GTR+R4 | 1.655 → 1.164 | 1.42× |

A separate 1,024-tip, 109-column check crossed JC, HKY and GTR with 2, 3, 4, 5 and 8 FreeRate categories, with and without an invariant class. Inputs included ambiguous states and a zero rate. Each combination was checked on the starting tree, after a branch and rate-weight change, and after an NNI. The concatenated root and edge scores, coefficients, inside/outside values and log scales matched byte for byte across all 90 phases (5,000,616 bytes). The largest absolute difference from fresh BEAGLE pruning was 1.46 × 10⁻¹¹. All 78 CTests passed.

## Reproduction

Use the fixed-work caps above with the target benchmark, and the corresponding CLI commands and SHA-256 values in the measurement file for the other panels. Supply a distinct output directory for each run. Full CPU, wall, RSS, fitted coefficients, independent-check differences, stop reasons, hashes and standing comparison results are recorded per experiment.

- [Registered benchmark and Kew input preparation](../../../benchmarks/cpu_budget_r4/README.md)
- [Heterogeneous input generator](../early-tip-spr-20261122/prepare_heldout.py)
- [Warmed six-trial probe](../../../benchmarks/cpu_budget_r4/thread_kernel.cpp)
- [Measurements and audit](measurements.json)
- [Standing five-method comparison](../../five_method_comparison.md)
