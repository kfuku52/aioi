# Experimental DTL SPR graft species limit

The default remains 63 species-tree nodes. Builds with limits of 255 and 511 nodes reached 125 and 250 species, respectively. They reduced DTL SPR scoring time on complete radius-four neighborhoods and on 30,000 unrestricted placements. On both 250-species families, the 256-placement prefix took longer in four of four pairs. This is evidence against unconditional expansion. The current measurements cover up to 250 species.

## Platform and inputs

- Base source `2329becbc05962273e3a67d43e6be82e34b89d2c` (0.1.48-dev). Builds used GCC 13.2 Release and the same BEAGLE source on Shirokane `mjobs.q@pc*` AMD EPYC 9654. Every pair ran sequentially in one allocation on eight distinct bound physical cores. Scheduler arrays were `134544388` for builds, `134544489` for attachment scoring, `134544491` for inference, and `134544842` for the setup-cost diagnostic.
- The experimental compile definitions were `-DAIOI_EXPERIMENT_DTL_GRAFT_MAX_STATES=255` and `-DAIOI_EXPERIMENT_DTL_GRAFT_MAX_STATES=511`. The standard build used 63. In the checker, the two independently timed methods use the same executable, candidate inventory, order, topology, mapping and event-rate parameters.
- The inputs were the empirical OG0000042 protein family, two synthetic 125-species families (253 and 610 copies), and two synthetic 250-species families (541 and 562 copies). The 610-copy family was generated with AsymmeTree from a registered seed and accepted by tip and species-coverage criteria. DNA and protein for a given family share the species tree and locus history and each use their own alignment and NJ starting tree.
- Each archive and member was verified with SHA-256. The benchmark directory keeps the source, patch, fixture and protocol hashes, build commands, the exact timed commands, raw results and timing profiles. Results below use process elapsed time and GNU peak RSS. Arm times and RSS are separately summarized by their medians. Speedups are medians of the within-allocation elapsed ratios.

## Fixed-rate DTL candidate scoring

The checker used D/T/L rates 0.1/0.1/0.2 and eight requested workers. After short warm-ups it ran three pairs in alternating arm order, then independently checked each placement. Radius four exhausted the respective neighborhoods. Radius zero means unrestricted and caps each measured prefix at 30,000 placements.

```sh
aioi_dtl_graft_check species.nwk start.nwk mapping.tsv 0.1 0.1 0.2 4 ordinary 30000 8
aioi_dtl_graft_check species.nwk start.nwk mapping.tsv 0.1 0.1 0.2 4 graft    30000 8
aioi_dtl_graft_check species.nwk start.nwk mapping.tsv 0.1 0.1 0.2 4 verify   30000 8
```

| Species | Copies | Radius | Placements | Ordinary s | Graft s | Speedup | Peak RSS MiB (ordinary → graft) |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 24 | 502 | 4 | 11,336 | 0.536 | 0.040 | 13.18× | 9.91 → 7.32 |
| 125 | 253 | 4 | 6,134 | 0.826 | 0.099 | 8.33× | 18.10 → 10.14 |
| 125 | 253 | unrestricted | 30,000 | 4.510 | 0.189 | 23.68× | 18.14 → 9.55 |
| 125 | 610 | 4 | 15,150 | 1.953 | 0.210 | 9.35× | 18.55 → 14.98 |
| 125 | 610 | unrestricted | 30,000 | 5.263 | 0.208 | 25.29× | 18.40 → 12.46 |
| 250 | 541 | 4 | 13,544 | 3.691 | 0.644 | 5.74× | 29.78 → 24.91 |
| 250 | 541 | unrestricted | 30,000 | 10.091 | 0.639 | 16.14× | 29.75 → 21.17 |
| 250 | 562 | 4 | 13,796 | 4.432 | 0.691 | 6.39× | 29.81 → 25.42 |
| 250 | 562 | unrestricted | 30,000 | 11.120 | 0.673 | 16.51× | 29.72 → 21.25 |

Across 179,960 ordered placement checks, the maximum absolute reconciliation log-likelihood difference was 2.27e-12. The configured tolerance was 1e-8. The 253-copy case exercises the checker below the CLI’s gene-copy eligibility window.

## Setup cost and short scans

The 256-placement warm-ups suggested a startup penalty. A separate diagnostic fixed radius four and tested 256, 1,024 and 4,096 ordered placements in four alternating pairs per cell.

| Species | Copies | Placements | Ordinary ms | Graft ms | Graft slower pairs |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 125 | 610 | 256 | 52 | 50 | 0/4 |
| 125 | 610 | 1,024 | 135 | 57 | 0/4 |
| 125 | 610 | 4,096 | 535 | 98 | 0/4 |
| 250 | 541 | 256 | 100 | 143 | 4/4 |
| 250 | 541 | 1,024 | 315 | 177 | 0/4 |
| 250 | 541 | 4,096 | 1018 | 281 | 0/4 |
| 250 | 562 | 256 | 70 | 144 | 4/4 |
| 250 | 562 | 1,024 | 197 | 178 | 0/4 |
| 250 | 562 | 4,096 | 1120 | 290 | 0/4 |

At 256 placements the 250-species graft setup took 127–128 ms, compared with about 3 ms for ordinary setup. The graft path forms the dense inverse and its transpose and prepares inside and outside rows. The two matrices alone occupy space quadratic in the number of species-tree nodes. Both 250-species families recovered the setup cost by the 1,024-placement measurement. More aggressive admission would need to account for setup, available memory and the work expected from the scan.

## Native inference at a shared evaluation limit

Two pairs per family alternated arm order. Each arm ran the full command from alignment input through initialization, joint ML fitting, all-edge root search and adaptive radius-four SPR. DNA used GTR+R4 and proteins used LG+R4. The alphabet-specific batching policy used grouped SPR for protein. All 20 runs returned the expected verified partial result at the 500,000-evaluation stop (exit 6). The process ceiling was 1,200 seconds per arm.

| Species | Copies | Model | Default s | Widened s | Speedup | Peak RSS MiB (default → widened) | Graft scores (default → widened) | Exact search work and trace |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- |
| 125 | 610 | LG+R4 | 87.64 | 43.76 | 2.00× | 396.37 → 399.62 | 0 → 274,823 | See work breakdown |
| 125 | 610 | GTR+R4 | 63.97 | 36.85 | 1.74× | 253.09 → 254.65 | 0 → 185,388 | Yes |
| 250 | 541 | LG+R4 | 165.54 | 69.02 | 2.40× | 367.98 → 379.90 | 0 → 308,697 | See work breakdown |
| 250 | 541 | GTR+R4 | 129.66 | 65.31 | 1.99× | 238.82 → 253.70 | 0 → 216,871 | See work breakdown |
| 24 | 502 | LG+R4 | 88.28 | 86.97 | 1.01× | 655.95 → 665.31 | 311,105 → 311,105 | Yes |

For each family and alphabet, both builds returned byte-identical gene trees, the same fitted models and likelihoods, and the same independent final reconciliation check. The 24-species control used the graft path in both builds. The wider compile-time row type also increases the storage width in this control.

The first repetition shows the differences in search work. The machine-readable summary has counts and timings for all repetitions.

- 125 species, AA. `branch_updates` 11,212 → 11,219, `root_candidates` 76,671 → 77,888, `topology_candidates` 284,662 → 283,367. Trace records agree after omitting the evaluation ordinal.
- 250 species, AA. `branch_updates` 9,816 → 9,820, `root_candidates` 47,476 → 48,555, `topology_candidates` 317,457 → 316,310. Trace records agree after omitting the evaluation ordinal.
- 250 species, DNA. `topology_candidates` 224,419 → 224,418. Trace records agree after omitting the evaluation ordinal.

## Checks

All three Shirokane Release builds passed 83 native CTests each. The macOS 511-node build also passed the focused DTL graft test. That executable was used in the separately audited [standing five-method comparison](../five_method_comparison.md#december-6--experimental-dtl-spr-graft-species-limit), with 560/560 successful fresh fits.

The raw experiment directory is `aioi-dtl-graft-limit-20261206.X2g4K73p`. Its `measurement-summary.json` has SHA-256 `308fc1ddbc82c8fd26586da742ea891a987286bef1874789a1d747735cda0594`.
