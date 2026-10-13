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
| GeneRax_DL | 112 / 0 / 0 | 112 (0) | 0.1300 | 0.0628 | 0.1847 | 11.2642 | — |
| GeneRax_DTL | 112 / 0 / 0 | 112 (0) | 0.0981 | 0.0466 | 0.1917 | 11.3111 | — |
| aioi_DL | 112 / 0 / 0 | 112 (0) | 0.1336 | 0.0667 | 0.3344 | 7.0057 | — |
| aioi_DTL | 112 / 0 / 0 | 112 (0) | 0.1046 | 0.0510 | 0.3466 | 7.0096 | — |
| aioi_DTLX | 112 / 0 / 0 | 112 (0) | 0.0866 | 0.0426 | 1.1301 | 8.4073 | 0.1716 |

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

入力は既存の固定回帰コホート。新しい未使用データでの優位性の証拠として扱わない。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/repos/aioi/benchmarks/results/fair-current/sessions/20261013T173158-f3da4bc6`

実行・再利用手順は [benchmark README](../benchmarks/generax/README.md#reusable-five-method-report)。

通常比較を埋めた実行では、GeneRax224件を同条件の今回の測定から再利用し、aioi336件を50万回上限で新規実行した。その後の同条件再実行は560/560件を再利用し、推論起動0件で木・精度・status・測定時間が一致した。

6万回上限の補助表は [保存結果](../benchmarks/results/fair-60000/comparison.md) に保持。104件の歴史的DTLXを完全一致条件で取り込み、55件のpartialを明示する。通常50万回上限へはこの104件を流用しない。

検証: キャッシュ/条件/母数の15回帰試験、DendroPyの独立RF照合1120件、native schema/予算/trace336件、GeneRaxモデル/率224件、全560件の出力hash/コマンド/RSS。タイムアウトで32MiBを確保した子のRSSも回収し、missing/unavailable各5行の実試験を保持。native推論コードと既存ビルドは変更していない。
