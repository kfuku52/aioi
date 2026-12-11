# Parallel branch updates on Apple silicon

## LG+R4 branch updates

Eligible AppleClang 21 arm64 Release builds reuse the ordered
20-state pruning kernel in the persistent site workers. The worker
for a site interval calculates an earlier representative locally
when it is outside that interval. Two-tip rows keep the existing
observed-state shortcut. The implementation uses the ordinary
floating-point controls, eight requested threads, at least 4,096
tips and 128 patterns, and 5–32 changed postorder rows. It requires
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
