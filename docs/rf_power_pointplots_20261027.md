# Point plot＋95%信頼区間：120独立家族（2026-10-27）

[同じ6手法のboxplot版](rf_power_benchmark_20261027.md)と同一の推定結果から作成した。主図の相対的な削除指標を[推定D nodeの平均DCS](rf_power_mean_dcs_20261027.md)へ置換した。50/100 sitesは同じ120家族のpaired条件。モデル・入力・コホートの選び直しや推定の再実行はしていない。

**点は家族ごとの値の算術平均、error barは95%信頼区間**。generator×生成regimeで層化したfamily bootstrapを10000回行い、既存解析と完全に同じfamily drawを全手法・両条件・全指標で共有した。個別家族の点・外れ値マーカーは表示しない。集計にはboxplotと同じ全値を含める。

| 指標 | 点の定義と分母 |
|---|---|
| RF、FP、イベント数の絶対誤差 | 共通家族の各指標の平均。生成機構別のRFは各60家族 |
| 平均DCS | 各家族内で推定DのDCSを平均し、全6手法共通Dあり家族を等重みで平均（n=64/67）。D=0は未定義で、0点へ置換しない |
| F1 / recall | 真イベントのある共通家族の値の平均。nは図に表示 |
| precision | 予測がある家族の値の平均。未定義値はN/Aとして残し、0へ置換しない |
| wall time | 各家族の3計測の中央値を取り、その家族間平均を表示。反復を独立家族として数えない |

F1 / precision / recallは**family macro平均**であり、元レポートのイベント総数から求めたmicro指標とは異なる。信頼区間は家族間の再標本化によるもので、標準偏差・SEMではない。

旧Low-DCS removal selectivityはDTLを参照する相対指標で、DTL自身が定義上0になるため主図から外した。[旧指標の診断](rf_power_dcs_diagnostics_20261027.md)は保存する。現在の主図は平均DCSで、推定Dが載るH（Xモデル）またはGで測る。最終G上の種重複候補の平均やD数・精度も[補助図](rf_power_mean_dcs_20261027.md)に示す。

各点の95%区間は補正前の記述的区間。手法差の判断には[元レポートのpaired差と主要対比の補正済み区間](rf_power_benchmark_20261027.md#事前指定したpaired対比)を用い、個別のerror barの重なりだけで判定しない。

両条件の軸範囲をそろえ、全信頼区間が見える範囲で描画した。wall timeは0始まりの線形軸、better方向つき。

## RF distance

![RF point plot](figures/rf-power-20261027-v1-point-rf.png)

## 主要指標

![Challenging point plot](figures/rf-power-20261027-v1-point-mean-dcs-challenging.png)

![Moderate point plot](figures/rf-power-20261027-v1-point-mean-dcs-moderate.png)

## イベント精度と偽陽性

![Challenging event point plots](figures/rf-power-20261027-v1-point-challenging-events.png)

![Moderate event point plots](figures/rf-power-20261027-v1-point-moderate-events.png)

## イベント数の誤差

![Event-count point plots](figures/rf-power-20261027-v1-point-counts.png)

## 生成機構による感度

![Generator point plots](figures/rf-power-20261027-v1-point-generator.png)

## 数値と検証

[平均DCS・上下限・有効n](validation/rf-power-20261027-v1/mean-dcs/point-estimates.csv)、[平均DCSの検証](validation/rf-power-20261027-v1/mean-dcs/validation.json)。その他の指標と旧版の数値は[従来CSV](validation/rf-power-20261027-v1/pointplots/point-estimates.csv)、[JSON](validation/rf-power-20261027-v1/pointplots/point-estimates.json)、[描画範囲](validation/rf-power-20261027-v1/pointplots/axis-ranges.json)、[検証記録](validation/rf-power-20261027-v1/pointplots/validation.json)。PNGと同名のSVGも保存した。

旧版では元の34001観測値と全420集計群の分母を照合し、有効な400群の平均と信頼区間を独立に再計算した。今回、平均DCSを追加再集計し、その他の指標の値・区間は維持した。過去の図と元の推定結果は保存している。

旧版の再生成は`python3 benchmarks/generax/rf_power_points.py`、平均DCS版は`python3 benchmarks/generax/rf_power_mean_dcs.py`。開発用NumPy・Matplotlibを使用し、native inferenceへの依存追加はない。
