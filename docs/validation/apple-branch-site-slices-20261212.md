# Parallel branch updates on Apple silicon

## LG+R4 branch updates

Eligible AppleClang 21 arm64 Release builds reuse the ordered
20-state pruning kernel in the persistent site workers. The worker
for a site interval calculates an earlier representative locally
when it is outside that interval. Two-tip rows keep the existing
observed-state shortcut. The implementation uses the ordinary
floating-point controls, eight requested threads, at least 4,096
tips and 128 patterns. The original implementation admitted 5–32 changed postorder rows. It requires
the shared native root workspace and default memory policy.

Simulation B has 10,000 gene copies and 256 amino-acid columns.
The signed alignment and tree use fixed eta zero with LG+R4 DTLX.
The Kew 4.0 locus 4471 alignment has 10,000 taxa and 472 columns.
It uses sequence-only LG+R4. Both workloads optimize branch lengths
and substitution parameters. All runs used eight requested threads
on the same M2 Max. The first two pairs toggled the path in the same
executable. The installed binaries repeated the pairs in reverse order.
Each row shows baseline followed by sliced pruning.

| Pair and execution order | Dataset | Evaluations | Whole wall s | Branch sweep s | Coordinate verification s | Process CPU s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Same executable, baseline first | Simulation B DTLX | 619,999 | 136.12 → 95.49 | 78.30 → 38.14 | 59.74 → 19.06 | 478.49 → 506.35 | 3809.34 → 3222.11 |
| Same executable, candidate first | Kew 4471 sequence-only | 810,000 | 342.50 → 292.39 | 280.69 → 231.76 | 238.59 → 190.63 | 707.18 → 719.16 | 4511.42 → 4509.28 |
| Installed binaries, candidate first | Simulation B DTLX | 619,999 | 138.34 → 97.31 | 79.98 → 38.89 | 61.02 → 19.25 | 481.02 → 508.48 | 3804.70 → 3208.28 |
| Installed binaries, baseline first | Kew 4471 sequence-only | 810,000 | 341.45 → 295.16 | 280.05 → 234.10 | 238.02 → 192.51 | 706.65 → 721.80 | 4502.23 → 4509.00 |

All eight runs reached the evaluation ceiling during initialization,
with zero topology candidates. Fitted substitution parameters,
likelihood components, branch-length tree bytes, work counts and
ordered search traces matched by dataset. Simulation B retained
54,695 branch updates, RF 42 to the generating tree and joint
log-likelihood −1,304,443.9120009842. Kew retained 44,726 branch
updates, RF 0 to the starting tree and sequence log-likelihood
−580,829.4408670099. The scans quantify initialization under a fixed
evaluation budget.

An independent 4,096-tip, 137-pattern LG+R4 control with one zero-rate
category activated the branch workers and reproduced the serial tree,
likelihood bits, branch updates and search trace. The actual installed
Release/reference build passed 111 CTests. The five-method audit
verified 560 runs, 1,120 RF values and 336 exact paired fitted results
and ordered traces.

The timing and verification records are in `apple-lg-branch-slices-dec12-mac`
and `apple-lg-branch-slices-product-mac` in the December 11–12 benchmark
workspace. [Kew inputs](../../benchmarks/cpu_budget_r4/kew_4471_suite.json)
· [Standing five-method comparison](../five_method_comparison.md)

## GTR+R4 branch updates

Eligible four-state FreeRate branches use the existing ordered DNA
pruning and sibling-projection kernels. Large changed frontiers
use the existing bounded representative scratch and tip-observation
slots. At the tested eight-thread setting, both 10,000-tip pairs
reached their evaluation ceilings during initialization. Simulation
B used 768 nucleotide columns and fixed eta zero with DTLX. Kew 4471
used sequence-only ML with 1,416 nucleotide columns and 1,414
patterns. The prototype used one executable and changed the maximum
frontier eligible for slicing. The installed pairs reversed the
prototype order and used distinct Release binaries.

| Pair | Dataset | Evaluations | Whole wall s | Branch sweep s | Coordinate verification s | Process CPU s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Prototype, up to 32 rows | Kew 4471 sequence-only | 810,000 | 122.61 → 109.42 | 103.67 → 90.49 | 81.07 → 67.83 | 206.37 → 212.67 | 3167.30 → 3164.05 |
| Prototype, up to 32 rows | Simulation B DTLX | 650,000 | 50.79 → 41.22 | 29.04 → 19.61 | 17.84 → 8.33 | 156.69 → 164.69 | 2010.16 → 2021.08 |
| Prototype, deeper rows | Kew 4471 sequence-only | 810,000 | 122.61 → 67.94 | 103.67 → 48.39 | 81.07 → 25.48 | 206.37 → 228.84 | 3167.30 → 3183.11 |
| Installed, baseline first | Kew 4471 sequence-only | 810,000 | 124.38 → 67.60 | 104.97 → 48.52 | 82.10 → 25.32 | 208.66 → 227.08 | 3174.84 → 3186.92 |
| Installed, candidate first | Simulation B DTLX | 650,000 | 51.62 → 41.70 | 29.28 → 19.80 | 18.02 → 8.14 | 155.25 → 164.02 | 2026.52 → 2019.86 |

The full fitted substitution models, evaluation counts, diagnostics,
branch-length trees and search traces matched by dataset. Simulation
B retained 43,623 branch updates, RF 22 to the generating tree, and
joint log-likelihood −2,815,276.137518843. Kew retained 45,634 branch
updates, RF 0 between the final trees and to the starting tree, and
sequence log-likelihood −1,523,806.1386974766. In the starting tree,
12,160 of 19,998 edges were deeper than 32 nodes and the deepest
leaf was at depth 81. Simulation B had maximum leaf depth 24.

The ordered four-state kernels matched state and scale bits over
304,800 synthetic site-category rows with singleton, ambiguous and
zero-rate observations. On a 4,096-tip, 137-pattern synthetic tree
with a deep spine, the installed branch workers used four workers
and matched all 2,600 evaluations, 82 branch updates, score bits,
branch lengths and trace. The LG+R4 control also matched the serial
fit. The Release/reference build passed 111 CTests and the standing
audit verified all 560 fits with 336 exact paired fitted states and
ordered traces.

The raw timing records are under `apple-gtr-branch-slices-dec12-mac`
and `apple-dna-branch-slices-product-mac` in the December 11–12
benchmark workspace. [Standing five-method comparison](../five_method_comparison.md)

### Held-out GTR+R4 locus

Kew 4.0 locus 4691 (TL17) has 10,000 taxa and 552 nucleotide
columns, all distinct site patterns. The median depth was 33
and 10,566 of 19,998 edges were deeper than 32. The installed
build ran first on the same Apple M2 Max with eight requested
threads and the registered starting tree. It reached 549,999
evaluations in 14.92 seconds, compared with 27.91 seconds for the
preceding build. Branch optimization took 27.07 → 14.08 seconds.
Process CPU was 27.89 → 36.79 seconds and peak RSS was
1724.78 → 1726.78 MiB. Both retained 33,781 branch updates,
sequence log-likelihood −690,863.0679301488 and RF 0 to the
starting tree. The fitted model, branch lengths, diagnostics and
trace matched. Both reached the evaluation ceiling in
initialization. [Registered TL17 inputs](../../benchmarks/cpu_budget_r4/kew_4691_suite.json)

## Deeper LG+R4 branch frontiers

The Apple branch workers now cover up to 96 changed rows when
those rows fit the bounded observation workspace. The preflight
counts the observations the pending rows can hold before dispatch.
Both Kew 4.0 alignments have 10,000 taxa and use sequence-only
LG+R4 with eight requested threads. Loci 4471 and 4757 have 472
and 195 amino-acid columns and maximum starting depths of 81
and 98. Both use the same registered tree and alignment within
each pair. All rows compare the original 32-row limit to the
wider frontier.

| Pair | Evaluations | Whole wall s | Branch sweep s | Process CPU s | Peak RSS MiB | RF to start |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kew 4471, prototype wide first | 810,000 | 296.68 → 166.51 | 234.72 → 104.67 | 726.21 → 780.92 | 4503.19 → 4515.06 | 0 |
| Kew 4471, installed narrow first | 810,000 | 302.22 → 162.60 | 240.12 → 101.93 | 730.27 → 776.41 | 4507.62 → 4495.95 | 0 |
| Kew 4757, held-out prototype narrow first | 550,000 | 113.57 → 39.44 | 111.75 → 37.72 | 117.15 → 151.16 | 2849.14 → 2841.62 | 0 |

Each pair matched fitted parameters, likelihoods, branch-length
trees, diagnostics, RF and ordered search traces. Kew 4471
returned sequence log-likelihood −580,829.4408670099 and Kew
4757 returned −216,833.54474543265. Every run reached its
initialization evaluation ceiling with zero topology candidates.
A 4,096-tip deep-tree LG control
reproduced every scored branch update and exercised the parallel
path. The Release/reference build passed 111 CTests and the
standing audit verified 560 fits.

[Registered 4757 data](../../benchmarks/cpu_budget_r4/kew_4757_suite.json)
· [Standing five-method comparison](../five_method_comparison.md)


## LG+R4 outside messages on Apple silicon

The branch-profile workspace uses the existing ordered propagation
kernel for eligible large LG+R4 fits. The kernel writes complete
rows without clearing the old vector first. When an internal
sibling has at least two sites per distinct pattern on average,
its transition product is computed once per representative.
The parent-side likelihood and scale still use the individual
site values. The Arm reduction preserves the verified AppleClang
operation order.

Both Kew loci have 10,000 taxa, with 472 and 195 amino-acid
positions respectively. The sequence-only ML jobs used eight
requested threads, fitted branch lengths and reached evaluation
ceilings during initialization. Times show reference followed by
the combined path. The first and third rows toggle the path in
one binary. The second row uses separate Release binaries.

| Pair | Evaluations | Whole wall s | Outside preparation s | Branch sweep s | Process CPU s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Kew 4471, candidate first | 810,000 | 156.69 → 151.42 | 20.52 → 14.11 | 103.74 → 97.18 | 719.22 → 715.51 | 5723.20 → 5689.09 |
| Kew 4471, installed baseline first | 810,000 | 153.74 → 150.21 | 19.80 → 14.09 | 101.03 → 96.96 | 714.30 → 710.85 | 5724.78 → 5976.16 |
| Kew 4757, held-out baseline first | 550,000 | 40.62 → 38.74 | 5.20 → 3.53 | 38.59 → 36.96 | 152.45 → 151.24 | 2858.12 → 2849.02 |

Every pair matched the likelihood, model, fitted branch lengths,
ordered trace and evaluation counts, with paired RF zero. Direct
state and scale comparisons reproduced the original AppleClang
arithmetic at `-O2` and `-O3`, across nine repeated-pattern sibling
fixtures and eight 20-state propagation fixtures at each setting.
The fixtures include zero-rate and mixed observation cases. The
installed Release/reference build passed 111 CTests and reproduced
all 560 standing scientific results, including the 336 fitted
models and ordered search traces.

[Standing five-method comparison](../five_method_comparison.md)


## GTR+R4 edge-profile assembly

Eligible Apple arm64 branch profiles use the existing specialized
four-state assembly. It reads the certified inside and outside
rows and accumulates spectral projections in the original input
state order. The default requires eight requested threads,
4,096 or more tips, 128 or more patterns and the ordered native
branch workspace under the default floating-point controls.

Both 10,000-tip workloads reach initialization evaluation limits.
Simulation B is 768 nt GTR+R4 DTLX at fixed eta zero. Kew 4471
has 1,416 nt and uses sequence-only GTR+R4. Both fit branch
lengths and substitution parameters. The installed arm order
reverses the single-executable prototype comparisons.

| Pair | Dataset | Evaluations | Whole wall s | Outside and profile assembly s | Branch sweep s | Process CPU s | Peak RSS MiB |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Prototype | Kew 4471 sequence-only | 810,000 | 67.59 → 64.62 | 11.61 → 8.60 | 48.38 → 45.76 | 228.71 → 223.92 | 3178.19 → 3190.20 |
| Prototype | Simulation B DTLX | 650,000 | 42.01 → 40.28 | 6.04 → 4.41 | 20.22 → 18.58 | 162.56 → 162.93 | 2025.28 → 2010.84 |
| Installed | Kew 4471 sequence-only | 810,000 | 67.35 → 65.04 | 11.23 → 8.74 | 48.17 → 46.10 | 227.02 → 225.67 | 3160.50 → 3165.38 |
| Installed | Simulation B DTLX | 650,000 | 41.51 → 40.39 | 5.79 → 4.41 | 19.95 → 18.45 | 162.05 → 164.53 | 2006.00 → 2009.11 |

All pairs reproduced the same fitted models, branch-length trees,
RF, likelihoods, diagnostics and ordered traces. Simulation B
retained RF 22 to truth and joint log-likelihood −2,815,276.137518843.
Kew retained RF 0 to its starting tree and sequence log-likelihood
−1,523,806.1386974766. In 16 synthetic controls the AppleClang
`-O2` and `-O3` specialization reproduced the coefficients bit for
bit, including compact observations and ambiguous rows. The
installed reference-enabled Release build passed 111 CTests
and the independent audit verified 560 standing runs and
336 fitted states and ordered traces.

[Standing five-method comparison](../five_method_comparison.md)
