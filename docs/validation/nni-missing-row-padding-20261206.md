# Full-width NNI rechecks with exact missing DNA

Eligible GNU x86 GTR+R4/DTLX searches can reuse one private BEAGLE workspace for the 768-pattern ordinary NNI recheck. The existing scorer requires an all-root, fixed-branch, undated auto-eta inference with 10,000 gene copies and eight requested workers. The one-workspace route additionally requires the bundled synchronous four-state CPU implementation, normal floating-point controls, and sites that are single nucleotide states or fully missing. The fallback uses the existing resident blocks.

Each missing observation selects the fifth slot of the transition row. The private uploader computes that slot with the same ordered four-term sum as a dense all-ones input for each parent state and category. It validates normal nonnegative transition entries before updating the matrix. The public BEAGLE upload retains its ordinary padding semantics. The NNI traversal, candidate order, scaling, global pattern weighting and final independent verification retain their established paths.

## Matched prototype scorer replay

Native job 134471707 revisited the same 19,996 proposals in each of two captured incumbents and replayed their 38 boundary and 35 main rechecks. Timed arms used the same GCC 13.2 executable, runtime and physical Xeon 6966P-C core 9 on HC017. Each scope includes scorer setup, the candidate cursor, ordinary rechecks and teardown. The timed paths excluded per-site instrumentation.

| Stage and order | Four-block → full-width scope, s | Four-block → full-width GNU CPU, s | Four-block → full-width GNU peak RSS, MiB |
| --- | ---: | ---: | ---: |
| Boundary, four blocks first | 1.452810 → 1.059250 | 1.68 → 1.28 | 1519.28 → 1229.78 |
| Main, four blocks first | 1.421310 → 1.052760 | 1.65 → 1.27 | 1519.28 → 1229.78 |
| Boundary, full width first | 1.426760 → 1.067210 | 1.66 → 1.29 | 1519.28 → 1229.78 |
| Main, full width first | 1.409670 → 1.048130 | 1.65 → 1.27 | 1519.28 → 1229.78 |

Combining both stage replays gives 2.874120 → 2.112010 seconds and 2.836430 → 2.115340 seconds in the two orders, reductions of 26.52% and 25.42%. The maximum RSS reduction was 289.50 MiB in each pair. Competing activity ranged from 1.20% to 3.03%. These measurements cover the direct recheck scope.

All 73 signed weighted likelihoods matched bit for bit. Separate science runs matched both incumbents and 57,600 per-site likelihood values and 57,600 cumulative scale values in global pattern order. The existing four blocks already compressed 29,578 tip-block rows. The additional memory reduction comes from the remaining 10,422 tip-block rows and removing the three duplicate transition and dependency workspaces. [Machine-readable evidence](nni-missing-row-padding-20261206.json.gz)

## Clean native product

The new bundled CPU subtype advertises its private matrix-upload capability without adding a virtual function to the public BEAGLE interface. GNU job 134472327 linked the actual product libraries and matched all ordered likelihoods and site-scale bits for the 73 contenders and two incumbents. Controls covered partial-ambiguity and floating-point fallback, mixed-tip arithmetic, child swaps, atomic refusal of a malformed matrix, and ordinary uniform padding. Cross-runtime testing with the preceding CPU plugin exercised capability refusal and reproduced the four-block scores. The public BEAGLE symbol inventory matched the preceding build.

The clean CLI used 768 DNA columns and patterns and the signed Simulation A 10,000-copy, 1,000-species input. With eight requested and eight pinned physical workers, it reported four effective threads and reached its one-round bound with exit 6. It reproduced 83,388 evaluation charges, 39,994 root placements, 39,992 NNI proposals, the fitted model, Q, exact gene tree, search trace and final objective of −2,754,034.1247385642. The final independent DenseLU8 verification matched the reference. The process took 338.89 GNU wall seconds, 1,210.82 CPU seconds and 2,796,272 KiB peak RSS. The earlier clean four-block run reached 2,795,032 KiB and 304.55 seconds on a different allocation. Those whole-process observations are unpaired. The matched memory and timing estimates are from the direct sequence recheck scopes.

The native product passed all 78 CTests. Job 134473003 exercised the additional focused regression with the same native executable and libraries, checking 12,288 additional partial bits and the ordinary scalar pad on the same handle. The full macOS suite was rerun after the focused test was added. The standing executable and both BEAGLE libraries matched their pre-test hashes. [Machine-readable evidence](nni-missing-row-padding-20261206.json.gz)

## Integrated build

The integrated macOS Release/reference executable passed all 111 CTests and 560 fresh standing five-method fits. The independent audit verified every inventory, process peak and command, 336 native search contracts and 1,120 RF values. All scientific records matched the preceding panel. [Standing panel](../five_method_comparison.md) · [Machine-readable evidence](nni-missing-row-padding-20261206.json.gz)

## Applying the same padding to the four fixed-fit banks

Job 134473693 captured 42 actual model proposals from the normal fixed-root and fixed-branch GTR+R4 optimizer on the signed Simulation A input. An experimental four-bank scorer used the same missing-tip padding for all four 192-pattern bands. Its first replay compared 16 proposals and matched every score, site likelihood and matrix upload. Both timing orders exceeded the five-percentage-point activity-gap limit. The scoped memory peaks agreed within 0.01 MiB.

Job 134474027 compared all 42 proposals in one quiet stock-first pair. Every aggregate and all 32,256 ordered site values matched bit for bit, with 3,359,664 matrix uploads in each arm. Fit setup through teardown took 4.021800 → 3.953263 seconds, a 1.70% saving. Scoped peak RSS was 1,238,200 KiB in both arms. A forced pad refusal joined every lane, rebuilt the original four bands once and reproduced the current and next proposals exactly. The observed saving fell short of the 3% wall and 160 MiB memory thresholds. The reverse and 100-evaluation follow-up were omitted. The fixed-fit padding remains experimental. [Machine-readable evidence](nni-missing-row-padding-20261206.json.gz)
