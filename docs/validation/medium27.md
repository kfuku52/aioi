# Aioi on ten Triphyophyllum orthogroups

Shirokane · 26–27 December 2026 JST · Cutoff 27 December 02:51:14 JST · [Paired results](medium27.csv) · [Audit JSON](medium27.json)

**B used less wall time in 15 of 18 pairs that stopped normally.** Median paired wall savings were 11.15% for GTR+R4 (8/8 faster) and 5.75% for LG+R4 (7/10 faster). Of 20 planned pairs, 19 returned both results. OG38 DNA reached the round cap in both arms. OG35 DNA timed out in A and its retry was still running. Neither case enters the normal-stop medians.

## Scope and setup

This empirical M4/M6 comparison covers DTLX, DNA and protein rate variation, CPU search and the joint objective under [AIOI_SPEC 0.3.0](../../AIOI_SPEC.md) §§6–8, 12–13 and 16 (RQ-05–06, RQ-08–12 and RQ-16–17). The [10,000-tip simulations](weekend-integrated-linux-20261227.md) used the same two binaries in `wrap/overall` as `wrap/ogall` here. The [later zero-rate recovery update](weekend-recovery-20261227.md) and [five-method comparison](../five_method_comparison.md) are separate. No GeneRax timing enters these pairs.

Shirokane build 137355973 used GCC 13.2 Release and CPU BEAGLE. A was aioi 0.1.62-dev (historical `9ca24a28`, relabeled `47e77e3e`, binary SHA-256 prefix `e0afa350f0c9`). B was 0.1.65-dev through `415c5962` (`674f543d149e`). Each pair ran sequentially on the same eight bound Xeon 6966P-C cores with eight threads, once per arm without warm-up. Shared load and different search paths limit attribution to individual changes.

Each of ten orthogroups supplied 400–600 gene tips and the same resolved start for both models, with a 10⁻⁵ branch length floor at input. Both arms used seed 0, ML DTLX, all roots, auto η, screened sequence seeds, adaptive radius-four staging then unrestricted SPR, `--spr-stop-gain 1`, protein SPR batching only and no NNI batching. See `runs["wrap/ogall"].finished` for commands, order and fingerprints.

Each arm allowed 10¹² evaluations with no internal wall limit. The usual limits were 100,000 rounds per stage and 26,500 s external. OG35 and OG38 DNA used 28 rounds per stage and 8,200 s external. The OG35 retry raised only the external limit to 22,800 s. Equal ceilings allow different elapsed times and evaluation counts. A normal stop does not prove convergence.

## Production results

Savings are 100 × (1 − median of B/A). Negative savings mean B took more time or space. Normal pairs exited 0. Both OG38 DNA arms returned partial results (exit 6) after 56 rounds across two stages.

| Model and stop | Pairs | Faster B | Wall saved % | CPU saved % | Peak RSS saved % |
|---|---:|---:|---:|---:|---:|
| GTR+R4 normal | 8 | 8 | 11.15 | 20.23 | -0.95 |
| GTR+R4 limited | 1 | 0 | -0.62 | 2.74 | 0.65 |
| LG+R4 normal | 10 | 7 | 5.75 | 10.24 | 0.06 |

GNU time measured wall and CPU (user plus system) seconds through exit. Peak RSS is KiB divided by 1,048,576. Sites count aligned columns. Unique pattern counts were unavailable. ΔJ is B minus A in nats, higher is better. J is sequence log likelihood plus the log of the summed reconciliation likelihood with a zero log prior. RF is unrooted split disagreement between the two returned trees. The second RF excludes internal edges with length zero. RF measures disagreement between arms. No true tree is known.

| OG | Model | Tips × sites | Stop | Order | Wall s A / B | CPU s A / B | GiB A / B | ΔJ | RF raw / collapsed |
|---:|---|---:|---|---|---:|---:|---:|---:|---:|
| 35 | LG+R4 | 600 × 584 | normal | BA | 929.45 / 942.47 | 2969.16 / 2908.09 | 1.61 / 1.60 | +0.241672 | 646 / 10 |
| 38 | LG+R4 | 524 × 747 | normal | AB | 2307.23 / 2369.91 | 8071.86 / 7929.08 | 1.89 / 1.89 | -5.32309e-08 | 0 / 0 |
| 38 | GTR+R4 | 524 × 2241 | limited | BA | 742.31 / 746.88 | 1978.99 / 1924.79 | 0.85 / 0.84 | +0 | 0 / 0 |
| 42 | LG+R4 | 502 × 501 | normal | BA | 525.64 / 459.56 | 1684.44 / 1369.20 | 1.28 / 1.27 | -0.255704 | 2 / 0 |
| 42 | GTR+R4 | 502 × 1503 | normal | AB | 4109.64 / 3817.84 | 12435.33 / 10894.97 | 0.62 / 0.59 | +0 | 0 / 0 |
| 43 | LG+R4 | 493 × 523 | normal | BA | 1317.99 / 1359.29 | 3720.37 / 3573.53 | 2.44 / 2.44 | +4.63471 | 122 / 75 |
| 43 | GTR+R4 | 493 × 1569 | normal | AB | 5387.86 / 4775.68 | 13338.99 / 10634.25 | 1.01 / 1.04 | +0 | 0 / 0 |
| 50 | LG+R4 | 457 × 963 | normal | AB | 855.86 / 805.58 | 2867.37 / 2571.55 | 4.03 / 4.03 | -0.00230318 | 0 / 0 |
| 50 | GTR+R4 | 457 × 2889 | normal | BA | 2226.80 / 2071.37 | 6419.78 / 5124.31 | 1.55 / 1.55 | +0 | 0 / 0 |
| 56 | LG+R4 | 434 × 834 | normal | AB | 906.50 / 823.86 | 3070.97 / 2426.86 | 3.63 / 3.60 | +2.6905e-06 | 0 / 0 |
| 56 | GTR+R4 | 434 × 2502 | normal | BA | 1729.74 / 1436.01 | 4797.77 / 3382.29 | 1.30 / 1.33 | +0 | 0 / 0 |
| 57 | LG+R4 | 431 × 698 | normal | BA | 392.83 / 349.39 | 1104.78 / 900.38 | 2.19 / 2.20 | -2.69203e-07 | 0 / 0 |
| 57 | GTR+R4 | 431 × 2094 | normal | AB | 452.26 / 392.82 | 991.93 / 812.98 | 0.73 / 0.73 | +0 | 0 / 0 |
| 65 | LG+R4 | 407 × 601 | normal | BA | 440.66 / 415.83 | 1354.01 / 1170.74 | 1.86 / 1.86 | +0.421933 | 20 / 7 |
| 65 | GTR+R4 | 407 × 1803 | normal | AB | 1359.93 / 1096.15 | 3855.90 / 2507.22 | 0.75 / 0.76 | +0 | 0 / 0 |
| 67 | LG+R4 | 401 × 500 | normal | AB | 547.99 / 517.46 | 1683.38 / 1512.31 | 1.91 / 1.90 | +0.426548 | 8 / 1 |
| 67 | GTR+R4 | 401 × 1500 | normal | BA | 1282.51 / 1142.36 | 3860.64 / 2951.68 | 0.81 / 0.82 | +0 | 0 / 0 |
| 68 | LG+R4 | 400 × 463 | normal | AB | 412.42 / 384.27 | 1275.25 / 1148.27 | 1.76 / 1.86 | -0.000541453 | 6 / 0 |
| 68 | GTR+R4 | 400 × 1389 | normal | BA | 488.73 / 472.79 | 1300.64 / 1131.25 | 0.74 / 0.75 | +0 | 0 / 0 |

In **9/9 completed DNA pairs**, including OG38, tree hashes, J and traces with version metadata removed matched. In **10/10 protein pairs**, tree hashes and normalized traces differed. Unrooted splits differed in 6/10, falling to 4/10 after collapsing zero-length internal edges. On OG42 the first different action was trace record 108. B gained 0.000052 nat in sequence fit and lost 0.255756 nat in reconciliation. OG43 gained 4.635 nats overall.

The [isolated protein correction](protein-transition-speed-adoption-20261226.md#triphyophyllum-lgr4-searches) compared `89289708` before and after the protein patch (array 137345293, both 0.1.65-dev). Each arm reproduced its corresponding production tree, normalized trace, likelihood components and J for all ten families. Its timings stay separate.

## Where work remains

Only OG35 had a zero category rate in B’s final LG+R4 model. None of these families meets the later 8,192-tip threshold for wide LG zero-rate recovery. Final parameters cannot establish which rates were active at intermediate stages.

* GTR+R4 across 8 normal B runs used a median of 2.37 CPU seconds per wall second on eight allocated cores. Median inclusive sequence evaluation time divided by elapsed time was 0.36, and the corresponding SPR midpoint ratio was 0.19.
* LG+R4 across 10 normal B runs used a median of 2.96 CPU seconds per wall second on eight allocated cores. Median inclusive sequence evaluation time divided by elapsed time was 0.78, and the corresponding SPR midpoint ratio was 0.23.

The inclusive timers overlap and may sum concurrent work. For example, OG42 DNA on B accumulated 5,452 s of root and η work in 3,818 s of elapsed time. The ratios help select code for profiling. They do not measure additive fractions of wall time or predict parallel speedup.

## Scope of all empirical arrays

Timings stay separate across source snapshots. The single-arm pilot does not estimate savings. In the earlier paired arrays below, all completed pairs matched on checked outputs including trees, scores and traces. The table counts both normal and round-limited pairs as complete. Faster B and median savings use normal pairs only.

| Array | Source or change | Complete tasks / planned | Normal pairs | Faster B | Median wall saved % | Limited pairs | External limit (s) |
|---|---|---:|---:|---:|---:|---:| ---: |
| 137297164 | Single-arm DNA and protein pilot | 20 / 20 | — | — | — | 0 | 26,500 |
| 137303814 | Medium SPR ranking | 20 / 20 | 20 | 19 | 6.08 | 0 | 26,500 |
| 137305781 | Medium SPR ranking, 7 rounds | 4 / 4 | — | — | — | 4 | 4,000 |
| 137305634 | Root and η trial | 20 / 20 | 20 | 13 | 0.67 | 0 | 26,500 |
| 137312099 | Conflict rescue | 20 / 20 | 18 | 18 | 7.51 | 2 | 26,500 or 6,400 |
| 137326520 | 0.1.63-dev integration, 7 rounds | 4 / 4 | — | — | — | 4 | 4,000 |
| 137328279 | 0.1.63-dev integration, full | 1 / 2 | 1 | 1 | 11.96 | 0 | 25,400 |
| 137358669 | Production comparison | 19 / 20 | 18 | 15 | 7.04 | 1 | 26,500 or 8,200 |
| 137367499 | Retry of OG35 DNA, 28 rounds | 0 / 1 | — | — | — | 0 | 22,800 |

The lower limits in arrays 137312099 and 137358669 apply to OG35 and OG38 DNA at 28 rounds per stage. All three incomplete tasks concerned OG35 DNA.

* **137328279.2** was running. B returned normally in 9,700.63 s, with one of two process records available.
* **137358669.3** timed out in A at 8,200.04 s (exit 124). The single process record supplied no usable pair.
* **137367499.1** repeated the production commands and binaries with the longer timeout. Neither process had returned at the cutoff.

The CSV contains only the 19 completed production pairs. The JSON preserves task records, limits, provenance, discrepancies and SHA-256 checks. The original audit verified feasibility, stdout agreement and absolute final reconciliation differences below 10⁻⁶ nat. It cross-checked DendroPy RF against independent split differences.

The 24 species cited for [OG35](beagle-subnormal-scaling-20261211.md) and [OG68](small-species-eta-20261215.md#replay-from-fitted-trees) correspond to the 24 tips of the species tree. The CSV and JSON `species` field counts distinct species mapped from gene tips. All 600 OG35 protein tips map to one species, while the 400 OG68 tips map to 22 species in both DNA and protein runs. The archive audit verified each archive’s SHA-256 and checked both arms of all 19 finished pairs. For each archived `*.run.json`, it parsed `species_tree` with DendroPy, confirmed that every distinct `reconciliation_state.mapping` value was a leaf name and matched the mapped gene and distinct species counts to `tips` and `species`, respectively. Pair counts use orthogroup and model.
