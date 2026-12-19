# Parallel evaluation of uncached DTLX rate trials

## Scope

During parameter fitting the non-incumbent DTLX trials with positive
transfer can evaluate independent postorder intervals concurrently.
The worker team stops at eight. Each worker has its own rate solver,
reads the same species observations and writes a disjoint set of
internal rows. The caller scores the connecting nodes in postorder
after all workers finish. The two levels of rows needed for X1
rotations are retained across interval boundaries. The per-node
evaluation order stays fixed. The η = 0 case omits rotation terms.

This applies to rooted undated constant-rate DTLX with at least
8,191 gene tree nodes, the existing positive-transfer tree-solver
guard (511–2,047 species-tree nodes), nearest rounding, eight or more
requested fit workers and no explicit memory budget. The incumbent,
gradient evaluations and score cache hits retain their existing
paths. A resource shortage starting a team leaves the serial
evaluation available. Numerical errors propagate.

## Experiments

The [paired study](../../benchmarks/streamed_spr/parallel_rate_20261220.json)
uses simulation B, 10,000 tips in 1,000 species, 768 nucleotides or
256 amino acids. Each A/B pair ran sequentially in the same Shirokane
allocation on eight bound Neoverse-N1 cores with GCC 13.2 Release,
aioi 0.1.57-dev, December 20 JST. A used the original single-worker
cold trial and B the parallel trial. The time cap was 4,300 seconds
per arm. Other cores estimates competing load. RSS is per process.
The objective is joint log likelihood. RF compares unrooted splits.

The six-round test estimates substitution and DTL parameters, with
fixed root and branch lengths, NNI moves and η fixed at 0.35 for
GTR+R4 or 0.45 for LG+R4. These are capped timings. Both arms in a
pair completed the same number of likelihood evaluations.

### Positive transfer fit

Build 136553905, 4/4 pairs verified. Binary prefixes `e197d79e6cf81949` → `b5c34dcbbfff6525`.

| Job | Input | Order | Wall s | CPU s | DTL fit s | Peak MiB | Other cores | Joint log L | RF truth | RF pair |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136555110.1 | B DNA | AB | 1,066.55 → 810.82 | 2,042.71 → 2,038.56 | 347.66 → 92.92 | 10,699.19 → 9,752.75 | 2.97 → 2.86 | -2,867,165.23533417 | 110 | 0 |
| 136555111.2 | B DNA | BA | 1,041.16 → 802.35 | 1,932.43 → 1,942.50 | 345.30 → 102.36 | 10,685.25 → 9,689.44 | 1.45 → 1.05 | -2,867,165.23533417 | 110 | 0 |
| 136555113.3 | B AA | AB | 1,613.15 → 1,355.94 | 3,636.37 → 3,622.85 | 350.54 → 96.60 | 6,903.50 → 6,921.88 | 1.71 → 1.87 | -1,316,783.73873209 | 108 | 0 |
| 136555116.4 | B AA | BA | 1,581.21 → 1,318.34 | 3,631.27 → 3,622.77 | 347.63 → 93.14 | 6,931.50 → 6,921.06 | 0.67 → 0.53 | -1,316,783.73873209 | 108 | 0 |


The other panel uses automatic η, branch optimization and adaptive
SPR. Its evaluation limit stops in the initial search before DTL
rate fitting. It checks the unchanged path and cannot establish a
rate-fit speedup.

### Pre-fit controls

Build 136553905, 4/4 pairs verified. Binary prefixes `e197d79e6cf81949` → `b5c34dcbbfff6525`.

| Job | Input | Order | Wall s | CPU s | DTL fit s | Peak MiB | Other cores | Joint log L | RF truth | RF pair |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 136553906.1 | B DNA | AB | 412.04 → 407.48 | 1,144.45 → 1,140.45 | 0.00 → 0.00 | 2,021.69 → 2,021.31 | 0.41 → 0.53 | -2,828,277.15623585 | 54 | 0 |
| 136553907.2 | B DNA | BA | 420.17 → 396.31 | 1,171.53 → 1,170.41 | 0.00 → 0.00 | 2,020.50 → 2,020.88 | 0.51 → 0.44 | -2,828,277.15623585 | 54 | 0 |
| 136553908.3 | B AA | AB | 932.11 → 914.87 | 4,598.09 → 4,589.36 | 0.00 → 0.00 | 3,505.88 → 3,505.44 | 0.60 → 0.72 | -1,317,869.07823900 | 66 | 0 |
| 136553909.4 | B AA | BA | 794.87 → 795.56 | 4,608.86 → 4,604.01 | 0.00 → 0.00 | 3,505.44 → 3,507.44 | 0.17 → 0.19 | -1,317,869.07823900 | 66 | 0 |


Both arms of every verified pair produced identical likelihoods,
trees including lengths, fitted parameters and ordered search traces.
Independent evaluation of the distinct endpoints differed by at
most 1.16e-09 log units. CPU time includes overlapping worker effort.
The benefit is in elapsed time. The two DNA measurements took
1,066.55 → 810.82 s and 1,041.16 → 802.35 s. The protein pairs took 1,613.15 →
1,355.94 s and 1,581.21 → 1,318.34 s. These runs do not
establish a runtime for a converged SPR analysis.

## Verification

Apple Release passed 113/113 tests with Python references enabled.
The [five-method run](../five_method_comparison.md) verified all
560 scientific records and 336 fitted states and ordered traces.
The Arm pilots passed 79/79 native tests. A 4,096-tip, 256-species
rate regression checks the η = 0 and η = 0.3 paths, worker count,
budget, fitted rates and agreement with a direct evaluation. The
integrated version omits the level schedule for the eight-worker
path and handles worker allocation failures. The
[ordinary ML panel](ordinary-ml-10000-20261219.md) tracks the
integrated search separately.
