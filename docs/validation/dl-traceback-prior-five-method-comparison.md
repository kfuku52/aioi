# 5手法の共通比較

112入力 / 20独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA JC、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 336、全手法successの組 336。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 336 / 0 / 0 | 0 (0) | 0.0810 | 0.0353 | 0.1593 | 11.4337 | — |
| GeneRax_DTL | 336 / 0 / 0 | 0 (0) | 0.0461 | 0.0192 | 0.1680 | 11.4774 | — |
| aioi_DL | 336 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2299 | 6.3047 | — |
| aioi_DTL | 336 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2613 | 6.2660 | — |
| aioi_DTLX | 336 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.7905 | 7.9720 | 0.1788 |

各条件の共通組RF（全体と同じfamily重み）:

| 条件 | 共通組 | GeneRax_DL | GeneRax_DTL | aioi_DL | aioi_DTL | aioi_DTLX |
|---|---:|---:|---:|---:|---:|---:|
| DL | 24 | 0.0147 | 0.0147 | 0.0147 | 0.0147 | 0.0147 |
| DTLX | 192 | 0.1094 | 0.0574 | 0.1078 | 0.0511 | 0.0322 |
| MSC | 24 | 0.0885 | 0.0288 | 0.0692 | 0.0635 | 0.0635 |
| pure-X1 | 96 | 0.0832 | 0.0721 | 0.0769 | 0.0635 | 0.0514 |

対応付きRF差（左−右、family bootstrap探索的95%区間、5000再標本、多重比較補正なし）:

- aioi_DL − GeneRax_DL: -0.0057, [-0.0140, 0.0000] (20 families)
- aioi_DTL − GeneRax_DTL: 0.0027, [-0.0085, 0.0157] (20 families)
- aioi_DTLX − aioi_DTL: -0.0100, [-0.0177, -0.0034] (20 families)

入力suite: Fresh ML-gradient/cache cohort seed2026122401 after source/binary freeze:112 inputs/20 families; all five methods on every input. Native default legacy optimizer; analytic experiment separately reported.
測定は各入力3反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-ml-gradient-fresh/sessions/20261014T151415-f282f391`

## 汎用描画・A0追加時の扱い（2026-10-14）

共通document契約と開発用の代表derivation検証を追加した。nativeの推論・
optimizer・性能は変更していないため、この段階では5手法を再実行していない。
上表の測定日・条件・母数は保持しており、新規履歴復元の結果とは呼ばない。
GeneRaxの既存測定は `--do-not-reconcile` で履歴なし、aioiもnative代表履歴は
未実装。これらを架空のイベント図へ変換しない。A1–A4のnative出力や実行時間を
変更する段階で、全5手法の共通protocolを更新して再測定する。
[A0と検証範囲](representative_derivation.md)を参照。

## 新版の診断・精度維持・大規模MLの範囲

今回のnative binaryは `build-ml-gradient/aioi`、既定rate optimizerはlegacy。
source/binary固定後のseed2026122401、20独立family/112入力、3新規反復で、
歴史的timing再利用は0。各手法336実行、全1680実行が期限内success。

|手法|success|partial|max-rounds/failed|timeout|missing/late/unavailable/cache-error|
|---|---:|---:|---:|---:|---:|
|GeneRax DL|336|0|0|0|0|
|GeneRax DTL|336|0|0|0|0|
|aioi DL|336|0|0|0|0|
|aioi DTL|336|0|0|0|0|
|aioi DTLX|336|0|0|0|0|

同じ新規112入力の旧版055c7a7と新版は、実評価数・model/search状態・
branch/tree/trace bytes・最終scoreが全組で一致（差0）。両版のfamily RFは
0.0388038901、η MAEは0.1787672105。今回のDTLXの低いRFはcohortの結果であり、
この実装変更による精度改善ではない。旧cohortの順位・timingは
[保存した前表](validation/ml-gradient-prior-five-method-comparison.md)を参照する。

解析勾配の明示的実験も同じ112入力でRF同値112/112、正常完遂112/112。
最終joint差は約±1.3e-8だが、実評価数は全組で異なり同評価数の一致とは呼ばない。
family幾何時間比0.8683、探索的95%CI[0.8428,0.8942]は小規模の一反復比較。
同200trialの開発用固定樹では低いjointで止まる例があるため既定は変更しない。

1000種/1000葉modulo7の全ML60秒は旧版・新版・解析方式とも0/3完遂、
3/3 timeout。返却木・η/率の推定精度はNA。約60000trialの初期branch途中状態は
9.3230→8.0625秒、peak344.625→359.870MiB、木/状態/最終scoreは一致。
途中返却と固定率の全1997根scanを、全パラメータML収束とは数えない。
[診断と全測定](ml_gradient_scaling.md)に母数・制約・検算をまとめた。

独立監査は1680 inventory/RSS/command、3360 DendroPy RF、1008 native
schema/count/trace、5 family集約を確認。
[検証記録](validation/ml-gradient-five-verification.json)。
