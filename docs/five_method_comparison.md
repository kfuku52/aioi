# 5手法の共通比較

112入力 / 20独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA JC、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 112、全手法successの組 112。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.0810 | 0.0353 | 0.1601 | 11.4412 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0461 | 0.0192 | 0.1676 | 11.4744 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2299 | 6.3296 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2608 | 6.3196 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.7861 | 8.0206 | 0.1788 |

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

入力suite: Frozen ML-gradient cohort reused for A1 default-off inference regression:112 inputs/20 families, all five methods on every input; no new held-out or performance superiority claim.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-dl-traceback-A1/sessions/20261014T201134-70d910e4`

## A1 native DL履歴復元追加時の回帰比較（2026-10-14）

実装commit `8239af0`、実測binary `build-dl-traceback-native/aioi`。
同じ凍結済みML-gradient cohortの112入力/20独立familyを再利用し、
入力の選択は変更していない。新規のheld-out精度改善実験とは呼ばない。
今回は1反復、新しいtiming epochで全560実行を新規測定し、timing再利用0。
以前の3反復表・歴史的測定は[保存した前表](validation/dl-traceback-prior-five-method-comparison.md)に保持した。

|手法|success|partial|failed|timeout|missing/late/unavailable/cache-error|
|---|---:|---:|---:|---:|---:|
|GeneRax DL|112|0|0|0|0|
|GeneRax DTL|112|0|0|0|0|
|aioi DL|112|0|0|0|0|
|aioi DTL|112|0|0|0|0|
|aioi DTLX|112|0|0|0|0|

全5手法successの共通組112。family RFは全5手法とも前表と同じ値で、
この追加による精度改善・速度改善は主張しない。共通60秒wall上限であり、
同じ消費時間や同じ尤度評価回数の比較ではない。1反復の時間/RSSは観測値で、
厳密な速度優位・温度/負荷条件の一致は保証しない。

aioiは既定のtraceback off、GeneRaxは `--do-not-reconcile` のため、
この表は推論の回帰比較であり、履歴の品質/復元コストの比較ではない。
A1のDL traceは明示オプション時だけ最終検証済み状態から作る。
[48組の旧/新binary検証と16件の独立JSON replay](validation/dl-traceback-old-new-pairs.json)
は別の4遺伝子fixtureであり、上表の112入力と母数を混ぜない。

独立監査は560出力inventory/RSS/command、1120 DendroPy RF、
336 native schema/count/trace、および5 family aggregatesを検証。
[監査結果](validation/dl-traceback-five-method-verification.json)、
[固定suite](../benchmarks/generax/fair_dl_traceback_A1_suite.json)、
[A1の測定定義と限界](dl_representative_derivation.md)を参照。
