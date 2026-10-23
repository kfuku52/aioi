# Performance proposals, 2026-10-23

This study follows the user's request for ten proposals, one separate subagent
per proposal, deeper validation of promising changes, and a local production
commit. It preserves the initial dirty tree and its unrelated implementation
work. This report records the local-commit phase. The subsequently requested
push is covered separately in [push_report.md](push_report.md).

**Final decision:** proposals 6, 8 and 9 pass the standalone and combined gates.
Seven proposals are rejected. The independent cache transaction repair and its
regression test are included with the three selected optimizations.

| # | Proposal | Assessment |
|---|---|---|
| 1 | [Bounded stack edge scratch](01_edge_scratch/report.md) | Rejected: fewer allocations, but representative wall regressions remain in long confirmation. |
| 2 | [Hoist derivative products](02_derivative_products/report.md) | Rejected before timing: 216/879 actual production records differ; one boundary gradient/Hessian differs by 8/34 ULP. |
| 3 | [Remove native pruning clears](03_native_clear/report.md) | Rejected: 0.4–1.9% measured reductions, no allocation saving, below the registered 5% criterion. |
| 4 | [Direct transition storage](04_transition_storage/report.md) | Rejected: DNA benefits and five saved allocations/update, but representative AA wall median regresses 12.05%. |
| 5 | [Positive-recipient initialization](05_positive_initialization/report.md) | Rejected after three complete 28-cell series: 1,372 samples preserve exact output, but the final comb/8/descendants cell regresses 4.87%. No sanitizer/public-model follow-up was run after this gate failed. |
| 6 | [Fixed DTLX mixture storage](06_dtl_mixture_storage/report.md) | Adopted: two fewer allocations per uncached internal mixture, 112/112 measured kernel pairs exact; independent tiny-DL kernel median improves 7.20%, larger cells are approximately flat. CLI/SAN and the 910-check artifact audit pass. |
| 7 | [Owned triangular RHS reuse](07_triangular_rhs/report.md) | Rejected: one allocation saved per solve and exact outputs, but the 1000-state direct solve regresses 7.47% (6/7 pairs above 3%). |
| 8 | [Canonical-Newick construction](08_canonical_newick/report.md) | Adopted: three complete exact-output series; no-length kernel improves 24–49%; consistent SAN, CLI equality and final aggregation pass. |
| 9 | [Finite-difference vector reuse](09_optimizer_scratch/report.md) | Adopted: affected kernels repeatedly improve 24–35%, with exact traces/fits. The original short CLI +6.97% is retained; independent short/long follow-ups pass. Scheduling noise prevents a reliable whole-CLI speed claim. |
| 10 | [Scalar LU/residual access](10_dense_scalar/report.md) | Both variants rejected before timing: the original has 344 returned-bit record differences; the residual-only variant changes acceptance on 949/11,776 boundary inputs. No timing cells were run. |

The frozen Release baseline passed 57/57 native CTests. Workloads, gates and
exceptions are registered in [protocol.md](protocol.md); the original source
and environment are identified in [baseline.md](baseline.md). Measurements use
the same Apple M2 Max/Apple Clang host and flags, one warmup and seven alternating
pairs. Study builds, checks and timings share an execution lock with other local
validation work. OS/user jobs remain a source of noise. Short or inconsistent
wall differences do not establish a speedup.

Each numbered report records the exact scope, numerical/ownership/failure checks,
retained failures, cancelled or unrun cases, timing denominators and limits. The
matching `benchmarks/performance_round2_20261023/` directories retain reproducible
harnesses and patches. Full raw records and frozen source/binary inventories are
under ignored `benchmarks/results/performance-round2-20261023/`; they are preserved
locally. Rejected patches in the experiment directory are not production changes.

The independent [sequence cache recovery repair](sequence_transaction.md) fixes
a verified pre-existing transaction defect exposed by these checks. Its new
DNA regression fails against the original archive and passes against the guard,
recovering 432 injected interruptions against independent pruning.

The production selection also has HEAD-compatible patches under
`benchmarks/performance_round2_20261023/commit-patches/`. The first direct
application of the experimental canonical patch to a temporary index failed
because its adjacent context contains the pre-existing AA extension. The
canonical and evaluation function bodies themselves are byte-identical in HEAD
and the frozen dirty baseline. Regenerating only those two function changes
against HEAD succeeds in a separate temporary review index, with no real index
changes. The resulting function bodies are exactly the measured implementations;
the adaptation adds no AA or other unrelated implementation. Only the paths in
`selection.json` are applied; the rejected P05 HEAD adaptation remains an
unapplied experiment fixture.

The mixture change keeps five owning `shared_ptr`s alive while borrowing only
the active term span, including cache eviction. It removes two heap allocations
per uncached internal mixture without changing terms, weights or normalization.
Canonical Newick retains lexical ordering, quoting, precision and the arbitrary
arity path; binary nodes use two strings and a generic recursive lambda. The
optimizer copies its two finite-difference trial vectors once per gradient and
restores the changed coordinate, preserving the evaluation sequence and analytic
gradient path. These are the production optimizations selected by the registered
gates; the rejected experiment patches remain fixtures only.

The working-source validation includes pre-existing uncommitted AA/experimental
extensions. A separate source exported from the initial HEAD plus only the
selected commit patches and new regression tests checks that the commit stands
alone. These source scopes are recorded separately; the existing extensions
are not included in this commit.

One clean-source reference fixture still hardcodes `build-local-msc/aioi` for
its final-score replay despite receiving an explicit executable argument. Its
first full CTest run passed 57/58, with only that missing-path failure. The
existing working-tree fixture fix belongs to preceding work and remains outside
this commit. The isolated replay uses a symlink at the historical path pointing
to the exact clean validated binary, records its SHA-256, and leaves all frozen
source files unchanged. The alias is a validation-only workaround; remove it
once the existing explicit-executable fixture fix is committed. Original failure
and replay receipts/logs remain separate.

P07's first harness attempt failed on the documented Newick nesting limit before
timing. Its source identities/logs remain, but its failed-attempt binaries were
overwritten by the corrected build before archival. This is an evidence-retention
limitation, not a reconstructed or passing original attempt. Corrected binaries
and all resulting timing/rejection evidence are retained.

## Combined correctness validation

| Source and build | Actual result |
|---|---|
| Frozen dirty baseline, Release, reference tests off | 57/57 native CTests pass. |
| Selected changes on the frozen working source, Release, references on | 70/70 CTests pass, including the development-only Python references. |
| Initial HEAD plus only selected commit changes, Release, references on | Initial 57/58 pass; one historical fixture-path failure. The isolated replay of that one test passes 1/1 against the same binary. No frozen source files change. |
| Selected working source, consistent full-core/BEAGLE ASan+UBSan | 15/15 affected CTests pass; AA/DNA, cache/fault recovery, streams, reuse and gradient coverage. |

Sanitizers use `-O1 -g -DNDEBUG`, container-overflow checks on, halt-on-error on,
and leak detection off. This is memory/undefined-behavior coverage on the Mac,
not a leak-detection claim. The Release reference option is development-only;
native compilation remains independent of Python. Test totals differ by source
scope/configuration and are not a throughput comparison. Commands, every original
failure, the replay alias/target SHA-256, source manifests and separate receipts
are preserved in the raw study directory.

## Actual integrated inference pairs

All four registered cells completed one warmup plus seven alternating measured
pairs: **64/64 processes succeed, 28/28 measured pairs are exact** for scientific
JSON, emitted tree, search trace and work counts. All eight warmup processes
also succeed with exact paired output. Failure/partial/timeout/missing/unrun
counts are zero. Each process has a 180-second external ceiling.

| Fixed cell | Baseline/candidate median wall s | Median paired wall ratio | Baseline/candidate median CPU s | Baseline/candidate peak RSS median MiB |
|---|---:|---:|---:|---:|
| JC, DL | 0.10045 / 0.10070 | 1.00229 | 0.09 / 0.09 | 4.609 / 4.625 |
| JC, DTL | 0.10979 / 0.11317 | 1.01556 | 0.09 / 0.10 | 4.766 / 4.734 |
| JC, DTLX | 0.22217 / 0.22012 | 0.99091 | 0.20 / 0.20 | 6.063 / 6.047 |
| LG+G4+I, AA-8, DL | 17.48460 / 17.59197 | 1.00973 | 17.36 / 17.33 | 38.250 / 39.719 |

The ratio is the median of the seven paired ratios, not the ratio of the two
marginal medians. No cell establishes a whole-inference speedup. Short DNA CPU
values have 0.01-second collector granularity and do not resolve small changes.
AA RSS marginal medians rise 1.469 MiB; paired RSS ratios range 0.9541–1.0896
with median 1.01357. This series establishes no whole-process memory saving;
the observed resource variation and every sample are retained. The optimizations'
evidence is the confirmed affected-kernel/allocation benefit and exact completed
inference work, with no paired wall median above the registered 3% regression
ceiling.

## Five-method refresh and evidence

10案を別々のサブエージェントで検証し、DTLX混合項の固定領域化、canonical Newick生成、有限差分ベクトル再利用の3案を採用。
[10案の最終報告](report.md)と[機械可読の根拠](evidence.json)を参照。
局所kernel・割り当て削減の効果であり、推論全体の高速化は主張しない。

実測binaryは `benchmarks/results/performance-round2-20261023/final-working-release/aioi`、SHA-256 `64b74a6806baed881bf5d56526db1d3529dc1528553b86affac01706e2a2b08a`。
2026-10-23の新規測定。Apple M2 Max、Clang21、各手法CPU1 worker、seed0、SPR半径5、1反復。
各実行60秒上限、aioi全尤度評価上限500000（探索100 rounds/K24）。
GeneRax DL/DTLとaioi DL/DTL/DTLXの全手法を登録どおり実行し、再利用・旧測定importは0。
共通wall上限であり、同じ実消費時間・CPU時間・評価回数の比較ではない。
GeneRaxは固有の停止規則を使う。生のjoint尤度をツール間順位に使わない。

既存standing cohort: **112入力・20 family、560/560 success**。5手法共通組112、全手法success組112。
RFは共通組の正規化unrooted RFをfamily内で平均し、20 familyを等重みで平均。

| Method | success / partial / timeout / failed / missing / other | Common RF | Common family-mean wall s | All-attempt median wall s |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.12999 | 0.18145 | 0.14264 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.09807 | 0.18706 | 0.14414 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.13355 | 0.31723 | 0.17906 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.10458 | 0.31728 | 0.19534 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 0.08661 | 0.95592 | 0.41515 |

既存AA control: **2入力・2 family、9 success / 1 timeout、10枠すべて記録**。
既に生成済みの8/16taxa LG+G4+I controlsであり、今回の新規独立検証familyではない。
5手法共通組と全手法success組はともに**1/2（AA-8のみ）**。
AA-16のaioi DTLXは60秒timeoutで、RFやscoreを0/successへ置換していない。

| Method | success / partial / timeout / failed / missing / other | Common RF | Common family-mean wall s | All-attempt median wall s |
|---|---:|---:|---:|---:|
| GeneRax_DL | 2 / 0 / 0 / 0 / 0 / 0 | 0.00000 | 7.82460 | 18.54009 |
| GeneRax_DTL | 2 / 0 / 0 / 0 / 0 / 0 | 0.00000 | 7.39976 | 18.08117 |
| aioi_DL | 2 / 0 / 0 / 0 / 0 / 0 | 0.00000 | 17.12992 | 35.98850 |
| aioi_DTL | 2 / 0 / 0 / 0 / 0 / 0 | 0.00000 | 17.58679 | 36.94681 |
| aioi_DTLX | 1 / 0 / 1 / 0 / 0 / 0 | 0.00000 | 36.98226 | 48.49296 |

`Common`列は共通組だけを使う。`All-attempt`列は打ち切りを含む全観測実行のwall中央値で、完走時間の推定ではない。
partial/failed/missing/未実行は全570枠で0。569 success、1 timeout。全status、母数、入力・binary・libraryのhash、全実行keyと出力inventoryを保持。
独立RF検査1138件、完了したaioi341件のschema/予算/trace/最終DTL照合とfresh固定状態replayを通過。
独立配列尤度の最大絶対差はJC `1.182e-11`、AA `2.910e-11`。
fresh最終状態の最大絶対差は `1.819e-12`。

別途、統合前後4条件の7組ずつ・64実行は全success、28/28 measured pairsで科学出力・tree・trace・処理量が一致。
対応wall比中央値はDL1.00229、DTL1.01556、DTLX0.99091、AA-DL1.00973。
共有ホスト上の記述的な1反復比較であり、旧測定との速度差や新しい精度改善の証明には使わない。
AAの検証は既存dirty working-source scope、commit単独の検証は別のclean exportとして分けている。

The numbered reports preserve their standalone handoff phase; the combined
results and final decision above supersede their pending-parent-validation notes.
The compact [evidence.json](evidence.json) records binary/source/compile flags,
validation receipts, every panel denominator/status, paired resource ratios and
SHA-256 identities for all ten proposal audits. Full raw data remain local under
`benchmarks/results/performance-round2-20261023/`; none of that raw history is
overwritten or included as production source.
