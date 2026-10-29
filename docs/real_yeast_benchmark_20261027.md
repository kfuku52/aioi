# 酵母実データ：200家族・7手法の比較（2026-10-27）

POInT Browseに保存されたYGOB由来の11ゲノムのCDSとsynteny参照を用いた。単コピー100・複数コピー100家族を、入力QCと固定seedの順序だけで選んだ。異なるコピー数の家族を同数にした比較用標本であり、全遺伝子家族の頻度を代表しない。

[事前設計](real_yeast_benchmark_design_20261027.md)。完全なイベント真値はないため、以下のprecision/recall/F1はsynteny参照との一致度である。転移やXの真のrecall、全イベントFPRは算出しない。Xは原因を限定しないdiscordanceで、ILS検出数ではない。

全手法をWAG、同一入力、共通NJ初期樹、1 CPU・180秒上限で新規実行した。DTLXは標準ML・X罰則0・event companion OFFの1設定。上限はCPU消費量や尤度評価数を一致させる条件ではない。

| 手法 | full成功 / 200 | 5-fold採点検証 / 200 | ortholog F1 % | test ΔLL/site対IQ-TREE | 平均DCS % | wall平均 s | RSS平均 MiB |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | 200/200 | 200/200 | 70.47 | 0.01864 | 59.86 | 2.32 | 13.99 |
| GeneRax_DTL | 200/200 | 199/200 | 60.27 | 0.01617 | 50.31 | 2.27 | 14.06 |
| aioi_DL | 200/200 | 198/200 | 71.90 | 0.02227 | 63.10 | 4.74 | 13.92 |
| aioi_DLX | 200/200 | 199/200 | 67.58 | 0.01764 | 60.48 | 9.95 | 14.63 |
| aioi_DTL | 200/200 | 199/200 | 60.90 | 0.01941 | 53.40 | 4.67 | 13.89 |
| aioi_DTLX | 200/200 | 199/200 | 60.50 | 0.01723 | 53.60 | 9.90 | 14.56 |
| IQTree_ML | 200/200 | 200/200 | 50.75 | 0.00000 | 43.58 | 4.60 | 5.13 |

平均は同じ有効家族を等重みで集計。wallは各家族の3計測の中央値を求めた後の家族間平均。DCSはDCS>0の最終G nodeを家族内で平均した値で、Dがない家族へ0点を与えない。対象nは図とCSVに示す。

## 今回の結果の読み方

aioi DLは、参照ortholog F1・保留サイトの平均予測スコア・最終Gの平均DCSが、この集合で記述的に最も高かった。GeneRax DLも近いF1で、実行時間は短かった。DL同士の優越性検定は事前の主要対比に含まれないため、順位だけで有意差を主張しない。

事前対比では、DLXはDLよりortholog F1と保留サイト予測が低く、6対比の多重性を補正した区間も0をまたがなかった。DTLX対DTL、およびaioi DTL対GeneRax DTLは、主評価の両方で補正区間が0をまたいだ。これは同等性の証明ではない。Xモデルの平均時間は対応する非Xモデルより長かった。

今回のWGD酵母と固定WAG条件では、モデルを拡張しただけでは外部整合性が上がらない。synteny参照はWGDと種樹に依存するため、D/Lで説明するモデルに有利な可能性もある。一方、配列予測にもDLXの低下があるので、参照バイアスだけでは結果を説明できない。転移数やX数の大小からイベントの正否を判定しない。

## コピー数による内訳

| 層 | 手法 | ortholog F1 % | test ΔLL/site対IQ-TREE | F1 / testの有効n |
|---|---|---:|---:|---:|
| single_copy | GeneRax_DL | 71.94 | 0.01769 | 100 / 100 |
| single_copy | GeneRax_DTL | 60.51 | 0.01607 | 100 / 100 |
| single_copy | aioi_DL | 74.05 | 0.01910 | 100 / 100 |
| single_copy | aioi_DLX | 69.02 | 0.01812 | 100 / 100 |
| single_copy | aioi_DTL | 62.09 | 0.01613 | 100 / 100 |
| single_copy | aioi_DTLX | 61.30 | 0.01372 | 100 / 100 |
| single_copy | IQTree_ML | 49.93 | 0.00000 | 100 / 100 |
| multi_copy | GeneRax_DL | 69.00 | 0.01960 | 100 / 98 |
| multi_copy | GeneRax_DTL | 60.02 | 0.01628 | 100 / 98 |
| multi_copy | aioi_DL | 69.76 | 0.02550 | 100 / 98 |
| multi_copy | aioi_DLX | 66.14 | 0.01714 | 100 / 98 |
| multi_copy | aioi_DTL | 59.72 | 0.02275 | 100 / 98 |
| multi_copy | aioi_DTLX | 59.70 | 0.02082 | 100 / 98 |
| multi_copy | IQTree_ML | 51.57 | 0.00000 | 100 / 98 |

層別値は記述的な内訳。単コピーであっても、古い重複と相互のlossによるhidden paralogyがありうるため、Dなしの負例とはみなさない。正式な主要対比は全200家族の共通有効集合で行う。

## 主要指標：point＋95%区間

![Main point plots](figures/real-yeast-20261027-v1-point-main.png)

配列予測は5つのtest foldのlog likelihoodを家族内で集計した。各手法のGの枝長は共通のIQ-TREE WAGでtrain上だけ最適化し、testでは固定した。testサイトで再最適化していないことを検証した。IQ-TREEとの差をpairedに表示し、家族ごとの情報量の違いを抑えた。

## 事前指定したpaired対比

| 指標 | first − second | n | 平均差 | 99.1667%区間 | pillar block区間 |
|---|---|---:|---:|---|---|
| pair_F1 | aioi_DTLX − aioi_DTL | 200 | -0.004008 | [-0.015382, 0.007447] | [-0.015045, 0.006964] |
| pair_F1 | aioi_DLX − aioi_DL | 200 | -0.043212 | [-0.064211, -0.023527] | [-0.063532, -0.023372] |
| pair_F1 | aioi_DTL − GeneRax_DTL | 200 | 0.006376 | [-0.009969, 0.022445] | [-0.008573, 0.022768] |
| heldout_delta | aioi_DTLX − aioi_DTL | 198 | -0.002173 | [-0.005017, 0.000769] | [-0.004939, 0.000647] |
| heldout_delta | aioi_DLX − aioi_DL | 198 | -0.004630 | [-0.009085, -0.000234] | [-0.009317, -0.000243] |
| heldout_delta | aioi_DTL − GeneRax_DTL | 198 | 0.003233 | [-0.001120, 0.008011] | [-0.001384, 0.008506] |

3対比×2主評価の6検定にBonferroni区間を用いた。block sensitivityは元4065 pillar上の連続20位置を再標本化し、選択家族の値を集計した。共有WGD・種樹などのモデル不確かさを全て表す区間ではない。

## 支持度・頑健性

![Robustness point plots](figures/real-yeast-20261027-v1-point-robustness.png)

ortholog判定には全7手法共通のminimum D+L rootingとLCA decoderを使い、根の選択に参照trackは使わない。参照樹自体が種樹とWGDを仮定して作られているため、参照RFは独立したgene-tree真値への誤差ではない。推定の安定性も正しさの保証ではない。

## 報告イベント：記述的比較

![Reported events](figures/real-yeast-20261027-v1-point-events.png)

各手法が報告したD/T/Lobs/Xと、共通G decoderのDを区別した。Xモデルの報告Dは潜在H上にある。Lobsは観測可能な境界であり、歴史上の全lossではない。配列のみのMLにはイベントモデルがないのでN/A。イベントが少ないことだけを改善とは呼ばない。報告Dの平均DCSは6手法すべてでDがある共通43家族に限る条件付き比較で、最終Gの複数コピー100家族の平均とは母数が異なる。

## Boxplot版

![Boxplot main](figures/real-yeast-20261027-v1-box-main.png)

![Boxplot robustness](figures/real-yeast-20261027-v1-box-robustness.png)

![Boxplot events](figures/real-yeast-20261027-v1-box-events.png)

個別点・外れ値マーカーは非表示、範囲は1.5IQRのひげを基準とする。外れ値は統計には含めた。wall timeは線形0始まり。

## 完了率と限界

| 手法 | full status | timingが定義された家族 | 5-foldの厳密検証が通った家族 |
|---|---|---:|---:|
| GeneRax_DL | {'success': 200} | 200/200 | 200/200 |
| GeneRax_DTL | {'success': 200} | 200/200 | 199/200 |
| aioi_DL | {'success': 200} | 200/200 | 198/200 |
| aioi_DLX | {'success': 200} | 200/200 | 199/200 |
| aioi_DTL | {'success': 200} | 200/200 | 199/200 |
| aioi_DTLX | {'success': 200} | 200/200 | 199/200 |
| IQTree_ML | {'success': 200} | 200/200 | 200/200 |

全計測status: {'success': 14000}。warmup: {'success': 1400}。test採点の厳密検査: {'success': 6991, 'evaluation-error': 9}。成功集合での指標と全予定家族の完了率を別に示す。

推定は予定15400件中15400件を取得し、failed・partial・timeout・late-output・output-error・missingは全て0件。採点側の厳密一致エラー9件とは区別する。wallは180秒whole-command上限で、CPU消費時間や尤度評価数を揃えた比較ではない。

参照はYGOB由来のsyntenyとPOInTのphasing推定であり、参照誤り・gene conversion・種樹誤りがありうる。旧BESTPROBのraw値を保存し、pairごとの真の確率とみなさない。WAG一様速度・この酵母集合での比較なので、別モデル・細菌のHGT・ILSの正確度への一般化はしない。共有ノードの負荷変動は残り、モデルのorigin・recipient制約・search/stoppingも実装間で異なる。

## 再現性と実行修正

入力は[POInTのYeastWGD公開データ](https://wgd.statgen.ncsu.edu/Downloads/YeastWGD/)から取得した。参照の作成方法と対象の制限は[提供元の説明](https://wgd.statgen.ncsu.edu/help.html)に従った。元CDS・参照表・取得hash・除外理由を保持し、選択順と全train/test・種maskを別途再構成して確認した。

pilotではnative Newickの引用符をIQ-TREEが別の名前と解釈したため採点が失敗した。全7手法へ同じsafe-unquote変換を適用し、node・label・枝長・child順が同一であることを検証した。旧protocolと失敗した採点は保存し、pilot推定はexact command/input/engine keyとinventoryが一致したものだけを再利用した。本計測は全て新規実行した。

[実行protocol](validation/real-yeast-20261027-v1/protocol.json)、[採点形式の修正記録](validation/real-yeast-20261027-v1/evaluator-amendment.json)、[入力の独立検証](validation/real-yeast-20261027-v1/input-verification.json)、[ジョブ履歴](validation/real-yeast-20261027-v1/execution-history.json)。推定のバイナリとnativeソースは直前の検証済み0.1.24から変更していない。

[家族別CSV](validation/real-yeast-20261027-v1/family-metrics.csv)、[集計](validation/real-yeast-20261027-v1/summary.json)、[区間](validation/real-yeast-20261027-v1/point-estimates.json)、[実行検証](validation/real-yeast-20261027-v1/validation.json)、[描画検証](validation/real-yeast-20261027-v1/figure-validation.json)。同名SVGも保存する。

## 枝長の読み書き精度の追加監査

7000 foldのtrain/test採点プロセスは全て正常終了した。9 foldで、trainの枝長とtest出力の枝長の完全一致検査が失敗した。追加監査ではsplit集合は同一、差は枝長1本ずつの最大4e-10で、固定入力treeのhash、WAG、-blfix、testのsearch反復0、最初と最適の表示尤度が同じこと、site尤度の総和を確認した。読み書きの数値精度による差として記録する。

凍結した厳密検査は変更せず、9件を失敗のまま保持し、主図・正式区間は全手法共通の198家族で計算した。追加の200家族感度分析の平均差は以下。正式検定へ置き換えていない。

| 保留サイト予測の対比 | n | 平均差 |
|---|---:|---:|
| aioi_DTLX − aioi_DTL | 200 | -0.002159 |
| aioi_DLX − aioi_DL | 200 | -0.004659 |
| aioi_DTL − GeneRax_DTL | 200 | 0.003260 |

[丸め差の全記録](validation/real-yeast-20261027-v1/heldout-rounding-audit.json)。198家族と200家族で平均差の方向は変わらない。

## 独立検証と実行条件の確認

別実装のpostorder LCAで1400本の最終Gからpair分類・D/L数・平均DCS・参照RFを再計算し、一致した。家族bootstrapの343区間、6主要対比、6 block対比、121 boxplot群も直接再標本化・scalar quartile計算と一致した。15400本のparsed Gのbyte hashは凍結出力inventoryに一致し、1400家族×手法の3反復で最終topologyは全て一致した。

200 allocationを確認し、node-895a5の1 CPUへ各家族をpinし、同時実行数は最大24だった。観測実行期間は2026-10-27T07:42:20.508640+00:00から2026-10-27T08:52:03.838320+00:00（UTC、後段採点を含む）。queue待ち・取得・alignment・build・追加採点は推定wall timeに含めない。共有ノードの負荷は完全には統制できない。

[独立検証](validation/real-yeast-20261027-v1/independent-verification.json)。native171 source hashは変更なしで、既存Linux binaryのnative71/71・reference91/91の検証証跡を継承した。この作業でnativeを再buildしていない。
