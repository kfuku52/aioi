# Reusing full-length sequence projections in sparse scans

## Memory and eligibility

For a fixed source tree and substitution model the full-length
projections are constant. When few graft targets remain after the
[lossless screen](sparse-spr-panels-20261219.md), we can keep more
site blocks in memory by constructing midpoint rows only for requested
edges. An edited edge keeps its worker-local projection. An original
edge takes its input from the immutable child projections or the tip
mask. The cache is discarded with the workspace.

This starts on the second sparse, multi-cut panel of at most 65,536
positions on a parallel, unrestricted scan with at least 8,192 tips.
The optional allocation is bounded at 8 GiB and is disabled under
an explicit memory limit. It covers only complete blocks, including
the final short block if it fits. One native test compares three
successive panels with fresh uncached workspaces, including the
initial uncached panel and the subsequent cache hits.

## Shirokane, December 19, 2026

Run the [Simulation B endpoints](../../benchmarks/model_transfer/lossless_spr_20261219.json)
with `--max-evaluations 64020000 --max-wall-seconds 2700`.
The data have 10,000 tips from 1,000 species, either 768 nt (GTR+R4)
or 256 amino acids (LG+R4). These one-round DTLX tests fix the root,
branch lengths and fitted parameters, including positive η with zero
transfer and loss. They include NNI and unrestricted SPR.

Build 136513082 used GCC 13.2.0 Release, aioi 0.1.57-dev, and passed
79/79 native tests. A is the wider sparse batch build
`b75a7a15cbd78d1a`. B adds the projection cache
`d0bd04aeaf3c3c01`. Each pair ran serially on the same eight physical
Neoverse-N1 cores. Other cores estimates competing load on the assigned
cores. Speed ratio divides A wall time by B wall time.

| Job | Input | Fit | Order | Wall s | CPU s | Peak MiB | Other cores | Speed ratio | B midpoint s |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 136513083.1 | B DNA | Fixed | AB | 67.54 → 46.04 | 174.86 → 61.31 | 2471.50 → 4463.81 | 0.34 → 1.21 | 1.467× | 2.977 |
| 136513083.2 | B DNA | Fixed | BA | 75.09 → 49.27 | 169.71 → 60.21 | 2471.50 → 4463.56 | 0.69 → 1.51 | 1.524× | 6.216 |
| 136513084.3 | B AA | Fixed | BA | 129.97 → 64.93 | 363.50 → 124.84 | 4624.19 → 7788.50 | 1.46 → 0.92 | 2.002× | 11.761 |
| 136513084.4 | B AA | Fixed | AB | 134.82 → 66.94 | 351.31 → 124.69 | 4624.12 → 7788.44 | 1.11 → 0.74 | 2.014× | 13.336 |

| Input | Fit | Sequence log L | Reconciliation log L | Objective | RF to start | RF to truth |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| B DNA | Fixed | -2,791,163.183049 | -23,357.001169 | -2,814,520.184217 | 2 | 44 |
| B AA | Fixed | -1,281,063.953909 | -23,357.103361 | -1,304,421.057271 | 2 | 76 |

All eight runs stopped at the evaluation cap. None was missing, failed
or timed out. Trees including branch lengths, parameters, component
scores and ordered search traces were identical. Each pair had RF 0.
Independent full-site replays agreed within 10⁻⁹. The larger batch
and this cache were measured in separate comparisons at different
evaluation counts.

The prior midpoint calculation took 25.00–31.05 s for DNA and
75.22–80.74 s for protein. Whole-command wall time fell by 31.8–34.4%
for DNA and 50.0–50.3% for protein. Peak RSS increased by 1,992 MiB
and 3,164 MiB respectively. Even after the cache, 59,799 DNA
placements and 59,791 protein placements required sequence scores
among the 64,000,003 SPR positions.

## Integration checks

The measured candidate used a separate temporary midpoint block per
worker. The integrated version uses a spare slot between the cut and
its first changed ancestor. The slot is private to that worker. An
Apple M2 Max replay against the preceding build at 64,020,000
evaluations reproduced the same trees, traces, parameters and component
scores for both inputs. Both comparisons had RF 0 and independent
full-site replays agreed within 10⁻⁹. Other benchmark processes were
active on the Mac, so the table uses the paired Shirokane runs.

## Longer checks

Jobs 136515433.1 and 136515435.2 were submitted at 20:38 JST with
the same fixed parameters, 10¹² evaluations, 100,000 rounds and
28,800 s. The paired timings above describe partial searches.
