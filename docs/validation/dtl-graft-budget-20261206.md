# Budgeted DTL SPR graft scoring on large species trees

On species trees through 511 nodes the graft scorer retains its dense kernels. Larger trees can use the same SPR recurrence with the existing forward and transposed tree-transfer solves, a separate solver scratch copy per lane, and rows sized for the actual species tree. The factored workspace avoids constructing a dense inverse or transpose. The solver eligibility and residual checks still apply.

The scorer estimates storage for inside and outside rows, cut paths and frontiers, score blocks, solver copies, and metadata. The default ceiling for this optional workspace is 128 MiB. Under `--memory-limit`, the workspace must also fit in the headroom above the process plan and in the remaining allowance after observed RSS and the safety reserve. Sequence batching keeps its existing memory-mode gate. DTL-only batching can use the optional headroom when the compatibility and candidate checks pass.

The factored path requires `max(2048, 2 * gene_tree_nodes)` eligible comparisons, bounded by the remaining evaluation allowance. The previous dense candidate thresholds and the 500–999-copy CLI eligibility window still apply. This yielded admission thresholds of 3,502 and 3,786 candidates for the 500- and 1,000-species families. The workspace estimate also bounds the temporary simultaneous storage of the old and new DFS buffers during growth.

## Inputs and runtime comparison

The synthetic families were generated before measuring with fixed AsymmeTree seeds and acceptance criteria based on species coverage and gene-copy counts. The 500-species family has 876 copies across 452 represented species. The 1,000-species family has 947 copies, across 676 represented species. DNA and protein use 256 and 128 aligned sites, respectively, and their own NJ starting trees. Controls use the previous 250-species DNA family and 24-species empirical OG0000042 protein family.

GCC 13.2 Release on eight distinct bound physical cores per Shirokane `mjobs.q@pc*` allocation (AMD EPYC 9654). The baseline is the archived 511-node release binary from the preceding admission study, freshly timed here. The final build uses the conservative frontier estimate. The initial study used a smaller frontier estimate and independently paired the primary cases in both launch orders. Model and scoring arithmetic are shared across the two new builds.

The CLI used joint ML DTL inference with GTR+R4 or LG+R4, all-edge root search, adaptive radius-four SPR and grouped protein SPR. The per-process wall ceiling was 1,200 seconds. Listed rows reached their planned evaluation caps with a verified partial result (exit 6). Peak memory is the GNU process peak in MiB.

| Species | Model | Evaluation cap | Baseline s | Final s | Speed ratio | Peak RSS MiB (baseline → final) | Graft scores (baseline → final) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 500 | GTR+R4 | 240,000 | 63.80 | 26.27 | 2.43× | 175.07 → 215.27 | 0 → 65,764 |
| 500 | LG+R4 | 240,000 | 96.32 | 30.51 | 3.16× | 367.93 → 408.58 | 0 → 104,003 |
| 1000 | GTR+R4 | 240,000 | 120.31 | 48.92 | 2.46× | 245.03 → 308.92 | 0 → 57,279 |
| 1000 | LG+R4 | 240,000 | 171.07 | 55.02 | 3.11× | 427.90 → 501.24 | 0 → 98,710 |
| 250 | GTR+R4 | 100,000 | 17.02 | 17.25 | 0.99× | 224.99 → 225.14 | 27,230 → 27,230 |
| 24 | LG+R4 | 100,000 | 41.16 | 40.05 | 1.03× | 632.16 → 632.24 | 24,920 → 24,920 |

All final trees, fitted models and reported likelihood components matched the baseline within each completed cell. The final scorer's independent reconciliation check also matched. Search trace or counter differences are listed below when present.

All search counts and ordered traces matched exactly.

### Explicit process memory ceilings

These completed cases use the same 1,000-species DNA input and stop at 170,000 evaluations. Spare planned bytes are the process limit less the planned peak. The allocation also retains the RSS reserve.

| Process ceiling | Spare planned MiB in final | Graft scores | Baseline s | Final s | Peak RSS MiB (baseline → final) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 2GiB | 0.001 | 0 | 104.43 | 102.97 | 472.93 → 470.95 |
| 1792MiB | 0.001 | 0 | 100.90 | 100.18 | 419.02 → 419.13 |
| 2304MiB | 179.709 | 47,368 | 107.01 | 48.85 | 481.94 → 565.39 |

A 768 MiB stress case was stopped before the baseline completed. After eight minutes without a baseline endpoint in the first study, the corresponding repeat was also stopped. There are no paired speed or peak RSS measurements at that ceiling. The 1792 MiB and 2 GiB cases retained the full 256 patterns and exercised rejection with the process plan fully reserved. The 2304 MiB case exercised admission. The scheduler receipts for the stopped tasks are in `resource-stress/stop.json`.

### Fixed-work verification

The tables below list the two-order initial CLI measurements on the larger families and the three-order direct probes on the final build. Direct pairs use the same ordered candidates and D/T/L rates 0.1/0.1/0.2. Setup time and process startup are included in both arms.

| Species | Model | Baseline median s | Initial trial median s | Paired speed ratio | Peak RSS MiB (baseline → initial) |
| ---: | --- | ---: | ---: | ---: | ---: |
| 500 | GTR+R4 | 65.15 | 27.04 | 2.41× | 175.11 → 214.59 |
| 500 | LG+R4 | 97.45 | 31.52 | 3.09× | 368.14 → 408.00 |
| 1000 | GTR+R4 | 118.22 | 49.74 | 2.38× | 245.14 → 308.23 |
| 1000 | LG+R4 | 172.47 | 54.95 | 3.14× | 428.17 → 500.88 |

| Species | Radius | Placements | Requested workers | Ordinary median s | Graft median s | Paired speed ratio | Peak RSS MiB (ordinary → graft) |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 500 | 4 | 4,096 | 1 | 2.376 | 0.433 | 5.43× | 47.89 → 47.36 |
| 500 | 4 | 4,096 | 8 | 2.404 | 0.271 | 8.90× | 47.91 → 49.77 |
| 500 | unrestricted | 12,000 | 8 | 9.380 | 0.250 | 37.70× | 47.60 → 36.81 |
| 1000 | 4 | 4,096 | 1 | 5.587 | 0.833 | 6.76× | 69.20 → 95.05 |
| 1000 | 4 | 4,096 | 8 | 5.842 | 0.535 | 10.91× | 69.09 → 98.23 |
| 1000 | unrestricted | 12,000 | 8 | 18.756 | 0.519 | 35.94× | 69.86 → 69.94 |

The two builds independently compared 108,864 ordered placement scores. The largest absolute log-likelihood difference was 2.73e-12.

## Reproduction and validation

The checksum-verified input manifest, source diffs, build receipts, exact commands, complete traces, timing profiles and scheduler logs are stored in the local study directory `aioi-dtl-graft-budget-20261206.iDW9EgWn`. Baseline source is `2329becbc05962273e3a67d43e6be82e34b89d2c` plus the preceding admission patch. A fixture-manifest path error stopped the first scheduler attempt before measurement. The corrected runner verified the original inputs and submitted separate jobs. Initial jobs were `134551186` (build), `134551324` (CLI) and `134551326` (probe). The final jobs were `134551567` (build), `134551569` (CLI), `134551571` (probe) and `134551669` (2304 MiB case).

```sh
aioi_dtl_graft_check species.nwk start.nwk mapping.tsv 0.1 0.1 0.2 4 verify 4096 8
aioi infer --species-tree species.nwk --gene-tree start.nwk --alignment alignment.fa \
  --mapping mapping.tsv --datatype dna --model GTR+R4 --reconciliation DTL \
  --parameter-mode ml --threads 8 --seed 0 --root-search all --root-support off \
  --traceback-mode off --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-stop-gain 1 --spr-batching off --nni-batching off --sequence-seed screened \
  --max-evaluations 240000 --max-rounds 1000 --profile-timing profile.json --prefix result
```

For the memory cases add `--memory-limit` and use `--max-evaluations 170000`. The machine-readable final summary SHA-256 is `15e2f77c18d84726346c88c58ad1bf96d59fd1f7a71d40108b9e5ff5368f7ab1`.

The final Linux Release build passed 83 native tests. The final macOS Release build passed 111 tests with the reference suite, and the large-width graft unit passed with ASan/UBSan. [Standing five-method validation](../five_method_comparison.md#december-6--memory-budgeted-dtl-spr-graft-scoring)
