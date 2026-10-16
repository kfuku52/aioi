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
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.0810 | 0.0353 | 0.1665 | 11.4353 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0461 | 0.0192 | 0.1704 | 11.4771 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2171 | 6.4330 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2465 | 6.4232 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.7533 | 8.1504 | 0.1788 |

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

入力suite: Frozen 112-input/20-family regression after large-input dense independent verifier memory-access optimization; unchanged inference model, search, logical budgets and verifier tolerance. Large native scaling has its own prespecified design.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-large-inference-speed-20261015/sessions/20261015T095619-33ecaa2a`

## 大規模検証高速化後の回帰確認（2026-10-15）

記録suite `benchmarks/generax/fair_large_inference_speed_20261015_suite.json`。
製品source freeze `7a9a539c63a90907556ab3ea1aeee37a54fec38e`、実binary
`build-dl-traceback-native/aioi` SHA-256は
`4ffc29f4c56168d7fd13d56a497751bb1770aa71e5a6cdfee109cd13f29aed4e`。
全112入力・20 familyで560/560 fresh success、再利用0。
partial/failed/timeout/late-output/output-error/missing/unavailable/cache-errorはすべて0。
前回と560/560推定樹byte・accuracy指標、336/336 native科学的17 field・固定state・
探索trace byteが完全一致。独立監査は560 inventory/command/RSS、1120 RF、336 native
schema/budget、224 GeneRax modelと5 family平均を検証した。

変更は独立dense LU検証の固定係数/作業行/複数残差行のメモリアクセス。
モデル、探索、pivot/係数順序、残差許容値、論理trial、検証の独立性を維持する。
大規模native旧新対応測定では1000種/1000配列、固定32評価のDTLXが約36%短縮、
ML60000評価上限のDTLXが約28%短縮。全60 measured pairs/20 warmup pairsの科学的状態・
樹・traceが完全一致。すべてexit6のprefixでありML収束ではない。
256種MLでの効果は小さく、ML process peak RSS増も観測したため詳細へ記載した。

この表の時間は2026-10-15の新規1反復で、旧時間をimportしていない。
速度効果の根拠は大規模の対応測定であり、この旧新readoutの単純比ではない。
共通wall上限は同じ実消費時間/評価数ではない。全status・母数・限界を保持し、
GeneRaxへの速度優位、新cohortでのaccuracy優位、最大10000配列ML完遂は主張しない。
本タスクのbuild/test/profile/auditはprimary timingと重ねず、以前の他タスクは変更しない。

[測定・実装・限界と再現](large_inference_speed_20261015.md)、
[5手法監査](validation/large-inference-speed-20261015-five-method.json)、
[全出力一致](validation/large-inference-speed-20261015-five-equality.json)、
[直前readout](validation/large-inference-speed-prior-five-method-comparison.md)。
