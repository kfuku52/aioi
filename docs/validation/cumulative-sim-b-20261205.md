# Cumulative 10,000-copy performance on Simulation B

Simulation B is the independent, previously registered `confirm` family with 10,000 gene copies mapped to 1,000 species. Its frozen alignments have 768 DNA columns and 256 amino-acid columns, all distinct patterns after compression. Both alphabets use the same starting tree and mapping. The comparison uses Aioi 0.1.47-dev at goal start `aff12cd5` and checkpoint `0898823f` with the same GCC 13.2 Release and BEAGLE build settings. The goal-start executable was reused after verifying its exact source, binary and runtime inventories. All four inference timings are new.

Each pair used identical eight-core physical placement within one Shirokane host and a 600-second search wall ceiling. Both arms in each pair used DTL reconciliation, adaptive radius-four SPR staging, a screened sequence seed, all-edge root search and the same frozen start. All four reached their respective evaluation limits and returned exit 6 with independently verified results. The two workloads use different run orders, with one measured pair per workload.

| Workload, job and arm order | Evaluations | SPR proposals | Process wall s | Process CPU s | GNU peak RSS MiB | Other busy core equivalents |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4, 134409882, checkpoint first | 500,000 | 9 | 169.06 → 142.77 | 470.56 → 464.16 | 1,582.82 → 1,481.25 | 0.338 → 0.499 |
| LG+R4, 134409881, goal start first | 481,325 | 12 | 162.83 → 122.81 | 647.62 → 438.44 | 2,134.18 → 1,703.77 | 0.332 → 1.239 |

Values read from goal start to checkpoint. Observed wall fell 15.55% for GTR+R4 and 24.58% for LG+R4. Process CPU fell 1.36% and 32.30%, and peak RSS fell 101.57 and 430.41 MiB, respectively. The LG checkpoint started after exhausting its occupancy preview. Both candidate windows recorded more activity from other work on their selected cores.

The model and Q matrix, score terms, tree, trace, search work and phase call counts matched within each alphabet. The two new DTL counters were zero in the checkpoint runs. Each arm accepted one SPR and reached unrooted RF distance 66 to truth, from 120 at the start. The returned tree recovered 27 true splits and removed 27 incorrect splits. The matched post-SPR fit checkpoint was at 299,303 evaluations for DNA and 269,913 for protein. Inclusive model-fitting time went from 121.868 to 99.400 seconds on DNA and from 108.398 to 73.735 seconds on protein.

The receipt records frozen input hashes, build and command identities, per-arm occupancy, the matched phase boundaries, peak RSS, independent verifier receipts and the RF calculation. [Machine-readable receipt](cumulative-sim-b-20261205.json.gz)

## December 11 — ML DTLX at 1.5 million evaluations

Shirokane job 135275475 compared the published December 10
revision `486674fe` with checkpoint `10713545` on eight
pinned AArch64 cores. The GTR+R4 analysis used the registered
768-column DNA input, fitted branches and model parameters,
and adaptive radius-four SPR staging. Each arm exhausted
the 1,500,000-evaluation allowance while matching the model,
tree with branch lengths, joint log likelihood
−2,828,313.561307115, diagnostics and ordered search trace.
Both returned RF 58 to simulation truth.

| Metric | Published version | Checkpoint |
| --- | ---: | ---: |
| Whole wall s | 3143.25 | 1741.53 |
| Process CPU s | 2219.02 | 1634.62 |
| GNU peak RSS MiB | 1870.81 | 1873.12 |
| Final parameter diagnostics s | 642.23 | 145.70 |
| Other busy core equivalents | 6.02 | 5.99 |

The original fit ran first. Both jobs returned the eta-zero
boundary state under the shared evaluation cap. The independent
audit checked every output inventory entry and reproduced the
reported likelihood components.

The LG+R4 counterpart (135275477) used the same revisions and
the 256-column amino-acid input on eight pinned cores on
pca18. The checkpoint ran first. The two arms stopped after
1,499,999 of the allowed 1,500,000 evaluations. They preserved
the fitted model, rooted tree with branch lengths, diagnostics,
ordered search trace and joint log likelihood
−1,317,887.1604155975. Both returned RF 70 to simulation truth.

| Metric | Published version | Checkpoint |
| --- | ---: | ---: |
| Whole wall s | 4093.86 | 3298.96 |
| Process CPU s | 7134.73 | 6403.37 |
| GNU peak RSS MiB | 2792.31 | 2793.38 |
| Final parameter diagnostics s | 156.06 | 35.60 |
| Other busy core equivalents | 1.96 | 2.25 |

The checkpoint took 19.42% less wall time. The independent
audit verified the archive contents and matched the scores,
model, Q matrix, root and rate diagnostics and ordered trace.
The 10,000-tip regular-stop runs have separate execution limits.
