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
| GeneRax_DL | 112 / 0 / 0 | 112 (0) | 0.0810 | 0.0353 | 0.1596 | 11.4367 | — |
| GeneRax_DTL | 112 / 0 / 0 | 112 (0) | 0.0461 | 0.0192 | 0.1683 | 11.4816 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2241 | 6.3620 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2609 | 6.3209 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.7934 | 8.0192 | 0.1788 |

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

入力suite: Frozen112 inputs/20 families, actual488a7c14 native binary. Transactional local updates of inside shape plan only at inside budgets greater than64MiB. Default64/128MiB budgets/scientific suite/timing epoch unchanged; full ML7168+1024MiB is separate.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-full10k-plan-20261015/sessions/20261015T160752-771f28e5`

# 5手法の共通比較

1入力 / 1独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・生成balanced初期木（全5手法共通）、DNA JC、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限60000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 0、全手法successの組 0。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 0 / 0 / 1 | 1 (0) | — | — | — | — | — |
| GeneRax_DTL | 0 / 0 / 1 | 1 (0) | — | — | — | — | — |
| aioi_DL | 0 / 1 / 0 | 0 (0) | — | — | — | — | — |
| aioi_DTL | 0 / 1 / 0 | 0 (0) | — | — | — | — | — |
| aioi_DTLX | 0 / 1 / 0 | 0 (0) | — | — | — | — | — |

各条件の共通組RF（全体と同じfamily重み）:

| 条件 | 共通組 | GeneRax_DL | GeneRax_DTL | aioi_DL | aioi_DTL | aioi_DTLX |
|---|---:|---:|---:|---:|---:|---:|

対応付きRF差（左−右、family bootstrap探索的95%区間、5000再標本、多重比較補正なし）:

- aioi_DL − GeneRax_DL: —, — (0 families)
- aioi_DTL − GeneRax_DTL: —, — (0 families)
- aioi_DTLX − aioi_DTL: —, — (0 families)

入力suite: Frozen1000-species/10000-gene safe-label compatible JC100/seed2026101505, one family. Actual488a7c14 native binary, transactional inside-plan updates only above64MiB. Common generated balanced initial tree,60s ceiling,complete observation/default rates/native60000 total cap/ordinary64+128MiB caches. Separate from full ML7168+1024MiB. Preserve all prior failed/timeout/partial results.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/fair-full10k-scale-plan-20261015/sessions/20261015T161012-53b744e2`
