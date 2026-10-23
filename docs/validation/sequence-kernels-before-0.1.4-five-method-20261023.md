# 5手法の共通比較

2026-10-22測定、23日に採用を確定した0.1.3-devの実バイナリ
`e39a5ea14cb762e1b914ed8435cb8c9bcb246d1f5a8396fb5ec8b74076b5d431`で更新。
AA対応・数値証明・例外復帰・互換性・metadata修正と、不変categoryのA3高速化を含む。
この主表は従前の掲載表と同じml-gradient20family/112入力で、保存済み移動証拠と
560入力役割hashを再照合した。全560件を新規測定し、旧時間の再利用は0。
全statusはsuccess560、partial/failed/timeout/missing/cache-errorは各0。

README既定のinside/DL20family/112入力も別枠で560/560successを新規測定した。
同じ112という数だけで2cohortを同一視しない。主表・既定panelとも、各560実行key/
inventory/command、1120 RF、336 nativeの独立JC尤度・schema/trace/dense最終検証と
336固定状態replayを監査した。元の旧パスは入力preflightで不在だったが、既に検証済みの
byte-identicalな移動先を使用した。再シミュレーションや精度による入力選別はない。
[検証結果](../validation/edge-speed-five-verification.json)、
[既定panel](../validation/edge-speed-default-five-verification.json)、
[入力の移動照合](../validation/edge-speed-input-relocation.json)を参照。

両panelの全560行ずつで修正のみの版とaccuracy指標が一致する。既定panelのfamily平均RFは
GeneRax DL/DTL .1300/.0981、aioi DL/DTL/DTLX .1336/.1046/.0866。
時間は共有M2 Max上の各入力1反復であり、高速化の因果効果を示す反復測定ではない。
A3の採否は[別のAA対比較](../joint_inference_performance.md)で判定した。
測定時のsuite説明は採用待ちの記録をそのまま保持する。修正のみの版の1120実行も別sessionに保存した。
旧mainの表も[統合前](../validation/main-before-integration-five-method-20261017.md)と
[旧最適化版](../validation/joint-inference-before-main-delivery-five-method-20261017.md)に保全している。

112入力 / 20独立family。各入力 60秒上限、CPU 1 worker。
同じ種樹・配列・対応表・NJ初期木、DNA JC（入力ごとに明示）、ML、初期D=.1/L=.2/T=.1（DLはT=0）、SPR半径5。
aioiは全尤度計算の上限500000（探索は29回分を予約）、100 rounds/K24。GeneRaxは固有の停止規則。
共通wall上限での結果比較であり、同じ評価回数・同じ実消費時間の比較ではない。

GeneRaxは --do-not-reconcile で探索後の履歴復元を無効化（尤度・DTL率のML探索は継続）。aioiの根supportもoff。

5手法の出力が揃った共通組 112、全手法successの組 112。
平均は入力・反復をfamily内で平均し、familyを等しく重み付け。partialは予算内の検証済み出力として明記。

| 手法 | success / partial / その他 | 再利用（旧測定） | 共通組 RF ↓ | quartet誤り ↓ | 時間 s | peak MiB | η MAE |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 | 0 (0) | 0.0810 | 0.0353 | 0.1662 | 11.4362 | — |
| GeneRax_DTL | 112 / 0 / 0 | 0 (0) | 0.0461 | 0.0192 | 0.1749 | 11.4794 | — |
| aioi_DL | 112 / 0 / 0 | 0 (0) | 0.0753 | 0.0330 | 0.2374 | 6.4737 | — |
| aioi_DTL | 112 / 0 / 0 | 0 (0) | 0.0488 | 0.0217 | 0.2701 | 6.4648 | — |
| aioi_DTLX | 112 / 0 / 0 | 0 (0) | 0.0388 | 0.0170 | 0.7863 | 8.2539 | 0.1788 |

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

入力suite: A3 actual0.1.3-dev frozen CMake binary, published112-input/20-family cohort, all5fresh methods; speed adoption remains conditional on separately registered AA timing gate. No historical timing reuse.
測定は各入力1反復。共通組は入力×反復の数であり、独立family数とは異なる。
転送先、率の意味、origin/ascertainment、探索・停止規則はツール間で異なる。生のjoint尤度をツール間の順位に使わない。
ηはDTLXだけを評価し、MSCでの真値は未定義。DL生成のη真値は0。
終了6、失敗、タイムアウト、未実行、欠損、期限後出力を別statusで保存し、RF=0やsuccessへ置換しない。
時間は起動・適合・探索・最終検証・診断・出力を含む。中断した仕事も時間/RSSに含み、出力を採用しない。
旧測定は記録されたOS/CPU/1 worker/collector/設定が一致したもの。測定日の負荷、熱状態は一致を保証できない。
旧測定を含む速度差は参考値。厳密な新規の同時期測定には新しい --timing-epoch と --repetitions 5 を使う。
実行順は入力・反復ごとに5手法を循環。再利用は新規実行を省くため、既存測定の位置を変更・均衡化できない。
JSONには全status/母数、全手法success組のRF、根精度、条件別、全コマンド、ハッシュ、測定元を保存。

保存session: `/opt/benchmark/user/repos/aioi/benchmarks/results/edge-likelihood-20261022/invariant3-five-published/sessions/20261022T222459-7476a7e6`

## 別枠：1000種・10000配列の上限付きstress比較

seed2026101505/JC100、同じbalanced初期樹・mapping、complete observation、初期D=.1/T=.1/L=.2
（DL T=0）、1worker/seed0、SPR5/K24、共通wall60秒、native総評価60000/100rounds、通常cache128/64MiB。
継続中full MLのquality .75..96、初期.02/.01/.3、大容量cacheとは別scope。
GeneRax2件は2026-10-15 12:14/12:15のexact-key/inventory確認済み旧測定、native3件は実新版でfresh。
共通0/1、全success0/1。timeout/partialをsuccessやRF0へ置換せず、accuracy順位を作らない。
共通wall上限は同じ実消費時間・尤度評価回数ではない。

| 手法 | status | wall s | CPU s | process peak MiB | 再利用 |
|---|---|---:|---:|---:|---|
| GeneRax_DL | timeout | 60.033 | 58.35 | 2638.52 | 2026-10-15旧測定 |
| GeneRax_DTL | timeout | 60.173 | 59.06 | 5149.64 | 2026-10-15旧測定 |
| aioi_DL | partial | 16.341 | 16.32 | 826.53 | 今回新規 |
| aioi_DTL | partial | 16.804 | 16.78 | 820.55 | 今回新規 |
| aioi_DTLX | partial | 28.046 | 28.02 | 922.62 | 今回新規 |

全status・metrics・尤度・推定率・樹・探索traceは旧f0bac81と同じ（上記の表示metadata更新を除く）。
独立監査と統合schema検証を通過。failed/missing/cache-errorは0件。safe ASCII labelのlossless
unquote、同じ20000quartets/seed20261023、全node/parent/label/length同一性を維持する。

suiteは`benchmarks/generax/fair_main_delivery_20261017_suite.json`とscale版、実コマンドと
collector/engine/input/output provenanceは[集約証拠](../validation/main-delivery-20261017.json)に保存。
