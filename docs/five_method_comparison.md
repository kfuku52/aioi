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
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.0810 | 0.0353 | 0.1540 | 11.4272 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0461 | 0.0192 | 0.1646 | 11.4591 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2213 | 6.5046 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2511 | 6.4659 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.7606 | 8.0741 | 0.1788 |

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

入力suite: Frozen 112-input/20-family five-method regression after independent-replay numerical and filesystem audit. No new cohort or superiority claim.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-history-audit2-20261015/sessions/20261015T075803-557b2dfa`

## 追加監査後の回帰確認（2026-10-15）

記録済みsuiteは `benchmarks/generax/fair_history_audit2_20261015_suite.json`。
実binary `build-dl-traceback-native/aioi` SHA-256は
`1697581208d286c883d142e2d0c512ce03214898bb0c3445c1a799072a74caaf`、
native source freezeはcommit `056821d9e6ebd95b18631da29c0b5110d0954079`。
560/560新規実行、再利用0。112入力・20 family、各手法112 success。
partial/failed/timeout/late-output/output-error/missing/unavailable/cache-errorは
すべて0。既存112入力の回帰試験であり、新cohortの優越性を主張しない。

前回監査と **560/560樹バイト列・accuracy指標**、**336/336 nativeの
scores/model/search/solver/parameter diagnostics/outputs/固定状態とhash**が
完全一致。独立監査は560 output inventory・command・RSS、1120 RF計算、
336 native schema/budget、224 GeneRax model、5 family平均を検証した。
純観測の微小正規化の誤りは境界条件で意図的に修正しており、この固定cohort外を
含めた全尤度の不変性を主張しない。

別工程で336/336 native履歴available、224/224 GeneRax履歴missingを保存した。
GeneRaxは推定計測時に履歴出力を無効化しているためで、全224推定樹を保持した。
全112 manifest・560 sourceを最終nwkitで読込し、byte hash・shared context・
文書/view整合性を確認した。履歴工程の時間・実行日は各manifestに別記し、
推定時間に合算しない。探索・再推定による代替履歴は作っていない。

今回の推定時間はすべて2026-10-15の新規測定。共通wall上限60秒、aioi総評価上限
500000であり、実消費時間・評価回数は手法間で一致させていない。監査開始前から
同じホストで走っていた別タスクの長時間ジョブを変更・停止せず保全した。
[ホスト負荷記録](validation/history-audit2-20261015-concurrent-host-jobs.txt)。
本タスクのbuild/testは推定時間計測と重ねていない。時間は当日の観測であり、
無負荷環境・速度向上・新規の優越性は主張しない。

過去の実行・cache・履歴・配布物は保持した。直前readoutも
[前回監査readout](validation/history-prior-audit1-five-method-comparison.md)に保全した。
[独立監査](validation/history-audit2-20261015-five-method.json)、
[科学的出力一致/全履歴](validation/history-audit2-20261015-all-history.json)、
[全manifest検証](validation/history-audit2-20261015-viewer.json)、
[追加監査の修正・検証範囲](history_audit2_20261015.md)。
