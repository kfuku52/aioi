# FreeRate starting points after the first branch sweeps

The ordinary single-worker Release build scores two additional four-category mixtures after the initial branch-length optimization in GTR+R4 and LG+R4 inference with at least 1,000 tips. Equal-weight rates are (0.85, 0.95, 1.05, 1.15) and (0.985, 0.995, 1.005, 1.015). The original incumbent competes with both. Each evaluation consumes the ordinary budget. The optimizer continues from the best scored state, including if the budget expires between candidates. Fixed parameters, explicit ML starting mixtures and +I models follow the existing path.

Each 10,000-tip condition uses one seeded synthetic family for 1,000 species. DNA has 768 sites and protein 256. Both use the ordinary DTL search with root search enabled. Delta is candidate minus baseline in natural-log units. Wall time includes independent verification and reporting.

| Search ceiling | Model | Baseline joint log L | Screened joint log L | Delta | Wall seconds, baseline → screened |
|---|---|---:|---:|---:|---:|
| 544,616 evaluations | GTR+R4 | −5,247,734.803 | −5,246,673.147 | +1,061.656 | 89.9 → 93.2 |
| 504,122 evaluations | LG+R4 | −2,956,756.165 | −2,952,667.062 | +4,089.103 | 112.5 → 120.2 |
| 300 search CPU seconds | GTR+R4 | −5,246,670.684 | −5,246,670.640 | +0.044 | 324.1 → 326.8 |
| 300 search CPU seconds | LG+R4 | −2,952,794.908 | −2,952,569.849 | +225.058 | 327.9 → 328.7 |

All eight fits returned verified partials. All retained the starting splits and scored zero topology and root candidates. The gains came from sequence likelihood. The fixed-work comparisons show better score per evaluation and longer wall time. All timings are single observations on a shared Apple arm64 host on 2026-11-22. The registered generator uses the same mutation probability across sites, which favors the narrower starting mixtures.

The separately seeded control used 250 species and 1,000 tips, a correct starting topology and four site classes with per-edge mutation probabilities 0.008, 0.035, 0.09 and 0.19. At 90 search CPU seconds all four fits returned verified partials. The two binaries returned identical joint scores and the original splits for both GTR+R4 (−451,518.949017) and LG+R4 (−266,598.653700). Across all 12 primary runs the counts were 12 verified partials, zero missing, zero failed and zero timeouts. Timing a pair at the same ceiling allows different amounts of search work. None of the 10,000-tip runs establishes converged search quality or equivalence to IQ-TREE or GeneRax.

The Release build passed 78/78 native CTests. The interruption regression exercises zero, one and two allowed proposals with both improving and losing candidates, independently checking returned parameters, cached likelihood and score. The FreeRate oracle covered 15 fixed cases, nine invalid cases and two ML replays. It also compared four small fixed-parameter fits against IQ-TREE 3.1.4. The independently audited five-method JC regression completed all 560 fits and reproduced all 560 trees, objectives and accuracy metrics from the preceding normal binary.

[Measured CPU, RSS, scores, branch counts, hashes and oracle results](measurements.json) · [Five-method audit](standing.json)

## Reproduction

Build the normal Release binaries at the previous commit 899a80c8 and at this change with the same compiler and BEAGLE build. From the repository root, use fresh output directories.

```sh
python3 benchmarks/cpu_budget_r4/run.py --tier target --baseline "$OLD" --aioi "$NEW" --directory "$OUT/cpu"
python3 benchmarks/cpu_budget_r4/run.py --tier target --datatype dna --fixed-work 544616 --baseline "$OLD" --aioi "$NEW" --directory "$OUT/dna-work"
python3 benchmarks/cpu_budget_r4/run.py --tier target --datatype aa --fixed-work 504122 --baseline "$OLD" --aioi "$NEW" --directory "$OUT/aa-work"
python3 docs/validation/r4-start-screen-20261122/heterogeneous_control.py --baseline "$OLD" --aioi "$NEW" --directory "$OUT/heterogeneous"
```
