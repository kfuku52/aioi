# Ordered DTLX root profiles at 10,000 tips

## Scope and work accounting

The parent is `b4babeb4`, aioi 0.1.58-dev. These measurements use
constant undated DTLX. The two simulated root fixtures and two separate
ML fixtures have 10,000 gene tips in 1,000 species. All four input
inventories match the [registered hashes](../../benchmarks/spr_policies_20261216/suite.json).
Only input identities carry over from that experiment.

Eight workers can run ordered pairs of adjacent roots on eligible
8,192–16,384-tip trees. The backend requires 511–2,047 species-tree
nodes, positive transfer, the optimized tree solver and its convergence
guard. The CLI selects this path for constant DTLX with four FreeRate
categories, no invariant category, default caches, no MAD weighting,
no explicit CPU or memory limit, and a free root η. The worker cache
retains η-independent leaves and cherries by ordered shape and expensive
internal clades by direction and η.

When the contraction bound is below 0.8, rounding is to nearest, the
allowance covers 64 trials per root and at least 900 wall seconds
remain (or no deadline applies), the workers can construct a shared
profile envelope. The 32 interior knots are equally spaced in the
arcsine coordinate, with the two endpoints moved to 0.00001 and
0.99999. The existing positive-history bound uses a secant in logit
coordinates after lifting by the maximum mixture degree. Exterior
intervals use the endpoint factor bound. The test includes the maximum
prior on each interval and leaves a one-log-unit numerical margin.
Nonfinite bounds keep the ordinary profile. The safety margin is empirical.
There is no interval-arithmetic proof for floating-point roundoff.

Only the incumbent and earlier roots' guaranteed starting trials can
raise the cutoff. The grid never supplies a new optimizer start.
The current η, 0, 0.2, 0.5, 1 and a distinct optional hint are
evaluated across all roots. Each survivor uses these columns in the
original order and runs the same bounded Brent search. A skipped
root charges 32 knots plus its distinct starts. A survivor charges
32 knots plus the ordinary profile count. Results are consumed in
the original root order. Logical evaluation counts therefore increase
even when elapsed time falls. A small allowance disables the grid.

The later candidate refinement has a separate fixed-η task. A private
worker shares directional rows among nearby proposals in the same
DTL rate generation. Its cache keys encode the ordered child shapes
and mapped species. Changing η discards the cache. A missing child
token prevents ancestral reuse. Rows have a 384 MiB allocation target
in addition to transient directional storage, worker and observation
memory. The ordinary cursor still checks every potential improvement.
The standard measurement of peak RSS includes the complete process.

## Fixed-tree results

Set the duplication, transfer and loss propensities to 0.1, 0.1, 0.2,
detection to one and the initial η to 0.35 for DNA and 0.45 for protein.
The sequence model, branch lengths and unrooted topology remain fixed.
The root traversal has 19,997 edges. Each run has a 2,000,000-evaluation
allowance. The selected edge was the second edge in both native traversals.

| Simulation | Sites | Brent profiles | Skipped | Charged trials | η | Reconciliation log likelihood | Joint log likelihood |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| X1 B, GTR+R4 | 1,536 | 11 | 19,986 | 739,977 | 0.4734830907 | −37053.886448 | −7098533.872800 |
| X1 A, LG+R4 | 768 | 9 | 19,988 | 739,970 | 0.5329159125 | −37058.179293 | −4390034.931707 |

On Apple M2 Max, all 20 retained profiles matched a fresh scalar replay
with the parent source in η, sequence, reconciliation and joint scores,
completion and ordinary trial count. Changing the worker assignment
from all edges to survivors left both 19,997-row score files identical.
The large-tree scalar replays did not include every omitted edge.

An additional diagnostic lowered the tree-size dispatch threshold in a
temporary copy of the worker pool. On 81 gene tips, 256 species and
159 root positions, the ordinary, penalized-with-hint and duplicate-start
cases pruned 154, 154 and 156 roots. Exhaustive scalar scans selected
the same best root, η and objective in all three cases. All surviving
individual profiles agreed. This diagnostic exercised the scheduling
and bounds at reduced size and did not alter the production threshold.

A separate check with the final Release library evaluated all roots
at the fitted η and at the 31 midpoints in the transformed coordinate.
The 639,904 checks per fixture selected the same edge at the fitted η.
The highest omitted score across these values was 11.5460 log units
below the winner for DNA and 10.8297 below it for protein. These
samples supplement the bound and the exact replays.

DendroPy RF against simulation truth was 128/19,994 and 122/19,994
unrooted for DNA and protein, respectively, unchanged from the supplied
tree by construction. Rooted RF went from 128 to 130 and from 122 to
124 out of 19,996. A higher fitted likelihood need not recover the
simulated root. This comparison measures rerooting only.

## Shirokane

All Shirokane runs used GCC 13.2.0 Release and eight bound physical
cores in `mjobs.q`. Jobs used local XFS scratch. GNU time measured
elapsed seconds and process peak RSS. The nodes were shared. Use
each paired comparison on its own node and treat the single timings
as observations. Hardware differs across rows.

| Input | Job and CPU | All edges / planned | Root loop s | Process s | Peak GiB |
| --- | --- | ---: | ---: | ---: | ---: |
| X1 B, GTR+R4 | 136585649.1, Xeon 6966P-C | 19,997/19,997 | 148.56 | 154.43 | 4.47 |
| X1 A, LG+R4 | 136585649.3, EPYC 9654 | 19,997/19,997 | 252.63 | 262.76 | 7.19 |

Both complete scans selected the same root and set of survivors as
the Mac. Across the retained profiles the maximum absolute differences
between those platforms were below 1.2e-11 in η, 8e-12 in reconciliation
log likelihood and 2e-9 in joint log likelihood. Timings cover one
fixed-topology scan. The ML search may repeat it under new rates.

### Ordered parallel work before screening

Job 136585113 compared the first 16 roots in order, starting with
the parent on one worker, then the eight-worker implementation with
its directional retention policy. The 1,000,000 allowance disabled
the grid. The same job also used a 2,000,000 allowance for a whole
scan followed by a parent scalar replay of every retained root.
The runs share a node within each row and use a fixed order. Other
processes were active on the reserved CPU set during the scalar arms.

| Input | CPU | Parent s | Parallel s | Ratio | Parent / parallel peak GiB | Additional whole scan s |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| X1 B, GTR+R4 | EPYC 9654 | 684.48 | 94.34 | 7.26× | 2.73 / 3.89 | 312.01 |
| X1 A, LG+R4 | Xeon 6966P-C | 406.46 | 56.91 | 7.14× | 5.45 / 6.75 | 160.93 |

Both 16-row files matched the corresponding parent byte for byte.
The two scans charged 212 and 233 ordinary profile trials for the
respective prefixes. The subsequent replay matched all 11 and 9
retained roots on the same hosts. The prefix ratios are descriptive,
with no estimate of the speedup for a complete unpruned scan.

### Reuse after NNI

In job 136585649 a fresh directional table alternated with a
cache shared across six topologies, starting with the supplied tree
and then five NNI placements spaced 59 moves apart in native order.
The fixed η was 0.35 for DNA and 0.45 for protein. Both directional
paths use up to four join lanes inside the eight-core allocation.
Each arm timed the table call. All 119,982 scores per input matched
exactly, including cold construction. The total process peaks for
the two-arm probes were 3.28 GiB on DNA and 6.02 GiB on protein.

| Input | Fresh total s | Shared total s | Reduction | Faster tables |
| --- | ---: | ---: | ---: | ---: |
| X1 B, GTR+R4 | 41.66 | 33.68 | 19.2% | 5/6 |
| X1 A, LG+R4 | 133.73 | 116.53 | 12.9% | 3/6 |

Cold construction and some individual protein tables cost more.
The reductions refer to the six-table totals. They cannot be
multiplied by the prefix ratios to predict end-to-end speed.

### Full ML jobs

The two inputs to job 136585987 share the same simulated B gene
tree, with separate alignments of 768 nucleotides and 256 amino acids.
A separate Mac diagnostic used the same fixed propensities and
starting η values as for the X1 fixtures. Both 19,997-edge scans
retained five roots and selected the third edge at η ≈ 0.04138533.
All ten profiles matched the scalar parent. The rooted and unrooted
RF counts against simulation truth were both 120 before and after
the scan. The two process times were 123.75 and 132.02 seconds under
variable local load. These runs used the final accounting build.
The two alignments provide one additional starting topology. At 10:32 JST on December 20, 2026,
the DNA run was in `dtlx_eta0_boundary` round 19 after 938 s and
the protein run was in `dtlx_eta0_boundary` round 10 after 583 s. Neither
run had a verified normal stop. Final likelihood, RF, peak RSS and
elapsed time remain open for both. Finishing within 48 hours is
unconfirmed.

## Reproduction

The [diagnostic](../../benchmarks/streamed_spr/root_eta_profile.cpp)
uses the same internal worker implementation as the executable.
In a disposable source checkout with the normal dependencies, append
the following target to the top-level CMake file. The same diagnostic
can be copied into the parent checkout for a scalar reference.

```cmake
add_executable(profile EXCLUDE_FROM_ALL benchmarks/streamed_spr/root_eta_profile.cpp)
target_link_libraries(profile PRIVATE aioi_core)
```

Configure a Release build, then run the following commands with DATA
pointing to the verified input directories. For a comparison across
revisions, use the parent's profile binary on the second command in
the loop. Redirect the files into an empty results directory.

```sh
cmake --build build --target profile --parallel 4
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
for input in large-x1-b-dna large-x1-a-aa
do
    dt=${input##*-}
    build/profile "$DATA/$input" "$dt" 8 19997 2000000 > "$dt.tsv"
    build/profile "$DATA/$input" "$dt" 1 19997 2000000 "$dt.tsv" > "$dt.replay.tsv"
done
```

For the short ordered-prefix comparison, use 16 roots and a 1,000,000
allowance, drop the replay argument and compare the two output files.
The allowance is too small for the complete grid. The worker pool can
compute speculative work beyond that prefix. The full ML jobs instead
use the CLI with one comparison per model, eight bound cores, seed zero,
`--parameter-mode ml --reconciliation DTLX --x-rate auto --root-search all
--topology-moves spr --spr-radius 0 --spr-staging radius4-adaptive
--spr-batching on --nni-batching positive-start --sequence-seed off
--root-support off --traceback-mode off --max-evaluations 1000000000000
--max-rounds 100000 --max-wall-seconds 169200`. They use the default
SPR stop gain. The scheduler limit is 48 hours and the application
limit is 47 hours with additional time for finalization.

## Validation and versions

The Linux builds 136585111 (ordered profiles) and 136585648 (profiles
plus cross-topology reuse) each passed 79/79 CTests. The second build
also supplied the ML binary. Its source patch over the parent has
SHA-256 `029ac6c074b21aeca03e62037e98c1fbc2b8a5d144009396a325dfffb1c75c86`.
The final local change counts the new candidate cache in
`working_memory_bytes()` and tests the estimate. The cluster timings
predate this accounting change. The estimate is independent of peak RSS
measured by GNU time.

The final Apple M2 Max Release build passed 113/113 CTests with
reference tests enabled and the installed version contract.
The [five-method comparison](../five_method_comparison.md)
verified 560/560 records including 336 newly executed aioi fits.
The numerical regression check compared stored fitted states,
tree hashes, scores and complete search traces against the installed
0.1.58-dev parent. It separately checked the 24-byte increase in
the rate-cache memory diagnostic. No other fitted or search field
changed. The standing suite uses small JC cases and one worker.
