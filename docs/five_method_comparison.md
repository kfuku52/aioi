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
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.0810 | 0.0353 | 0.1648 | 11.4435 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0461 | 0.0192 | 0.1703 | 11.4811 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2155 | 6.5744 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2473 | 6.5508 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.7591 | 8.2183 | 0.1788 |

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

入力suite: Frozen 112-input/20-family inference regression after sequence edge-profile allocation and invariant-log reuse; unchanged likelihood/search/budgets. Paired native inference timing is recorded separately.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-inference-speed-20261015/sessions/20261015T092115-8d953ab2`

## 推定本体高速化後の回帰確認（2026-10-15）

記録suite `benchmarks/generax/fair_inference_speed_20261015_suite.json`。
source commit `c65b1873f4573b25c902959e105ddd3d3c9f8f8a`、実binary
`build-dl-traceback-native/aioi` SHA-256は
`6358fb8615cebeba2b679d8184b28724c380506b588922623e2f002755ac15ac`。
全112入力・20 family、560/560 fresh success、再利用0。
partial/failed/timeout/late-output/output-error/missing/unavailable/cache-errorはすべて0。
各入力60秒wall・aioi総trial500000、実消費時間と評価回数はツール間で一致させていない。

前回履歴高速化と **560/560推定樹byte・accuracy指標**、**336/336 nativeの17科学的field・
固定状態・探索trace byte**が完全一致。独立inventory/command/RSS560、RF1120、
native schema/budget336、GeneRax model224、family平均5を検証した。
モデル・探索規則・論理trialは変更せず、辺尤度の不変message/logとowned bufferを再利用する。

別の20-family/500-site/全native3modelの直列交替5組測定は600 success、warmup120 success。
全300組で科学的状態・樹・traceが完全一致し、family geometric wall比.927329
（7.27%短縮）、探索的95% family区間.922228〜.932336（6.77〜7.78%短縮）。
速度効果の根拠はこの対応比較で、旧readoutとの単純な時間比ではない。
全720のschema・command・trial・hash・RSS、112 input原本、family集計を独立監査した。
[推定本体の測定・検証](inference_speed_20261015.md)。

この表の時間は2026-10-15の新規観測で旧測定をimportしない。別タスクの既存長時間
ジョブを保全し、[負荷記録](validation/inference-speed-20261015-concurrent-host-jobs.txt)を残す。
本タスクのbuild/test/profile/独立検証はprimary timingと重ねていない。
無負荷ホスト、GeneRaxへの速度優越性、新cohortのaccuracy優越性、全規模・他OSでの
速度を主張しない。GeneRax --do-not-reconcile、aioi traceback offを維持する。
生のjoint尤度をツール間で順位付けしない。

旧測定・cache・履歴・build・配布物を保持した。
[直前readout](validation/inference-speed-prior-five-method-comparison.md)、
[5手法独立監査](validation/inference-speed-20261015-five-method.json)、
[全出力一致](validation/inference-speed-20261015-five-equality.json)、
[paired監査](validation/inference-speed-20261015-paired-audit.json)、
[最終source/binary](validation/inference-speed-20261015-source-freeze.json)。
