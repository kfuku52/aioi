# Sharing reconciliation scores for sister tips

## Scope and correctness

Two sister leaves mapped to the same species have identical DTL inside
rows. Pruning either yields the same residual reconciliation for every
legal target. As targets, the two leaves share a parent and the opposite
child has the same row. The large-tree DTL scorer groups these moves in
a block and remembers the most recent cut per target across blocks.
A cache belongs to one fixed tree and model. A cancelled block cannot
publish incomplete values. A run with an explicit memory budget omits
this cache.

The substitution likelihood still depends on the actual tips, their
branch lengths and their sequences. The search consumes every score
in the original order. A unit test checks both kinds of symmetry,
mixed blocks, cancellation, score reuse across blocks and comparison
with direct reconciliation. In a separate 10,000-tip B DNA diagnostic,
all of the first 400,003 DTL placement scores agreed exactly with the
unshared path, with 136,963 reuses.

## Paired Shirokane measurements, December 19, 2026

Build 136508684 used GCC 13.2.0 Release and passed 79/79 native tests.
Both programs were aioi 0.1.57-dev. A was `87c54b33` and B added
sister reuse. Their SHA-256 prefixes are `fb39626a05779553` and
`4fc7f9fc4c13c1fe`. The separate zero-transfer and zero-loss change in
`21dcd107` is inactive here. All runs used DTLX with η fixed at zero
and a fixed root.

The [workloads](../../benchmarks/streamed_spr/large_freerate_20261219.json)
cover 10,000 tips and 1,000 species. B contains 768 nt or 256 amino
acids. X1 B has 1,536 nt and X1 A has 768 amino acids. Each entry
specifies input digests and the arguments for `aioi infer`. Run each
arm in a separate directory, creating the listed JSON sidecar when
required. DNA uses GTR+R4 and amino acids use LG+R4. The fixed runs
used D/T/L of 0.1/0.1/0.2 and substitution parameters from the B
starting-value study. The ML runs refitted the parameters and branches.

Each pair ran serially on the same eight physical Neoverse-N1 cores.
Other cores estimates the average number of assigned cores busy with
other work. Speed ratio is A wall time divided by B wall time.
Fixed runs allowed 1,620,000 evaluations, one round and 2,400 s.
ML runs allowed 1,500,000 evaluations, three rounds and 4,400 s.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | Sister reuses |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136509514.1 | B DNA | Fixed | AB | 236.52 → 214.13 | 1649.55 → 1157.57 | 4742.75 → 4744.56 | 0.03 → 0.03 | 1.105× | 531420 |
| 136509514.2 | B DNA | Fixed | BA | 245.91 → 216.32 | 1648.79 → 1160.09 | 4742.88 → 4744.75 | 0.09 → 0.24 | 1.137× | 531420 |
| 136509515.1 | B AA | Fixed | BA | 317.70 → 269.07 | 1876.79 → 1378.39 | 4890.81 → 4891.88 | 0.26 → 0.41 | 1.181× | 531420 |
| 136509515.2 | B AA | Fixed | AB | 301.76 → 270.89 | 1897.86 → 1396.57 | 4890.69 → 4892.56 | 0.49 → 0.75 | 1.114× | 531420 |
| 136509516.3 | X1 B DNA | Fixed | BA | 280.48 → 245.27 | 1833.44 → 1348.07 | 4978.75 → 4980.56 | 0.33 → 0.64 | 1.144× | 523813 |
| 136509517.4 | X1 A AA | Fixed | AB | 443.96 → 401.76 | 2574.20 → 2149.16 | 6607.56 → 6609.06 | 0.57 → 0.87 | 1.105× | 491396 |
| 136509518.5 | B DNA | ML | AB | 311.42 → 308.72 | 1063.28 → 901.92 | 2012.19 → 2012.69 | 0.87 → 1.15 | 1.009× | 166259 |
| 136509519.6 | B AA | ML | BA | 649.00 → 627.93 | 2694.40 → 2504.62 | 3425.06 → 3425.81 | 0.22 → 0.14 | 1.034× | 180347 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,826,536.055668 | -36,424.599648 | -2,862,960.655315 | 2 | 118 |
| B AA | Fixed | -1,306,779.313889 | -36,424.599545 | -1,343,203.913433 | 2 | 118 |
| X1 B DNA | Fixed | -6,952,927.278987 | -37,993.804422 | -6,990,921.083410 | 2 | 126 |
| X1 A AA | Fixed | -4,343,776.212014 | -38,120.547321 | -4,381,896.759336 | 2 | 120 |
| B DNA | ML | -2,792,101.087130 | -36,416.474044 | -2,828,517.561174 | 56 | 68 |
| B AA | ML | -1,281,608.703766 | -36,416.474083 | -1,318,025.177849 | 56 | 68 |

## Interpretation

All eight pairs returned identical component scores, fitted models,
branch-labelled trees and ordered search traces. Pairwise RF was zero.
Independent all-site evaluations at the reported parameters agreed
within 5.59 × 10⁻⁹ for all scores. The two RF columns count unrooted
splits. Only the simulations supply a known generating tree.

Of the 1,600,003 SPR placements in each fixed run, 491,396 to 531,420
used a shared reconciliation score. Wall time fell by 9.5–15.3% in
these six pairs. Peak RSS grew by less than 2 MiB. In the two ML runs
the wall reductions were 0.9% and 3.2%. Both had lower CPU times,
though a single pair per model gives little information on run-to-run
variability. Positive η uses another scoring path.

The first eight attempts (jobs 136508686.1–.2, 136508688.1–.2 and
136508689.3 through 136508692.6) failed in the comparison script.
A local variable shadowed the starting tree during RF calculation.
We excluded all eight incomplete pairs and retried the full design
using the original binaries after repairing the script. All 16 retry
runs stopped at their evaluation limits. None timed out, failed or was
missing. These are partial searches. The reported times include
initial fitting, NNI, SPR and final verification as applicable.
