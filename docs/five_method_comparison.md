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
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.0810 | 0.0353 | 0.1607 | 11.4389 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0461 | 0.0192 | 0.1844 | 11.4854 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2499 | 6.5714 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2751 | 6.5207 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.8384 | 8.2405 | 0.1788 |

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

入力suite: Frozen 112-input/20-family five-method regression after immutable native traceback caching. Inference equations and budgets unchanged; separate paired fixed-work history timing.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-history-speed-20261015/sessions/20261015T084325-94d0c98e`

## Native履歴高速化後の回帰確認（2026-10-15）

記録済みsuite `benchmarks/generax/fair_history_speed_20261015_suite.json`、
native source commit `34b80141ae925568dd400f44f4c6b3ea7ba06ec3`。
実binary `build-dl-traceback-native/aioi` SHA-256は
`e35bd568c6dc04fb542fc3e63124d9c4935170d325d29e77ec4ef962a5b75e05`。
112入力・20 familyの560/560 fresh success、再利用0。
partial/failed/timeout/late-output/output-error/missing/unavailable/cache-errorは
すべて0。wall60秒・aioi総評価上限500000で、実消費時間・評価回数は一致させていない。

前回監査IIと **560/560推定樹バイト列・accuracy指標**、**336/336 nativeの
score/model/search/solver/parameter diagnostics/outputs/固定状態・hash等17 field**が
完全一致。独立監査は560 inventory・command・RSS、1120 RF、336 native schema/budget、
224 GeneRax model、5 family平均を検証した。

今回の変更は代表履歴の固定対数・metadata・部分木cache再利用で、総和尤度と探索は
変更していない。別の直列・交替・5組の固定作業測定では履歴18条件が20.1〜51.9%短縮。
この表の推定はdefault traceback offであり、推定全体の速度向上を主張しない。
詳細は[履歴の速度測定](history_speed_20261015.md)。

別工程では、前回監査IIの保存済みrunから新binaryで336履歴を復元し、文書・events・
latent treeがすべてbyte単位で一致した。224 GeneRax履歴は明示的missing、224推定樹は
保持した。これらmanifestの推定時間は前回の実行日時・条件を保持し、今回の履歴復元時間
とbinary hashを別記する。この表のfresh推定時間とは混ぜていない。
nwkitは全112 manifest・560 sourceをhash/構造/view検証した。

この表の推定時間は2026-10-15の新規観測。他タスクの既存長時間ジョブを保全した。
[負荷記録](validation/history-speed-20261015-concurrent-host-jobs.txt)。
本タスクのbuild/testは推定時間計測と重ねていない。無負荷ホスト・速度優越性・
新cohortでの優越性は主張しない。旧測定・cache・履歴・buildはすべて保持した。
直前のreadoutは[監査IIの記録](validation/history-prior-audit2-five-method-comparison.md)。

[5手法独立監査](validation/history-speed-20261015-five-method.json)、
[科学的出力一致・旧履歴互換性](validation/history-speed-20261015-equality-history.json)、
[viewer全manifest](validation/history-speed-20261015-viewer.json)、
[最終source/binary](validation/history-speed-20261015-source-freeze.json)。
