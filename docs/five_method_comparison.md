# 5手法の共通比較

2026-10-15のSPR候補生成・候補保持の効率化後の、実際の `build-spr-stream/aioi` による更新です。
全560件を新しい timing epoch `spr-stream-20261015-v1` で測定し、旧タイミングの再利用は0件です。
同じ固定112入力・20独立familyを使う回帰比較で、新しい独立familyは追加していません。
通常constant-undatedを基準とし、dated/scaledは実験機能のままです。

112入力 / 20独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA JC、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 112、全手法successの組 112。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.1300 | 0.0628 | 0.2274 | 11.2825 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0981 | 0.0466 | 0.2408 | 11.3193 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.1336 | 0.0667 | 0.3629 | 6.4792 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.1046 | 0.0510 | 0.3632 | 6.4938 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0866 | 0.0426 | 1.0961 | 8.1960 | 0.1716 |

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

入力suite: 固定された回帰比較。既存コホートの再利用であり、新しい未使用データではない。
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/repos/aioi/benchmarks/results/fair-spr-stream/sessions/20261015T152057-b91868e2`

測定記録は2026-10-15 15:20:57–15:25:39 JSTです。負荷・熱状態を専有/統制していません。
各入力1反復で、前回と測定時間帯・環境負荷が異なるため、旧表との比から解析全体の高速化率は結論しません。
[SPRの同一実行ファイル・交互5反復の測定](spr_streaming.md#measured-candidate-generation)は候補生成と全ノードchecksumの値です。

| 手法 | family平均根正解率 | 根正解数/出力 | success/partial/failed/timeout/late/missing |
|---|---:|---:|---|
| GeneRax_DL | 0.518750 | 53/112 | 112/0/0/0/0/0 |
| GeneRax_DTL | 0.525000 | 54/112 | 112/0/0/0/0/0 |
| aioi_DL | 0.518750 | 53/112 | 112/0/0/0/0/0 |
| aioi_DTL | 0.525000 | 54/112 | 112/0/0/0/0/0 |
| aioi_DTLX | 0.518750 | 56/112 | 112/0/0/0/0/0 |

全560件success、partial/failed/timeout/late/missing/unavailable/cache-errorはいずれも0です。
実測binaryのSHA-256は `dad9131154511e9a7dcf4de0c2c5f05a49775db0278b66800dc748c18952c3b2`。
[独立検証](validation/spr-stream-five-method-verification.json)で、execution key/inventory/RSS/command各560件、
GeneRax契約224件、native schema/budget/trace336件、RF1120件、family平均5件が通過しました。

[変更前との照合](validation/spr-stream-scientific-equivalence.json)も全336 native件で通過しました。
樹形・枝長ファイル、探索履歴、モデル/尤度/パラメータ/診断、精度指標・評価回数が完全一致しています。
実時間・RSS・出力先/コマンドpath・git識別情報・profile秒数は一致条件に含めません。
変更前336件＋変更後336件、計672件の output inventoryを再検証しました。

変更前の測定は2026-10-15 14:51:16–14:56:59 JST、旧binary SHA
`0c4526b7f53a321f070d4efa2c08f351decd3aa0c1ec727d8a1d07991628595e`です。[直前の表](validation/spr-stream-prior-five-method-comparison.md)と全原データ・過去sessionを保存しました。
旧タイミングを今回の測定として流用していません。公開・remote作成・pushは行っていません。
