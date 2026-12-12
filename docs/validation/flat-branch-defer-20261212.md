# Deferring native branch updates on medium FreeRate trees

The 493-tip Triphyophyllum LG+R4 run on `830cf5c0` spent about 27 s
preparing native partials at the 45,000-evaluation ceiling. An edge
profile uses the row below that edge and sibling rows on the way to
the root. BEAGLE verifies the proposed length with separate partials.
The next profile can often reuse the changed edge without reading any
of its strict ancestors.

The incremental branch sweep now leaves those ancestors dirty until
they are needed. A full refresh still updates them. The added path
requires 250–499 tips, four FreeRate categories, four or twenty states,
a request to share branch work, flat BEAGLE scaling, no shared native
root, no pattern blocking and no explicit memory budget. Topology
candidates retain the previous behavior. Larger trees already have
separate policies.

## Screening

A single 11,000-evaluation LG+R4 run per variant on OG0000043 took
10.90 s with the parent, 6.71 s with four site workers for branch
profiles, 4.71 s with deferred ancestors, and 4.82 s with both. The
deferred run reduced native partial updates from 18,566 to 1,428.
BEAGLE still made 18,590 updates. All four trees and traces were
identical. Only deferral went into the final build.

## Controlled comparison

We used a Release build on an Apple M2 Max, AppleClang 21, the same
BEAGLE CPU libraries, and eight requested threads. Each input ran twice
per binary, with reversed order in the second pair. Runs were serial
and unpinned. Timings include the CLI and profiling overhead. The table
gives arithmetic means for elapsed and process CPU seconds, the largest
process peak RSS per binary, and the mean inclusive time in
`native_prepare`. Phase times can overlap. Each arrow goes from
`830cf5c0` to the candidate.

Both builds ran ML DTLX with automatic η, all roots, seed 0, adaptive
radius-four SPR staging, protein SPR batching, no NNI batching and no
support or traceback. All 24 runs reached the 45,000-evaluation limit
with 44,999 or 45,000 evaluations. None hit the 950 s wall ceiling.
Each condition had identical evaluation counts in both builds.
These are partial searches. Throughput at ordinary stopping and
performance on 10,000 tips remain unmeasured by this experiment.

The two empirical families were Triphyophyllum OG0000043 (493 tips,
1,569 DNA sites or 523 amino acids) and OG0000068 (400 tips, 1,389 DNA
sites or 463 amino acids). Empirical RF measures change from the
initial tree. The two 253-tip simulations (768 DNA sites or 256 amino
acids) use unrooted RF to the generating tree. RF between binaries
was zero in all six conditions.

| Tips | Model | Wall s | Saved | CPU s | Peak MiB | Native preparation s | Native partial updates | RF |
| ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 493 | GTR+R4 | 17.84 → 12.28 | 31.2% | 36.36 → 30.98 | 1,499 → 1,775 | 5.78 → 0.26 | 77,373 → 3,871 | 2 |
| 493 | LG+R4 | 63.37 → 37.23 | 41.3% | 106.38 → 80.61 | 3,193 → 3,510 | 26.72 → 0.59 | 79,806 → 4,961 | 8 |
| 400 | GTR+R4 | 12.17 → 10.25 | 15.8% | 34.20 → 32.21 | 1,324 → 1,308 | 2.08 → 0.23 | 32,295 → 4,153 | 4 |
| 400 | LG+R4 | 29.59 → 21.65 | 26.8% | 62.86 → 55.16 | 2,033 → 2,531 | 8.04 → 0.32 | 43,039 → 4,866 | 78 |
| 253 | GTR+R4 | 7.36 → 6.67 | 9.4% | 14.17 → 13.44 | 446 → 427 | 0.78 → 0.11 | 20,098 → 3,193 | 54 |
| 253 | LG+R4 | 14.22 → 10.64 | 25.1% | 20.04 → 16.48 | 593 → 708 | 3.88 → 0.29 | 24,357 → 3,359 | 64 |

All twelve pairs were faster with deferral. CPU time fell in all six
conditions. Peak RSS varied substantially between repeats and rose in
four conditions, most on 400-tip LG+R4 (+498 MiB). Two runs per build
give limited evidence on the size of the changes.

Every final tree including branch lengths and every ordered search
trace matched byte for byte within its condition. Scores, fitted
rates, reconciliation state, branch updates, BEAGLE partial and matrix
counts and all search diagnostics agreed. The [individual runs](flat-branch-defer-20261212.json)
include command basenames, input digests, unrounded scores, SHA-256
digests and worker settings. The normalized result digest uses sorted
compact JSON, substitutes input digests and argument basenames, removes
the wall budget record, and omits elapsed seconds and peak memory
from runtime settings.

## Verification and remaining work

The branch test compares the interrupted sweep against eager evaluation
at 250 DNA and 499 protein tips, checks the full reference score and
reprofiles both root daughters. It retains the 500-tip regression.
The Release build passed all 111 reference-enabled CTests on macOS.
Both GCC 13.2 builds on Shirokane passed all 78 native tests each
(x86_64 job 135386122 and AArch64 job 135386128).
The installed Mac build also passed the
[five-method regression comparison](../five_method_comparison.md).
The Shirokane eight-core timings are pending.

On the first optimized 493-tip LG+R4 run, parameter fitting took 13.07 s
and branch optimization took 12.94 s, including 9.80 s verifying branch
length changes. This leaves verification as the largest measured part
of branch optimization. The acceptance test and summation order were
unchanged.
