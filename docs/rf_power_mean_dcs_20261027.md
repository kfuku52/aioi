# 推定D nodeの平均DCSによる比較（2026-10-27）

主図のLow-DCS removal selectivityを**推定D nodeの平均DCS**に置き換えた。基準DTLとの自己比較や削除頻度による0固定がなく、各手法の出力を直接要約できる。DCSは種集合の重なりであり、正しいDである確率ではない。

## 平均の定義と有効n

各家族で、推定されたD nodeのDCS（左右childに含まれる観測種集合のJaccard係数）を平均する。その後、**全6手法がDを1つ以上推定した同じ家族**を等重みで平均する。50 sitesは64家族、100 sitesは67家族。D=0の家族は平均が未定義なので0点を与えない。

元のコホートは独立120家族のまま。DCSの有効nだけが64/67であり、120と偽らない。この共通集合は推定Dの有無で定まるため、条件付きの記述的比較として読む。50/100 sites間でも有効集合が異なる。全120家族のD数・precision・recallを併記し、Dを推定しない家族も精度評価から消さない。

XモデルのDイベントは潜在樹Hにあるため、主図はH上のDを使う。他のモデルでは報告reconciliationのG上のDを使う。最終推定G上で全手法に同じ種重複ルールを適用した値も、別指標として確認した。両者を混同しない。

点は平均、error barはgenerator×生成regimeで層化したfamily bootstrap 10000回の95%区間。既存解析と同じfamily drawを両条件・全手法で共有し、nodeを独立標本として扱わない。これは利用者の提案に基づく事後の指標更新であり、登録済みRF主評価の条件・検定・推定モデルは変更していない。

## 共通家族での平均DCSと全120家族でのD精度

### challenging

| Method | DCS % [95% CI] | D nodes | D-positive families / 120 | D precision % | D recall % |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 78.37 [74.12, 82.46] | 320 | 81/120 | 49.06 | 58.36 |
| GeneRax_DTL | 89.47 [86.44, 92.41] | 226 | 64/120 | 71.24 | 59.85 |
| aioi_DL | 79.01 [74.89, 82.94] | 319 | 81/120 | 51.72 | 61.34 |
| aioi_DLX | 83.56 [80.26, 86.69] | 290 | 75/120 | 55.52 | 59.85 |
| aioi_DTL | 86.24 [82.82, 89.48] | 254 | 71/120 | 68.50 | 64.68 |
| aioi_DTLX | 86.48 [83.11, 89.63] | 257 | 71/120 | 67.70 | 64.68 |

### moderate

| Method | DCS % [95% CI] | D nodes | D-positive families / 120 | D precision % | D recall % |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 71.17 [66.65, 75.52] | 363 | 84/120 | 44.90 | 60.59 |
| GeneRax_DTL | 87.00 [83.47, 90.38] | 236 | 67/120 | 73.31 | 64.31 |
| aioi_DL | 70.89 [66.42, 75.18] | 365 | 84/120 | 45.48 | 61.71 |
| aioi_DLX | 81.20 [77.57, 84.66] | 303 | 75/120 | 55.45 | 62.45 |
| aioi_DTL | 85.24 [81.84, 88.56] | 253 | 70/120 | 72.73 | 68.40 |
| aioi_DTLX | 87.38 [84.09, 90.55] | 251 | 70/120 | 76.49 | 71.38 |


D precision / recallはイベント総数から求めるmicro指標。主図の従来recallパネルは元のfamily macro平均を維持しているため、数値が異なる。

## 更新した主図：point plot

![50 sites mean DCS](figures/rf-power-20261027-v1-point-mean-dcs-challenging.png)

![100 sites mean DCS](figures/rf-power-20261027-v1-point-mean-dcs-moderate.png)

## DCSの範囲と集約方法の感度

補助図では以下を区別する。

- **Reported D / matched families**：主図の指標。家族内平均から、共通64/67家族の等重み平均を求める。
- **Final G / species overlap > 0**：最終Gの全内部nodeでDCSを計算し、DCS>0のnodeを種重複候補とする。各家族内平均から共通75家族の平均を求める。この75家族は入力mappingに同一種の複数コピーがある家族で、全手法・両条件で同じ。reconciliationのDラベルではなく、TやXに由来するnodeも含みうる。
- **Node-pooled mean DCS**：全120家族の推定D nodeをまとめた平均。Dが多い家族ほど重くなるので、主図と分ける。
- **D数・precision・recall**：全120家族。D数の破線は観測可能な真D数の家族平均で、少ないほど常によいわけではない。

Final Gの根は各手法の報告reconciliationにそろえた。GeneRaxの480出力中31出力では、geneTree.newickの根とreconciliation XMLの根が異なった。元のXMLのhashを照合し、lossを除いて単子分岐を縮約したGを復元した。全480樹でtaxaとunrooted splitが元のGと完全一致することを確認した。主図の報告D平均や、元のunrooted RF・実行時間は変わらない。

| Method | Final-G mean DCS: 50 sites % | Final-G mean DCS: 100 sites % |
|---|---:|---:|
| GeneRax_DL | 77.91 | 75.05 |
| GeneRax_DTL | 70.46 | 71.36 |
| aioi_DL | 78.22 | 75.25 |
| aioi_DLX | 76.70 | 74.83 |
| aioi_DTL | 73.96 | 73.74 |
| aioi_DTLX | 74.41 | 73.71 |

![DCS support and accuracy 50](figures/rf-power-20261027-v1-mean-dcs-detail-challenging.png)

![DCS support and accuracy 100](figures/rf-power-20261027-v1-mean-dcs-detail-moderate.png)

## Boxplot版

箱は各家族内の平均DCSの分布。個別点・外れ値マーカーは非表示、描画範囲は1.5 IQRのひげを基準に決め、統計には全値を残す。wall timeは線形の0始まり。その他の既存指標・対象家族は維持した。

![Boxplot mean DCS 50](figures/rf-power-20261027-v1-box-mean-dcs-challenging.png)

![Boxplot mean DCS 100](figures/rf-power-20261027-v1-box-mean-dcs-moderate.png)

## 解釈と検証

平均DCSも単独の正確度指標ではない。高DCSの少数Dだけを残しても上がり、真Dでもloss等で種重複が小さいことがある。主図では「高いほど種重複が大きい」と表示し、precision/recallやRFの優劣と区別した。旧selectivityは主比較から外し、[診断記録](rf_power_dcs_diagnostics_20261027.md)として保存する。

今回の点推定では、報告Dの平均は50 sitesでDTL 86.24%・DTLX 86.48%と近く、100 sitesで85.24%・87.38%だった。一方、最終G上の共通種重複ルールでは50 sitesで73.96%・74.41%、100 sitesで73.74%・73.71%と近かった。したがって、潜在HでのDの支持度の変化を、そのまま最終GのDCS改善と解釈できない。これらは記述的比較で、DCS差の有意性を検定した結果ではない。

全1440出力（120家族×2条件×6手法）の報告D計3437 nodeについて、gene child partitionとmappingからDCSを再計算した。最終GとGeneRax XMLは元の出力inventoryと照合し、別のNewick parserでも1440樹すべてを再計算して一致を確認した。入力mappingも凍結済みhashと照合した。全96集計群の95%区間を、同じfamily drawの出現頻度を重みにする別計算で照合し、最大差は2.23×10⁻¹⁶未満だった。推定・ベンチマークの再実行はしていない。

[家族別データ](validation/rf-power-20261027-v1/mean-dcs/family-metrics.csv)、[平均と95%区間](validation/rf-power-20261027-v1/mean-dcs/point-estimates.csv)、[集計JSON](validation/rf-power-20261027-v1/mean-dcs/summary.json)、[検証記録](validation/rf-power-20261027-v1/mean-dcs/validation.json)、[実行スクリプト](../benchmarks/generax/rf_power_mean_dcs.py)。同名のSVGも保存した。

再生成用の[出力抽出スクリプト](../benchmarks/generax/rf_power_dcs_inputs.py)は元出力のあるshirokaneで`--base <run-directory>`を指定する。生成された`final-G-dcs-inputs-rooted-verified.json.gz`をローカルのrun-directory内`shirokane/`へ取得し、`python3 benchmarks/generax/rf_power_mean_dcs.py`で集計・描画する。推定バイナリと凍結済み計測用スクリプトの変更はない。
