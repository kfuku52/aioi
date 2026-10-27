# DTLXイベント推定の改善と独立確認（2026-10-26）

> この結果は公開前の凍結0.1.8-devによる歴史的な実験であり、0.1.22-devの再実行結果ではない。生のrun・build・全source snapshotはローカルのignored成果物として保持し、ここではprotocol・summary・hash manifest・監査と図を公開する。公開版の配送検証は[公開チェック](event_inference_publication_20261027.md)を参照。

> 2026-10-27追記：X支持度の署名が候補・出力と一致しない不具合を確認した。旧確認の正のX支持度428署名すべてに不一致があり、選択された43 Xは全て支持度0として記録されていた。参照PGFにも同じ定義違いがあったため、本稿のX支持度の数学的検証は撤回する。履歴出力を採点した以下の精度・実行時間は当時の実測値として維持する。[修正・独立再確認](dtlx_decoder_improvement_20261027.md)を参照。

独立確認は 120/120 家族で全6手法が成功した。IID96家族とDCSstress24家族を分け、各家族1000 sites、8/16種、遺伝子4–16を使う。校正44家族、確認120家族、過去144入力の配列ハッシュ重複は0。

**今回の候補を既定設定へ採用する根拠は得られなかった。** 主コホートの転移F1は0.229→0.265と上がったが、対応付き差の95%区間は[−0.057,+0.152]で0を含む。D再現率は0.754→0.746、X再現率は0.383→0.362。低DCS選択性は主コホートでは上向いた一方、stressでは下向き、X再現率も0.265→0.176に低下した。診断・実験用の明示的な追加機能として残し、既定MLは維持する。

ここでIIDは6生成条件各16家族からなる主コホートの表記で、単一の同一生成条件を意味しない。家族は独立で、条件別の生データと集計も保存した。

![独立確認の主要指標](figures/event-improvement-20261026-overview.png)

## 実装と校正

既存の線形η罰則に、根を混合したD2/T2/X支持度と合法履歴の選択を追加した。`conditional`は共有パラメータを固定し、`marginal`は返された1つの非根付きG上で共有D/T/L/ηを根の総和尤度に再適合する。根ごとに別パラメータを最大化した値は混ぜない。非根付き樹形探索自体は従来どおりで、完全な根周辺化探索の実装ではない。
支持度は固定パラメータでのMonte Carlo推定（512 draws、専用seed0）。根の重みは数値尤度から計算する。候補は各根のViterbi履歴で、D2/T2/Xのmacro posterior-Dice surrogateが最大の合法履歴を選び、replayで検証する。全履歴に対するBayes最適解やパラメータ不確実性の積分ではない。
既定のML出力と保存状態は維持し、選択した履歴は`event_inference.reconciliation_document`に保存する。比較では改善後だけこの明示的なcompanion出力を採点した。`aioi reconcile --run`は従来のprimary状態を復元する。
校正は方式3×λ4の12候補を全44家族で評価し、`conditional`、λ=1を事前規則で固定した。校正での再現率制約を満たす判定は **True**。主指標はstrict T2 F1、D recall低下許容0.03、X recall低下許容0.05、完了率0.95以上。確認結果での再選択はない。

## IID独立データの結果

| 手法 | T2 F1 [95% CI] | T2 precision | T2 recall | D recall | X recall | wall秒 [95% CI] |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax DL | 0.000 [0.000, 0.000] | — | 0.000 | 0.685 | 0.000 | 0.202 [0.173, 0.234] |
| GeneRax DTL | 0.186 [0.101, 0.269] | 0.154 | 0.235 | 0.685 | 0.000 | 0.204 [0.175, 0.237] |
| aioi DL | 0.000 [0.000, 0.000] | — | 0.000 | 0.685 | 0.000 | 0.308 [0.251, 0.370] |
| aioi DTL | 0.254 [0.157, 0.351] | 0.224 | 0.294 | 0.731 | 0.000 | 0.330 [0.272, 0.395] |
| DTLX before | 0.229 [0.131, 0.318] | 0.244 | 0.216 | 0.754 | 0.383 | 0.817 [0.670, 0.982] |
| DTLX after | 0.265 [0.152, 0.387] | 0.277 | 0.255 | 0.746 | 0.362 | 0.832 [0.687, 0.994] |

改善後−改善前の家族ペアbootstrap：

- T2_F1: 0.036 [-0.057, 0.152]
- D_recall: -0.008 [-0.026, 0.000]
- X_recall: -0.021 [-0.075, 0.000]
- wall_ratio: 1.018 [0.992, 1.048]

主コホートの転移TPは11→13、FPは34→34で、2件の真の転移を追加回復した。DはTP98→97・FP25→27、XはTP18→17・FP18→11となり、Xの偽陽性削減と再現率の低下が同時に起きた。転移F1の点推定はaioi DTLの0.254、GeneRax DTLの0.186を上回るが、この表だけで有意な優越性を主張しない。時間比の区間も1を含み、速度改善は示していない。

D/Xはstrictなイベント位置・観測gene partitionで照合する。T2は両側が観測され、donor/recipientの方向と種位置も一致する転移。物理的な全転移・全lossの検出率ではない。GeneRaxおよびXを持たないモデルのX recall=0は構造的制約。FPRは選択した負例宇宙に依存するため、ここではTP/FP/FN、precision、recall、FDRを主に出す。

## 低confidence duplicationの選択性

DCSは基準aioi DTLの代表Hにおける子の種集合のJaccard係数。各手法との比較前に固定し、同じgene child partitionのDが消えたかを測る。選択性は家族ごとのCov(removed, −DCS)で、正が低DCS優先を表す。Dが無い家族、DCSが一定、全部削除・全部保持では0。したがって無条件平均と有効な分母を併記する。

GeneRaxにも同じ基準D集合を使う。Xを持たない手法でも正の選択性は生じるため、この指標だけをXモデル固有の効果とは解釈しない。

![DCS選択性と削除率](figures/event-improvement-20261026-selectivity.png)

| 集団 | 比較 | 選択性 [95% CI] | 基準Dあり家族 | DCS可変家族 | 可変かつ部分削除家族 | 追加TP/FP | 削除TP/FP |
|---|---|---:|---:|---:|---:|---:|---:|
| IID | aioi_DTLX_before vs aioi DTL | 0.00275 [0.00000, 0.00723] | 46/96 | 21 | 2 | 5/4 | 2/8 |
| IID | aioi_DTLX_after vs aioi DTL | 0.00511 [0.00069, 0.01097] | 46/96 | 21 | 4 | 4/7 | 2/9 |
| DCSstress | aioi_DTLX_before vs aioi DTL | 0.00792 [0.00033, 0.01713] | 21/24 | 11 | 4 | 8/14 | 8/13 |
| DCSstress | aioi_DTLX_after vs aioi DTL | 0.00033 [0.00000, 0.00098] | 21/24 | 11 | 1 | 6/10 | 7/7 |

選択性の改善後−改善前：IID 0.00236 [0.00000, 0.00639]、stress -0.00759 [-0.01694, 0.00000]。DCS分布を見て家族を採否選択していない。stressのD/T/L=.5/.03/.65、η=.35、遺伝子6–16という条件は生成前に登録した。D消失には樹形変化とイベント再分類が含まれ、選択的な偽D削除だけを意味しない。

主コホートで可変DCSかつ部分削除を示す家族は2→4だが、選択性の対応付き差の区間は0を含む。stressでは4→1へ減った。DCS=0の点は主コホートで1 nodeのみ、stressでは0 nodeであり、端の削除率から一般的な選択性を推論しない。

![IIDとstressのイベント回復](figures/event-improvement-20261026-strata.png)

## TP・FP・FNと実行状況

| 集団 | 手法 | T2 TP/FP/FN | D TP/FP/FN | X TP/FP/FN | success / planned | その他 |
|---|---|---:|---:|---:|---:|---|
| IID | GeneRax DL | 0/0/51 | 89/85/41 | 0/0/47 | 576 / 576 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |
| IID | GeneRax DTL | 12/66/39 | 89/23/41 | 0/0/47 | 576 / 576 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |
| IID | aioi DL | 0/0/51 | 89/86/41 | 0/0/47 | 576 / 576 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |
| IID | aioi DTL | 15/52/36 | 95/29/35 | 0/0/47 | 576 / 576 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |
| IID | DTLX before | 11/34/40 | 98/25/32 | 18/18/29 | 576 / 576 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |
| IID | DTLX after | 13/34/38 | 97/27/33 | 17/11/30 | 576 / 576 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |
| DCSstress | GeneRax DL | 0/0/8 | 39/50/47 | 0/0/34 | 144 / 144 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |
| DCSstress | GeneRax DTL | 2/31/6 | 33/34/53 | 0/0/34 | 144 / 144 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |
| DCSstress | aioi DL | 0/0/8 | 39/50/47 | 0/0/34 | 144 / 144 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |
| DCSstress | aioi DTL | 2/24/6 | 34/37/52 | 0/0/34 | 144 / 144 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |
| DCSstress | DTLX before | 2/21/6 | 34/38/52 | 9/15/25 | 144 / 144 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |
| DCSstress | DTLX after | 2/21/6 | 33/40/53 | 6/9/28 | 144 / 144 | partial=0, failed=0, timeout=0, late-output=0, output-error=0, missing=0 |

stressでは転移F1は0.129→0.129で変わらず、D再現率は0.395→0.384、X再現率は0.265→0.176。校正時のX再現率制約は、この独立stress集団では点推定でも守られなかった。全120家族を補助的に合算したX再現率は27/81→23/81（0.333→0.284、差の区間[−0.100,−0.011]）だが、主コホートとstressは上の表で分けて評価する。

次の改善対象は、ηの一律縮小とmacro-Dice選択が弱いXを捨てる挙動である。D/Xの再現率制約を生成条件ごとに校正すること、同じ根で複数の合法履歴を候補にすること、根を周辺化した樹形探索まで評価することが候補になる。今回の確認データでは設定を再調整していない。次の採用判定には、再び未使用の確認データが必要になる。

## 公平性・検証・限界

- 同一alignment、species tree、mapping、NJ初期木、JC、seed0、SPR半径5、1 worker、60秒whole-command上限。全手法を各入力の全6実行順位置へ回し、各1 warmupと6反復を新規測定。履歴生成・posterior・復元・出力の全費用を含む。確認timing中はbuild/test/analysisを並走させていない。
- 共通wall上限であり同じ消費CPU・同じ尤度評価数ではない。native primary上限は1千万評価、1000 rounds。companion根尤度評価は別計上し、wall上限を共有する。GeneRaxの確率モデル・停止条件は同一ではなく、生の尤度をツール間順位に使わない。
- 同一macOSホスト。既存の長時間aioi job pid7913は維持したためidle-hostではない。反復と実行順回転で偏りを抑えるが、他負荷や別ハードウェアへの一般化は残る。
- 改善前・改善後・GeneRaxは同じcompilerとRelease `-O3 -DNDEBUG`。GeneRax 2.1.3は上流assert内の必須副作用を保持した別source copyのReleaseを使う。元sourceは変更していない。先行1536条件で標準版と科学出力が一致したパッチを使い、今回のengine/library SHAをprotocolに記録した。
- 最終Release CTest62/62（native52＋参照10）、ASan/UBSan contract2/2と独立posterior確認、既存32条件のprimary科学状態完全一致、新DLX独立尤度5件。D2/T2/X indicator PGFによる88支持度、全root重み、共有φでの根総和目的関数、同seed再現、履歴署名の一致を確認した。
- 校正44状態・570根と確認120状態・1534根を独立inside実装で再計算し、尤度・根重みの最大誤差は4.69e−12。4320出力inventory、GeneRax XML/count1440、native model/schema2880、warmup720を監査し、6反復の科学出力の相違は0だった。
- 種数8/16、最大16genes、JC、生成時ρ=1、指定された離散DTLX生成器という範囲の検証。X1は原因を限定しないdiscordanceであり、ILSや実データ全般の検証ではない。確認120家族のCIは家族再標本化5000回、6時間反復を独立家族に数えていない。複数指標の探索的CIは同時保証ではない。
- 選択性の可変DCS分母が小さい場合、0を含むCIを肯定的な証拠として扱わない。改善が再現しない指標も残し、既定設定は変更していない。
- 初回は追加尤度評価カウンターの不足を修正するため確認636/4320件で停止した（636成功、残り3684は未完了・中断、warmup108/720、receiptなしのrun1件）。精度を調べる前に計数だけ修正し、同じ設計・入力・校正規則で校正と全確認を別ディレクトリへ再実行した。初回の616校正、560 standing、部分確認、実行ファイル、出力、誤分類した最初の集計も元ディレクトリに保存し、最終結果へ時間を混ぜていない。

再現例：

```sh
python3 benchmarks/generax/event_improvement_study.py generate --directory NEW_BASE
python3 benchmarks/generax/event_improvement_study.py calibration --directory NEW_BASE --before OLD_BINARY --aioi NEW_BINARY
python3 benchmarks/generax/event_improvement_analysis.py calibration --directory NEW_BASE
python3 benchmarks/generax/event_improvement_study.py confirmation --directory NEW_BASE --before OLD_BINARY --aioi NEW_BINARY
# timing完了後
python3 benchmarks/generax/event_improvement_analysis.py confirmation --directory NEW_BASE
python3 benchmarks/generax/event_improvement_readout.py --directory NEW_BASE
python3 benchmarks/generax/event_improvement_figure_polish.py --directory NEW_BASE
```

NEW_BASEには生成前にdesign.jsonを登録する。既存ディレクトリの実験を上書きしない。

今回校正した実験設定は通常のDTLX推論に `--x-penalty 1 --event-inference conditional --event-draws 512 --event-seed 0 --traceback-mode viterbi_derivation` を付ける。λ=1が他のデータにも適切という保証はない。結果はprimaryではなく、明示的なcompanion履歴から読む。

[全指標CSV](validation/event-improvement-20261026-metrics.csv) · [確認summary](validation/event-improvement-20261026-summary.json) · [選択と全校正候補](validation/event-improvement-20261026-selection.json) · [実行条件・engine hash](validation/event-improvement-20261026-protocol.json) · [監査](validation/event-improvement-20261026-verification.json) · [設計](validation/event-improvement-20261026-design.json)

常設112入力・20家族の5手法回帰比較は[別のreadout](five_method_comparison.md)に掲載する。確認用の独立データや履歴込み時間と混ぜない。

[独立尤度監査](validation/event-improvement-final-confirmation-independent.json) · [native・参照テスト](validation/event-improvement-final-tests.log) · [88イベント確率の独立照合](validation/event-improvement-final-independent-posterior.json) · [ビルド条件](validation/event-improvement-final-build-equivalence.json) · [凍結source・原仕様監査](validation/event-improvement-final-source-audit.json)。
