# 5手法の共通比較

2入力 / 2独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA LG+G4+I（入力ごとに明示）、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 1、全手法successの組 1。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 2 / 0 / 0 | 0 (0) | 0.0000 | 0.0000 | 7.7647 | 16.6562 | — |
| GeneRax_DTL | 2 / 0 / 0 | 0 (0) | 0.0000 | 0.0000 | 7.6548 | 17.0000 | — |
| aioi_DL | 2 / 0 / 0 | 0 (0) | 0.0000 | 0.0000 | 13.7583 | 37.6562 | — |
| aioi_DTL | 2 / 0 / 0 | 0 (0) | 0.0000 | 0.0000 | 13.6065 | 36.7500 | — |
| aioi_DTLX | 1 / 0 / 1 | 0 (0) | 0.0000 | 0.0000 | 28.9264 | 38.1562 | 0.0000 |

各条件の共通組RF（全体と同じfamily重み）:

| 条件 | 共通組 | GeneRax_DL | GeneRax_DTL | aioi_DL | aioi_DTL | aioi_DTLX |
|---|---:|---:|---:|---:|---:|---:|

対応付きRF差（左−右、family bootstrap探索的95%区間、5000再標本、多重比較補正なし）:

- aioi_DL − GeneRax_DL: 0.0000, [0.0000, 0.0000] (1 families)
- aioi_DTL − GeneRax_DTL: 0.0000, [0.0000, 0.0000] (1 families)
- aioi_DTLX − aioi_DTL: 0.0000, [0.0000, 0.0000] (1 families)

入力suite: Fresh synthetic full-completion controls after original47-AA scope proves too long for180s. Registration precedes generation/outcomes; retain both8/16taxa datasets regardlessresult. Same native code/model, allfive methods; not the original Fig5 population.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/worktrees/snapshot/aioi/benchmarks/results/intel-beagle-compact-20261025/five-aa-v4/sessions/20261025T212718-82497465`
