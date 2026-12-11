# Parallel GTR+R4 branch updates on Linux AArch64

Eligible GCC 13 Linux AArch64 Release builds use the ordered
branch-rescore workers for shared-root updates with four-state,
four-category FreeRate models on trees with at least 4,096 tips
and 128 site patterns. Each worker fills a contiguous range of
sites. The admission check retains the
existing bound on live tip rows and observation representatives for
wide frontiers. The worker team is capped at eight and uses at least
32 patterns per worker. Explicit memory plans use the ordinary path.

## Matched evaluations on eight Shirokane cores

The Kew 4.0 empirical locus 4471 alignment has 10,000 tips and
1,416 nucleotide columns. The simulated X1 B alignment has 10,000
gene copies and 1,536 nucleotide columns. Kew used sequence-only
GTR+R4. X1 B used GTR+R4 DTLX at fixed positive η with ML fitting of
branches and the substitution model. Both comparisons reached an
evaluation ceiling during initialization. Each pair reproduced
the fitted model, likelihood components, output tree bytes and
ordered search trace. X1 B kept unrooted RF 128 to the latent gene
tree. The empirical tree has no reference RF and the two returned
Kew trees have paired RF zero.

| Job | Input | Evaluations | Wall s | Native row preparation s | Process CPU s | Peak RSS MiB |
| ---: | --- | ---: | ---: | ---: | ---: | ---: |
| 135266328 | Kew, prototype | 120,000 | 49.24 → 30.34 | 33.55 → 14.30 | 49.23 → 70.78 | 2482.19 → 2483.62 |
| 135266080 | X1 B, prototype, two repeats per arm | 240,000 | 277.92 → 252.27 | 46.49 → 20.97 | 323.66 → 367.26 | 2730.25 → 2730.62 |
| 135266790 | Kew, integrated | 120,000 | 48.97 → 27.55 | 33.65 → 12.03 | 48.90 → 70.43 | 2482.12 → 2483.62 |
| 135266791 | Simulation B, integrated, two repeats per arm | 120,000 | 41.06 → 35.17 | 12.14 → 6.24 | 59.95 → 69.67 | 1417.81 → 1418.31 |

Kew sequence log-likelihood was −1530261.5400576238. X1 B joint
log-likelihood was −6908240.667817233. The X1 B runs had about
0.19–0.39 equivalent cores of competing activity. Faster wall time
used more total CPU time in both comparisons.

Simulation B has 10,000 copies and 768 nucleotide columns. It
used GTR+R4 DTL, and each arm retained joint log-likelihood
−2884024.203108329 and unrooted RF 120. The reported times are
arm means and RSS is the maximum across repetitions. The installed
build passed 78 native CTests and a targeted reconciliation replay.
The Mac build passed 111 reference CTests and reproduced the
preceding executable byte for byte. The native standing suite
(135266792) matched all 560 scientific rows and all 336 paired
fitted aioi results and ordered traces.

[Standing five-method comparison](../five_method_comparison.md)

## Check against the December 10 published executable

Shirokane jobs 135267091 and 135267092 compared `486674fe` and
`cfad80ce` on the X1 simulations. Each pair shared its inputs,
options, fixed positive η and eight pinned physical cores. The
GTR+R4 runs kept RF 128 and joint log-likelihood −6908240.667817233
at 240,000 evaluations. The LG+R4 runs kept RF 122 and joint
log-likelihood −4269888.597625514 at 239,999 evaluations. Fitted
parameters, rooted tree bytes and ordered search traces matched
within each pair.

| Resource or stage | X1 B GTR+R4, published → December 11 | X1 A LG+R4, published → December 11 |
| --- | ---: | ---: |
| Process wall, s | 770.58 → 241.10 | 1147.68 → 309.47 |
| Process CPU, s | 796.15 → 349.51 | 1173.57 → 648.59 |
| Parameter diagnostics, s | 541.80 → 134.77 | 543.19 → 134.50 |
| Peak RSS, MiB | 2730.06 → 2730.62 | 5530.75 → 5531.25 |

The pairs measure the cumulative changes through `cfad80ce`.
Both reached their evaluation ceilings during initialization.

## Ordered likelihood and derivative trials on AArch64

Eligible FreeRate edge profiles can evaluate two site patterns
at a time with the original per-site state, category and weight
ordering. The ordinary branch path handles exceptional
probabilities and the short-transition cases.

Two opposite-order pairs per model used the empirical 10,000-tip
Kew 4.0 locus 4471 alignment on Shirokane. The eight pinned
cores were unchanged between arms of each benchmark. Each arm
stopped at 120,000 evaluations during initialization. The branch
updates, fitted models, likelihoods, rooted trees with lengths,
ordered traces and paired RF zero matched.

| Job and model | Mean whole wall s | Mean process CPU s | Mean likelihood trials s | Mean derivative trials s | Peak RSS MiB |
| --- | ---: | ---: | ---: | ---: | ---: |
| 135279244 GTR+R4 | 30.74 → 27.25 | 63.27 → 59.55 | 5.32 → 2.95 | 1.68 → 1.05 | 2483.88 → 2483.75 |
| 135279247 LG+R4 | 55.01 → 52.88 | 189.00 → 186.40 | 3.53 → 2.01 | 2.34 → 1.76 | 3496.31 → 3496.31 |

Other activity in the two GTR orders was 0.46 → 0.54 and
2.39 → 1.52 equivalent cores. In LG it was 0.16 → 0.26
and 0.59 → 0.36. Individual comparison windows varied.
In 135278988, Kew GTR wall rose from 29.07 to 30.97 seconds
as other activity rose from 0.79 to 2.11 cores, while process
CPU fell from 66.01 to 59.59 seconds. One additional quiet LG
pair (135279014) took 50.43 → 52.31 seconds with less CPU
and shorter trial phases. On the independent Simulation B
GTR+R4 workload (135279015), matched elapsed was
38.84 → 35.89 seconds and RF 120 was unchanged.

Native build 135278673 passed 78 CTests. The integrated Mac
build passed 111 CTests and independently verified all 560
exact standing records. The first DNA submission referenced a
registry without the Kew DNA entry and stopped before scoring.
The reported DNA measurements use the signed 1,416-column
Kew DNA input or the signed Simulation B cohort.
