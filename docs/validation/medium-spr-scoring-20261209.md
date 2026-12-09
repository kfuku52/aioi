# SPR scoring on 253-copy DTLX searches

The registered 253-copy DNA simulation has 768 unique site patterns and a 125-species tree with 249 nodes. The NJ starting tree, alignment, mapping, species tree and generating tree come from the signed DTL benchmark corpus. GeneRax 2.1.3 fits GTR+FO+R4 and UndatedDTL with radius 1 to 5. Aioi 0.1.53-dev fits GTR+R4 and DTLX with all-edge root profiling, an eta-zero start and an independent positive-eta start. Adaptive radius-four SPR can broaden to all legal placements. Both time measurements include inference and its own verification through normal stop. Independent endpoint rescoring follows the timed command.

## Fixed-work tests

| Mac control | Evaluations | Baseline s | Trial s | Agreement |
| --- | ---: | ---: | ---: | --- |
| Eta zero, sequence batch | 420,000 | 89.31 | 43.83 | Exact |
| Eta zero, graft batch with cutoff recheck | 420,000 | 89.31 | 81.40 | Exact |
| Eta zero, both batches with cutoff recheck | 420,000 | 89.31 | 32.66 | Exact |
| Positive eta, six reconciliation lanes and two sequence lanes | 410,000 | 210.70 | 83.02 | Exact |

The exact comparisons cover the accepted trace, rooted tree with branch lengths, fitted parameters, scores and evaluation counts. Unguarded graft scores changed one shortlist assignment after a 2.2e−13 shift in the reconciliation component and returned a 0.00564 lower endpoint at the same evaluation ceiling. A 1e−6 margin around each ranking cutoff includes contenders for ordinary scoring in original candidate order. The margin is empirical. Initial admission tests use 2,047 and 2,048 available candidates and verify that 2,048 is the first enabled prefix.

The six positive-eta lanes reproduced the bitwise reconciliation score streams at eta .2 on the input tree and eta .02 on a fitted tree. Each stream covered 20,000 placements. The parallel worker inherits the native search ordering and evaluates with a private inside cache.

## Across-round reuse census

A separate diagnostic interns ordered source subtrees and tests exact numerical dependencies for the sequence inside row, its edge projection, and the reconciliation inside row. Sequence keys include the fitted model and descendant branch lengths. Projected keys include the outgoing edge length. Reconciliation keys include the DTL rates and eta and are independent of sequence branch lengths. A distinct search start clears the census. Counts include cold first passes and exclude proposal-specific changed rows and the worker caches within a pass. The rates therefore measure possible source row reuse across passes.

## First completed normal stops on Shirokane

Every row uses eight verified physical EPYC 9654 cores. The rows with a
complete Aioi endpoint reproduce the exact reference score,
rate model, rooted tree including lengths, RF 18 and zero independent
verification delta. The rechecked arms also reproduce the search trace
and all 4,115,932 evaluations. The compilation used GCC 13.2 Release.
The patched rows used the code in `c003e8df` and `472617a4`.

| Method and task | Stop | Wall s | Peak process-tree RSS MiB | RF to truth | Native Aioi joint log-likelihood |
| --- | --- | ---: | ---: | ---: | ---: |
| GeneRax DTL, 135008631.2 | Normal | 35.06 | 824.63 | 30 | — |
| Aioi DTLX, 135008631.2 | Normal | 2,361.65 | 578.61 | 18 | −118486.93821461417 |
| GeneRax DTL, 135015202.1 | Normal | 33.49 | 820.91 | 30 | — |
| Aioi DTLX with eta-zero sequence batching, 135015005.3 | Normal | 1,581.78 | 599.47 | 18 | −118486.93821461417 |
| Aioi DTLX with positive-eta batching, 135015006.8 | Normal | 1,875.49 | 575.86 | 18 | −118486.93821461417 |
| Aioi DTLX with rechecked eta-zero sequence and graft batches, 135015203.3 | Normal | 1,248.26 | 591.57 | 18 | −118486.93821461417 |
| Aioi DTLX with both patches, 135015202.2 | Normal | 979.27 | 593.32 | 18 | −118486.93821461417 |
| Aioi DTLX with both patches and profiling, 135015203.4 | Normal | 952.86 | 602.31 | 18 | −118486.93821461417 |

The unprofiled 979.27-second run is 2.41× faster than the 2,361.65-second
December 9 reference at the same evaluation count on the same CPU
model and core count. Those times come from separate allocations. It
takes 27.93× the 35.06-second GeneRax reference time. The matched-order
crossover is job 135015202. The two crossover tasks begin with opposite
methods. Each uses the same eight physical cores for all arms. The
individual scorer comparisons are jobs 135015005, 135015006 and
135015203. The GTR+R4 and LG+R4 controls are jobs 135015204 and
135015277. The 2-hour DTLX and 6-hour GeneRax process ceilings leave
normal stops distinguishable from capped results. The raw registered
protocols, binary hashes, per-member hashes and execution receipts are
under `/opt/benchmark/user/local-benchmarks/aioi-medium-spr-20261209.IETrtoPq`.

The trials with only the positive-eta change or only the rechecked
eta-zero change also match the original search counters. Standalone
sequence batching without the shortlist recheck took 4,123,800
evaluations to the same endpoint. The earlier unguarded integrated
prototype completed in 963.80 seconds with the same endpoint and
4,123,799 evaluations. The fixed-work rank divergence motivated the
adopted ordinary recheck.

## Completed reuse census on the rechecked integration

Task 135015203.4 finished normally with all 4,115,932 evaluations and
the exact reference trace. Its archived checksum is
`232b1e4bed99e714b5731159c9ce86fe089e6b65ff2ca1ce6d941361345947dc`.
The table counts matches to any previous pass within the same search
start.

| Source row | All 63 passes | Nine unrestricted passes |
| --- | ---: | ---: |
| Ordered topology, ignoring fitted parameters | 14,624/15,876 (92.11%) | 2,209/2,268 (97.40%) |
| Sequence inside | 200/15,876 (1.26%) | 0/2,268 (0.00%) |
| Sequence projected | 58/15,813 (0.37%) | 0/2,259 (0.00%) |
| Reconciliation inside | 10,259/15,876 (64.62%) | 504/2,268 (22.22%) |

The 18 positive-eta passes had 2,927 of 4,536 (64.53%) matching
reconciliation source rows. The comparison counts cache eligibility
under an unlimited history. Setup cost and memory availability
determine the savings of a retained cache. The probe used
`--profile-timing` and a separate reuse observation sidecar.

## Standing suite

The Mac Release/reference build passed 101/101 CTests including the
ordered medium-species SPR score regression. The standing single-core,
60-second five-method cohort returned 560/560 successes with all
13,440 output hashes verified. All five reproduced their previous
scientific fields. The timed binary has SHA-256
`4a2dd1741b74c3ce9b7d2ddd1f2c35c6635d2c4f8922af1c8d01201ae290bd78`.
[Five-method readout](../five_method_comparison.md)
