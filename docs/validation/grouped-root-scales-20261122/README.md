# Large-tree likelihood verification at a search cutoff

A 15-search-CPU-second run on the registered 10,000-gene-tip, 1,000-species GTR+R4 + DTL input could exit 4 during final verification. At 181,581 evaluations two independent native prunings agreed at −5,208,798.2402776303. The previous BEAGLE evaluation gave −5,208,798.2402777569. Including reconciliation, the difference was −1.2665987 × 10⁻⁷, just above the absolute 10⁻⁷ acceptance threshold. At the identical cutoff historical releases 899a80c8 and 6072e5ba also failed. The diagnostic build of afec383b printed the retained tree and component scores before enforcing the same check.

BEAGLE CPU stores one log scaling factor per internal node and site pattern. On trees with at least 1,000 tips, Aioi now sums at most 64 consecutive postorder factors into a scratch BEAGLE buffer, then accumulates the group totals into the root scale. This applies to both fresh BEAGLE pruning and cached matrix/partial updates. The memory planner accounts for an extra double per active site pattern. Native pruning, the reconciliation engine and the absolute final verification threshold are unchanged.

## Registered cutoff

The original instrumented binary failed all four evaluation-cap replays and both 15-second runs. The production candidate returned an independently verified partial (exit 6) at all three retested evaluation caps and both 15-second limits. Each fixed-work candidate exported the original incumbent tree byte for byte after stripping the file terminator. The signed differences below compare the independently verified sequence component with the retained original native score. The time-capped runs can stop at different incumbents. Whole-process CPU and wall include startup and final verification beyond the search cap.

| Stop condition | Completed evaluations | BEAGLE − retained native sequence lnL | Process CPU s | Wall s | Peak GiB |
|---|---:|---:|---:|---:|---:|
| fixed-181581 | 181,581 | -9.313e-10 | 34.3 | 36.3 | 3.96 |
| fixed-181580 | 181,580 | -9.313e-10 | 34.9 | 37.1 | 4.02 |
| fixed-181610 | 181,610 | +9.313e-10 | 33.9 | 35.2 | 4.02 |
| 15s-0 | 186,936 | — | 34.7 | 37.5 | 4.08 |
| 15s-1 | 173,810 | — | 35.2 | 38.7 | 2.35 |

## Independent scalar regression

A balanced tree with branch lengths 0.08, cyclic A/C/G/T at the tips, and a single site pattern of weight 512 provides a separate scalar-oracle comparison. The following signed errors apply to both cached and fresh BEAGLE evaluations. The native tree-ordered evaluator agreed with the scalar recursion at these three sizes. The checked-in CTest covers 4,096 tips and repeats both modes after changing one branch length.

| Tips | Previous BEAGLE − scalar | Grouped BEAGLE − scalar |
|---:|---:|---:|
| 1,024 | +7.451e-09 | -4.657e-10 |
| 4,096 | -2.296e-07 | +0.000e+00 |
| 10,000 | -8.699e-07 | -3.725e-09 |

## Matched-work controls

The plant data are the empirical 1KP 1,022-tip sequence-only locus. The heterogeneous 10,000-tip family is a separate synthetic joint DTL comparison. Both versions retained identical tree bytes, model coefficients and substitution matrices on each input. The 10,000-tip control counts come from the reference 120-search-CPU-second runs and were replayed as evaluation caps. Each cell is a single whole-process measurement on a shared Apple M2 Max with one inference worker. The direction of timing changes varied by input.

| Input | Model | Evaluations | Δ verified objective | CPU s, before → after | Wall s, before → after | Peak GiB, before → after |
|---|---|---:|---:|---:|---:|---:|
| 1KP | GTR+R4 | 122,392 | -5.821e-11 | 78.2 → 82.3 | 83.1 → 89.7 | 0.63 → 0.68 |
| 1KP | LG+R4 | 65,701 | +8.731e-11 | 79.7 → 90.2 | 81.3 → 97.3 | 1.28 → 1.32 |
| Heterogeneous 10k | GTR+R4 | 547,173 | +3.725e-09 | 142.5 → 136.8 | 148.8 → 142.8 | 5.37 → 5.38 |
| Heterogeneous 10k | LG+R4 | 500,799 | -9.313e-10 | 145.9 → 150.8 | 149.1 → 162.5 | 7.41 → 7.35 |

## Reproduction

Generate the registered DNA data using the [10k benchmark protocol](../early-tip-spr-20261122/README.md). Run the candidate with the arguments below, then repeat with 181580 and 181610. For the time cutoff use `--max-evaluations 1000000000 --max-cpu-seconds 15`. The [paired measurements](measurements.json) contain the complete argument lists, input and executable SHA-256 hashes, native/BEAGLE diagnostic values, process CPU, wall, peak RSS and stopping reasons.

```sh
aioi infer --species-tree species.nwk --gene-tree gene.nwk --mapping mapping.tsv \
  --alignment alignment.fa --model GTR+R4 --datatype dna --reconciliation DTL \
  --root-search all --root-support off --threads 1 --max-evaluations 181581 \
  --max-rounds 10000 --prefix fit
```

The Release executable passed 78/78 CTests. The standing five-method regression on the 112 registered JC inputs completed 560/560, with 336 fresh native runs and 224 exact-key same-host GeneRax runs measured November 22. The tree hashes, objectives, estimated parameters, metrics, external fit statistics and native evaluation counts matched afec383b throughout. The large-tree quality and external convergence comparisons run separately.
