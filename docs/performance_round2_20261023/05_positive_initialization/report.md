# Proposal 05: rejected after final confirmation

**Reject P05; do not apply its production patch.** The final registered all-cell
series failed the unchanged 3% wall-regression ceiling: comb/eight-tips/descendants
had median paired candidate/baseline wall ratio **1.048691897543878**. Fourteen
cells reproduced >=5% improvement across all three series, but that does not waive
the regression gate. No additional timing retries, variants, or validation runs
were launched after rejection. Production `positive_recipients.cpp` still matches
the frozen baseline; the isolated candidate and all evidence remain preserved.

The candidate removed two redundant full-vector initializations from the actual
independent positive-recipient production operator. Subtree/sibling/descendant
arithmetic and division order stayed unchanged. Incomparable scratch was resized
and its root explicitly zeroed; preorder propagation overwrote reachable nonroot
slots. Output was resized and each slot assigned its original division or positive
zero. Input copying preceded output mutation, preserving public input/output alias.
No optimized aggregation or external naive algorithm replaced the timed operator.

Release correctness passed **84,153,545 checks** across **4,000** balanced/comb,
1–1000-tip, descendant-mode cases with shuffled IDs/root; the gate covered exact
means/counts, zero/tiny/large values, input/output alias, repeated calls, input-size
exceptions, and selected fresh-allocation-failure/retry cases. Digest:
`ed7c19aeecc39ae4`; verification process wall was 1.540 seconds. The compiler/flags
came directly from frozen CMake `flags.make`: absolute Apple C++, C++20,
`-O3 -DNDEBUG`, arm64, explicit macOS SDK, and the original warnings; no fast-math.

Every series completed all **28 registered cells** with one warmup pair and seven
alternating measured pairs. First-series iterations came only from baseline
calibration (~0.1-second target); series two used every original count times five,
and series three used every original count times ten (~one-second target).
Nothing was selected or dropped based on candidate timing. All paired scientific
digests and working-memory estimates matched; warmed timed loops allocated zero
in both versions. Construction/first-call probes, wall/CPU/process time, peak RSS,
allocation counts, commands, exits, and source/binary hashes are retained.

First-series median paired kernel wall ratios (below one is faster),
**28 cells / 476 process samples**:

| Tips | Balanced, incomparable | Balanced, descendants | Comb, incomparable | Comb, descendants |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.8536 | 0.8551 | 0.8561 | 0.8607 |
| 2 | 0.8158 | 0.7646 | 0.6712 | 0.7669 |
| 8 | 0.7776 | 0.9681 | 0.8096 | 1.0010 |
| 50 | 0.8184 | 0.9066 | 0.9482 | 0.9418 |
| 100 | 0.9589 | 0.9839 | 0.9518 | 0.9638 |
| 500 | 0.9441 | 0.9546 | 0.9619 | 0.9705 |
| 1000 | 0.9502 | 0.9773 | 0.9683 | 0.9785 |

Second-series ratios, **28 cells / 448 samples**:

| Tips | Balanced, incomparable | Balanced, descendants | Comb, incomparable | Comb, descendants |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.8652 | 0.8526 | 0.8501 | 0.8712 |
| 2 | 0.8176 | 0.7592 | 0.7463 | 0.7556 |
| 8 | 0.7825 | 0.9672 | 0.8319 | **1.030145** |
| 50 | 0.8604 | 0.9169 | 0.9472 | 0.9428 |
| 100 | 0.9579 | 0.9856 | 0.9354 | 0.9635 |
| 500 | 0.9664 | 0.9288 | 0.9060 | 0.8647 |
| 1000 | 0.9745 | 0.9601 | 0.9910 | 1.0194 |

The second gate correctly stopped with exit 3 before SAN/public-model work. Its
failing cell had paired CPU median 0.96129744 and paired wall ratios ranging
0.80499–1.42326. This motivated the separately preregistered final all-cell series;
CPU improvement was never substituted for the wall criterion.

Third/final ratios, **28 cells / 448 samples**:

| Tips | Balanced, incomparable | Balanced, descendants | Comb, incomparable | Comb, descendants |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 0.8676 | 0.8539 | 0.8500 | 0.8536 |
| 2 | 0.8091 | 0.7610 | 0.6760 | 0.7670 |
| 8 | 0.7767 | 0.9696 | 0.8156 | **1.048692** |
| 50 | 0.8230 | 0.9140 | 0.9203 | 0.9372 |
| 100 | 0.9692 | 0.9890 | 0.9560 | 0.9612 |
| 500 | 0.9495 | 0.9465 | 0.9641 | 0.9466 |
| 1000 | 0.9633 | 0.9472 | 0.9609 | 0.9498 |

Only comb/eight-tips/descendants exceeded 1.03 in the third series. Its paired CPU
median was 0.98851994; baseline/candidate kernel wall medians were 1.020608166 /
1.114258667 seconds, and CPU medians 1.002866 / 0.998183 seconds. The registered
statistic is the median of paired ratios, so dividing the separate wall medians
produces a different number. Shared-host user/OS variability remains a limitation;
it does not authorize acceptance, cell removal, or another retry. The final
continuation exited 3 before any SAN/public-reference stages.

The serialized final audit verified **1,372 retained samples**, all 84 cell-series
rows, original calibrated iteration multipliers, exact pairs, zero warm allocations,
all original and second-script hashes, the final rejection/early-stop history,
and absence of validation-stage execution. The following planned stages remain
explicitly **UNRUN**: standalone consistent ASan/UBSan operator verification;
complete native public reference scores/gradients/clone updates and public ML;
original public-reference unit comparison; and targeted fully consistent
core/newick/timing/BEAGLE sanitizer reference/ML checks. Their fixture/registration
sources are retained as unexecuted preparation, with no validation claim.

Scope: this reference operator is already used by CLI fresh final undated
verification (`analysis.cpp` calls `make_reconciliation(...,true)`; `dated.cpp`
selects positive subtrees and batched solve). Ordinary search scoring/ML uses its
existing optimized backend. There is no invented aggregation option and no
whole-CLI speedup claim. Since P05 is rejected, no P05 integrated native/reference,
CLI, or five-method speedup/adoption result is claimed.

Evidence lives under
`benchmarks/results/performance-round2-20261023/05_positive_initialization/`:
`build/manifest.json`, `verification.json`, `series-{1,2,3}/` raw samples/metadata/
calibration/summaries, `confirmation-review.json`, `third-assessment.json`,
`third-continuation-commands.json`, and `final-rejection-audit.json`. The original
registration and separately registered deeper/third scopes remain in this report
folder. All study builds/tests/timing/audits used the common serialization wrapper.
