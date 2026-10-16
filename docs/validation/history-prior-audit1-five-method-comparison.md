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
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.0810 | 0.0353 | 0.1569 | 11.4206 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0461 | 0.0192 | 0.1659 | 11.4612 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2216 | 6.4089 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2525 | 6.3937 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.7645 | 8.0298 | 0.1788 |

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

入力suite: Frozen 112-input/20-family cohort; all five methods after history I/O audit fixes. Regression only; no accuracy/speed superiority claim.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-history-audit-20261015/sessions/20261015T061140-b0e79218`


## 履歴復元監査後の回帰確認（2026-10-15）

実バイナリ `build-dl-traceback-native/aioi` SHA-256
`ea138a69e362d1a410986ad2975bc6c10bae63d372f4189e9a2feac8408e8a7e`。
source freeze は `validation/history-audit-20261015-source-freeze.json`。
560/560 fresh success、再利用0。partial/failed/timeout/late-output/output-error/
missing/unavailable/cache-errorはすべて0。112入力・20 family、共通wall上限60秒、
aioi総評価上限500000。実消費時間と評価回数は5手法で一致させていない。

旧A2–A4実行と **560/560の樹バイト列・RF/quartet等の指標が完全一致**。
aioi **336/336のscores/model/search/solver/parameter diagnostics/outputs/
固定状態とハッシュが完全一致**。独立監査は全560出力inventory・コマンド・RSS、
1120 RF計算、336 native schema/budget、224 GeneRaxモデルを検証した。

履歴は探索・再推定なしの別工程で、336/336 native available、224/224 GeneRax
missing。GeneRaxは計測時に履歴出力を無効化したためで、全224推定樹は保持した。
全112 manifest・560 source文書をnwkitで再読込・変換検証した。
cache-error/output-error/late-output/unavailableも比較に保持するラッパーを修正し、
キャッシュ外への樹参照、手法の付け替え、キャッシュ内へのexportは拒否する。
履歴工程の時間・実行日は各manifestに別記され、推定時間に合算していない。

他タスクの長時間ジョブ（監査開始前に起動）が同じホストで実行中だった。
変更・停止せず、記録は `validation/history-audit-20261015-concurrent-host-jobs.txt`。
本タスク自身のbuild/testと推定時間計測は重ねていない。
時間は当日の観測であり、速度向上・無負荷環境・新規の優越性を主張しない。
旧測定・キャッシュ・履歴・readoutはすべて保持した。

[独立監査](validation/history-audit-20261015-five-method.json)、
[科学的出力の完全一致と全履歴](validation/history-audit-20261015-all-history.json)、
[監査内容・検証範囲](history_audit_20261015.md)。
