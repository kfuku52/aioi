# 5手法の共通比較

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
