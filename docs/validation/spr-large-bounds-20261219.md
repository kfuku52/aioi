# Screening large DTL neighborhoods with sequence bounds

## Which placements can be dropped

The [sequence upper bound](spr-bounds-20261216.md) applies to every
cut. At η = 0 the large DTL scorer supplies reconciliation scores before
the sequence pass. For a scan with separate rank lists, a placement must
lose on all three lists, miss the joint improvement threshold and lie
outside the exploratory positions. We keep the whole first panel until
the lists have enough entries. A scan that cannot produce a ranked
shortlist needs only the incumbent's threshold. The bound leaves a
10⁻⁵ margin around the decision, wider than the 10⁻⁶ recheck range.
If a panel has no valid DTL score, the sequence pass leaves the placement
eligible and ordinary reconciliation scores it at readout.

The large path needs an unrestricted scan, no explicit memory limit,
at least a million remaining evaluations and a compatible DTL and
sequence workspace. It preserves the placement order and charges each
position once. The bound needs residual and stem rows. We omit
midpoint projections during that pass on uncached blocks. After the
first large panel, up to 8 GiB of projections can be retained on trees
with at least 8,192 tips. Cached blocks store both sets of rows. No
cache is shared across tree or parameter changes.

## Checks on ranked and unranked scans

A native regression compares three 120,000-placement panels on an
8,192-tip GTR+R4 tree against scoring all sites. It checks every
retained score and requires a strict loss at every skipped position,
including panels with thresholds set exactly at the reference score.

A separate diagnostic forced compact ranking on the first 1,600,003
SPR moves of each B simulation. It compared every result with a full
site pass and checked 49 retained entries per case, including their
ordinals. The DNA test dropped 1,439,887 positions and the protein test
dropped 1,439,832. Neither dropped a position meeting its threshold or
changed a surviving score. The ordered records matched a second build
without the filter. The production runs below use the real evaluation
allowances. Their partial unrestricted passes cannot use a final
ranked shortlist.

## Paired Shirokane measurements, December 19, 2026

Build 136510059 used GCC 13.2.0 Release and passed 79/79 native tests.
A was aioi 0.1.57-dev at `87c54b33` with
[sister reuse](spr-sister-reuse-20261219.md). B added the large
sequence bound. SHA-256 prefixes were `4fc7f9fc4c13c1fe` and
`207fe89d718b2aa7`. Both used DTLX at η = 0 with fixed roots. The
integrated build also contains the separate positive-η optimizations
and excludes explicitly budgeted memory from this new path.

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

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | Dominated bounds |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136510060.1 | B DNA | Fixed | AB | 231.94 → 213.40 | 1164.81 → 1051.27 | 4744.56 → 6761.50 | 0.91 → 0.75 | 1.087× | 1600002 |
| 136510060.2 | B DNA | Fixed | BA | 409.99 → 382.07 | 1167.11 → 1057.25 | 4744.06 → 6762.50 | 3.77 → 3.77 | 1.073× | 1600002 |
| 136510062.1 | B AA | Fixed | BA | 287.99 → 241.75 | 1391.65 → 1114.72 | 4892.06 → 11244.88 | 0.55 → 0.55 | 1.191× | 1600001 |
| 136510062.2 | B AA | Fixed | AB | 300.31 → 265.01 | 1368.04 → 1109.77 | 4892.56 → 11246.12 | 0.38 → 0.41 | 1.133× | 1600001 |
| 136510063.3 | X1 B DNA | Fixed | BA | 257.88 → 219.28 | 1361.77 → 1132.71 | 4980.81 → 10980.81 | 0.55 → 0.80 | 1.176× | 1600001 |
| 136510064.4 | X1 A AA | Fixed | AB | 732.18 → 579.32 | 2229.92 → 1495.08 | 6609.56 → 14740.06 | 3.48 → 3.56 | 1.264× | 1599996 |
| 136510065.5 | B DNA | ML | AB | 300.18 → 282.87 | 896.43 → 895.59 | 2012.75 → 2012.75 | 1.08 → 1.43 | 1.061× | 0 |
| 136510066.6 | B AA | ML | BA | 602.31 → 606.51 | 2527.76 → 2533.00 | 3425.94 → 3425.94 | 0.79 → 0.92 | 0.993× | 0 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,826,536.055668 | -36,424.599648 | -2,862,960.655315 | 2 | 118 |
| B AA | Fixed | -1,306,779.313889 | -36,424.599545 | -1,343,203.913433 | 2 | 118 |
| X1 B DNA | Fixed | -6,952,927.278987 | -37,993.804422 | -6,990,921.083410 | 2 | 126 |
| X1 A AA | Fixed | -4,343,776.212014 | -38,120.547321 | -4,381,896.759336 | 2 | 120 |
| B DNA | ML | -2,792,101.087130 | -36,416.474044 | -2,828,517.561174 | 56 | 68 |
| B AA | ML | -1,281,608.703766 | -36,416.474083 | -1,318,025.177849 | 56 | 68 |

## Interpretation

All 16 runs stopped at the stated evaluation caps. No arm was missing,
failed or timed out. These times include preparation, any initial fitting,
NNI, SPR and final verification. They are partial searches. All eight pairs
had identical trees including branch lengths, models, component scores and
ordered traces. The unrooted RF distance within each pair was zero.
Independent full-site score replays agreed within 5.59 × 10⁻⁹.

In the six fixed comparisons the bound stopped the sequence calculation
early for 1,599,996 to 1,600,002 of 1,600,003 placements. The all-site
checks and the final rankings still use the surviving scores. The six
wall reductions ranged from 6.8% to 20.9%, with lower CPU in all six.
Peak RSS reached 14,740 MiB, up to 8,131 MiB above the matching control.
There was appreciable competing work, especially on jobs 136510060.2
and 136510064.4.

Both short ML cases reached SPR with less than a million evaluations
remaining. Neither used the bound. The apparent 5.8% DNA saving and
0.7% protein increase therefore give no evidence for the new path.

The integrated Release build on Apple M2 Max also repeated both B
fixed workloads. Component scores, ordered traces, final models and
trees matched the unfiltered sister-reuse control. This host had
another analysis in progress.

## Longer ML checks

Four additional pairs using the same binaries, two per B alignment
with opposite orders, allow 5,020,000 evaluations, three rounds and
4,400 s per arm. At 20:19 JST all four pairs were still running
(136511930.1, 136511932.2, 136511933.3 and 136511934.4).
