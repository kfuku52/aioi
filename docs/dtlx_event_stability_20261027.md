# DTLXのX署名修正・D/T保護と独立追加確認（2026-10-27）

> この結果は公開前の凍結0.1.8-devによる歴史的な実験であり、0.1.22-devの再実行結果ではない。生のrun・build・全source snapshotはローカルのignored成果物として保持し、ここではprotocol・summary・hash manifest・監査と図を公開する。公開版の配送検証は[公開チェック](event_inference_publication_20261027.md)を参照。

今回の改善は限定的で、追加方式の既定採用は見送る。主集団の転移F1は0.250→0.333（TP3→4、FP10→9）、stressのX再現率は10/38→11/38となった。D再現率と低DCS選択性は両集団で旧v1と一致した。対応付き差の95%区間は0を含み、主集団も24家族のpilotである。低DCS選択性の改善は未達。
前回の弱点を受け、X支持度の署名不一致を修正し、独立な条件付き標本から合法履歴候補を追加した。通常MLの出力は維持する。以下は設定選択に使っていない新しい48家族の確認結果。

![独立確認](figures/event-stability-20261027-overview.png)

## 判明した原因と変更

前段の120家族では無制約v2が失敗した。その全結果を[別レポート](dtlx_decoder_improvement_20261027.md)に残す。今回のv3は、各根Viterbi候補のD/T posterior-Dice和が最大となる履歴を基準に、D・Tそれぞれの支持低下を指定margin内に制約してから、標本平均F-betaを最大化する。基準候補自体が制約を満たすため、候補を失敗時に別モデルへ差し替える処理はない。これは固定モデル内の推定支持を守る制約であり、未知の真イベントに対する再現率保証ではない。

- Xの最後のgene集合が、samplerと参照PGFでは潜在Hの残り枝、候補・出力ではouter Hから実際のG joinを除いた集合になっていた。旧確認120家族の正のX支持度428署名すべてが不一致、選択された43 Xすべてが支持度0として記録されていた。手計算反例G=((a,b),c), H=((a,c),b)の正しい署名はX({a,b,c},{a,c},{a,b},{c})。samplerと参照PGFを修正し、nativeの集合不変条件を追加した。過去の確認精度は出力履歴を採点した実測値として残すが、過去のX支持度検証は撤回する。
- 各根1本のViterbi候補に、別のRNG領域で抽出した128本の合法履歴を追加。支持度用512標本とは独立。候補ごとのD2/T2/X特徴一致を確認し、選択履歴を独立replayする。隠れたcycleは抽出後の代表履歴でのみ除去し、標本を棄却しない。
- 期待イベント数を分母にするDice近似から、標本ごとのF-betaの平均へ変更。D/Tはβ1、Xのβを校正で固定。joint event/total histogramから選択utilityを再計算可能。
- 校正の再現率guardを主集団・stress・十分な真イベント数のある生成条件で個別に適用。旧opt-inと無罰則MLの良い方を基準にDは0.03、Xは0の低下許容。主集団/stressの選択性低下もguard対象。

校正44家族・12方式528実行から固定した候補：`sampled`, λ=1, X β=1, D/T支持margin=0.03。校正guard適格：**False**。適格でない場合は最小違反の実験候補であり、既定採用の根拠とはしない。確認結果で再選択しない。

## IID（24家族）

| 方式 | 転移F1 | D再現率 | X再現率 | 選択性 | wall秒 |
|---|---:|---:|---:|---:|---:|
| GeneRax DL | 0.000 | 0.520 | 0.000 | 0.00336 | 0.161 |
| GeneRax DTL | 0.121 | 0.400 | 0.000 | 0.00984 | 0.161 |
| aioi DL | 0.000 | 0.520 | 0.000 | 0.00584 | 0.205 |
| aioi DTL | 0.138 | 0.560 | 0.000 | 0.00000 | 0.221 |
| DTLX ML | 0.154 | 0.560 | 0.444 | 0.01528 | 0.528 |
| DTLX v1 | 0.250 | 0.680 | 0.444 | 0.01047 | 0.564 |
| DTLX v2 rejected | 0.160 | 0.560 | 0.444 | 0.01528 | 0.542 |
| DTLX v3 stable | 0.333 | 0.680 | 0.444 | 0.01047 | 0.562 |

対応付き家族bootstrapによるv3差 [95% CI]：

| 基準 | 転移F1差 | D再現率差 | X再現率差 | 選択性差 | wall比 |
|---|---:|---:|---:|---:|---:|
| DTLX v1 | 0.0833 [0.0000, 0.3750] | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] | 0.9971 [0.9875, 1.0065] |
| DTLX ML | 0.1795 [0.0000, 0.4000] | 0.1200 [0.0000, 0.2424] | 0.0000 [0.0000, 0.0000] | -0.0048 [-0.0156, 0.0012] | 1.0657 [1.0205, 1.1134] |

イベント照合内訳（TP / FP / FN）：

| 方式 | D2 | T2 | X |
|---|---:|---:|---:|
| GeneRax DL | 13 / 20 / 12 | 0 / 0 / 11 | 0 / 0 / 9 |
| GeneRax DTL | 10 / 6 / 15 | 2 / 20 / 9 | 0 / 0 / 9 |
| aioi DL | 13 / 19 / 12 | 0 / 0 / 11 | 0 / 0 / 9 |
| aioi DTL | 14 / 7 / 11 | 2 / 16 / 9 | 0 / 0 / 9 |
| DTLX ML | 14 / 10 / 11 | 2 / 13 / 9 | 4 / 11 / 5 |
| DTLX v1 | 17 / 4 / 8 | 3 / 10 / 8 | 4 / 1 / 5 |
| DTLX v2 rejected | 14 / 10 / 11 | 2 / 12 / 9 | 4 / 11 / 5 |
| DTLX v3 stable | 17 / 4 / 8 | 4 / 9 / 7 | 4 / 1 / 5 |

DCS分母：基準D 21 node、Dあり11家族、DCS可変3家族。低DCS優先の意味はCov(removed, −DCS)>0。全部保持・全部削除・Dなし・一定DCSは0を含む。

## DCSstress（24家族）

| 方式 | 転移F1 | D再現率 | X再現率 | 選択性 | wall秒 |
|---|---:|---:|---:|---:|---:|
| GeneRax DL | 0.000 | 0.525 | 0.000 | 0.02944 | 0.361 |
| GeneRax DTL | 0.078 | 0.434 | 0.000 | 0.04304 | 0.362 |
| aioi DL | 0.000 | 0.525 | 0.000 | 0.02944 | 0.540 |
| aioi DTL | 0.160 | 0.535 | 0.000 | 0.00000 | 0.603 |
| DTLX ML | 0.190 | 0.444 | 0.263 | 0.04100 | 1.286 |
| DTLX v1 | 0.182 | 0.465 | 0.263 | 0.04360 | 1.348 |
| DTLX v2 rejected | 0.250 | 0.444 | 0.289 | 0.04100 | 1.325 |
| DTLX v3 stable | 0.182 | 0.465 | 0.289 | 0.04360 | 1.352 |

対応付き家族bootstrapによるv3差 [95% CI]：

| 基準 | 転移F1差 | D再現率差 | X再現率差 | 選択性差 | wall比 |
|---|---:|---:|---:|---:|---:|
| DTLX v1 | 0.0000 [0.0000, 0.0000] | 0.0000 [0.0000, 0.0000] | 0.0263 [0.0000, 0.0851] | 0.0000 [0.0000, 0.0000] | 1.0027 [0.9981, 1.0079] |
| DTLX ML | -0.0087 [-0.0471, 0.0000] | 0.0202 [0.0000, 0.0500] | 0.0263 [0.0000, 0.0851] | 0.0026 [-0.0055, 0.0126] | 1.0509 [0.9999, 1.1200] |

イベント照合内訳（TP / FP / FN）：

| 方式 | D2 | T2 | X |
|---|---:|---:|---:|
| GeneRax DL | 52 / 56 / 47 | 0 / 0 / 8 | 0 / 0 / 38 |
| GeneRax DTL | 43 / 32 / 56 | 2 / 41 / 6 | 0 / 0 / 38 |
| aioi DL | 52 / 56 / 47 | 0 / 0 / 8 | 0 / 0 / 38 |
| aioi DTL | 53 / 40 / 46 | 2 / 15 / 6 | 0 / 0 / 38 |
| DTLX ML | 44 / 50 / 55 | 2 / 11 / 6 | 10 / 20 / 28 |
| DTLX v1 | 46 / 48 / 53 | 2 / 12 / 6 | 10 / 16 / 28 |
| DTLX v2 rejected | 44 / 54 / 55 | 2 / 6 / 6 | 11 / 20 / 27 |
| DTLX v3 stable | 46 / 48 / 53 | 2 / 12 / 6 | 11 / 15 / 27 |

DCS分母：基準D 93 node、Dあり24家族、DCS可変16家族。低DCS優先の意味はCov(removed, −DCS)>0。全部保持・全部削除・Dなし・一定DCSは0を含む。

![DCS選択性](figures/event-stability-20261027-selectivity.png)

## 公平性、完了状況、限界

確認は48/48共通家族、測定1152件。status={'success': 1152}、warmup 384件={'success': 384}。反復間の科学出力不一致=0。失敗・partial・timeout・late-output・missingを除外して成功扱いしない。

8方式すべてに同じspecies/alignment/mapping/NJ初期樹、JC、1 worker、SPR半径5、whole-command 60秒。nativeは同じ凍結共通sourceから本課題の変更だけを加えたbefore/after Release -O3 -DNDEBUG、GeneRaxも同じcompilerのRelease互換修正済み2.1.3。推定・履歴・支持度・候補抽出・選択をすべて計時。1 warmupと3反復、家族をまたいで順番を回転。各家族で8位置すべてを通す反復設計ではない。旧日のtimingは再利用しない。既存の別作業pid7913は維持し、idle hostとは称さない。

主集団は6生成条件×4家族、別にstress24家族。校正44・確認48は異なるseedとalignmentで、過去144入力・旧校正44・旧確認120・前段の校正44/確認120とのalignment hash重複0。確認開始前に選択とbinary/library hashを固定。確認48で再調整しない。

strict D2/T2/Xの位置・gene partition一致を採点。T2は観測された両側と方向も一致する転移。物理的な全イベントの回収率ではない。XのないDL/DTLのX recall=0は構造的。FPRは真Hから定義した有限候補負例宇宙に依存するため、TP/FP/FN・precision・recall・FDRもCSVに残す。

支持度は返された1つの非根付きG・固定fitパラメータに条件付き。パラメータ・非根付き樹形の不確実性は積分しない。候補集合は有限で大域Bayes最適性は保証しない。Xは原因非限定のdiscordanceで、ILSの同定ではない。今回の小規模8/16種、4–16gene、1,000sitesから大規模・実データ一般の改善を結論しない。

[全指標CSV](validation/event-stability-20261027/metrics.csv) · [対応付き差](validation/event-stability-20261027/paired-contrasts.json) · [旧署名の診断](validation/event-decoder-20261027/prior-signature-diagnosis.json) · [設計](validation/event-history/dtlx-stability-20261027/design.json) · [校正全候補](validation/event-history/dtlx-stability-20261027/selection.json) · [summary](validation/event-history/dtlx-stability-20261027/confirmation/summary.json)

全測定status（方式ごと48家族×3反復=144予定、warmupは別48件）：

| 方式 | success | partial | failed | timeout | late-output | output-error | missing |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 144 | 0 | 0 | 0 | 0 | 0 | 0 |
| GeneRax DTL | 144 | 0 | 0 | 0 | 0 | 0 | 0 |
| aioi DL | 144 | 0 | 0 | 0 | 0 | 0 | 0 |
| aioi DTL | 144 | 0 | 0 | 0 | 0 | 0 | 0 |
| DTLX ML | 144 | 0 | 0 | 0 | 0 | 0 | 0 |
| DTLX v1 | 144 | 0 | 0 | 0 | 0 | 0 | 0 |
| DTLX v2 rejected | 144 | 0 | 0 | 0 | 0 | 0 | 0 |
| DTLX v3 stable | 144 | 0 | 0 | 0 | 0 | 0 | 0 |

DCSは共通基準aioi DTLの子種集合のJaccard係数。削除は同じgene child partitionのDが無くなったことを表し、厳密な種位置付きイベント照合とは分ける。低DCSの真D/偽Dと、それぞれの削除数も[診断JSON](validation/event-stability-20261027/diagnostics.json)に残す。

前段v2はη罰則の除去とutility変更を同時に含む。今回v3も罰則の復元とD/T制約を組み合わせた評価で、独立確認から個々の変更の因果的寄与は分離しない。校正・確認結果で再調整は行っていない。

確率モデルはツール間で同一ではない。nativeはincomparable recipient、GeneRaxはPARENTS制約でdescendant transferも許す。origin・率の単位・探索/収束規則も異なり、生の尤度や率をツール間で順位付けしない。生成機構はaioiに近く、任意の生物学的条件の優越性は示さない。今回揃えたのは入力と計算資源の条件である。

数学・実装検証：Release76/76、ASan/UBSanの関連5/5（このMacではLSan無効）、既存primary状態の36ケース比較、独立PGF支持度と選択utility、全48状態/658 rootsの独立尤度・重み確認が通過。最終binaryの共通5手法は560/560成功、112入力/20家族、reuse0。GeneRax224・native336・独立RF1120を確認した。

検証対象は保存した凍結binary/sourceである。実行中に別作業が共通header・sequence・optimizer等を更新したため、最後のsource照合は[凍結snapshotのmanifest](validation/event-history/dtlx-stability-20261027/native-source-freeze.json)で行った。今回の実装箇所は保持されており、CLIの共通部の差分は別作業のSequenceLikelihood初期化1行である。最新working tree全体をこの検証で認証したとは扱わない。[source差分記録](validation/event-stability-20261027/source-drift.json)。

この追加確認の主集団は24家族で、前段96家族より検出力が低い。均衡6生成条件の集団と、24家族の条件付きstressを別に扱う。遺伝子数等によるadmissionを受けた小規模コホートであり、未条件付けの母集団や最大規模へ一般化しない。

## 残った弱点の診断

追加確認48家族の真Xは47件、取り逃し32件。このうち20件はη推定0の14家族に属し、固定されたη=0の条件付きdecoderではXが数学的に不可能だった。主集団では取り逃し5/5、stressでは15/27がこの条件に該当する。候補本数や同じ条件でのMC標本数を増やしても、この20件は回復しない。これはηが0へ適合した理由の因果診断ではない。次のモデル上の検討対象はηの点推定・パラメータ不確実性であり、今回実装したと称さない。

stressの基準低DCS帯(0,.5)には13 Dがあり、真D4・偽D9を含む。旧v1もv3も真D2・偽D5を削除した。低DCSのDは全て偽陽性ではなく、選択性を単に上げると真Dを失う余地がある。今回の選択性は改善していない。

nativeの864出力/288状態で、model・scores・reconciliation_state・event_inferenceが計時反復間に一致した。最終before/after48ペアではprimary状態を別途照合し、companion選択の効果と区別した。

mainのnative primary capは1e7評価・1000 rounds、companionの根尤度評価・Viterbi候補本数は別ledgerで記録する。全方式で60秒wall ceilingを共通化したが、消費時間・尤度評価回数は同じではない。standing fiveは別suiteの500000評価・100 rounds、1反復、companion offであり、mainの3反復時間と混ぜない。

[診断と反復一致](validation/event-stability-20261027/diagnostics.json) · [最終数値監査](validation/event-history/dtlx-stability-20261027/confirmation/decoder-audit.json) · [共通5手法監査](validation/event-stability-20261027/five-verification.json)
