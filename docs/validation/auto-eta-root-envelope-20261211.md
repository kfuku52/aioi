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

## Ordered root-profile workers for smaller species trees

The positive-transfer root optimizer can use up to four workers
when the species tree has 31–62 nodes. These workers run the original
root profiles and consume the results in cursor order. The envelope
screen retains its existing eligibility. Zero transfer, explicit
memory ceilings and nondefault inside cache limits retain their
existing behavior.

In Shirokane job 135257639.2, both LG+R4/DTLX arms completed the
ordinary stop on the 502-copy Triphyophyllum family OG0000042 and
501 amino-acid columns. They used the same eight pinned AMD EPYC
9654 cores, input tree and 10,829,318 evaluations. The 72,248
root-eta evaluations, fitted likelihoods, parameters, diagnostics,
branch-labelled trees and ordered traces matched. Paired RF was
zero. The joint log-likelihood was −80,258.4464814963 at eta
0.34316560952037173.

| Root scoring s | Whole wall s | Process CPU s | Peak RSS MiB |
| ---: | ---: | ---: | ---: |
| 171.45 → 63.33 | 1552.10 → 1453.88 | 3732.87 → 3793.27 | 799.93 → 800.36 |

The LG trial ran first. Competing activity was 0.97 → 1.28 core
equivalents.

The 1,503-nucleotide GTR+R4 replay of the same orthogroup
(135257640.1) also reached ordinary stopping in both arms, on
eight pinned EPYC cores. Both completed 61,245,977 evaluations
and 4,784,438 root-eta evaluations. The joint log-likelihood was
−154,285.66222691786, the fitted model and ordered traces matched
and paired RF was zero. Root scoring fell from 6280.32 to 2161.36
seconds. Whole elapsed fell from 10704.99 to 6588.01 seconds,
process CPU rose from 15,619.73 to 16,913.28 seconds and peak RSS
was 602.41 → 625.96 MiB. Competing activity was 2.34 → 1.70 core
equivalents. Branch optimization took 1386.71 and 1386.80 seconds.

The separate seven-round-per-stage replay used ten Triphyophyllum
orthogroups and both GTR+R4 and LG+R4 (135257638). All 20 pairs
returned results. The 19 matched-work pairs verified scores,
trees, fitted parameters and diagnostics. Seven of ten exact
DNA pairs and seven of nine exact protein pairs had lower wall
time. The median reductions were 3.7% and 4.0%. In some families
few root profiles qualified, and whole wall time could vary
with the competing load. The OG0000035 protein pair hit the
2,900-second search ceiling in both arms at different evaluation
counts (1,139,898 → 1,150,750).

The integrated macOS executable passed 111 CTests and reproduced
all 560 standing scientific records. Shirokane AArch64 build
135271123 passed 78 native CTests. Job 135271124 verified all 560
standing rows and all 336 matched fitted states and ordered traces.
The 431-tip LG+R4 AArch64 replication (135271127.10) reached
the ordinary stop at 5,672,723 evaluations in both arms.
Joint likelihood was −49,854.506579450855. The fitted parameters,
tree, diagnostics and ordered trace matched, with paired RF zero.
Whole wall was 3992.62 → 4046.63 seconds, peak RSS was
2090.31 → 2090.25 MiB and competing activity was 1.51 → 2.69
equivalent cores.

The 502-tip, 501-column Triphyophyllum LG+R4 replication on
Neoverse-N1 (135271125.2) also completed the ordinary stop in both
arms. Both used 10,833,891 evaluations, including 73,730 root-eta
trials, and returned joint log-likelihood −80,258.70218569241 at
eta 0.3270894200652973. Fitted model and rate diagnostics, branch
lengths and ordered traces matched. The paired RF was zero.

| Root scoring s | Whole wall s | Process CPU s | Peak RSS MiB | Other activity on pinned cores |
| ---: | ---: | ---: | ---: | ---: |
| 1942.81 → 645.16 | 8278.38 → 6952.56 | 21101.16 → 21417.91 | 799.75 → 808.44 | 2.91 → 2.58 |

Times run from baseline to candidate. The candidate ran first on
the same eight pinned pca22 cores.

## Six-hour GTR+R4 replay on Triphyophyllum OG0000042

Job 135271128.1 used 502 tips, 1,503 nucleotide columns and eight
pinned Neoverse-N1 cores on pca21. Both searches hit the 21,600-second
search deadline. The independent verification reproduced the same tree
with branch lengths, fitted model, diagnostics, eta zero and joint
log-likelihood −154,285.6469945629 in both arms. The paired RF was
zero. RF to the input tree was 636 in both arms.

| Measurement | Baseline | Parallel root profiles |
| --- | ---: | ---: |
| Wall time through reporting, s | 21,609.36 | 21,609.05 |
| CPU time, s | 29,514.37 | 71,612.96 |
| Peak RSS, MiB | 571.50 | 603.19 |
| Average other activity on pinned cores | 2.76 | 0.90 |
| Evaluations through primary stop | 30,165,923 | 30,165,923 |
| Wall through primary stop, s | 3,797.10 | 3,879.46 |
| Additional positive-start wall, s | 17,802.83 | 17,720.46 |
| Additional positive-start evaluations | 3,228,753 | 7,117,010 |
| Additional positive-start final joint log-likelihood | −156,660.60135277844 | −155,639.61434945418 |
| Total search evaluations | 33,394,676 | 37,282,933 |

The positive start used 82% of the allotted search time in each arm.
The primary fit supplied the returned tree and reached its own
`free-rate-small-continuous-gain` stop at the same evaluation in both
arms. Every search trace row through that point matched. The final
summary row recorded the different amount of restart work. The
parallel arm evaluated more restart states and improved the restart's
joint score. The process comparison remains an equal-wall-budget
comparison with variable competing load. Archive and 20 member
hashes, fitted states, and independent paired RF were verified.

### Restart from the fitted 502-tip GTR+R4 tree

An isolated restart experiment on an Apple M2 Max used the primary
tree and fitted substitution model from job 135271128.1. The probe
ran the same branch, substitution, reconciliation and topology
optimizers as the existing positive restart. It skipped the primary
fit and supplied its saved tree. Both restart rates were tested at
initial eta zero and 0.2. The original duplication, transfer and
loss rates were 0.1, 0.1 and 0.2. The four short searches used eight
requested workers and the same 1,700,000-evaluation ceiling.

| Initial DTL rates | Initial eta | Wall s | Peak RSS MiB | Final joint log-likelihood | RF to primary |
| --- | ---: | ---: | ---: | ---: | ---: |
| Fitted | 0 | 35.49 | 857.75 | −154284.24868307626 | 8 |
| Fitted | 0.2 | 44.59 | 801.02 | −154284.26654907240 | 10 |
| Original | 0 | 43.77 | 787.66 | −154278.38040035695 | 22 |
| Original | 0.2 | 50.24 | 826.25 | −154277.90210406476 | 18 |

With the original DTL rates, both restarts also reached
`free-rate-small-continuous-gain` under separate 900-second and
20,000,000-evaluation safety ceilings.

| Initial eta | Evaluations | Wall s | CPU s | Peak RSS MiB | Final joint log-likelihood | RF to primary |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 3,702,769 | 77.54 | 254.86 | 739.95 | −154278.37696406848 | 22 |
| 0.2 | 4,704,068 | 96.73 | 346.78 | 727.13 | −154277.89113273023 | 20 |

Both finished with eta zero. Their joint scores improved on the
primary by 7.27003 and 7.75586. At the equal short budget, resetting
the DTL rates improved the result for either initial eta. RF measures
topology change relative to the primary tree in this empirical family.
The reported time covers only the isolated restart. An end-to-end
comparison with the supplied-tree restart still needs a common host
and starting budget. The probe does not change the released search
schedule. Commands, reports, ordered traces and original input digests
are archived in `trip502-positive-eta-start-control-dec12-mac` in the
December 11–12 benchmark workspace.

### Restart controls on protein and simulated trees

The same isolated restart was run on the simulated 253-tip
GTR+R4 and LG+R4 panels and the 502-tip empirical LG+R4
Triphyophyllum orthogroup. The 253-tip saved trees and fitted
models came from the ordinary stops in jobs 135258901.0 and
135216012.0. The empirical primary fit came from job 135257639.2.
Each arm used eight workers, at most 12 rounds, 1,000,000
evaluations and 150 search seconds. The warm arms used each
saved tree. The supplied-tree control used its original topology.
All four arms for an input shared the fitted substitution model.

| Input | Start | Initial DTL rates | Initial eta | Stop | Wall s | Final eta | Joint log-likelihood | RF to primary | RF to truth |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 253-tip GTR+R4 | Supplied | Original | 0.2 | Round limit | 61.56 | 0.01829 | −118512.87786 | 30 | 28 |
| 253-tip GTR+R4 | Warm | Original | 0.2 | Ordinary | 33.89 | 0 | −118486.81281 | 2 | 16 |
| 253-tip GTR+R4 | Warm | Original | 0 | Ordinary | 28.15 | 0 | −118486.81307 | 2 | 18 |
| 253-tip GTR+R4 | Warm | Fitted | 0.2 | Ordinary | 32.84 | 0 | −118486.81281 | 2 | 16 |
| 253-tip LG+R4 | Supplied | Original | 0.2 | Round limit | 97.62 | 0.11393 | −77919.54383 | 52 | 58 |
| 253-tip LG+R4 | Warm | Original | 0.2 | Ordinary | 90.28 | 0 | −77829.70260 | 2 | 20 |
| 253-tip LG+R4 | Warm | Original | 0 | Ordinary | 85.07 | 0 | −77829.70260 | 2 | 20 |
| 253-tip LG+R4 | Warm | Fitted | 0.2 | Ordinary | 91.15 | 0 | −77829.70260 | 2 | 20 |
| 502-tip LG+R4 | Supplied | Original | 0.2 | Wall ceiling | 151.36 | 0.05085 | −81253.61464 | 530 | — |
| 502-tip LG+R4 | Warm | Original | 0.2 | Wall ceiling | 152.27 | 0.30669 | −80254.87086 | 18 | — |
| 502-tip LG+R4 | Warm | Original | 0 | Wall ceiling | 152.33 | 0.24878 | −80256.54377 | 14 | — |
| 502-tip LG+R4 | Warm | Fitted | 0.2 | Wall ceiling | 152.39 | 0.40780 | −80254.71786 | 16 | — |

Both simulated primary fits had RF 18 to the generating tree.
Warm starts improved their joint log-likelihood by about 0.125
for DNA and 0.573 for protein. The DNA outcomes had RF 16 or 18
to the generating tree. The protein outcomes all had RF 20.
The empirical primary score of −80258.44648 at eta 0.34317
improved by 1.90–3.73 units across the warm controls. All four
empirical arms reached the same search-time ceiling and
completed different numbers of evaluations. End-to-end
comparisons with the existing restart are queued in Shirokane
jobs 135308099 and 135308100.
Commands, input checks and complete records are under
`dtlx-restart-heldouts-dec12-mac` in the December 11–12
benchmark workspace.
