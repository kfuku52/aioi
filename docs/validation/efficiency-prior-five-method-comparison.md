# 5手法の共通比較

2026-10-14の[検討区切りと再開条件](dated_and_exposure_models.md#closeout-decision-and-restart-conditions-2026-10-14)に従い、
通常constant-undatedとこの五手法比較を基準として維持する。dated・枝長拡張は実験機能として保存する。
以下の実測表・suite・再利用元は変更せず、文書への区切り記録のための新規測定は行っていない。

112入力 / 20独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA JC、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 112、全手法successの組 112。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 112 (0) | 0.1300 | 0.0628 | 0.1820 | 11.2629 | — |
| GeneRax_DTL | 112 / 0 / 0 | 112 (0) | 0.0981 | 0.0466 | 0.1913 | 11.3023 | — |
| aioi_DL | 112 / 0 / 0 | 112 (0) | 0.1336 | 0.0667 | 0.3793 | 6.9931 | — |
| aioi_DTL | 112 / 0 / 0 | 112 (0) | 0.1046 | 0.0510 | 0.3387 | 6.9831 | — |
| aioi_DTLX | 112 / 0 / 0 | 112 (0) | 0.0866 | 0.0426 | 1.0002 | 8.5172 | 0.1716 |

各条件の共通組RF（全体と同じfamily重み）:

| 条件 | 共通組 | GeneRax_DL | GeneRax_DTL | aioi_DL | aioi_DTL | aioi_DTLX |
|---|---:|---:|---:|---:|---:|---:|
| DL | 8 | 0.0250 | 0.0250 | 0.0375 | 0.0375 | 0.0375 |
| DTLX | 64 | 0.1341 | 0.0639 | 0.1380 | 0.0691 | 0.0499 |
| MSC | 8 | 0.3038 | 0.2846 | 0.3038 | 0.2942 | 0.2692 |
| pure-X1 | 32 | 0.0529 | 0.0529 | 0.0505 | 0.0529 | 0.0264 |

対応付きRF差（左−右、family bootstrap探索的95%区間、5000再標本、多重比較補正なし）:

- aioi_DL − GeneRax_DL: 0.0036, [-0.0036, 0.0120] (20 families)
- aioi_DTL − GeneRax_DTL: 0.0065, [-0.0000, 0.0142] (20 families)
- aioi_DTLX − aioi_DTL: -0.0180, [-0.0323, -0.0061] (20 families)

入力suite: 固定された回帰比較。既存コホートの再利用であり、新しい未使用データではない。
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/repos/aioi/benchmarks/results/fair-dated-budget/sessions/20261014T184716-58c87b2f`

今回の評価上限検証では、全560件のexact execution keyとoutput inventoryを検証して再利用しました。元測定は2026-10-14 10:58:37 JST開始の `fair-current/sessions/20261014T105837-f1b12399`。時間は今回の再測定ではありません。560/560 success、partial/failed/timeout/late/missing 0。直前の表は[保存版](validation/dated-budget-prior-five-method-comparison.md)に保持しました。

実測binaryは `build-dated/aioi`、SHA-256 `4dbbe69b7749a2ca54cffeb39e317b84bba821ebc97e1b595901adbcbd200f6d`。[72-familyの評価上限比較](dated_budget_ladder_evaluation.md)は別suiteで、元の五手法の入力・方法は変更していません。新コホートへGeneRaxを追加した比較ではありません。

| 手法 | family平均根正解率 | 根正解数/出力 | success/partial/failed/timeout/late/missing |
|---|---:|---:|---|
| GeneRax_DL | 0.518750 | 53/112 | 112/0/0/0/0/0 |
| GeneRax_DTL | 0.525000 | 54/112 | 112/0/0/0/0/0 |
| aioi_DL | 0.518750 | 53/112 | 112/0/0/0/0/0 |
| aioi_DTL | 0.525000 | 54/112 | 112/0/0/0/0/0 |
| aioi_DTLX | 0.518750 | 56/112 | 112/0/0/0/0/0 |

[全560件のコマンド・inventory・RSS・RF監査](validation/dated-budget-five-method-verification.json)は通過しました。
