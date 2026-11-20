# Native UNREST and three-cycle root-report timing

Both methods run inside aioi. The main comparison used the same 660 fixed
unrooted NJ trees, 1,000-site alignments and 20,362 edge midpoints, matching
the [earlier IQ-TREE qualification](native_models_20261120.md). Every timed
invocation read the same pre-fitted GTR frequencies and exchangeabilities for
its family, used the same DTLX model, and wrote the full joint root report.
UNREST profiled eleven relative rates independently at each midpoint.
Three-cycle integrated the same fixed amplitudes as before.
Input parsing, reconciliation and JSON output were included. Fitting the shared
GTR parameters, topology search, and Python verification ran outside the
fixed-tree timing interval.

## Paired results

The optimized UNREST root report took 4.81 times the wall time of the
optimized three-cycle report (median of family ratios, 95% stratified family
bootstrap interval 4.74–4.88). Both models got faster compared with their own
unoptimized implementation. The intervals below resample families, keeping
each family's before/after and model measurements paired.

| Native root model | Wall before / after (ms) ↓ | CPU before / after (ms) ↓ | Peak RSS before / after (MiB) ↓ | Paired wall reduction (95% interval) ↑ |
|---|---:|---:|---:|---:|
| 3-cycle | 16.68 / 14.73 | 13.82 / 11.93 | 5.11 / 5.19 | 12.0% (11.3–12.6%) |
| UNREST | 82.13 / 69.84 | 78.61 / 66.57 | 6.39 / 6.50 | 14.4% (14.3–14.6%) |

The denominator is 660 families, including all six generation conditions. Each
family had three repetitions of each of four arms, with counterbalanced process
order and four families running concurrently. The table first takes the median
within each family, then across families. Absolute times include process
startup. No run was partial, failed, missing or timed out (7,920/7,920).
UNREST was quicker after optimization in 653/660 families and three-cycle in
593/660. Peak RSS rose by about 0.11 MiB and 0.08 MiB respectively.

![Paired timings](validation/native-root-speed-20261120/native-timing.png)

Both the highest-scoring sequence root and joint root sets were preserved on
all 660 families in each model. Every one of the 20,362 UNREST sequence scores
and every fitted rate vector and gradient matched exactly. Reported forward
evaluations fell from 1,399,680 to 968,132 per pass over the panel.
Three-cycle's largest absolute log likelihood difference was 5.46e−12 nat,
and its largest absolute root-weight difference was 5.43e−13. All primary
tree outputs and objectives matched. The standard suite separately verified
560/560 fresh executions across GeneRax DL/DTL and aioi DL/DTL/DTLX. All
560 primary tree hashes, objectives and accuracy metrics matched the baseline.

## Normal tree search

In 120 prespecified families, full ML inference from the same initial tree took
a median of 2.156 s for three-cycle and 2.233 s for UNREST. The median within-family
ratio was 1.027 (95% family-bootstrap interval 1.023–1.031). The shared GTR and
DTLX parameter fits and topology/branch search dominate this end-to-end cost.
The extra cost of per-root fitting was consequently much smaller as a fraction
of a complete search. The same 120 families had the same primary tree, scores
and search evaluation counts in both arms.

These are medians over families after averaging each family's two repetitions.
Median CPU time was 2.115 versus 2.178 s and peak RSS was 13.75 versus 14.60 MiB
(three-cycle, UNREST). Each arm completed 240/240 assigned runs with zero
partial, failed, timeout and missing. Each invocation used a single CPU thread
and default event sampling, with a 180 s wall ceiling and a 500,000-evaluation
search cap. Boxplots across the report use linear time axes, 1.5-IQR whiskers
and no individual observations or fliers. All observations enter the statistics.
[Normal-search results](validation/native-root-speed-20261120/normal-search-summary.json)
· [Fixed-tree results](validation/native-root-speed-20261120/summary.json).

## Implementation

* A projected BFGS step in UNREST usually requests the likelihood and then its
  gradient at the same rate vector. The gradient now reuses the immediately
  preceding forward partials and transition matrices on that root. Reading
  back the last gradient also avoids repeating the final derivative. The rate
  bounds, gradients, acceptance rule and per-root starts are the same.
  `unrest_evaluations` now counts forward likelihood calculations actually run.
* In the three-cycle report, the two additional cycles can skip normalization
  at internal nodes when a bound certifies that every positive joint assignment
  is representable. For each edge take the smallest positive entry across its
  transition and midpoint-joint matrices, capped at one. Their product bounds
  every positive assignment from below, including partial assignments. The
  unscaled pass requires a sum of log minima of at least −400. The scaled pass
  handles the remaining cases. The first cycle keeps its original arithmetic
  because the terminal NNI verification reuses its score.

On a 14-tip family, native stack sampling placed 992 top-of-stack samples in
UNREST's pruning routine and 1,091 in `log` for three-cycle. These are sample
counts for one root-scoring workload. Runtime conclusions below use complete
CLI processes. [Native profile](validation/native-root-speed-20261120/profile.json).

## Reproduction

Use release binaries built from the baseline and optimized commits, an isolated
output directory, and the fixed GTR vectors provided in the validation folder.
The default baseline SHA-256 selects the measured release. Supply
`--base-sha256` with a locally verified hash when building that commit on
another machine. The `prepare` phase reproduces the common GTR inputs using
the pinned IQ-TREE release. Both timed arms use only aioi.

```sh
python benchmarks/native_root_speed_20261120/bench.py confirm \
  --base /path/to/before/aioi --candidate /path/to/after/aioi --out /path/to/results
python benchmarks/native_root_speed_20261120/report.py /path/to/results
python benchmarks/native_root_speed_20261120/search.py /path/to/after/aioi /path/to/results
```

[Fixed-tree design](../benchmarks/native_root_speed_20261120/design.md) ·
[Normal-search design](../benchmarks/native_root_speed_20261120/normal-search-design.md) ·
[Ordinary five-method regression](validation/native-root-speed-20261120/standing-verification.json).
