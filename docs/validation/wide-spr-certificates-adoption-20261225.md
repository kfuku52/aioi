# Wide SPR sequence bounds adopted

25 December 2026 JST · aioi 0.1.62-dev · base `ae36c348` · M4/M6

[AIOI_SPEC v0.3.0](../../AIOI_SPEC.md) §§7–8, 11–13, 15–16 · RQ-04–05, RQ-08–12, RQ-16–18, RQ-20

`/usr/bin/patch -p1 -F0` applied the [measured patch](../../benchmarks/streamed_spr/wide_spr_certificates.patch)
in 33 hunks without offsets. All six SHA-256 values matched the trial.
The 21 specification bundle hashes also matched.

| File | Adopted SHA-256 |
|---|---|
| `include/aioi/detail/spr_likelihood.hpp` | `5b6c881417fee7eeab060077fed93cb3f2aa90598572c4468d0c1ae49f91c9a6` |
| `include/aioi/timing.hpp` | `79dd0a36ff976201451387586cb687794e96cc3e4fd6a90832530cc9680634fe` |
| `src/numerics/timing.cpp` | `bffea3931d3739d1867bdaefc0d3f586c421d0f9f68168d3fde1eb156eeaed1c` |
| `src/search/nni.cpp` | `fe1bf21abd75944028aa74d40d733a92724325dd0c2b44291688299113db1ccf` |
| `src/sequence/spr_likelihood.cpp` | `18845e4f847ca6f08cb3ed113ff9da3cfff5d908ac051430cd3d1f69b9580077` |
| `tests/unit/spr_boundary_tests.cpp` | `ec02e51183fe08e91be641da4850bf6afedede5e178e232679dfde1df255b5b6` |

## Fixed work on Linux

Shirokane jobs `137169525.1` and `137169525.2` ran the
[fixed X1 prefixes](wide-spr-certificates-20261225.md#matched-production-prefixes)
on eight physical cores with T = η = 0. The supplied savings use one minus
the median of three paired patched/baseline ratios per input, excluding
one warm-up pair each. All six measured pairs matched exactly.

| 10,000-tip input | Evaluations | Wall saved | Wall wins | CPU saved |
|---|---|---|---|---|
| X1-B high-rate DNA | 1,939,997 | 6.83% | 2/3 | 14.53% |
| X1-A LG | 1,619,997 | 25.03% | 3/3 | 37.50% |

DNA peak RSS rose about 0.23 GiB. Single positive-transfer controls showed
no benefit. A dense first LG pass can cost more near a deadline. These
prefixes establish neither convergence nor a gain under
[wall limits](refine-linux-20261225.md#matched-wall-schedules).

## Safety and local evidence

The [LG bound](wide-spr-certificates-20261225.md#why-a-target-can-be-rejected)
tightens one class and retains all four. Each cut recomputes residual
weights, the fused edge and the changed path. Workers own separate cuts
and write disjoint site or node ranges. LG codes and DNA scales become
reusable only after a complete measuring pass on the same source.
Block deadline polls and the 1,024-position readout limit remain.

Local macOS arm64 builds used AppleClang 21, CMake 3.31.8, Release,
`--parallel 4`, native testing on, reference tests off and CPU BEAGLE
`615c85312953c7febffc0d79b213d060e5302412`. All builds matched the
baseline's 100 compiler warnings.

Release passed **21/21** focused CTests in 66.18 s and
`AIOI_ENABLE_SANITIZERS=ON` passed **21/21** with ASan and UBSan in
486.60 s. Coverage included SPR, candidates, sequence workspaces, budgets,
recovery, timing and progress. ThreadSanitizer passed **2/2**
(`parallel_spr_reconciliation` and `spr_boundary`) in 736.22 s.
No tests skipped or reported sanitizer findings. Instrumented builds
use the generic path. Native Release exercised the ordered Arm kernels.

The [boundary regression](../../tests/unit/spr_boundary_tests.cpp)
checked 240,000 LG placements across two panels, cancellation, ties,
protected targets, a short site block, changed DNA cuts and memory limits.

The archive matched the trial SHA-256 before safe extraction. All ten X1
hashes passed. One local pair per row and two LG threshold pairs matched
on scores, model, ledger, trace, tree with lengths, quality table and all
1,005 warnings. All eight runs returned feasible exit 6 at the evaluation
cap with zero final reconciliation difference. DNA reused 480 blocks.
LG screened 1,561,463 targets early. With 959,999 and 960,000 evaluations
left, LG screened 0 and 951,311 early. Local runs checked equivalence only.

Both [trial audits](wide-spr-certificates-20261225.md#ranked-fixed-source-replay)
and their self-tests passed. X1-A retained 1,272 of 150,000 LG placements
and passed 4,026 stem checks and an open-floor replay. X1-B rejected
638,531 of 641,024 DNA placements with identical ranks and trace. The
second panel reused 96 blocks. All 156 full-tree checks agreed within
2.24 × 10⁻⁸ log units.

## Cancellation and allocation probes

After forced stops on fresh and repeated panels, retries matched unfiltered
scores. Four high-rate DNA panels preserved exact ties with nine reused
blocks, then with zero reuse when the scale allocation failed. Across three
LG panels of 120,000 positions each, both the normal and denied byte-table
runs retained 18,592 bitwise matches and dropped 341,408 strictly below
their floors.

**Arm allocation limit.** The [scorer](../../src/sequence/spr_likelihood.cpp#L2341)
reserves one penalty per node. [Rounding to 16 lanes](../../src/sequence/spr_likelihood.cpp#L1480)
can allocate again on a worker. A forced failure propagated without
publishing early counts. Retry matched all 120,000 decisions. In a separate
X1-A CLI probe the [clade fallback](../../src/search/nni.cpp#L2239) resumed
ordinary scoring and matched the 979,997-evaluation result with zero
screened positions. Lossless ranking lacks that catch and can report
resource exit 5. Reserving the padded size would require a new measured build.
