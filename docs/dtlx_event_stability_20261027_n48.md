# 最新aioi 0.1.24-dev：DLXを含む6モデルの比較

aioi DL・DLX・DTL・DTLXを最新版で測り直した。DTLXは標準ML、X罰則0、追加イベント推定OFFの1設定だけとし、variantsや設定選択は行っていない。GeneRax DL/DTLは同じ48家族の前回結果を、実行キー・入力・出力inventoryの照合後に再利用した。

通常24家族とDCS stress24家族、共通完走48/48家族。新規aioiは576計測＋192 warmup、再利用GeneRaxは288計測＋96 warmupを実行した。各モデルのstatusと欠測を下に残す。過去の複数DTLX候補の比較は[履歴](dtlx_event_stability_20261027_historical.md)に保存した。

## 家族ごとの分布

箱は中央値と四分位範囲、ひげは1.5 IQR。individual pointsと外れ値は表示せず、軸範囲は外れ値を除いた各boxのひげから決めた。通常群とstress群は同じ軸範囲を使う。箱・中央値・表・CSVとnは全有効家族から算出し、外れ値の元データは保持する。95%信頼区間ではない。実行時間は3反復の家族内中央値を用いる。F1・再現率はイベントごとの共通truth-positive家族だけを用い、precisionの分母0はN/Aとして図のnに反映した。偽陽性数は全共通家族で数える。縦軸にはbetterの方向を記した。

![通常24家族のboxplot](figures/latest-six-20261027-v24-iid.png)

![DCS stress24家族のboxplot](figures/latest-six-20261027-v24-dcsstress.png)

## IID：イベント照合と代表時間

| モデル | 転移F1 ↑ | D再現率 ↑ | X再現率 ↑ | 低DCS選択性 ↑ | 家族時間の中央値 s ↓ |
|---|---:|---:|---:|---:|---:|
| GeneRax DL* | 0.000 | 0.520 | 0.000 | 0.00336 | 0.110 |
| GeneRax DTL* | 0.121 | 0.400 | 0.000 | 0.00984 | 0.111 |
| aioi DL | 0.000 | 0.520 | 0.000 | 0.00584 | 0.166 |
| aioi DLX | 0.000 | 0.520 | 0.667 | 0.01568 | 0.344 |
| aioi DTL | 0.138 | 0.560 | 0.000 | 0.00000 | 0.175 |
| aioi DTLX | 0.154 | 0.560 | 0.444 | 0.01528 | 0.428 |

表のイベント比は家族のTP/FP/FNを合算したmicro比。箱ひげ図の家族分布の中央値とは別の量。選択性は家族等重み平均、時間は各家族3反復の中央値をさらに家族間で中央値にした値。

| モデル | D TP/FP/FN | T2 TP/FP/FN | X TP/FP/FN |
|---|---:|---:|---:|
| GeneRax DL* | 13/20/12 | 0/0/11 | 0/0/9 |
| GeneRax DTL* | 10/6/15 | 2/20/9 | 0/0/9 |
| aioi DL | 13/19/12 | 0/0/11 | 0/0/9 |
| aioi DLX | 13/14/12 | 0/0/11 | 6/13/3 |
| aioi DTL | 14/7/11 | 2/16/9 | 0/0/9 |
| aioi DTLX | 14/10/11 | 2/13/9 | 4/11/5 |

truth-positive家族数：D=14、T2=7、X=5。DCS基準Dは21 node、DCS可変家族は3/24。

## DCSstress：イベント照合と代表時間

| モデル | 転移F1 ↑ | D再現率 ↑ | X再現率 ↑ | 低DCS選択性 ↑ | 家族時間の中央値 s ↓ |
|---|---:|---:|---:|---:|---:|
| GeneRax DL* | 0.000 | 0.525 | 0.000 | 0.02944 | 0.359 |
| GeneRax DTL* | 0.078 | 0.434 | 0.000 | 0.04304 | 0.364 |
| aioi DL | 0.000 | 0.525 | 0.000 | 0.02944 | 0.536 |
| aioi DLX | 0.000 | 0.455 | 0.263 | 0.04845 | 1.019 |
| aioi DTL | 0.160 | 0.535 | 0.000 | 0.00000 | 0.609 |
| aioi DTLX | 0.190 | 0.444 | 0.263 | 0.04100 | 1.232 |

表のイベント比は家族のTP/FP/FNを合算したmicro比。箱ひげ図の家族分布の中央値とは別の量。選択性は家族等重み平均、時間は各家族3反復の中央値をさらに家族間で中央値にした値。

| モデル | D TP/FP/FN | T2 TP/FP/FN | X TP/FP/FN |
|---|---:|---:|---:|
| GeneRax DL* | 52/56/47 | 0/0/8 | 0/0/38 |
| GeneRax DTL* | 43/32/56 | 2/41/6 | 0/0/38 |
| aioi DL | 52/56/47 | 0/0/8 | 0/0/38 |
| aioi DLX | 45/53/54 | 0/0/8 | 10/25/28 |
| aioi DTL | 53/40/46 | 2/15/6 | 0/0/38 |
| aioi DTLX | 44/50/55 | 2/11/6 | 10/20/28 |

truth-positive家族数：D=24、T2=6、X=22。DCS基準Dは93 node、DCS可変家族は16/24。

## イベント別のprecision・recall・偽陽性

![イベント別boxplot](figures/latest-six-20261027-v24-event-detail.png)

Dは子遺伝子集合と種枝、T2は両観測子と種枝・方向、Xは作用するHの辺とGのjoinを厳密照合する。同じ位置の誤りはFPとFNに数える。Lobsは消失側の観測境界であり、隠れた絶滅を含む物理的な全L総数ではない。

低DCS選択性は、今回のaioi DTLが返したD nodeを共通基準にCov(removed, −DCS)で定義する。DCSは2子の種集合のJaccard係数。Dの削除は同じgene child partitionが消えたことを指す。Dなし・DCS一定・全部削除・全部保持の家族は0として含む。より正の値が低DCS優先の削除を示すが、それだけで真D/偽Dの識別精度が高いとは意味しない。

## 完了状況と比較条件

| モデル | success | partial | failed | timeout | late/output error | missing | 計測の再利用 |
|---|---:|---:|---:|---:|---:|---:|---:|
| GeneRax DL* | 144 | 0 | 0 | 0 | 0 | 0 | 144 |
| GeneRax DTL* | 144 | 0 | 0 | 0 | 0 | 0 | 144 |
| aioi DL | 144 | 0 | 0 | 0 | 0 | 0 | 0 |
| aioi DLX | 144 | 0 | 0 | 0 | 0 | 0 | 0 |
| aioi DTL | 144 | 0 | 0 | 0 | 0 | 0 | 0 |
| aioi DTLX | 144 | 0 | 0 | 0 | 0 | 0 | 0 |

warmup：288件、status={'success': 288}。予定は各モデル48家族×3反復=144計測、warmupは別48件。

前回と同じ種樹・alignment・mapping・NJ初期木、DNA JC、1 worker、SPR半径5、whole-command wall60秒。nativeの総評価上限10000000、max rounds1000。履歴生成・最終検証・診断・出力を含めて計時した。計測中にbuild/test/解析を並行実行していない。共有M2 Max上の既存推論・VM等の背景作業は保持し、idle hostとは称さない。

* GeneRax計測は2026-10-27 07:34 JST〜2026-10-27 07:50 JSTの保存値。aioiは今回の再計測であり、同時期の厳密な速度優劣を示す比較ではない。元のキー・測定日時・host・コマンド・出力hashを保持した。

同じwall上限は消費wall/CPUや尤度評価数の一致を意味しない。確率モデル、率、origin、転移recipient、最適化・停止規則はツール間で異なる。nativeはincomparable recipient、GeneRaxはPARENTS制約。生成機構はaioiに近い。小規模8/16種・4–16gene・1000sitesの既存集団であり、新しい独立精度評価や実データ一般の優越性とは扱わない。

## 検証と再現

固定した最新版：`354f58aae045f08a61220539c7e462933005a6c9`、0.1.24-dev。実バイナリSHA-256：`b281bdcf6cc2849c99cd14bcb859d12f8e02cca7950121dda50913c84b658d15`。公開版の171 source hashと一致し、再ビルドの通常75/75・参照込み95/95・install/versionが通過した。製品の推論コードは変更していない。

出力inventory・入力hash・実行キー・JSON schema・GeneRax XML/counts・構造的T=0を検証した。追加独立チェック={'independent_RF': 288, 'independent_native_states': 192}、最大絶対尤度差={'reconciliation': 9.379164112033322e-13, 'sequence': 2.3646862246096134e-11}。native反復間の科学状態比較384件で一致。

[登録suite](../benchmarks/generax/fair_latest_six_20261027_suite.json) · [protocol](validation/latest-six-20261027-v24/protocol.json) · [全実行行](validation/latest-six-20261027-v24/execution-rows.json) · [検証](validation/latest-six-20261027-v24/verification.json)

[家族別CSV](validation/latest-six-20261027-v24/family-metrics.csv) · [全イベント指標CSV](validation/latest-six-20261027-v24/event-metrics.csv) · [boxplotの元値](validation/latest-six-20261027-v24/boxplot-values.csv) · [四分位数](validation/latest-six-20261027-v24/box-statistics.json) · [集約値・母数](validation/latest-six-20261027-v24/summary.json)

[数値・母数の独立再計算](validation/latest-six-20261027-v24/quantitative-validation.json) · [図の確認](validation/latest-six-20261027-v24/figure-qa.json) · [検証スクリプト修正の履歴](validation/latest-six-20261027-v24/validation-history.json)

CSVにはT（観測recipientを持つ全転移）、T2、D、X、LobsのTP/FP/FN、precision、recall、F1、FDR、event Jaccard、有限候補宇宙FPR/accuracy、候補外FP、イベント数誤差を保持した。候補宇宙は真のHから固定しており、TNの多さに依存するaccuracyだけで方式を順位付けしない。生run/cache/buildは元のローカルignoredディレクトリに保持する。
