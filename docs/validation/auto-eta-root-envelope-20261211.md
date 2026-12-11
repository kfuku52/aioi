# Bounding the DTLX root and η search

For fixed DTL rates and a rooted gene topology, the exact X1
likelihood is a sum of nonnegative terms in η and 1−η. Inserting
η + (1−η) into lower-degree terms gives a common degree. The degree
is bounded by the number of eligible branching vertices, with an
allowance for the one cherry that rerooting can break. On the logit
scale the lifted log-likelihood is convex, so each secant bounds
the corresponding interval. The two exterior intervals use the
largest positive term ratio at the nearest sampled endpoint.
The screen also bounds the maximum of the η penalty or prior
over each interval.

The search samples nine interior η values for every root on
eligible medium constant-undated DTLX scans. A root whose upper
bound lies more than one log-likelihood unit below the current
feasible score needs no further profile. The one-unit buffer and
hidden contraction bound restrict the use of rounded scores.
Every surviving root uses the original seed and Brent scorer for
all of its trials and supplies the score for acceptance. The
candidate cursor keeps its original ordering and tie rule.

Each ordered root consumes the nine sampled evaluations plus any
ordinary profile trials. The full sweep is admitted only with
enough budget to charge every root and still fit every surviving
profile. Time-limited sample workers check the shared wall
deadline. Small remaining budgets, explicit process CPU or
memory limits and nondefault cache settings continue to use the
ordinary profile.

## Shirokane verification

The two 253-copy simulations contain 125 species. They use GTR+R4
with 768 DNA columns and LG+R4 with 256 protein columns. The
eight-core Shirokane comparisons used the same species tree,
alignment, mapping, initial topology and binary dependencies
within each pair. The normal stops matched every fitted score,
parameter, rooted tree with lengths, RF to truth and search-trace
field apart from charged evaluation indices.

The installed GNU 13.2 build reached the ordinary
`two-small-unrestricted-spr-rounds` stop in both arms of both
pairs. The GTR+R4 baseline ran first on eight EPYC 9654 cores.
The LG+R4 candidate ran first on eight Xeon 6966P-C cores. Both
pairs returned identical rooted trees with lengths, fitted
parameters, likelihoods and ordered traces apart from charged
evaluation indices.

| Model | Shirokane job | Wall s | CPU s | Peak RSS MiB | Total evaluations | Joint log-likelihood | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135246835 | 717.27 → 477.40 | 2,446.51 → 906.22 | 475.39 → 434.16 | 4,115,932 → 3,999,221 | −118486.93821461417 | 18 |
| LG+R4 | 135246840 | 685.27 → 517.37 | 2,134.73 → 911.96 | 574.95 → 533.55 | 4,317,117 → 4,164,375 | −77830.2756472904 | 18 |

Other pinned activity was 2.08 → 2.82 equivalent cores for GTR+R4
and 2.19 → 3.16 for LG+R4. The candidate skipped 13,552 of 13,581
ordinary GTR+R4 profiles and 18,042 of 18,108 LG+R4 profiles on the
admitted sweeps. The remaining root scoring includes other search
stages and took 276.12 → 55.24 and 215.24 → 42.45 seconds,
respectively. The endpoint estimates of η were zero in both
pairs.

The installed GNU 13.2 build reproduced the endpoints of the
seven-round-per-stage comparisons. The table reports the matching
outputs of these partial runs, including tests with an η penalty
of 10 and with crown origin and ascertainment disabled.

| Model and options | Shirokane job | Wall s | CPU s | Peak RSS MiB | Evaluations | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135246837 | 164.46 → 138.36 | 481.37 → 362.75 | 459.02 → 409.28 | 873,238 → 863,784 | 24 |
| LG+R4 | 135246841 | 133.72 → 126.74 | 358.35 → 280.18 | 560.10 → 487.34 | 801,736 → 792,577 | 38 |
| GTR+R4, penalty 10 | 135247503 | 179.44 → 146.78 | 453.57 → 336.89 | 459.21 → 398.61 | 873,394 → 863,854 | 24 |
| LG+R4, crown, ascertainment off | 135247504 | 180.34 → 160.90 | 523.11 → 394.02 | 564.69 → 493.07 | 810,244 → 800,917 | 46 |

The protein pair used eight Xeon 6966P-C cores. The other three
pairs used eight EPYC 9654 cores. Other pinned activity was
1.69 → 2.24, 2.28 → 2.08, 2.53 → 2.81 and 1.65 → 2.55 equivalent
cores in table order. All four pairs matched on the fitted tree
with lengths, model, joint, sequence and reconciliation likelihoods,
and the ordered trace apart from its evaluation indices.

| Model | Prototype job | Wall s | Peak RSS MiB | Evaluations | RF to truth |
| --- | ---: | ---: | ---: | ---: | ---: |
| GTR+R4 | 135241173 | 512.26 → 382.14 | 472.46 → 426.25 | 4,115,932 → 3,999,221 | 18 |
| LG+R4 | 135241178 | 981.08 → 700.52 | 579.93 → 534.71 | 4,317,117 → 4,164,375 | 18 |

Jobs 135243275 and 135243279 reran the original complete profiles
for all the roots the screen would have discarded. The audits
completed normally and checked 13,552 DNA profiles across 27
sweeps and 18,042 protein profiles across 36 sweeps. No discarded
profile improved the corresponding incumbent.

Using a matched 340-second DNA search ceiling, the verified
partial output improved by 0.16166419 joint log-likelihood units
and both trees had RF 18 to truth (135243383). The 450-second
protein pair independently verified equal scores and RF 30 to truth
(135243386). Completed work was 2,868,655 → 3,591,414 for DNA and
2,735,388 → 2,876,887 for protein.

For a direct numerical check, the Mac executable evaluated all
503 roots at the nine knots on each fitted seven-round endpoint.
All 9,054 directional scores exactly matched their ordinary root
scores. The upper bounds at the retained root exceeded the native
score at the fitted η by 1.6618 and 2.0469 log units, respectively.

All 111 Mac Release/reference and 78 GNU native CTests passed.
The two focused Mac ASan/UBSan tests passed. The cap regression
checks nine sampled values per candidate, ordinary evaluation
accounting and agreement with the unscreened profile. Both
standing five-method audits matched 560 scientific rows and
336 separately checked aioi fitted states.
[Standing comparison](../five_method_comparison.md)

The signed inputs, commands, binaries, timing records and
inventory-checked output archives are recorded in
`/opt/benchmark/user/local-benchmarks/aioi-20261211-cycle.ubvP0UuG`.
