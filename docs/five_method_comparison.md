# 5手法の共通比較

112入力 / 20独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA JC、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 336、全手法successの組 336。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 336 / 0 / 0 | 0 (0) | 0.0841 | 0.0405 | 0.1678 | 11.2272 | — |
| GeneRax_DTL | 336 / 0 / 0 | 0 (0) | 0.0599 | 0.0292 | 0.1727 | 11.2632 | — |
| aioi_DL | 336 / 0 / 0 | 0 (0) | 0.0901 | 0.0453 | 0.2330 | 6.4075 | — |
| aioi_DTL | 336 / 0 / 0 | 0 (0) | 0.0619 | 0.0297 | 0.2628 | 6.3648 | — |
| aioi_DTLX | 336 / 0 / 0 | 0 (0) | 0.0518 | 0.0261 | 0.7783 | 7.8299 | 0.2045 |

各条件の共通組RF（全体と同じfamily重み）:

| 条件 | 共通組 | GeneRax_DL | GeneRax_DTL | aioi_DL | aioi_DTL | aioi_DTLX |
|---|---:|---:|---:|---:|---:|---:|
| DL | 24 | 0.0000 | 0.0000 | 0.0250 | 0.0250 | 0.0250 |
| DTLX | 192 | 0.0962 | 0.0435 | 0.1011 | 0.0421 | 0.0306 |
| MSC | 24 | 0.1654 | 0.1654 | 0.1654 | 0.1558 | 0.1558 |
| pure-X1 | 96 | 0.0630 | 0.0471 | 0.0582 | 0.0447 | 0.0168 |

対応付きRF差（左−右、family bootstrap探索的95%区間、5000再標本、多重比較補正なし）:

- aioi_DL − GeneRax_DL: 0.0060, [-0.0014, 0.0175] (20 families)
- aioi_DTL − GeneRax_DTL: 0.0020, [-0.0087, 0.0153] (20 families)
- aioi_DTLX − aioi_DTL: -0.0102, [-0.0205, -0.0009] (20 families)

入力suite: New families generated after source/binary freeze.112 inputs/20 independent families, DL/pure-X1/DTLX/MSC; all five methods on every input; no outcome selection.
測定は各入力3反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/repos/aioi/benchmarks/results/fair-recipient-nni-fresh/sessions/20261014T100557-e1eec16c`

## 未使用cohortと全status

source／製品binary凍結後、seed2026122101で生成したDL4／pure-X1 4／DTLX8／MSC4の20family。
metadataだけで採用し、入力・手法を精度で選ばない。全方法・全入力・3反復を新規測定。
今回の再利用は0。各方法336実行、共通組は入力×反復336で、独立familyは20。

| 手法のstatus | success | partial | timeout | failed | late-output | missing | unavailable | cache-error |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL status | 336 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| GeneRax_DTL status | 336 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| aioi_DL status | 336 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| aioi_DTL status | 336 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| aioi_DTLX status | 336 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |

3反復の循環順であり、5反復の完全なposition均衡ではない。全時間は同じwall上限で測り、消費時間／評価数の一致とは異なる。

旧固定regression表は[保存版](validation/recipient-nni-prior-five-method-comparison.md)と既存Git履歴に保持する。

[実装・同評価回数・同2秒・modulo7返却の証拠](dtlx_recipient_nni.md)を参照。

記録日時: 2026-10-14 10:05:57～10:15:53 JST。Apple M2 Max／macOS 27.0.1／1 worker。
cache読み戻し1680/1680、新規推論0。key・status・metrics・wall・RSS・provenanceは不変。
独立検証: inventory／RSS／command各1680、GeneRax contract672、native schema1008、RF3360、family平均5。
