# Sequence ranking of impossible reconciliation proposals

## What is eliminated

With complete detection, no transfers and no losses, some SPR
placements have exactly zero reconciliation probability. A ranked
pass still needs the best moves under the sequence model alone,
including proposals with zero reconciliation likelihood. It also
needs the joint and reconciliation lists and four predetermined
exploratory positions.

The new pass first protects the exploratory positions. Until all
three lists have finite cutoffs it keeps every position. For a proven
zero outside the protected set, the current sequence threshold
minus 10⁻⁵ supplies a lower cutoff. The existing
[sequence bound](spr-bounds-20261216.md) must place even the upper
estimate below this cutoff before a placement can be dropped. Ties,
uncertain results and candidates with nonzero reconciliation support
remain eligible. Every position still consumes one evaluation.

This path applies to eligible unrestricted four-category FreeRate
scans with branch optimization, 4,096–10,000 tips, candidate
refinements, enough evaluations for the full neighborhood and no
explicit memory cap. It uses up to 160,000 placements per panel.
The timing counter `spr_dominated_bounds` records removals. The
diagnostic `spr_candidates` includes both the lookahead and replay
cursor. Use the search evaluation count for the logical budget.

## Shirokane on December 19–20, 2026

We used the [Simulation B endpoints](../../benchmarks/model_transfer/lossless_spr_20261219.json)
for 10,000 tips in 1,000 species, fixing the transferred root,
substitution and DTL parameters. The models were GTR+R4 on 768 nt
and LG+R4 on 256 amino acids. We set `--branch-optimization on`,
`--max-evaluations 1000000000000` and the wall ceilings below.
The fixed-η = 0 study also set `--x-rate fixed:0`.

Each arm ran one round with branch fitting, NNI and a complete
unrestricted SPR scan. A used the previous scorer for that η and
B also applied the sequence cutoff to proven zeros. Each pair ran
serially on the same eight Neoverse-N1 cores with aioi 0.1.57-dev
and GCC 13.2 Release. Arrows go from A to B. Speed ratios divide
A wall time by B wall time. Other cores estimates concurrent work
on the assigned cores. Times and binary hashes refer to the paired
prototypes. The production change combines both η cases.

As of December 20, 04:49 JST, 4/4 pairs had completed both arms
and independent replay. Each verified pair matched scores, fitted
model, ordered trace, evaluations and tree with lengths (RF 0).
All replays agreed within 10⁻⁸. A full round is a partial search.
None of the one-round comparisons measures convergence time.

### Build 136513677 with transferred positive η

The per-arm ceiling was 18,000 s. A used binary `e1482c67ae0789a0` and B used `6c8ad8ce93ed1ad1`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136513678.1 | B DNA | Fixed | AB | 7313.06 → 1684.04 | 34331.35 → 5141.21 | 3706.88 → 5722.06 | 0.42 → 0.63 | 4.343× | 398991791 |
| 136513680.3 | B AA | Fixed | BA | 12881.74 → 3185.03 | 81887.71 → 12867.87 | 3140.56 → 9490.06 | 0.08 → 0.34 | 4.044× | 398984279 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.150082 | -23,357.001169 | -2,814,520.151251 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.090771 | -1,304,417.461447 | 2 | 76 |

### Build 136533017 with fixed η = 0

The per-arm ceiling was 14,400 s. A used binary `6c8ad8ce93ed1ad1` and B used `e3ead8cce3b8596e`.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B removals |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136533019.1 | B DNA | Fixed | AB | 4986.86 → 1419.12 | 33603.52 → 5193.27 | 3680.19 → 5696.00 | 0.03 → 0.25 | 3.514× | 398943774 |
| 136533020.3 | B AA | Fixed | BA | 13072.83 → 3308.42 | 82275.90 → 13075.41 | 3116.00 → 9464.75 | 0.15 → 0.55 | 3.951× | 398935851 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,162.958925 | -23,357.299834 | -2,814,520.258759 | 2 | 44 |
| B AA | Fixed | -1,281,060.370676 | -23,357.299834 | -1,304,417.670510 | 2 | 76 |

## All-site audit on Apple M2 Max

The development build forced ranked scoring under a short evaluation
cap. For every placement in the screening panels it also computed
the ordinary all-site value. Every retained score agreed exactly
and every omitted score was below its cutoff. All 49 final
retained records matched the unfiltered build bit for bit. The
1,620,000-evaluation runs used the same inputs with the indicated η.
The first partial panel where no finite floor existed was also
checked. These diagnostics are separate from the timings above.

| Input | η | Decisions | Eliminated by the screen | Retained ranks |
| --- | ---: | ---: | ---: | ---: |
| B DNA | 0.014703 | 1,600,003 | 1,438,062 | 49/49 |
| B AA | 0.012711 | 1,600,003 | 1,438,059 | 49/49 |
| B DNA | 0 | 1,600,003 | 1,278,711 | 49/49 |
| B AA | 0 | 1,600,003 | 1,278,707 | 49/49 |
