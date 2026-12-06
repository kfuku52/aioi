# Work-based admission for the DTL SPR graft scorer

An eligible scan or ranked replay on 64–511 species-tree nodes requires room for at least 2,048 SPR placements in its current evaluation allowance. The scan must contain that many distinct proposals. Unrestricted scans have an existing exact count. A local scan checks a copied cursor through the first 2,048 proposals, and a ranked replay counts its retained SPR moves. The check precedes construction of the inverse and inside/outside rows. Candidate generation order and evaluation charges come from the original cursor.

The rate and inverse eligibility checks and ordinary DTL scorer continue to apply. The wider workspaces require positive transfer, and the existing 500–999 copy, adaptive FreeRate, radius and batching conditions still govern this path. Species layouts through 63 nodes keep the previous admission and row width. The next widths are 255 and 511 nodes. The upper width corresponds to 256 species in a binary tree. The 511-node boundary bounds quadratic inverse and transpose memory, and the performance measurements reach 250 species.

## Command-level comparisons

GCC 13.2 Release on Shirokane `mjobs.q@pc*`, AMD EPYC 9654. Every pair ran sequentially on eight distinct bound physical cores in one allocation. Each fit was measured twice with reversed arm order. The baseline binary is the 63-node Release build from the experiment based on `2329becbc05962273e3a67d43e6be82e34b89d2c`. All timings here were measured in this run. The inputs are the same frozen 125- and 250-species synthetic alignments and NJ trees and empirical 24-species OG0000042 protein control documented in the earlier limit experiment.

Runs used joint ML with GTR+R4 or LG+R4, all-edge root search, adaptive radius-four SPR, grouped protein SPR, one-log-unit SPR stop, and an outer wall ceiling of 1,200 seconds per arm. All CLI rows returned verified partial endpoints at their evaluation ceiling (exit 6). Each row in the table represents two baseline and two new processes. Other exit statuses, failed runs and timeouts were absent.

| Species | Copies | Model | Baseline wall s | New wall s | Observed time ratio | Peak RSS MiB (baseline → new) | Graft placements (baseline → new) |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 125 | 610 | LG+R4 | 87.58 | 45.58 | 1.92× | 396.67 → 398.51 | 0 → 274,823 |
| 125 | 610 | GTR+R4 | 65.57 | 37.12 | 1.77× | 254.05 → 254.69 | 0 → 185,388 |
| 250 | 541 | LG+R4 | 162.26 | 70.84 | 2.29× | 367.73 → 378.09 | 0 → 308,697 |
| 250 | 541 | GTR+R4 | 135.55 | 67.59 | 2.00× | 240.32 → 250.92 | 0 → 216,871 |
| 24 | 502 | LG+R4 | 85.83 | 86.85 | 0.99× | 656.32 → 656.35 | 311,105 → 311,105 |

The 500,000 total evaluations, output gene trees, fitted model, likelihoods and independent final reconciliation check match in each row. The observed ratio is the median of within-allocation elapsed ratios. Each arm time and peak RSS is summarized by its own median.

- 125 species, LG+R4. The trace matches when evaluation ordinals are omitted. `branch_updates` 11,212 → 11,219, `root_candidates` 76,671 → 77,888, `topology_candidates` 284,662 → 283,367.
- 125 species, GTR+R4. The search counters and trace match exactly.
- 250 species, LG+R4. The trace matches when evaluation ordinals are omitted. `branch_updates` 9,816 → 9,820, `root_candidates` 47,476 → 48,555, `topology_candidates` 317,457 → 316,310.
- 250 species, GTR+R4. The trace matches when evaluation ordinals are omitted. `topology_candidates` 224,419 → 224,418.
- 24 species, LG+R4. The search counters and trace match exactly.

### Short search tails

The DNA checks deliberately left 1,600 chargeable SPR placements after initialization, root and NNI work. Each arm also generated the next proposal before reaching the search ceiling. The earlier widened experimental build used graft scoring for 1,600 placements in both orders. The new build used ordinary scores throughout and exactly reproduced the baseline work, tree, fitted parameters and likelihood. Two repetitions used each of the 63-node, ungated widened and production builds.

| Species | Total evaluation cap | Graft scores in ungated trial | Graft scores in new build | Baseline s | Ungated s | New s |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 125 | 43,391 | 1,600 | 0 | 7.10 | 6.88 | 7.15 |
| 250 | 36,849 | 1,600 | 0 | 12.82 | 12.60 | 12.61 |

Near the threshold, setup can already pay off on some inputs. The policy uses one conservative boundary across both row widths and worker counts.

The boundary check repeated each DNA run at exactly 2,047 and 2,048 chargeable SPR placements. Both families used the ordinary scorer at 2,047 and the graft scorer for all 2,048 placements at the boundary. At each cap, the new CLI matched the baseline's final tree, scores, fitted parameters and search counts. The four paired checks ran as job `134549049`. The raw `boundary/summary.json` links each case to its checked archive.

## Fixed-work placement scoring

The direct scorer exercised both paths on the same radius-four placements at D/T/L rates 0.1/0.1/0.2. Four alternating pairs timed each combination. Setup and process startup are included. The one-worker check tests the same admission floor with no concurrent graft computation.

| Species | Copies | Placements | Workers | Ordinary ms | Graft ms | Faster pairs | Speed ratio |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 125 | 610 | 256 | 8 | 53 | 41 | 4/4 | 1.27× |
| 125 | 610 | 2,048 | 1 | 273 | 86 | 4/4 | 3.17× |
| 125 | 610 | 2,048 | 8 | 280 | 60 | 4/4 | 4.65× |
| 125 | 610 | 4,096 | 1 | 610 | 143 | 4/4 | 4.36× |
| 250 | 541 | 256 | 8 | 103 | 171 | 0/4 | 0.62× |
| 250 | 541 | 2,048 | 1 | 560 | 389 | 4/4 | 1.44× |
| 250 | 541 | 2,048 | 8 | 582 | 239 | 4/4 | 2.43× |
| 250 | 541 | 4,096 | 1 | 1064 | 640 | 4/4 | 1.66× |
| 250 | 562 | 256 | 8 | 74 | 178 | 0/4 | 0.42× |
| 250 | 562 | 2,048 | 1 | 564 | 418 | 4/4 | 1.33× |
| 250 | 562 | 2,048 | 8 | 544 | 243 | 4/4 | 2.25× |
| 250 | 562 | 4,096 | 1 | 1192 | 656 | 4/4 | 1.82× |

The independent ordinary-score comparison covered 25,344 ordered placements. The largest absolute log-likelihood difference was 2.27e-12.

## Reproduce and verify

The checker can force either scoring mode to isolate the preparation cost. Replace `ordinary` with `graft` to time the same work or `verify` to compare each score.

```sh
aioi_dtl_graft_check species.nwk start.nwk mapping.tsv 0.1 0.1 0.2 4 ordinary 2048 1
aioi infer --species-tree species.nwk --gene-tree start.nwk --alignment alignment.fa \
  --mapping mapping.tsv --datatype dna --model GTR+R4 --reconciliation DTL \
  --parameter-mode ml --threads 8 --seed 0 --root-search all --root-support off \
  --traceback-mode off --topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive \
  --spr-stop-gain 1 --spr-batching off --nni-batching off --sequence-seed screened \
  --max-evaluations 500000 --max-rounds 1000 --profile-timing profile.json --prefix result
```

Raw study directory `aioi-dtl-graft-admission-20261206.N3fOCbgb`. It contains the input manifest, source patch, build commands, exact fit commands, verified member inventories, traces and scheduler receipts. Job `134548627` built the new executable, `134548679` ran the CLI cases, and `134548680` ran the direct probes. The SHA-256 of `summary.json` is `0dcd94510c7af067a0357cf7b060ce4813895752ddf16abd16e2b89f893c753b`.

Native Linux Release passed 83/83 tests. macOS Release passed 111/111 with the reference suite, including 11 reference retries with the configured development dependencies. Focused ASan/UBSan tests covered both row-width boundaries and candidate-cursor counting. The macOS Release binary also completed the audited standing cohort. [Standing five-method results](../five_method_comparison.md#december-6--work-based-dtl-spr-graft-admission)
