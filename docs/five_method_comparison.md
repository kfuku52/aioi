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
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.1336 | 0.0667 | 0.2981 | 6.8480 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.1046 | 0.0510 | 0.3000 | 6.8545 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0866 | 0.0426 | 0.9172 | 8.2278 | 0.1716 |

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

保存session: `/opt/benchmark/user/repos/aioi/benchmarks/results/fair-final-aggregation/sessions/20261013T214202-d8126d0e`


独立最終検証版への更新（2026-10-14記録）: 実際の `build-final-aggregation/aioi` でaioi336件を500000上限で新規測定し、旧版と推定値・科学状態・木・traceが一致。最終scoreの最大差は1.42109e-14。保持するresourceの計上値1項目は別比較。GeneRax224件は完全一致execution keyと出力inventoryを検証して再利用し、原測定の日時・コマンド・hashをresults.jsonに保持する。全560件success、partial／failed／timeout／missing／lateは各0。

GeneRax原測定: 2026-10-13 17:18:28～17:19:23 JST。新aioi測定: 同日21:42:02～21:45:07 JST。記録されたmacOS27.0.1 arm64／Apple M2 Max／1 worker／collector／入力・設定は一致するが、負荷・熱状態の一致は保証できない。GeneRax旧測定は新規同時期測定として扱わない。

[独立最終検証の実装・同評価回数・同時間予算・大規模返却率](dtlx_final_aggregation.md)。以前の表は `benchmarks/results/fair-solver-layout/`、新表は `benchmarks/results/fair-final-aggregation/` に保持。独立監査RF1120/native schema336/GeneRax契約224/保存結果560を確認。cache再実行560件も全再利用で、追加inference0、キー・精度・wall・RSSは同一。前の版からRFとη誤差は変わっていない。

使用方法: `python3 benchmarks/generax/fair_compare.py --aioi build-final-aggregation/aioi`。変更のない結果は検証済みcacheから再利用し、全5手法のstatusと母数を保持して更新する。
