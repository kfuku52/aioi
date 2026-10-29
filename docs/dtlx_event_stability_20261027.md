# 最新6モデル比較：独立120家族（2026-10-27）

**shirokaneのGrid Engineで実行・検証完了。各条件120/120家族が全6手法で成功した。** 計測4320回＋warmup1440回、failed/partial/timeout/missingはすべて0。

aioi 0.1.24-devとGeneRax 2.1.3を同じ入力・1 CPU・120秒上限で比較した。新コホートなのでGeneRaxも新規計測。50/100 sitesは同じ120家族のpaired条件であり、240独立家族ではない。DTLXは標準ML・X罰則0・event companion OFFの1設定。

[全結果・7図・CSV・独立検証](rf_power_benchmark_20261027.md) / [事前設計](rf_power_benchmark_design_20261027.md)。

[Point plot＋95%信頼区間の別版](rf_power_pointplots_20261027.md)も用意した。

主図の相対的なLow-DCS removal selectivityを、[推定D nodeの平均DCS](rf_power_mean_dcs_20261027.md)に置き換えた。全6手法共通Dあり家族を等重みで比較（50/100 sitesでn=64/67）し、D=0は未定義のまま扱う。全120家族のD数・precision・recall、最終G上の共通種重複ルールによる平均も併記した。元の推定とRF主評価は変更していない。

主評価の50 sitesでは、DTLX−DTLの平均normalized RF差は−0.0130（補正済み98.75%区間 −0.0224〜−0.0044）、DLX−DLは−0.0267（−0.0405〜−0.0145）。aioi DTL対GeneRax DTLの差は0.0003（−0.0133〜0.0136）で、差を確定できなかった。

![RF distance](figures/rf-power-20261027-v1-rf.png)

![Main event and runtime metrics](figures/rf-power-20261027-v1-box-mean-dcs-challenging.png)

Boxplotは個別点・外れ値マーカーなし、範囲は1.5 IQRのひげから決定、wall timeは0始まりの線形軸、better方向つき。DCSは「高いほど種集合の重なりが大きい」と表示し、推定の正確度と区別した。旧選択性は診断記録として保存する。

[前回の同一48家族refresh](dtlx_event_stability_20261027_n48.md)と[それ以前の歴史的研究](dtlx_event_stability_20261027_historical.md)も保存している。
