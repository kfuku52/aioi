# Compact DNA tip masks in native site classes

In the bounded four-state FreeRate observation path, an internal node can use a compact tip's exact observation mask as that child's component of the ordered site-class key. Two sites had the same old tip representative exactly when their masks matched. Each child component uses one representation across sites, so scanning in the original order selects the same first occurrence for every parent class. The tip's taxon dependency key and class token still participate in invalidation. The ordinary representative-pair loop serves the other paths.

## Matched 10,000-tip simulation A

Simulation A maps 10,000 gene copies to 1,000 species. The GTR+R4/DTL alignment has 768 DNA sites and patterns. Both orders used the same eight physical cores per pair, GCC 13.2 Release and node-local XFS. The GTR arms reached 1,050,000 evaluations within a 900-second wall ceiling and returned verified partials with exit 6. The LG+R4/DTL guard used the registered 256-site protein alignment and reached its 1,040,000-evaluation ceiling. All pairs matched scores, model parameters, Q, recomputation, serialized tree, accepted trace and evaluation counts. The DTL recipient and structured-solve timing counters varied between runs.

| Workload and Shirokane job | First arm | Process wall s | Process CPU s | Peak RSS MiB | First branch RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: |
| GTR+R4, 134391192 pair 1 | Baseline | 128.17 → 129.41 | 448.65 → 449.82 | 1976.12 → 1918.50 | 1521.97 → 1463.23 |
| GTR+R4, 134391192 pair 2 | Candidate | 148.80 → 137.18 | 448.26 → 450.39 | 1995.20 → 1933.72 | 1521.97 → 1463.23 |
| LG+R4, 134391194 | Candidate | 181.62 → 179.25 | 583.00 → 584.48 | 2966.59 → 2966.11 | 2070.21 → 2070.21 |

Arrows run from baseline to candidate. Peak RSS is from GNU time. First branch RSS is the progress snapshot at the same work checkpoint. DNA peak RSS fell 57.62–61.48 MiB and both first branch snapshots fell 58.74 MiB. CPU grew 0.26–0.48%. Elapsed time grew 0.97% in one order and fell 7.81% in the other. The direct LG guard recorded a 0.48 MiB peak difference and the same first branch RSS. Its single elapsed comparison fell 1.30%.

## Numerical and search checks

The GCC 13.2 Release baseline and candidate passed all 78 native CTests on Shirokane. A 1,024-tip probe with 131 patterns compared fixed-model likelihoods, branch likelihoods and derivatives, ambiguity and near-zero lengths, cache refill, leaf reassignment, NNI and branch rollback, workspace recreation and a 1,200-evaluation search. Both output files have SHA-256 `4eda93ae5f52f5ef25a76a4219500570e45f91db32b3f3ea1f51e7abee576090`. The proof covered GTR+R4 and LG+R4. Job 134391189 retains both executable and input identities.

The actual macOS Release build passed 111 CTests with the Python reference oracles enabled. The same binary completed 560 fresh JC fits across the standing 112-input, 20-family suite. All 560 scientific records matched the preceding verified run. The audit checked 560 inventories, command and peak-RSS records, 336 native contracts and 1,120 RF values. Missing, unavailable, failed, partial, timed-out and reused counts were zero. Each method used one worker and the same 60-second wall ceiling. Consumed time and work varied between methods. [Standing five-method comparison](../five_method_comparison.md)

## Reproduction

Build Release from `8dbe9b18` and the compact tip masks source with the same BEAGLE dependency and compiler settings. Use the recorded simulation alignment, mapping, species tree and rooted start with eight distinct physical CPUs. Substitute their verified paths in the argument arrays and alternate arm order. The receipt lists executable and input hashes, parameters, timing scopes, source identity, output checks and test records. [Machine-readable receipt](dna-compact-tip-masks-20261205.json.gz)
