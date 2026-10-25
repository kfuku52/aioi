# Twelve runtime proposals: historical screening and integration

2026-10-25. **Historical screening is retained below. The actual combined 0.1.9-dev passes the final 17-cell gate and common delivery checks.**

[Actual final evidence](../accuracy_12_20261025/integrated_evidence.json) includes native59/59, mathematical-reference72/72, full ASan/UBSan59/59, installed empty-PATH contracts, all-five560/560 and independent numerical audits. The final17 cells preserve scientific output, pass the3% regression ceiling and qualify all three proposals. Kernel wall ratios range0.7259-0.9993; this is no general whole-inference speed claim. The supplied final-library pair also includes the RAM and numerical repair changes, so proposal names identify workload panels rather than isolated causal effects.

The current addition selects **P02/P11/P12**. **P10 is already upstream in `0ac8c26`** and is not counted as a new change. Twelve separate agents assessed the original proposals. The original `2814e62` / 0.1.6-dev screening (37 initial and 31 confirmation conditions) and superseded `3d825c9` plus four-change integration (23 conditions) remain separate. Matching version strings do not make their source/binary identities the same as the current joint candidate.

Historical raw evidence remains at the original absolute path `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/performance-12-20261025`; links below deliberately retain that location. Current `OUT` is `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/performance-12-20261025`. No historical native, reference, sanitizer or inference result is presented as certification of the new shared source.

## All twelve assessments

| # | Proposal | Historical decision / current disposition | Reason and tradeoff |
|---|---|---|---|
| [p01](p01/report.md) | Borrow root partial/scaling arrays | rejected / rejected | The arrays are lightweight spans; there is no payload copy to remove. |
| [p02](p02/report.md) | Hoist shared-root category log weights | adopted / shared final gate passed | One category-sized temporary allocation is added per call; only the opt-in shared-root path at >=1000 taxa benefits. |
| [p03](p03/report.md) | Cache zero-rate edge dot products | rejected / rejected | Public inside/outside arrays are mutable; a stale cache changes existing behavior and incomplete-profile callers. |
| [p04](p04/report.md) | Hoist eigenbasis square roots | rejected / rejected | Small constant setup saving; representative profile regressions and no allocation benefit. |
| [p05](p05/report.md) | Bounded 20-state transition scratch | rejected / rejected | Larger stack scratch removes AA allocations, but the DNA control regresses and AA wall improvement is inconsistent. |
| [p06](p06/report.md) | Skip zero-transfer recipient aggregation | held / held | Preserving extreme/nonfinite/signed-zero inputs requires another scan; derivatives with respect to transfer can be nonzero at T=0. |
| [p07](p07/report.md) | Memoize recipient means | held / held | Safe ownership/budget design is required; about 62.5 MiB of extra means at 1999 states and 4096 entries duplicates existing reuse. |
| [p08](p08/report.md) | Precompute transfer-solver reciprocals | rejected / rejected | Reciprocal multiplication changes rounded results and can change residual acceptance; numerical gates take priority. |
| [p09](p09/report.md) | Avoid SPR adjacency-vector copies | rejected / rejected | Allocation savings alone do not pass the repeatable same-condition wall gate. |
| [p10](p10/report.md) | Fixed two-child root snapshot | adopted / already upstream; no new patch | A two-element array replaces the owning vector; the same change is already upstream, so it is not a new joint-candidate patch. |
| [p11](p11/report.md) | Reserve binary Newick string capacity | adopted / shared final gate passed | Reserve is overflow-guarded and limited to binary output without lengths; length formatting remains a control. |
| [p12](p12/report.md) | Reuse private quasi-Newton work vectors | adopted / shared final gate passed | Private scratch capacity persists across iterations; about 2*n doubles can overlap a later gradient. No RSS saving is claimed. |

## Original 0.1.6-dev screening

Each cell has one warmup pair and seven alternating measured pairs. Ratios are medians of candidate/baseline inner wall or CPU ratios; lower is faster. Full outputs and work match. C++ `new` counts come from separate untimed probes; direct C `malloc` and RSS savings are not measured by that counter. Counter-free timing binaries omit the replacement allocator.

| Condition | Initial wall / CPU; faster pairs | Confirmation wall / CPU; faster pairs | Untimed allocations: initial; confirmation |
|---|---:|---:|---|
| p02 / shared JC 128 | 0.8760 / 0.8993; 5/7 | 0.9488 / 0.9423; 7/7 | 0 → 1; 0 → 1 / 1 op |
| p02 / shared GTR+G4+I 128 | 0.9242 / 0.9100; 7/7 | 0.9180 / 0.9180; 7/7 | 0 → 1; 0 → 1 / 1 op |
| p02 / shared LG+G4+I 128 | 0.9569 / 0.9739; 5/7 | 0.9609 / 0.9611; 7/7 | 0 → 1; 0 → 1 / 1 op |
| p04 / profile GTR+G4+I 8 | 1.1186 / 1.0584; 1/7 | not scheduled | 1 → 1; not scheduled / 1 op |
| p04 / profile GTR+G4+I 128 | 1.0419 / 1.0057; 2/7 | not scheduled | 1 → 1; not scheduled / 1 op |
| p04 / profile LG+G4+I 8 | 0.9045 / 0.9924; 5/7 | not scheduled | 1 → 1; not scheduled / 1 op |
| p04 / profile LG+G4+I 128 | 0.9964 / 0.9570; 4/7 | not scheduled | 1 → 1; not scheduled / 1 op |
| p05 / transition JC 8 | 1.0519 / 1.0359; 3/7 | not scheduled | 32 → 32; not scheduled / 32 op |
| p05 / transition LG+G4+I 8 | 0.8873 / 0.9356; 5/7 | not scheduled | 62 → 32; not scheduled / 32 op |
| p09 / spr 32 balanced 5 | 1.0384 / 0.9481; 3/7 | 0.9526 / 0.9518; 7/7 | 13955 → 12087; 13955 → 12087 / 1116 op |
| p09 / spr 32 ladder 5 | 0.9107 / 0.9366; 5/7 | 0.9634 / 0.9662; 7/7 | 15351 → 13933; 15351 → 13933 / 602 op |
| p09 / spr 128 balanced 5 | 0.9253 / 0.9656; 6/7 | 0.9838 / 0.9755; 5/7 | 81099 → 71935; 81099 → 71935 / 5852 op |
| p09 / spr 128 ladder 5 | 0.9852 / 1.0050; 4/7 | 0.9900 / 0.9894; 4/7 | 198917 → 192699; 198917 → 192699 / 2714 op |
| p09 / spr 512 balanced 5 | 0.9034 / 0.9678; 4/7 | 0.9497 / 0.9523; 6/7 | 390984 → 352636; 390984 → 352636 / 25052 op |
| p09 / spr 512 ladder 5 | 0.8891 / 1.0504; 4/7 | 0.9914 / 0.9874; 6/7 | 2960659 → 2935241; 2960659 → 2935241 / 11162 op |
| p09 / spr 32 balanced 0 | 1.0996 / 0.9950; 2/7 | 0.9630 / 0.9629; 7/7 | 39687 → 34107; 39687 → 34107 / 3292 op |
| p09 / spr 32 balanced 1 | 0.9922 / 1.0102; 4/7 | 1.0030 / 1.0038; 3/7 | 1227 → 1107; 1227 → 1107 / 56 op |
| p10 / root 16 balanced all | 0.8790 / 0.8793; 7/7 | 0.8996 / 0.8989; 7/7 | 143 → 115; 143 → 115 / 29 op |
| p10 / root 16 ladder all | 0.8505 / 0.8719; 6/7 | 0.8995 / 0.8994; 7/7 | 142 → 114; 142 → 114 / 29 op |
| p10 / root 128 balanced all | 0.9933 / 0.9728; 4/7 | 0.8856 / 0.8854; 7/7 | 1044 → 792; 1044 → 792 / 253 op |
| p10 / root 128 ladder all | 0.9135 / 0.8775; 4/7 | 0.8681 / 0.8696; 7/7 | 1041 → 789; 1041 → 789 / 253 op |
| p10 / root 1000 balanced all | 0.8495 / 0.8332; 7/7 | 0.8557 / 0.8559; 7/7 | 8023 → 6027; 8023 → 6027 / 1997 op |
| p10 / root 1000 ladder all | 0.9276 / 0.9071; 5/7 | 0.8706 / 0.8729; 7/7 | 8020 → 6024; 8020 → 6024 / 1997 op |
| p11 / newick 16 balanced no-lengths | 0.8189 / 0.8683; 7/7 | 0.8756 / 0.8756; 7/7 | 10 → 7; 10 → 7 / 1 op |
| p11 / newick 16 ladder no-lengths | 1.0456 / 1.0096; 3/7 | 0.9686 / 0.9688; 7/7 | 13 → 13; 13 → 13 / 1 op |
| p11 / newick 128 balanced no-lengths | 0.8134 / 0.8418; 7/7 | 0.8533 / 0.8530; 7/7 | 95 → 64; 95 → 64 / 1 op |
| p11 / newick 128 ladder no-lengths | 0.9496 / 0.9486; 6/7 | 0.9479 / 0.9482; 7/7 | 129 → 126; 129 → 126 / 1 op |
| p11 / newick 1000 balanced no-lengths | 0.8683 / 0.8586; 7/7 | 0.8721 / 0.8716; 7/7 | 766 → 509; 766 → 509 / 1 op |
| p11 / newick 1000 ladder no-lengths | 0.9140 / 0.9019; 7/7 | 0.8653 / 0.8651; 7/7 | 1110 → 998; 1110 → 998 / 1 op |
| p11 / newick 128 balanced lengths | 1.0852 / 1.0569; 2/7 | 1.0124 / 1.0141; 2/7 | 357 → 357; 357 → 357 / 1 op |
| p11 / newick 128 balanced long-no-lengths | 0.9680 / 0.9362; 6/7 | 0.9376 / 0.9282; 7/7 | 639 → 512; 639 → 512 / 1 op |
| p12 / optimizer 3 balanced finite | 0.7907 / 0.7958; 7/7 | 0.8079 / 0.8083; 7/7 | 62 → 41; 62 → 41 / 1 op |
| p12 / optimizer 3 balanced analytic | 0.7272 / 0.7168; 7/7 | 0.7276 / 0.7276; 7/7 | 49 → 28; 49 → 28 / 1 op |
| p12 / optimizer 8 balanced finite | 0.8081 / 0.8228; 7/7 | 0.8557 / 0.8510; 7/7 | 116 → 71; 116 → 71 / 1 op |
| p12 / optimizer 8 balanced analytic | 0.7463 / 0.7371; 7/7 | 0.7252 / 0.7250; 7/7 | 91 → 46; 91 → 46 / 1 op |
| p12 / optimizer 24 balanced finite | 0.9170 / 0.9010; 7/7 | 0.9641 / 0.9643; 7/7 | 125 → 76; 125 → 76 / 1 op |
| p12 / optimizer 24 balanced analytic | 0.9531 / 0.9291; 7/7 | 0.8985 / 0.8996; 7/7 | 98 → 49; 98 → 49 / 1 op |

The four historical selections require a benefit in the **same condition in both series**: at least 6/7 faster pairs and either ≥5% median wall reduction or fewer C++ allocation requests with a median below one. Every confirmation condition for each selected proposal stays at or below the 1.03 regression ceiling. P10's historical result is retained as evidence of prior work, not a new current contribution.

- p02 qualifying paired conditions: shared GTR+G4+I 128.
- p10 qualifying paired conditions: root 16 balanced all; root 16 ladder all; root 1000 balanced all.
- p11 qualifying paired conditions: newick 16 balanced no-lengths; newick 128 balanced no-lengths; newick 128 ladder no-lengths; newick 1000 balanced no-lengths; newick 1000 ladder no-lengths; newick 128 balanced long-no-lengths.
- p12 qualifying paired conditions: optimizer 3 balanced finite; optimizer 3 balanced analytic; optimizer 8 balanced finite; optimizer 8 balanced analytic; optimizer 24 balanced finite; optimizer 24 balanced analytic.

The independent screening audit passes **68 cells / 1,088 timed-and-warmup process records / 68 exact allocation-probe pairs**. Six rejected-candidate conditions were intentionally excluded from confirmation; five static proposals were never timed. Those decisions do not create silently missing scheduled processes.

### Retained initial regressions

| Condition | Initial wall / CPU; faster pairs | Confirmation wall |
|---|---:|---:|
| p04 / profile GTR+G4+I 8 | 1.1186 / 1.0584; 1/7 | not scheduled |
| p04 / profile GTR+G4+I 128 | 1.0419 / 1.0057; 2/7 | not scheduled |
| p05 / transition JC 8 | 1.0519 / 1.0359; 3/7 | not scheduled |
| p09 / spr 32 balanced 5 | 1.0384 / 0.9481; 3/7 | 0.9526 |
| p09 / spr 32 balanced 0 | 1.0996 / 0.9950; 2/7 | 0.9630 |
| p11 / newick 16 ladder no-lengths | 1.0456 / 1.0096; 3/7 | 0.9686 |
| p11 / newick 128 balanced lengths | 1.0852 / 1.0569; 2/7 | 1.0124 |

Initial regressions are retained even when longer confirmation later improves. Historical scope is affected kernels, not a general multiplier for completed ML inference. P02 applies only to the opt-in cached shared-root path at ≥1000 taxa.

## Historical 3d825c9 plus four-change integration

This separate, now superseded source preserved the certified sequence candidate frontiers from `3d825c9b5753b2a47c93d69879f5966c7b5d1ee8` and combined P02/P10/P11/P12. Its delivery-checked binary is 0.1.8-dev, SHA-256 `96ccc74771a43482c4705143a17d351db7d64b96aeab261e063898682d88c65c`, under the old worktree. It is **not** the current joint source based on `0ac8c26` plus three new proposals.

Its completed independent kernel audit covers **23 conditions / 161 measured pairs / 368 timed-and-warmup process records / 23 allocation-probe pairs**. Full fingerprints and work match. Proposal IDs label workload families; the candidate here contains all four changes.

| Historical combined condition | Wall / CPU ratio | Faster pairs | Untimed allocations before → after |
|---|---:|---:|---:|
| p02 / shared JC 128 | 0.9383 / 0.9381 | 7/7 | 0 → 1 / 1 op |
| p02 / shared GTR+G4+I 128 | 0.9141 / 0.9153 | 7/7 | 0 → 1 / 1 op |
| p02 / shared LG+G4+I 128 | 0.9608 / 0.9611 | 6/7 | 0 → 1 / 1 op |
| p10 / root 16 balanced all | 0.8834 / 0.8840 | 7/7 | 143 → 115 / 29 op |
| p10 / root 16 ladder all | 0.8745 / 0.8755 | 7/7 | 142 → 114 / 29 op |
| p10 / root 128 balanced all | 0.8788 / 0.8742 | 7/7 | 1044 → 792 / 253 op |
| p10 / root 128 ladder all | 0.8632 / 0.8622 | 7/7 | 1041 → 789 / 253 op |
| p10 / root 1000 balanced all | 0.8889 / 0.8879 | 7/7 | 8023 → 6027 / 1997 op |
| p10 / root 1000 ladder all | 0.8854 / 0.8863 | 7/7 | 8020 → 6024 / 1997 op |
| p11 / newick 16 balanced no-lengths | 0.8720 / 0.8735 | 7/7 | 10 → 7 / 1 op |
| p11 / newick 16 ladder no-lengths | 0.9756 / 0.9757 | 7/7 | 13 → 13 / 1 op |
| p11 / newick 128 balanced no-lengths | 0.8479 / 0.8481 | 7/7 | 95 → 64 / 1 op |
| p11 / newick 128 ladder no-lengths | 0.9327 / 0.9375 | 7/7 | 129 → 126 / 1 op |
| p11 / newick 1000 balanced no-lengths | 0.8652 / 0.8654 | 7/7 | 766 → 509 / 1 op |
| p11 / newick 1000 ladder no-lengths | 0.8798 / 0.8800 | 7/7 | 1110 → 998 / 1 op |
| p11 / newick 128 balanced lengths | 0.9952 / 0.9948 | 5/7 | 357 → 357 / 1 op |
| p11 / newick 128 balanced long-no-lengths | 0.9288 / 0.9291 | 7/7 | 639 → 512 / 1 op |
| p12 / optimizer 3 balanced finite | 0.8026 / 0.8034 | 7/7 | 62 → 41 / 1 op |
| p12 / optimizer 3 balanced analytic | 0.7380 / 0.7378 | 7/7 | 49 → 28 / 1 op |
| p12 / optimizer 8 balanced finite | 0.8538 / 0.8523 | 7/7 | 116 → 71 / 1 op |
| p12 / optimizer 8 balanced analytic | 0.7299 / 0.7291 | 7/7 | 91 → 46 / 1 op |
| p12 / optimizer 24 balanced finite | 0.9636 / 0.9640 | 7/7 | 125 → 76 / 1 op |
| p12 / optimizer 24 balanced analytic | 0.9024 / 0.9012 | 7/7 | 98 → 49 / 1 op |

All observed integrated ratios, including any above 1.03, remain in the table and evidence. They are not pooled with the old single-proposal screening or future shared-source timings.

## Historical correctness checks

| Historical source / scope | Actual result |
|---|---|
| 2814e62 screening baseline native | 55/55 pass; [raw log](/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/performance-12-20261025/baseline-ctest.log) |
| 3d825c9 refreshed baseline native | 56/56 pass; [raw log](/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/performance-12-20261025/integration/logs/baseline/ctest.stdout.log) |
| 3d825c9 plus four proposals: native Release | 56/56 pass; [raw log](/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/performance-12-20261025/delivery/native-ctest.stdout.log) |
| Same historical source: Release references | 69/69 pass; [raw log](/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/performance-12-20261025/delivery/reference-ctest.stdout.log) |
| Same historical source: ASan + UBSan | 56/56 pass; [raw log](/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/performance-12-20261025/delivery/safety-ctest.stdout.log) |
| Same historical source: installed executable | Version/JSON/history/document/trace contracts pass |
| Historical P11 verifier | 4,053 exact-content/ownership/fault checks pass |
| Historical P12 Release comparator | 720 exact observable traces; 156 interruption/retry cases pass |
| Historical P12 ASan/UBSan comparator | 720 exact observable traces; 156 interruption/retry cases pass |

Historical sanitizers use Debug **-O1 -g**, assertions enabled, with core and pinned BEAGLE instrumentation. macOS leak detection is off. Optimizer equality is checked within each build; the different Release/sanitizer digests are not a cross-build equivalence claim. Native builds have no Python dependency; mathematical references remain development-only.

Historical tested source inventory: **167 files**, SHA-256 `9c749d4ac437d8dda4026ed94cc6ceae991d247b0040b32b537ff467ce9e0e00`. All historical logs, source, binary and library identities stay in [evidence.json](evidence.json).

## Superseded work and separate final delivery

| Workflow | Disposition | Actual rows / planned slots |
|---|---|---:|
| Old inference | missing / superseded; 80 planned slots missing | 0 / 80 |
| Old five_method | missing / superseded; 560 planned slots missing | 0 / 560 |

These missing slots belong to an unstarted superseded historical workflow; they are not completed final runs, zero-error results or failed measurements. The separate current shared-source native/reference/sanitizer/install checks, completed standing-inference controls and full GeneRax DL/DTL plus aioi DL/DTL/DTLX560-row refresh all pass; see the final evidence linked above. Those actual final runs do not retroactively fill these superseded historical slots.

The current P02/P11/P12 shared-library kernel panel completes17 conditions,272 process records and17 exact allocation-probe pairs with a separate helper/receipt. P10 is already upstream. No future shared result is inferred from historical check counts or matching version text.

## Historical outcome inventory

Counts are success / partial / timeout / failed / missing / unrun / other. These denominators concern the listed historical scheduled processes, not the unstarted superseded inference/five-method slots above.

| Scope | Outcomes |
|---|---|
| Initial screening timed and warmup | 592 / 0 / 0 / 0 / 0 / 0 / 0 |
| Initial screening allocation | 74 / 0 / 0 / 0 / 0 / 0 / 0 |
| Initial screening calibration | 37 / 0 / 0 / 0 / 0 / 0 / 0 |
| Confirmation screening timed and warmup | 496 / 0 / 0 / 0 / 0 / 0 / 0 |
| Confirmation screening allocation | 62 / 0 / 0 / 0 / 0 / 0 / 0 |
| Confirmation screening calibration | 31 / 0 / 0 / 0 / 0 / 0 / 0 |
| Old four-change integration timed and warmup | 368 / 0 / 0 / 0 / 0 / 0 / 0 |
| Old four-change integration allocation | 46 / 0 / 0 / 0 / 0 / 0 / 0 |
| Old four-change integration calibration | 23 / 0 / 0 / 0 / 0 / 0 / 0 |

The original input-preparation failure was preserved before inference; it does not contribute a scientific success row. Its receipt/error and absolute evidence path remain recorded in the evidence.

All historical timings use the shared M2 Max / Clang 21 host, a shared execution lock, one worker and no overlapping study builds/tests/audits. Unrelated user/OS work and a long-running inference can contribute noise. Historical sources, failures, initially regressing cells and the original specification bundle are retained.
