# 5手法の共通比較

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

main統合版0.1.1-devの実binaryは`2e80a908a616c9502c32d06ee25a0b1ccf902534d3254df141d1a1760cf588ce`。
既存mainのdated/scaledモデルとSPR公開API、f0bac81までの履歴復元・DP/配列最適化を統合した。
通常比較560/560success、336 fresh nativeと224 exact-key/inventory確認済みGeneRax再利用。
旧f0bac81との尤度・率・探索counter・樹・traceは、明示したmodel_idのconstant区分と
software_version更新、および別記したメモリ計上bytesを除きexact。
GeneRaxのtimingは2026-10-15 10:58の旧測定で、今回のnativeとの因果速度比は作らない。
同じ科学条件・予算・112入力/20familyを保持。独立inventory/RSS/command/budget/RF監査と
統合後のrun schema検証を通過。partial/failed/timeout/missing/cache-errorは通常panelで0件。

旧main/f0のreadoutは`validation/main-before-integration-five-method-20261017.md`と
`validation/joint-inference-before-main-delivery-five-method-20261017.md`へ保全した。
[main統合の証拠](main_delivery_20261017.md)と[過去の性能測定](joint_inference_performance.md)を参照。

112入力 / 20独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA JC、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 112、全手法successの組 112。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | cache再利用（legacy import） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 112 (0) | 0.0810 | 0.0353 | 0.1596 | 11.4367 | — |
| GeneRax_DTL | 112 / 0 / 0 | 112 (0) | 0.0461 | 0.0192 | 0.1683 | 11.4816 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.1885 | 6.4400 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2183 | 6.4188 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.6778 | 8.1966 | 0.1788 |

各条件の共通組RF（全体と同じfamily重み）:

| 条件 | 共通組 | GeneRax_DL | GeneRax_DTL | aioi_DL | aioi_DTL | aioi_DTLX |
|---|---:|---:|---:|---:|---:|---:|
| DL | 8 | 0.0147 | 0.0147 | 0.0147 | 0.0147 | 0.0147 |
| DTLX | 64 | 0.1094 | 0.0574 | 0.1078 | 0.0511 | 0.0322 |
| MSC | 8 | 0.0885 | 0.0288 | 0.0692 | 0.0635 | 0.0635 |
| pure-X1 | 32 | 0.0832 | 0.0721 | 0.0769 | 0.0635 | 0.0514 |

対応付きRF差（左−右、family bootstrap探索的95%区間、5000再標本、多重比較補正なし）:

- aioi_DL − GeneRax_DL: -0.0057, [-0.0140, 0.0000] (20 families)
- aioi_DTL − GeneRax_DTL: 0.0027, [-0.0085, 0.0157] (20 families)
- aioi_DTLX − aioi_DTL: -0.0100, [-0.0177, -0.0034] (20 families)

入力suite: Main integration of f0bac81 with f7a7dac; actual0.1.1-dev binary 2e80a908a616c9502c32d06ee25a0b1ccf902534d3254df141d1a1760cf588ce. Same frozen inputs/science/budgets/timing epoch. Identical collector/independent auditor run in the original validated data checkout (hash equality checked) with actual new main binary. Canonical input paths and exact cached commands preserved. Fresh aioi, exact-key inventory-verified historical GeneRax only. No causal performance or large-ML convergence claim.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/repos/aioi/benchmarks/results/fair-main-delivery-20261017/sessions/20261017T080122-98ebe92e`

## 別枠：1000種・10000配列の上限付きstress比較

seed2026101505/JC100、同じbalanced初期樹・mapping、complete observation、初期D=.1/T=.1/L=.2
（DL T=0）、1worker/seed0、SPR5/K24、共通wall60秒、native総評価60000/100rounds、通常cache128/64MiB。
継続中full MLのquality .75..96、初期.02/.01/.3、大容量cacheとは別scope。
GeneRax2件は2026-10-15 12:14/12:15のexact-key/inventory確認済み旧測定、native3件は実新版でfresh。
共通0/1、全success0/1。timeout/partialをsuccessやRF0へ置換せず、accuracy順位を作らない。
共通wall上限は同じ実消費時間・尤度評価回数ではない。

| 手法 | status | wall s | CPU s | process peak MiB | 再利用 |
|---|---|---:|---:|---:|---|
| GeneRax_DL | timeout | 60.033 | 58.35 | 2638.52 | 2026-10-15旧測定 |
| GeneRax_DTL | timeout | 60.173 | 59.06 | 5149.64 | 2026-10-15旧測定 |
| aioi_DL | partial | 16.341 | 16.32 | 826.53 | 今回新規 |
| aioi_DTL | partial | 16.804 | 16.78 | 820.55 | 今回新規 |
| aioi_DTLX | partial | 28.046 | 28.02 | 922.62 | 今回新規 |

全status・metrics・尤度・推定率・樹・探索traceは旧f0bac81と同じ（上記の表示metadata更新を除く）。
独立監査と統合schema検証を通過。failed/missing/cache-errorは0件。safe ASCII labelのlossless
unquote、同じ20000quartets/seed20261023、全node/parent/label/length同一性を維持する。

suiteは`benchmarks/generax/fair_main_delivery_20261017_suite.json`とscale版、実コマンドと
collector/engine/input/output provenanceは[集約証拠](validation/main-delivery-20261017.json)に保存。
