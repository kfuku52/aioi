# DLX実装と6手法のイベント精度比較

[最新0.1.24-dev・独立120家族の6モデルboxplot](rf_power_benchmark_20261027.md)。以下は元の歴史的cohortの結果を保持したもの。

> この結果は公開前の凍結0.1.8-devによる歴史的な実験であり、0.1.22-devの再実行結果ではない。生のrun・build・全source snapshotはローカルのignored成果物として保持し、ここではprotocol・summary・hash manifest・監査と図を公開する。公開版の配送検証は[公開チェック](event_inference_publication_20261027.md)を参照。

DLXはDLに比べ、DのF1が0.595→0.641、D個数MAEが0.576→0.292へ改善した。低DCSの優先的削除も支持された。一方、DTLX対DTLの低DCS選択性の95%区間は0を含み、この比較での仮説の支持は弱い。DTLXはD/XのF1が6手法中最大だが、T2のF1はDTLの0.210より低い0.179だった。X個数MAEもゼロ予測より改善せず、すべてのイベントで有利という結果ではない。最速はGeneRax DL/DTLである。

η>0条件では、物理的な全履歴のD+T+L+X推定平均はDTLの7.544→DTLXの7.007へ減少した。観測側D+T+Lobs+X平均は3.722→3.944へ増加し（真値5.083）、その合計個数MAEは1.417→1.306へ改善した。総数の定義を分けて評価する。

DLXはD/L/X1を含み、転移率Tを構造的に0へ固定する。DLXとDTLX(T=0)は同じ尤度を返し、η=0ではDLに一致する。η=0の推定結果もDLXとして記録し、暗黙のモデル切替を行わない。

## 条件と母数

新規12 family × S/DL/DTL/X/DLX/DTLXの6生成条件、計72独立family。8/16種、4〜16遺伝子、少なくとも4観測種。各familyは500/2000塩基の同じ配列のprefixを使う144入力。実現イベント数・精度による選別はしない。seed=2026102521。

6手法すべてを全入力で実行。各入力・手法に独立processのwarmup1回と測定6回。測定順を循環して各手法が全6位置を1回ずつ占める。単一worker、seed0、同じ種木・配列・mapping・NJ初期木と枝長・JC・nominal SPR radius5。whole-command 60秒上限に推論、reconciliation、必須出力を含む。nativeは1000 rounds/K24、総評価上限10000000。同じ上限は同じ実消費時間・CPU・評価回数を意味しない。事前固定したcohortと反復数を最後まで実行し、結果を見た停止・手法選択は行わない。

全推論は直列。ビルド・テスト・解析を本番および最終追加対照の計測と重ねていない。既存の長時間aioi jobは維持したため、idle hostとは主張しない。host/binary/library/入力/argv/生成設定/出力inventoryのhashは下記protocolとreceiptに保存。歴史的タイミングの再利用は0。

**確率モデルは同一ではない。** nativeはincomparable recipient、GeneRaxはPARENTS制約でdescendant transferも許す。origin分布や率の単位、探索と収束規則も異なる。従って資源と入力を揃えた手法比較であり、生の尤度・率をツール間で順位付けしない。生成器は独立実装のforward DTLとX1だが、機構はaioiに近く、任意の生物学的条件での優越性を証明しない。

測定5184枠、共通success入力144/144、共通family72/72。warmup 864枠: `{"success": 864}`。成功反復間の科学的出力不一致0組。精度は入力ごとに最初の成功反復を使い、配列長・反復を独立familyと数えない。95%区間はfamilyを単位とする5000回bootstrap。区間は探索的で多重比較補正なし。

![概要](figures/dlx-six-overview.png)

| 手法 | success / partial / failed / timeout / late | wall s [95% CI] | CPU s | peak MiB | RF |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 864 / 0 / 0 / 0 / 0 | 0.280 [0.225, 0.341] | 0.260 | 11.6 | 0.002 [0.000, 0.005] |
| GeneRax_DTL | 864 / 0 / 0 / 0 / 0 | 0.280 [0.224, 0.341] | 0.260 | 11.6 | 0.00069 [0.000, 0.002] |
| aioi_DL | 864 / 0 / 0 / 0 / 0 | 0.443 [0.348, 0.543] | 0.427 | 8.1 | 0.002 [0.000, 0.005] |
| aioi_DLX | 864 / 0 / 0 / 0 / 0 | 0.937 [0.735, 1.152] | 0.919 | 9.3 | 0.002 [0.000, 0.004] |
| aioi_DTL | 864 / 0 / 0 / 0 / 0 | 0.459 [0.362, 0.563] | 0.443 | 8.0 | 0.00069 [0.000, 0.002] |
| aioi_DTLX | 864 / 0 / 0 / 0 / 0 | 1.121 [0.872, 1.385] | 1.103 | 9.3 | 0.00069 [0.000, 0.002] |

## ビルド条件を揃えた追加対照

本番のGeneRaxは上流既定のassert有効`-O3 -g`、aioiは`-O3 -DNDEBUG`で、コンパイラはいずれもApple Clang21。各生成条件のfamily番号000/001を精度によらず選び、12 family・24入力で、GeneRaxの既定2モデル／修正版Release2モデル／aioi4モデルの8 variantを測定した。warmup1、8反復で全8位置を1回ずつ占める。

上流GeneRaxをそのままNDEBUGでビルドすると、assert内のSPR更新・rollback・履歴生成・乱数更新が実行されなくなる。失敗した試行は96 failed / 288 success / 1152 not-run-or-interrupted（測定予定1536枠）として保存した。2操作だけを直したpreflightも履歴生成時に失敗したため、必要な副作用をすべて保持する独立source copyを作った。上流の原本は変更していない。修正は[差分](../benchmarks/generax/generax-2.1.3-release-side-effects.patch)に保存し、上流で同じ副作用問題が解決された版を検証できた時点で除去する。

最終対照は1536/1536 success、warmup192/192 success、partial/failed/timeout/missing各0。全1536出力のrooted樹形と位置・方向を含むイベントが本番と完全一致し、成功反復間の差も0。異なるcohortの時間を本番平均へ混ぜていない。Release/既定の対応時間比はDL 1.001 [0.996, 1.005]、DTL 1.001 [0.993, 1.012]で、この対照ではビルド差が速度の結論を変える証拠はない。

![ビルド対照](figures/dlx-six-build-control.png)

[追加対照protocol](validation/dlx-build-control-protocol.json) · [監査・全結果](validation/dlx-build-control-summary.json) · [中止試行の母数](validation/dlx-build-control-aborted.json) · [修正版preflight](validation/dlx-generax-release-preflight.json)


時間・CPU・RSSは失敗・打切りも含む全attemptのfamily平均。RFとイベント精度は6手法の共通成功入力。部分結果や欠測を正解・ゼロへ置換しない。停止理由・実評価回数・負例母数はJSONに保持。

## イベントの正解条件

Dは2子の観測遺伝子集合と種枝、Tは観測recipientを持つ転移のdonor/recipient遺伝子集合・種枝・方向、Xは作用するHの辺と再結合先を照合する。種枝は下流種集合でツール間の内部ラベル差を除く。重複する同一signatureもmultisetで数え、誤った位置はFPとFNを1つずつ生む。T2は両子に観測遺伝子を持つ転移。Lobsは消失側の境界であり、隠れたD/Tと絶滅を含む物理的L総数とは異なる。

precision=TP/(TP+FP)、recall=TP/(TP+FN)、F1=2TP/(2TP+FP+FN)、event accuracy=TP/(TP+FP+FN)、FDR=FP/(TP+FP)。陽性・予測陽性がない場合の比はN/A。通常の(TP+TN)/全候補accuracyとFP/(FP+TN)は、真のHから固定した有限候補集合上で別途算出する。候補外FPもprecision・F1には必ず含め、別欄に記録する。膨大なTNでaccuracyが高く見えるため、F1とFP/100分岐を主に読む。

![適合率・再現率・偽陽性](figures/dlx-six-event-quality.png)

| 手法 | event | TP / FP / FN | precision | recall | F1 | event accuracy | FDR | candidate FPR | FP / 100 joins | count MAE |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | D | 152 / 137 / 70 | 0.526 | 0.685 | 0.595 | 0.423 | 0.474 | 0.003 | 11.011 | 0.576 |
| GeneRax_DL | T | 0 / 0 / 96 | — | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 | 0.667 |
| GeneRax_DL | T2 | 0 / 0 / 78 | — | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 | 0.542 |
| GeneRax_DL | Lobs | 178 / 501 / 104 | 0.262 | 0.631 | 0.370 | 0.227 | 0.738 | 0.009 | 44.089 | 3.201 |
| GeneRax_DL | X | 0 / 0 / 56 | — | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 | 0.389 |
| GeneRax_DTL | D | 142 / 42 / 80 | 0.772 | 0.640 | 0.700 | 0.538 | 0.228 | 0.00058 | 3.533 | 0.319 |
| GeneRax_DTL | T | 19 / 106 / 77 | 0.152 | 0.198 | 0.172 | 0.094 | 0.848 | 2.8e-05 | 10.006 | 0.493 |
| GeneRax_DTL | T2 | 19 / 106 / 59 | 0.152 | 0.244 | 0.187 | 0.103 | 0.848 | 5.8e-05 | 10.006 | 0.479 |
| GeneRax_DTL | Lobs | 106 / 48 / 176 | 0.688 | 0.376 | 0.486 | 0.321 | 0.312 | 0.00088 | 4.580 | 1.139 |
| GeneRax_DTL | X | 0 / 0 / 56 | — | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 | 0.389 |
| aioi_DL | D | 152 / 137 / 70 | 0.526 | 0.685 | 0.595 | 0.423 | 0.474 | 0.002 | 11.011 | 0.576 |
| aioi_DL | T | 0 / 0 / 96 | — | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 | 0.667 |
| aioi_DL | T2 | 0 / 0 / 78 | — | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 | 0.542 |
| aioi_DL | Lobs | 178 / 501 / 104 | 0.262 | 0.631 | 0.370 | 0.227 | 0.738 | 0.009 | 44.089 | 3.201 |
| aioi_DL | X | 0 / 0 / 56 | — | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 | 0.389 |
| aioi_DLX | D | 148 / 92 / 74 | 0.617 | 0.667 | 0.641 | 0.471 | 0.383 | 0.001 | 7.022 | 0.292 |
| aioi_DLX | T | 0 / 0 / 96 | — | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 | 0.667 |
| aioi_DLX | T2 | 0 / 0 / 78 | — | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 | 0.542 |
| aioi_DLX | Lobs | 162 / 320 / 120 | 0.336 | 0.574 | 0.424 | 0.269 | 0.664 | 0.005 | 28.468 | 2.069 |
| aioi_DLX | X | 14 / 65 / 42 | 0.177 | 0.250 | 0.207 | 0.116 | 0.823 | 0.001 | 5.368 | 0.576 |
| aioi_DTL | D | 148 / 52 / 74 | 0.740 | 0.667 | 0.701 | 0.540 | 0.260 | 0.00074 | 4.233 | 0.264 |
| aioi_DTL | T | 19 / 84 / 77 | 0.184 | 0.198 | 0.191 | 0.106 | 0.816 | 2.4e-05 | 7.366 | 0.396 |
| aioi_DTL | T2 | 19 / 84 / 59 | 0.184 | 0.244 | 0.210 | 0.117 | 0.816 | 4.9e-05 | 7.366 | 0.382 |
| aioi_DTL | Lobs | 126 / 66 / 156 | 0.656 | 0.447 | 0.532 | 0.362 | 0.344 | 0.001 | 6.591 | 0.931 |
| aioi_DTL | X | 0 / 0 / 56 | — | 0.000 | 0.000 | 0.000 | — | 0.000 | 0.000 | 0.389 |
| aioi_DTLX | D | 158 / 50 / 64 | 0.760 | 0.712 | 0.735 | 0.581 | 0.240 | 0.00066 | 3.943 | 0.208 |
| aioi_DTLX | T | 14 / 64 / 82 | 0.179 | 0.146 | 0.161 | 0.087 | 0.821 | 1.9e-05 | 5.661 | 0.236 |
| aioi_DTLX | T2 | 14 / 64 / 64 | 0.179 | 0.179 | 0.179 | 0.099 | 0.821 | 3.9e-05 | 5.661 | 0.222 |
| aioi_DTLX | Lobs | 126 / 58 / 156 | 0.685 | 0.447 | 0.541 | 0.371 | 0.315 | 0.001 | 5.798 | 0.931 |
| aioi_DTLX | X | 18 / 27 / 38 | 0.400 | 0.321 | 0.356 | 0.217 | 0.600 | 0.006 | 3.256 | 0.396 |

![生成条件別](figures/dlx-six-regimes.png)


TP/FP/FNは144入力の生合計であり、500/2000塩基の同一家族を含む。比率と区間はfamilyでcluster化。全指標の95% CI・count bias・count exact accuracy・candidate TN/母数・候補外FPは[CSV](validation/dlx-six-event-metrics.csv)および[全summary](validation/dlx-six-timed-summary.json)に保存。

## 真の総数への近さ

左図は両ツールが出力できる観測側の点推定イベント数。右図はnativeで独立marked-inside法により計算した、固定推定パラメータでの全物理履歴の条件付き期待数。GeneRaxのXML/countsは絶滅側履歴を列挙しないため、その全履歴D/T/L条件付き期待数はN/Aとする。構造的に存在しないT/Xだけは0で評価する。Lobsを物理Lへ読み替えた比較は行わない。期待数の計算は全計測終了後で、CLI wallには含めない。

![イベント総数の誤差](figures/dlx-six-counts.png)

| 手法 | full D MAE | full T MAE | full L MAE | full X MAE | full total MAE |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | — | 0.778 | — | 0.389 | — |
| GeneRax_DTL | — | — | — | 0.389 | — |
| aioi_DL | 6.584 | 0.778 | 10.588 | 0.389 | 16.260 |
| aioi_DLX | 3.184 | 0.778 | 5.622 | 0.614 | 8.377 |
| aioi_DTL | 1.413 | 0.528 | 2.247 | 0.389 | 3.448 |
| aioi_DTLX | 1.266 | 0.343 | 2.004 | 0.422 | 3.094 |

| 全物理履歴の平均個数 | D | T | L | X | total |
|---|---:|---:|---:|---:|---:|
| 生成真値 | 2.514 | 0.778 | 3.264 | 0.389 | 6.944 |
| GeneRax_DL 条件付き期待数 | — | 0.000 | — | 0.000 | — |
| GeneRax_DTL 条件付き期待数 | — | — | — | 0.000 | — |
| aioi_DL 条件付き期待数 | 8.448 | 0.000 | 12.953 | 0.000 | 21.401 |
| aioi_DLX 条件付き期待数 | 4.851 | 0.000 | 7.627 | 0.569 | 13.046 |
| aioi_DTL 条件付き期待数 | 2.499 | 1.040 | 3.070 | 0.000 | 6.608 |
| aioi_DTLX 条件付き期待数 | 2.395 | 0.848 | 2.763 | 0.339 | 6.346 |

| 手法 | 観測側 D+T+Lobs+X 平均 | 真値平均 | 合計個数MAE |
|---|---:|---:|---:|
| GeneRax_DL | 6.722 | 4.556 | 2.972 |
| GeneRax_DTL | 3.215 | 4.556 | 1.368 |
| aioi_DL | 6.722 | 4.556 | 2.972 |
| aioi_DLX | 5.562 | 4.556 | 2.035 |
| aioi_DTL | 3.438 | 4.556 | 1.146 |
| aioi_DTLX | 3.576 | 4.556 | 1.090 |

## DLX/DTLX拡張の対応比較

以下は同じfamilyでのcandidate−baseline。負のcount MAE差・FP差は改善、正のD confidence selectivityは低confidence Dの優先的削除を表す。後者はspecies Jaccardによるbaseline DCSを固定し、同数の一様ランダム削除との差を共分散として計算する。樹形が消えた分岐も削除に含み、因果的な分類変更だけを表すものではない。

| candidate − baseline | D count MAE差 | D FP差 | 低DCS選択性 | wall比 |
|---|---:|---:|---:|---:|
| aioi_DLX minus aioi_DL | -0.285 [-0.431, -0.153] | -0.312 [-0.486, -0.167] | 0.018 [0.008, 0.030] | 2.102 [2.041, 2.166] |
| aioi_DTLX minus aioi_DTL | -0.056 [-0.139, 0.014] | -0.014 [-0.097, 0.056] | 0.002 [0.000, 0.006] | 2.399 [2.315, 2.486] |
| aioi_DLX minus aioi_DTLX | 0.083 [-0.035, 0.222] | 0.292 [0.083, 0.542] | — | 0.818 [0.778, 0.858] |
| aioi_DL minus GeneRax_DL | 0.000 [0.000, 0.000] | 0.000 [0.000, 0.000] | — | 1.230 [1.108, 1.363] |
| aioi_DTL minus GeneRax_DTL | -0.056 [-0.125, 0.000] | 0.069 [0.000, 0.153] | — | 1.332 [1.209, 1.458] |

![DCSと削除率](figures/dlx-six-confidence.png)

DCS bandごとの分母は図中と[機械可読の監査](validation/dlx-confidence-bands.json)に保存。点と区間は同一家族の2配列長をcluster化した削除率で、右の共分散は同数一様削除を差し引く。

η>0条件のbaseline DTLにはDCS=0のDノードが0個で、このbandの削除率は評価不能。DLでは37個あり、35個がDLXで消えた。候補数の差も図で明示する。


η>0のX/DLX/DTLX生成条件だけの36 family・72入力でも、DLX−DLのD個数MAE差は -0.417 [-0.667, -0.194]、低DCS選択性は 0.021 [0.006, 0.038]。DTLX−DTLはD個数MAE差 -0.139 [-0.306, -0.028]、低DCS選択性 0.004 [0.000, 0.011]。イベント数の改善と選択的削除の支持は同じではない。[η>0条件の全集計](validation/dlx-six-x-positive-summary.json)。


## 真のG固定control

72 familyの真のG/2000塩基を固定して6手法432枠を実行。status=`{"success": 432}`、共通success 72/72。Gの樹形とrootが動いていないことを監査。GeneRax EVALはsequence処理を省くため、このcontrolの時間を推論時間の手法比較に使わない。

| 手法 | D F1 | T2 F1 | Lobs F1 | X F1 |
|---|---:|---:|---:|---:|
| GeneRax_DL | 0.560 | 0.000 | 0.327 | 0.000 |
| GeneRax_DTL | 0.760 | 0.214 | 0.549 | 0.000 |
| aioi_DL | 0.560 | 0.000 | 0.327 | 0.000 |
| aioi_DLX | 0.636 | 0.000 | 0.414 | 0.469 |
| aioi_DTL | 0.756 | 0.216 | 0.531 | 0.000 |
| aioi_DTLX | 0.744 | 0.282 | 0.551 | 0.633 |

## 検証・再現

Release CTest 51/51、独立数式reference 9/9、重点ASan/UBSan 3/3。既存none/DL/DTL/DTLXのfixed/ML、evaluate/infer、JC/JC+G4で旧binaryと32組のscore/search/modelが完全一致。DLX独立尤度5組、dated/undatedのDLX=DTLX(T=0)、η=0でDL、正のtransferの拒否、optimizerのT=0維持、saved-state roundtripを検証。GeneRax XMLは独自eventCountsと一致し、native保存状態は独立尤度・schema・構造ゼロを確認。RFはDendroPyと照合。

生データと全receipt: `benchmarks/results/dlx-six-20261025-main`。測定hostは `Apple M2 Max`。

手計算可能な3遺伝子の両X方向を強制し、H/Gのtarget joinに基づく真値照合を検証。生のイベント真値と物理履歴は保持し、[事前の照合定義補正](validation/dlx-event-projection-clarification.json)を適用した。古い派生集計は各stageのsuperseded-analysisに保存。12 family・108科学入力ファイルのseed再生成が完全一致し、原仕様bundle21 SHA-256も一致した。[生成監査・依存version](validation/dlx-generation-audit.json)。

[測定protocol](validation/dlx-six-timed-protocol.json) · [測定監査](validation/dlx-six-timed-verification.json) · [固定G監査](validation/dlx-six-fixed-verification.json) · [旧モデル不変性](validation/dlx-legacy-verification.json)

```sh
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dlx_six_study.py generate --directory NEW_DIRECTORY --families 12 --seed 2026102521
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dlx_six_study.py fixed --directory NEW_DIRECTORY --aioi build-dlx-20261025/aioi
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dlx_six_study.py timed --directory NEW_DIRECTORY --aioi build-dlx-20261025/aioi
# Only after all timed commands finish:
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dlx_six_analysis.py --directory NEW_DIRECTORY --stage fixed
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dlx_six_analysis.py --directory NEW_DIRECTORY
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dlx_six_readout.py --directory NEW_DIRECTORY
```
