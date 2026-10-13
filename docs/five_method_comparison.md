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
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.1300 | 0.0628 | 0.1782 | 11.2545 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0981 | 0.0466 | 0.1851 | 11.2992 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.1336 | 0.0667 | 0.3161 | 6.9024 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.1046 | 0.0510 | 0.3149 | 6.9144 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0866 | 0.0426 | 0.9464 | 8.4043 | 0.1716 |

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

保存session: `/opt/benchmark/user/repos/aioi/benchmarks/results/fair-directional-root-serial/sessions/20261014T081028-977171ac`

## 方向別inside再利用版の測定

2026-10-14、実バイナリ `build-directional-root/aioi`。
`benchmarks/results/fair-directional-root-serial/`、timing epoch
`directional-root-serial-20261014-2026122001`。
全5手法560/560は新規測定でsuccess。GeneRaxの過去測定は今回の表に再利用していない。
最初の実行 `fair-directional-root/` は照合処理と一部重なったため、
全560行とcacheを保存して主表の時間から除外した。新しいepochは全入力・全手法を
再実行し、精度を見て入力・手法を選んでいない。

単一反復の固定regression suiteであり、同評価回数・同実消費時間の比較ではない。
新しいnative-only104入力の同work／同2秒／1000葉全根試験とは母数が異なる。
1000種／1000葉の全1997根は固定率・固定η・branch-offで3/3が約29～30秒で
検証済みpartialを返した。automatic-η／枝／樹形ML収束を確認した結果ではない。
メモリと小規模入力の時間増加を含む詳細は
[方向別insideの検証](dtlx_directional_root.md)を参照。

全手法の記録日時: 2026-10-14 08:10:29～08:14:23 JST。
cache確認では560/560再利用、新規推論0、key・status・metrics・wall・RSSが不変。
独立検証はinventory560、GeneRax DL/DTL contract224、native schema336、RF1120。
前回とnative336推定状態／木／traceが一致しscore最大差0、GeneRax224科学metricも一致した。
