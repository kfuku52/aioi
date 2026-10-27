<!-- BEGIN DP REUSE CACHE 20261027 -->
## DP再計算・cache検証の共通5手法更新（2026-10-27）

既存ソースを固定し、DTL/DTLXの全体時間を比較。初回280/280成功・出力一致。独立確認と大規模8枠の打切りを全て保持。
製品へのprototype採用はなく、既定設定は維持。native71/71、全inventory/科学出力監査と既存112入力・20family・全5手法の新規比較を実行。

| 方法 | 状態 | family平均wall秒 |
|---|---|---:|
| GeneRax_DL | {'success': 112} / 112 | 0.1757 |
| GeneRax_DTL | {'success': 112} / 112 | 0.1830 |
| aioi_DL | {'success': 112} / 112 | 0.2880 |
| aioi_DTL | {'success': 112} / 112 | 0.2943 |
| aioi_DTLX | {'success': 112} / 112 | 0.9055 |

[候補別・独立確認・全状態・限界](dp_reuse_cache_20261027.md) · [機械可読の監査](validation/dp-reuse-cache-20261027/summary.json)。
<!-- END DP REUSE CACHE 20261027 -->

<!-- BEGIN LARGE RUNTIME 20261027 -->
## 大きい入力のwhole-command比較（2026-10-27）

前回検証済みinstalled7fa4ae40…を明示し、3つの固定size-stress入力に全5手法を新規実行した。
DNA JC100 sites/100 patterns、共通の生成balanced初期木（NJではない）、1worker、seed0、60秒wall。
aioiは評価上限10^9、100rounds/SPR5/K24、cache既定。通常112入力の500000評価回帰とは別suiteである。

| 方法 | 50種/100gene（3反復中央値） | 200種/500gene（1反復） | 1000種/10000gene（1反復） |
|---|---:|---:|---:|
| GeneRax DL | 1.452秒・success3/3 | 49.662秒・success1/1 | >60秒・timeout1/1 |
| GeneRax DTL | 1.563秒・success3/3 | >60秒・timeout1/1 | >60秒・timeout1/1 |
| aioi DL | 2.922秒・success3/3 | >60秒・timeout1/1 | >60秒・timeout1/1 |
| aioi DTL | 2.342秒・success3/3 | >60秒・timeout1/1 | >60秒・timeout1/1 |
| aioi DTLX | 8.204秒・success3/3 | >60秒・timeout1/1 | >60秒・timeout1/1 |

25/25枠実行、16success/9timeout、partial/failed/missing/unavailable/late-output/cache-error/output-error0、reuse0。
50/100の対応時間比中央値はaioi DTL/GeneRax DTL1.480、DTLX/GeneRax DTL5.411。
大きい2条件はDTL/DTLXの完了時間比を出せず、同じ60秒を同じ速度と解釈しない。
各サイズ1入力で合成sequenceの性能試験であり、一般的な速度・精度優位は主張しない。
共通wall上限は同じ消費CPU、評価回数、探索量ではない。初回の引用ラベル不受理・低評価上限試行は別に保全した。
独立監査は25key/inventory/resources、RF32、GeneRax契約7、native JC/schema/final-DTL9を通過。
[条件・全状態・RSS](large_runtime_comparison_20261027.md) ·
[再現suite](../benchmarks/large_runtime_20261027/README.md) ·
[監査](validation/large-runtime-20261027/summary.json)。
<!-- END LARGE RUNTIME 20261027 -->

<!-- BEGIN DTLX SPEED VALIDATION 20261027 -->
## DTLX速度案は未採用、最小LRU復元修正後（2026-10-27）

実installed binaryによる常設112入力/20family・全5手法の新規比較。560/560正常、共通112/112、
reuse/import0。partial/failed/timeout/missing/unavailable/late-output/cache-error各0。
高速化prototypeは入れず、既存map型LRUの確保失敗時rollbackだけを修正した最終版である。

| 手法 | 成功/予定 | normalized unrooted RF | family平均wall秒 | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.129993 | 0.1990 | 11.28 |
| GeneRax_DTL | 112/112 | 0.098071 | 0.1997 | 11.32 |
| aioi_DL | 112/112 | 0.133551 | 0.3159 | 6.75 |
| aioi_DTL | 112/112 | 0.104577 | 0.3112 | 6.78 |
| aioi_DTLX | 112/112 | 0.086614 | 0.9563 | 8.31 |

ML/JC、seed0、1thread、60秒whole-command上限、aioi評価500000/100rounds/K24/SPR5、各入力1反復。
family内平均後に20familyを等重み集計。同じwall上限は同じ消費時間・CPU・評価数ではない。
旧時点との時間差を修正の因果的速度効果と解釈しない。固定workのage内蔵試作は約6%短縮したが、
対応した完了推論96コマンドは約1.14%差で3%採用基準未達だったため、製品へ採用していない。
独立監査は560 execution keys/inventories/resources、RF1120、GeneRax契約224、
native JC/schema/default/final-DTL336を通過。最大独立JC差1.18e-11。
[全条件・採否・制約](dtlx_speed_validation_20261027.md) ·
[実行suite](../benchmarks/dtlx_speed_validation_20261027/five_suite.json) ·
[最終監査](validation/dtlx-speed-validation-20261027/summary.json)。
<!-- END DTLX SPEED VALIDATION 20261027 -->

# 5手法の共通比較

<!-- BEGIN TREE SEARCH KERNELS 20261025 -->
## 2026-10-25 樹形候補生成の改善後（0.1.8-dev）

比較元main `3d825c9b5753b2a47c93d69879f5966c7b5d1ee8` に5案を適用した実installed binaryで、新規timing epochの全5手法を実行した。既存112入力/20familyの回帰suiteであり、新しい独立accuracy cohortではない。560/560 success、partial/failed/timeout/missing/unavailable/late-output各0、過去結果再利用0、共通組112。各入力1反復、CPU1、60秒whole-command上限、aioi総評価上限500000、SPR半径5、100 rounds/K24、seed0。同じwall上限は同じ実消費時間・CPU時間・評価回数ではない。平均はfamily内平均後のfamily等重み。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.1300 | 0.0628 | 0.2078 | 11.2718 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0981 | 0.0466 | 0.2131 | 11.3187 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.1336 | 0.0667 | 0.3290 | 6.7329 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.1046 | 0.0510 | 0.3316 | 6.7519 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0866 | 0.0426 | 0.9816 | 8.3844 | 0.1716 |

全keyとinventory560、独立RF1120、GeneRax契約224、native schema/budget/trace/最終DTL336、独立JC336、fresh fixed-state336を監査し通過した。kernelでは最大52.49%短縮したが、実CLI対応7組の全体時間比はDL1.0061/DTL1.0132/DTLX1.0050で、この小規模入力に全推論高速化の証拠はない。過去の表は削除・上書きしていない。

[条件別・全readout](tree_search_kernels_20261025/evidence/five-comparison.md)、[protocol/engine/library hash](tree_search_kernels_20261025/evidence/five-protocol.json)、[独立監査](tree_search_kernels_20261025/evidence/five-audit.json)、[12案と性能の限界](tree_search_kernels_20261025/report.md)。生結果は `benchmarks/results/tree-search-kernels-20261025/five/`、厳密な実行keyと出力inventoryは同 `five-cache/`。
<!-- END TREE SEARCH KERNELS 20261025 -->

<!-- BEGIN PERFORMANCE ROUND2 PUSH 20261023 -->
## Performance round2 delivery, 0.1.6-dev (2026-10-23)

The three selected improvements and regression test are integrated with remote
main `41d856ada6c819c54025641c26eb06ae231f63c2`. The upstream broader exception
recovery guard supersedes the local inner key-clearing catch. All unrelated
uncommitted work remains outside the published commit.

Actual merged-source checks: native Release **55/55**, Release with
reference oracles **68/68**, full Debug ASan+UBSan **55/55**,
and installed version/JSON/history/trace contracts all pass. These are macOS
checks with leak detection off; hosted Linux checks follow the push.

Fresh five-method panels use the actual 0.1.6-dev binary: standing 560
rows / 112 inputs / 20 families, statuses
`{"success": 560}`; AA 10 rows / 2 inputs / 2
families, statuses `{"success": 9, "timeout": 1}`. Reused/imported rows are zero. Every scheduled
method, missing/failure/timeout count, common-set denominator and observed
resource metric is retained in the [delivery report](performance_round2_20261023/push_report.md)
and [evidence](performance_round2_20261023/push_evidence.json).

The 60-second wall ceiling and 500,000-counted-evaluation native ceiling are
separate limits; one fresh repetition is descriptive. This integrated source
includes newer remote optimizations and is not a controlled before/after timing
comparison. Kernel savings do not establish whole-inference speedup.
<!-- END PERFORMANCE ROUND2 PUSH 20261023 -->

<!-- BEGIN PERFORMANCE ROUND2 20261023 -->
## 性能改善10案の最終比較（2026-10-23）

10案を別々のサブエージェントで検証し、DTLX混合項の固定領域化、canonical Newick生成、有限差分ベクトル再利用の3案を採用。
[10案の最終報告](performance_round2_20261023/report.md)と[機械可読の根拠](performance_round2_20261023/evidence.json)を参照。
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
<!-- END PERFORMANCE ROUND2 20261023 -->

2026-10-23、最終0.1.5-dev実バイナリ
`ec631eaf8c61b34ee43d76511ccfb8e5706b1d17fc38fd25dcd9d0cc57447872`で再測定。
掲載用とREADME既定の異なる2panelを、各112入力・20独立family・全5手法で更新した。
各560/560、計1120/1120がsuccess。partial/failed/timeout/missing/cache-errorは全て0、
旧実行の再利用・importも0。手法を精度で選別していない。

各入力はwall60秒、CPU1、DNA JC、ML、同じ種樹・配列・mapping・初期木。
SPR5/K24、native総評価500000（探索用は29回分を予約）/100rounds。
初期D=.1/L=.2/T=.1（DLはT=0）、GeneRax履歴復元とaioi根supportはoff。
率・origin/ascertainment・停止規則はツール間で異なり、消費時間・評価回数は揃わない。
時間は共有M2 Max上の各入力1反復で、今回の高速化の因果効果は別の対応付き試験で判定する。

## 掲載panel

全5手法が揃う共通組112、全手法successの組112。family内を平均してから20familyを等しく重み付け。

| 手法 | success / partial / その他 | RF ↓ | quartet誤り ↓ | 時間 s | peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0.0810 | 0.0353 | 0.1698 | 11.4383 |
| GeneRax_DTL | 112 / 0 / 0 | 0.0461 | 0.0192 | 0.1747 | 11.4836 |
| aioi_DL | 112 / 0 / 0 | 0.0753 | 0.0330 | 0.2397 | 6.5444 |
| aioi_DTL | 112 / 0 / 0 | 0.0488 | 0.0217 | 0.2714 | 6.5318 |
| aioi_DTLX | 112 / 0 / 0 | 0.0388 | 0.0170 | 0.8010 | 8.3126 |

[独立監査](validation/native-workspace-five-published-verification.json)。

## README既定panel

全5手法が揃う共通組112、全手法successの組112。family内を平均してから20familyを等しく重み付け。

| 手法 | success / partial / その他 | RF ↓ | quartet誤り ↓ | 時間 s | peak MiB |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0.1300 | 0.0628 | 0.1741 | 11.2555 |
| GeneRax_DTL | 112 / 0 / 0 | 0.0981 | 0.0466 | 0.1818 | 11.3039 |
| aioi_DL | 112 / 0 / 0 | 0.1336 | 0.0667 | 0.3130 | 6.7056 |
| aioi_DTL | 112 / 0 / 0 | 0.1046 | 0.0510 | 0.3153 | 6.7252 |
| aioi_DTLX | 112 / 0 / 0 | 0.0866 | 0.0426 | 0.9352 | 8.4053 |

[独立監査](validation/native-workspace-five-default-verification.json)。

各panelで560の実行key/inventory/command、1120のRF、336のnative schema/trace/独立JC尤度と
336の新規固定状態replayを監査し、全て通過した。原仕様bundle21ファイルのSHA-256も一致。
全1120行のRF/quartet/root指標は共有前候補と一致し、共有前候補も0.1.4-devと一致する。
このDNA比較は1000配列未満の従来経路を使う。巨大データの共有経路の数学・精度をこれだけで認定しない。
XはX1不一致モデルでありMSCと同一視しない。

入力・suite・上限・全statusは[登録protocol](validation/native-workspace-20261023-protocol.json)と
[共有経路の適用protocol](validation/native-workspace-final-20261023-protocol.json)、
個別の高速化・巨大データ・未採用実験は[性能検証](native_workspace_performance_20261023.md)を参照。
[0.1.4-devの従前表](validation/native-workspace-before-0.1.5-five-method-20261023.md)を全文保存した。
共有前0.1.5候補の別1120件も保存しており、最終候補の1120件に混ぜない。
未採用の全サイズ共有候補は5手法測定前に置き換え、計画1120件をnot-run-supersededとして別記した。
旧時間を新規対応付き測定として扱わない。


## 2026-10-25: candidate-frontier sequence preparation

Actual new binary `04c86051ee2e1c0de154ed678140a0a3c8ffe85aab2e06973340f015a5394cf8` (0.1.7-dev). Standing112 inputs/20 independent families; all-five common outputs112, all-five-success112. Fresh measurements for all methods; reused/imported0. Same60-second wall ceilings, aioi500000 evaluations, one repetition, CPU1worker. Equal ceilings do not imply equal consumed time or evaluation work.

| 手法 | success / partial / timeout / failed / missing / other | 共通組 RF↓ | 共通組 平均wall秒 | 共通組 平均peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.129993 | 0.185876 | 11.269531 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.098071 | 0.193222 | 11.317676 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.133551 | 0.323723 | 6.727734 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.104577 | 0.327535 | 6.744824 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 0.086614 | 0.975489 | 8.345020 |

Family-balanced common-output means; all statuses and denominators, baseline comparison, exact-output/SciPy/fixed-state audits and timing limits are in [the study](tree_search_20261025.md) and [evidence](validation/tree-search-20261025.json). Single-repetition full-inference times are descriptive.
