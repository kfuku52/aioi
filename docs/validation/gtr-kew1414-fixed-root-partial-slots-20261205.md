# Live internal partial slots for the 1,414-pattern Kew GTR+R4 fit

The fixed-root scalar GTR+R4 fit uses the existing internal-slot plan on both standard four-band widths, 768 and 1,414 compressed patterns. The compact-tip rule still decides whether to allocate private bands. When the tree is fixed and no bands are selected, the ordinary owner can use the same live-slot plan while reserving full virtual IDs for subsequent changes. The raw eight-worker request, scalar-resource check, fixed-branch sequence-only route and promotion rules remain in effect.

## Native empirical comparison

The Kew Tree of Life release 4.0 locus 4471 has 10,000 DNA sequences from 10,000 species. The alignment has 1,416 columns and 1,414 distinct patterns, including two patterns with weight two. Its certified tree needs 42 live internal partial slots for the 9,999 internal nodes. The fits used the supplied tree, fixed branches and root, same sealed CPU-4State-Double BEAGLE runtime and eight pinned physical Intel cores. The four fit banks used widths of 353, 354, 353 and 354. Native job 134424673 passed all 78 CTests in both builds.

| Order in job 134424680 | Whole wall s | Process CPU s | GNU peak RSS MiB | Other selected-core activity |
| --- | ---: | ---: | ---: | ---: |
| Stable layout first | 17.83 → 15.47 | 50.21 → 42.26 | 3840.965 → 2163.945 | 2.83% → 6.82% |
| Live layout first | 17.43 → 15.04 | 49.65 → 42.26 | 3842.465 → 2162.461 | 2.75% → 5.28% |

Arrows compare the stable layout with the live-slot layout. Whole elapsed fell by 2.36–2.39 seconds, and GNU peak RSS fell by 1,677.020–1,680.004 MiB. Initial owner RSS fell from approximately 3823.88 to 2145.56 MiB. Sampled PSS during fitting and fresh verification fell from about 3840.04 to 2161.74 MiB. The GNU maximum covers the complete process.

All runs reached the same 100-evaluation cap with exit 6. The initial sequence score was −1,586,303.3071253058 and the independently verified fitted score was −1,546,421.1637210264. Fitted model, Q, tree, trace and work matched exactly, including 4,029,597 partial operations and 8,059,194 matrix updates.

## Compatibility controls

Native job 134424741 passed 34 linked controls. The tests compared 16,968 ordered scaled and 16,968 unscaled site values across 12 models for both the private four-band fit and an all-dense ordinary owner. Both routes exercised the 42-slot plan. Cold and post-fit NNI, SPR and branch-length changes promoted to stable IDs and reproduced the ordinary scores. The existing 768-pattern case retained its 17-slot plan. The 583, 770, 1,413 and 1,536 pattern controls, raw four- and sixteen-worker requests, branch-enabled cases, memory caps and incompatible BEAGLE resources exercised their ordinary routes. Additional fault controls checked allocation, worker launch and evaluation, simultaneous scientific errors, and stable owner recovery.

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](gtr-kew1414-fixed-root-partial-slots-20261205.json.gz)
