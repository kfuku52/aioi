# Parallel transition generation in fixed-branch LG model fits

The private native x86 LG FreeRate fitter can generate missing transition matrices in parallel when it uses the nonshared BEAGLE backend and the tree has sufficient pending matrix work. Workers read the same substitution basis and produce independent matrix rows in disjoint scratch. The owner plans the existing direct-mapped cache requests in order, publishes each computed row at its original request, and installs each full four-category matrix through the established single BEAGLE handle. Pruning and root summation stay on the existing serial backend.

A batch covers up to 128 edges with at most 1.56 MiB of matrix storage. It starts after at least 64 cache misses have been planned. Unchanged fits skip the matrix buffer and the workers. Setup failure uses the original serial path for that evaluation. The worker pool joins before pruning. Explicit memory and nondefault floating-point environments leave matrix generation on the original path. The independent final verifier uses its original separate backend.

## Matched 100-evaluation fit

Both Aioi 0.1.47-dev builds used the same Sim A data with 10,000 protein gene copies mapped to 1,000 species and 256 alignment columns. The runs fixed branch lengths and the root, used sequence-only LG+R4, and measured the same 100-evaluation boundary. Each pair shared eight pinned Shirokane physical CPUs. All six fits returned verified `max-evaluations` partials with Aioi exit 6. Model parameters, sequence scores, tree, trace and counted search work matched. Matrix uploads were 2,079,792 and BEAGLE partial updates 1,039,896 in each run.

| Pair and order | Whole wall s | Fixed model fit s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: | ---: |
| Diagnostic, baseline first, 134409518 | 108.90 → 98.84 | 104.369 → 94.287 | 108.21 → 109.31 | 3,469.43 → 3,469.43 | 51.55% → 39.84% |
| Diagnostic, candidate first, 134409518 | 108.94 → 98.70 | 104.339 → 94.176 | 108.24 → 109.16 | 3,469.43 → 3,469.43 | 38.00% → 39.23% |
| Clean Release, baseline first, 134409604 | 111.18 → 99.29 | 106.630 → 94.727 | 110.48 → 111.74 | 3,469.43 → 3,469.43 | 34.63% → 36.22% |

Values read from baseline to candidate. The clean fit reduced wall by 10.69% despite slightly higher other activity on the selected cores. Process CPU rose 1.14%. In the diagnostic crossovers the transition-generation stage fell from 15.637 → 6.028 and 15.661 → 6.004 seconds. The clean source removes the diagnostic switches and timers and allocates its slab only after eligible misses have been counted.

## Exactness and bounds

The clean x86 Release build passed 78/78 native CTests. Linked controls compared every published matrix with its serial counterpart, including regular rates, zero and repeated rates, in-batch cache hits and direct-map collisions. Outputs matched with SIMD enabled and disabled in the diagnostic controls. Directed rounding, one worker and an explicit memory allowance selected the serial route. Allocation and partial thread-creation failures scored identically, and the number of process threads returned to its starting count. The unchanged-matrix control allocated zero matrix slabs and started zero workers. The clean paired independent verifier agreed exactly with the reported scores.

The integrated macOS Release/reference build passed 111/111 CTests and the fresh five-method standing comparison. The x86 checks above exercised actual parallel matrix generation.

The receipt records the exact sources, binaries, arguments and affinity, per-arm metrics, matrix counts, independent verification and the standing comparison. [Machine-readable receipt](lg-parallel-beagle-matrices-20261205.json.gz)
