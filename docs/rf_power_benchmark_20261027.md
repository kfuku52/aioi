# 120独立家族の6手法比較（2026-10-27）

aioi 0.1.24-dev（`354f58aae045f08a61220539c7e462933005a6c9`）とGeneRax 2.1.3を、**独立120家族×2情報量条件**で比較した。各条件は同じ120家族に由来し、独立標本を240と数えない。DTLXは標準ML、X罰則0、event companion OFFの1設定だけである。

[事前設計](rf_power_benchmark_design_20261027.md)と[登録JSON](../benchmarks/generax/rf_power_design_20261027.json)に、生成条件、難度選択、主要対比、分母を記録した。新入力のため全6手法をLinuxで新規実行し、GeneRaxの過去の時間は再利用していない。

主評価の50 sites条件では、DTLX−DTLの平均normalized RF差が-0.0130（98.75%区間-0.0224〜-0.0044）、DLX−DLが-0.0267（-0.0405〜-0.0145）だった。aioi DTL対GeneRax DTLの差は0.0003（-0.0133〜0.0136）。 この条件ではDTLX対DTL、DLX対DLのRF低下を補正済み区間で確認できた。 aioi DTLとGeneRax DTLの差は確定できなかった。

同条件の転移T2 micro F1はDTLX 0.2561、DTL 0.2340、GeneRax DTL 0.2165。DTLXのD recallは0.6468、X recallは0.2238（DLXは0.2867）。推定D nodeの平均DCS（全6手法共通Dあり64家族）はDTLX 86.48%、DTL 86.24%。wall中央値はDTLX 3.4025 s、DTL 0.6732 s、GeneRax DTL 0.2982 sだった。イベント指標と時間は記述的比較である。

## RF distance

![RF distributions](figures/rf-power-20261027-v1-rf.png)

| 条件 | 全6手法共通の反復0成功家族 / 予定 | n≥100 |
|---|---:|---|
| challenging | 120/120 | 達成 |
| moderate | 120/120 | 達成 |

主指標はunrooted normalized RF。下の平均値は共通成功家族に条件づけた正確度であり、成功率は別に示す。反復0を事前に固定し、良かった反復を選んでいない。

| 条件 | 手法 | nRF平均 ↓ | nRF中央値 ↓ | RF=0の割合 ↑ | wall中央値 s ↓ | 平均DCS（共通Dあり家族）% |
|---|---|---:|---:|---:|---:|---:|
| challenging | GeneRax_DL | 0.1453 | 0.1176 | 0.3083 | 0.2893 | 78.3667 |
| challenging | GeneRax_DTL | 0.1076 | 0.0769 | 0.3417 | 0.2982 | 89.4675 |
| challenging | aioi_DL | 0.1380 | 0.1056 | 0.3250 | 0.3617 | 79.0062 |
| challenging | aioi_DLX | 0.1113 | 0.0769 | 0.3833 | 1.2602 | 83.5641 |
| challenging | aioi_DTL | 0.1079 | 0.0769 | 0.3500 | 0.6732 | 86.2363 |
| challenging | aioi_DTLX | 0.0949 | 0.0742 | 0.4083 | 3.4025 | 86.4757 |
| moderate | GeneRax_DL | 0.0993 | 0.0769 | 0.3750 | 0.3265 | 71.1688 |
| moderate | GeneRax_DTL | 0.0733 | 0.0541 | 0.4583 | 0.3263 | 86.9955 |
| moderate | aioi_DL | 0.0955 | 0.0690 | 0.3917 | 0.4135 | 70.8936 |
| moderate | aioi_DLX | 0.0719 | 0.0500 | 0.4833 | 1.0806 | 81.1956 |
| moderate | aioi_DTL | 0.0674 | 0.0526 | 0.4667 | 0.5858 | 85.2360 |
| moderate | aioi_DTLX | 0.0520 | 0.0000 | 0.5500 | 2.8675 | 87.3848 |

平均DCSは各家族内の推定D nodeを平均し、全6手法がDを推定した共通家族を等重みで平均した条件付き指標（50 sites n=64、100 sites n=67）。D=0は未定義で、0点へ置換しない。[平均DCS・D数・精度の詳しい比較](rf_power_mean_dcs_20261027.md)。これは事後の指標更新であり、RF主評価の登録設計と検定は変更していない。

## 事前指定したpaired対比

Δは最初の手法−比較手法。**負なら最初の手法のRFが小さい**。generator×生成regimeで層化したfamily bootstrapを10000回実行し、同じ家族drawを両情報量条件・全手法で共有した。challengingの主要4対比には98.75% Bonferroni区間を使う。moderateは副次的評価である。

| 条件 | 最初−比較 | n | Δ平均 nRF | 95%区間 | 98.75%区間 |
|---|---|---:|---:|---|---|
| challenging | aioi_DTLX − aioi_DTL | 120 | -0.0130 | [-0.0203, -0.0062] | [-0.0224, -0.0044] |
| challenging | aioi_DLX − aioi_DL | 120 | -0.0267 | [-0.0372, -0.0169] | [-0.0405, -0.0145] |
| challenging | aioi_DTL − GeneRax_DTL | 120 | 0.0003 | [-0.0102, 0.0107] | [-0.0133, 0.0136] |
| challenging | aioi_DL − GeneRax_DL | 120 | -0.0073 | [-0.0149, -0.0009] | [-0.0173, 0.0005] |
| moderate | aioi_DTLX − aioi_DTL | 120 | -0.0154 | [-0.0231, -0.0078] | [-0.0254, -0.0058] |
| moderate | aioi_DLX − aioi_DL | 120 | -0.0236 | [-0.0319, -0.0157] | [-0.0345, -0.0138] |
| moderate | aioi_DTL − GeneRax_DTL | 120 | -0.0059 | [-0.0135, 0.0012] | [-0.0156, 0.0030] |
| moderate | aioi_DL − GeneRax_DL | 120 | -0.0038 | [-0.0085, 0.0007] | [-0.0099, 0.0020] |

## イベントと時間

[Point plot＋95%区間版](rf_power_pointplots_20261027.md)も保存した。

![Challenging profile](figures/rf-power-20261027-v1-box-mean-dcs-challenging.png)

![Moderate profile](figures/rf-power-20261027-v1-box-mean-dcs-moderate.png)

boxは家族ごとの中央値・四分位点、ひげは1.5 IQR。個別点と外れ値を描かず、描画範囲も見えるひげから決めた。外れ値は統計・CSVから除去していない。wall timeは0始まりの線形軸で、各家族・手法の3反復の中央値。失敗attemptの時間も残した。

主図は相対的なremoval selectivityを平均DCSに置換した。DCSは両childの観測種集合のJaccard係数で、推定Dが載るH（Xモデル）またはGで測る。高いほど種集合の重なりが大きいが、Dの正確さ自体ではない。D数・precision・recallも別に示す。最終Gへ同一の種重複ルールを適用した値と、DCSの集約方法の感度も[平均DCSの比較](rf_power_mean_dcs_20261027.md)に保存した。旧selectivityは[歴史的な補助診断](rf_power_dcs_diagnostics_20261027.md)として残す。

| 条件 | 真Dあり | 真Tあり | 真T2あり | 真Lobsあり | 真Xあり | DTLにDあり / DCSに変動あり |
|---|---:|---:|---:|---:|---:|---:|
| challenging | 72 | 34 | 31 | 74 | 58 | 71 / 40 |
| moderate | 72 | 34 | 31 | 74 | 58 | 70 / 40 |

F1/recallのboxは全6手法共通の真イベントあり家族に限る。precisionは予測がある家族だけで定義され、未定義を0へ置換しない。下表は共通家族のイベント数を合計したmicro指標で、boxの中央値とは異なる。候補universe外の予測もFPに含める。FPRは共通候補site内の二値指標であり、樹空間全体の正確度を表さない。

### challenging

| 手法 | event | TP | FP | FN | precision ↑ | recall ↑ | F1 ↑ | candidate FPR ↓ | count MAE ↓ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | D | 157 | 163 | 112 | 0.4906 | 0.5836 | 0.5331 | 0.0002 | 0.5250 |
| GeneRax_DL | T | 0 | 0 | 101 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.8417 |
| GeneRax_DL | T2 | 0 | 0 | 78 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.6500 |
| GeneRax_DL | Lobs | 156 | 420 | 90 | 0.2708 | 0.6341 | 0.3796 | 0.0027 | 3.1667 |
| GeneRax_DL | X | 0 | 0 | 143 | N/A | 0.0000 | 0.0000 | 0.0000 | 1.1917 |
| GeneRax_DTL | D | 161 | 65 | 108 | 0.7124 | 0.5985 | 0.6505 | 3.44e-05 | 0.4417 |
| GeneRax_DTL | T | 25 | 128 | 76 | 0.1634 | 0.2475 | 0.1969 | 4.95e-06 | 0.5667 |
| GeneRax_DTL | T2 | 25 | 128 | 53 | 0.1634 | 0.3205 | 0.2165 | 1.01e-05 | 0.6917 |
| GeneRax_DTL | Lobs | 114 | 31 | 132 | 0.7862 | 0.4634 | 0.5831 | 0.0002 | 0.9750 |
| GeneRax_DTL | X | 0 | 0 | 143 | N/A | 0.0000 | 0.0000 | 0.0000 | 1.1917 |
| aioi_DL | D | 165 | 154 | 104 | 0.5172 | 0.6134 | 0.5612 | 0.0002 | 0.5000 |
| aioi_DL | T | 0 | 0 | 101 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.8417 |
| aioi_DL | T2 | 0 | 0 | 78 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.6500 |
| aioi_DL | Lobs | 156 | 394 | 90 | 0.2836 | 0.6341 | 0.3920 | 0.0025 | 2.9000 |
| aioi_DL | X | 0 | 0 | 143 | N/A | 0.0000 | 0.0000 | 0.0000 | 1.1917 |
| aioi_DLX | D | 161 | 129 | 108 | 0.5552 | 0.5985 | 0.5760 | 0.0001 | 0.2917 |
| aioi_DLX | T | 0 | 0 | 101 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.8417 |
| aioi_DLX | T2 | 0 | 0 | 78 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.6500 |
| aioi_DLX | Lobs | 150 | 280 | 96 | 0.3488 | 0.6098 | 0.4438 | 0.0016 | 2.0167 |
| aioi_DLX | X | 41 | 60 | 102 | 0.4059 | 0.2867 | 0.3361 | 0.0015 | 1.0333 |
| aioi_DTL | D | 174 | 80 | 95 | 0.6850 | 0.6468 | 0.6654 | 3.44e-05 | 0.2750 |
| aioi_DTL | T | 22 | 88 | 79 | 0.2000 | 0.2178 | 0.2085 | 4.38e-06 | 0.4417 |
| aioi_DTL | T2 | 22 | 88 | 56 | 0.2000 | 0.2821 | 0.2340 | 8.90e-06 | 0.4500 |
| aioi_DTL | Lobs | 129 | 46 | 117 | 0.7371 | 0.5244 | 0.6128 | 0.0003 | 0.8417 |
| aioi_DTL | X | 0 | 0 | 143 | N/A | 0.0000 | 0.0000 | 0.0000 | 1.1917 |
| aioi_DTLX | D | 174 | 83 | 95 | 0.6770 | 0.6468 | 0.6616 | 6.87e-05 | 0.2500 |
| aioi_DTLX | T | 21 | 65 | 80 | 0.2442 | 0.2079 | 0.2246 | 4.00e-06 | 0.2917 |
| aioi_DTLX | T2 | 21 | 65 | 57 | 0.2442 | 0.2692 | 0.2561 | 8.12e-06 | 0.2833 |
| aioi_DTLX | Lobs | 132 | 36 | 114 | 0.7857 | 0.5366 | 0.6377 | 0.0003 | 0.7333 |
| aioi_DTLX | X | 32 | 13 | 111 | 0.7111 | 0.2238 | 0.3404 | 0.0009 | 0.9000 |
### moderate

| 手法 | event | TP | FP | FN | precision ↑ | recall ↑ | F1 ↑ | candidate FPR ↓ | count MAE ↓ |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| GeneRax_DL | D | 163 | 200 | 106 | 0.4490 | 0.6059 | 0.5158 | 0.0004 | 0.8333 |
| GeneRax_DL | T | 0 | 0 | 101 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.8417 |
| GeneRax_DL | T2 | 0 | 0 | 78 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.6500 |
| GeneRax_DL | Lobs | 164 | 585 | 82 | 0.2190 | 0.6667 | 0.3296 | 0.0040 | 4.5417 |
| GeneRax_DL | X | 0 | 0 | 143 | N/A | 0.0000 | 0.0000 | 0.0000 | 1.1917 |
| GeneRax_DTL | D | 173 | 63 | 96 | 0.7331 | 0.6431 | 0.6851 | 3.44e-05 | 0.3917 |
| GeneRax_DTL | T | 28 | 136 | 73 | 0.1707 | 0.2772 | 0.2113 | 6.85e-06 | 0.7250 |
| GeneRax_DTL | T2 | 28 | 136 | 50 | 0.1707 | 0.3590 | 0.2314 | 1.39e-05 | 0.8333 |
| GeneRax_DTL | Lobs | 118 | 50 | 128 | 0.7024 | 0.4797 | 0.5700 | 0.0004 | 0.9667 |
| GeneRax_DTL | X | 0 | 0 | 143 | N/A | 0.0000 | 0.0000 | 0.0000 | 1.1917 |
| aioi_DL | D | 166 | 199 | 103 | 0.4548 | 0.6171 | 0.5237 | 0.0006 | 0.8500 |
| aioi_DL | T | 0 | 0 | 101 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.8417 |
| aioi_DL | T2 | 0 | 0 | 78 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.6500 |
| aioi_DL | Lobs | 164 | 591 | 82 | 0.2172 | 0.6667 | 0.3277 | 0.0041 | 4.5750 |
| aioi_DL | X | 0 | 0 | 143 | N/A | 0.0000 | 0.0000 | 0.0000 | 1.1917 |
| aioi_DLX | D | 168 | 135 | 101 | 0.5545 | 0.6245 | 0.5874 | 0.0001 | 0.3833 |
| aioi_DLX | T | 0 | 0 | 101 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.8417 |
| aioi_DLX | T2 | 0 | 0 | 78 | N/A | 0.0000 | 0.0000 | 0.0000 | 0.6500 |
| aioi_DLX | Lobs | 157 | 342 | 89 | 0.3146 | 0.6382 | 0.4215 | 0.0019 | 2.5417 |
| aioi_DLX | X | 62 | 71 | 81 | 0.4662 | 0.4336 | 0.4493 | 0.0012 | 0.9333 |
| aioi_DTL | D | 184 | 69 | 85 | 0.7273 | 0.6840 | 0.7050 | 3.44e-05 | 0.3000 |
| aioi_DTL | T | 26 | 100 | 75 | 0.2063 | 0.2574 | 0.2291 | 5.90e-06 | 0.5250 |
| aioi_DTL | T2 | 26 | 98 | 52 | 0.2097 | 0.3333 | 0.2574 | 1.12e-05 | 0.5500 |
| aioi_DTL | Lobs | 137 | 70 | 109 | 0.6618 | 0.5569 | 0.6049 | 0.0005 | 0.8750 |
| aioi_DTL | X | 0 | 0 | 143 | N/A | 0.0000 | 0.0000 | 0.0000 | 1.1917 |
| aioi_DTLX | D | 192 | 59 | 77 | 0.7649 | 0.7138 | 0.7385 | 5.15e-05 | 0.2667 |
| aioi_DTLX | T | 27 | 68 | 74 | 0.2842 | 0.2673 | 0.2755 | 5.33e-06 | 0.3000 |
| aioi_DTLX | T2 | 27 | 67 | 51 | 0.2872 | 0.3462 | 0.3140 | 1.04e-05 | 0.3000 |
| aioi_DTLX | Lobs | 135 | 39 | 111 | 0.7759 | 0.5488 | 0.6429 | 0.0003 | 0.7333 |
| aioi_DTLX | X | 54 | 14 | 89 | 0.7941 | 0.3776 | 0.5118 | 0.0012 | 0.7750 |

![Observable event count errors](figures/rf-power-20261027-v1-counts.png)

[challengingのイベント分布](figures/rf-power-20261027-v1-challenging-events.png)、[moderateのイベント分布](figures/rf-power-20261027-v1-moderate-events.png)。

Dはgene分割とspecies branchを照合するstrict duplication。Tはrecipient側だけが観測された転移も含み、T2は両側観測と方向を要求する。Lobsは観測可能なloss frontier、Xは観測可能なX1 block。完全に絶滅した潜在イベントを代表reconciliationのobservable countsと直接比較しない。構造的にXを持たないモデルのX予測は0である。

## 実行完了率と検証

計測は予定4320に対し実行4320、warmupは予定1440に対し1440。計測statusは`{'success': 4320}`、warmup statusは`{'success': 1440}`。

| 条件 | 手法 | success | partial | failed | timeout | late | output-error | missing |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| challenging | GeneRax_DL | 360 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenging | GeneRax_DTL | 360 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenging | aioi_DL | 360 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenging | aioi_DLX | 360 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenging | aioi_DTL | 360 | 0 | 0 | 0 | 0 | 0 | 0 |
| challenging | aioi_DTLX | 360 | 0 | 0 | 0 | 0 | 0 | 0 |
| moderate | GeneRax_DL | 360 | 0 | 0 | 0 | 0 | 0 | 0 |
| moderate | GeneRax_DTL | 360 | 0 | 0 | 0 | 0 | 0 | 0 |
| moderate | aioi_DL | 360 | 0 | 0 | 0 | 0 | 0 | 0 |
| moderate | aioi_DLX | 360 | 0 | 0 | 0 | 0 | 0 | 0 |
| moderate | aioi_DTL | 360 | 0 | 0 | 0 | 0 | 0 | 0 |
| moderate | aioi_DTLX | 360 | 0 | 0 | 0 | 0 | 0 | 0 |

実行host: `node-895a5` / AMD EPYC 9654 96-Core Processor。Grid Engineの1 slotとCPU bindingを各家族で検証した。同一ノードで最大24家族を並列実行し、各家族内の全6手法は直列。各processに同じ120秒whole-command ceilingを適用した。これはconsumed CPUや尤度評価数を一致させる条件ではない。

GCC 13.2.0で両ソフトをReleaseビルド。GeneRaxはMPI OFFと既存のassert side-effect修正を使った独立比較用実行物。aioiのnative inference sourceは公開0.1.24と同一。Linuxでnative CTest 71/71、reference-enabled CTest 91/91、install/version検証が通った。[Release receipt](validation/rf-power-20261027-v1/release-receipt.json)。参照検証の初回3件はmacOS用identity collectorのLinux呼出しで失敗し、既存GNU collectorへ接続して全reference testsを再実行した。失敗receiptとログを保存している。

独立検証件数: `{'inventories_and_keys': 5760, 'GeneRax_XML_counts_model_contracts': 1440, 'independent_RF': 2880, 'native_contracts': 2880, 'independent_native_likelihoods': 960}`。独立尤度の最大絶対誤差: `{'sequence': 7.958078640513122e-13, 'reconciliation': 1.7053025658242404e-13}`。入力・native source・binary/library・コマンド・生成設定・出力inventoryをhash照合し、反復間のscientific state一致も確認した。

## 生成機構による感度と限界

![Generator sensitivity](figures/rf-power-20261027-v1-generator.png)

undated forwardとfinite-time AsymmeTreeをそれぞれ60家族、S/DL/DTL/X/DLX/DTLXを各10家族含めた。生成条件はイベントが実現したことを保証しない。admissionは遺伝子数・観測種数・binary条件だけで行い、真イベント数、DCS、RF、手法の勝敗で家族を選んでいない。生成機構別の分母・イベント成績はsummary JSONに保存した。

pilot24家族の共通NJだけでbranch scale0.5、50/100 sitesを選び、その後に独立120家族を生成した。確認結果を見た難度調整、手法選別、追加家族による有意差探索は行っていない。16種・12–24 genesという範囲のsimulationであり、大規模家族や実データ一般の優越性を示すものではない。モデルのorigin、recipient、root探索、停止規則は完全には同一でなく、同じwall ceiling下の各実装を比較している。共有ノード上の他ジョブによる負荷の影響は残る。

## 再現用データ

[Protocol](validation/rf-power-20261027-v1/protocol.json)、[集計](validation/rf-power-20261027-v1/summary.json)、[検証](validation/rf-power-20261027-v1/verification.json)、[family CSV](validation/rf-power-20261027-v1/family-metrics.csv)、[全イベントCSV](validation/rf-power-20261027-v1/event-metrics.csv)、[全予定slot CSV](validation/rf-power-20261027-v1/completion.csv)、[図の値](validation/rf-power-20261027-v1/boxplot-values.csv)、[axis ranges](validation/rf-power-20261027-v1/axis-ranges.json)。

[CPU割当て・最大並列数の監査](validation/rf-power-20261027-v1/cluster-validation.json)、[入力・独立seedの監査](validation/rf-power-20261027-v1/input-design-validation.json)、[旧boxplotの描画修正記録](validation/rf-power-20261027-v1/rendering-amendment.json)も保存した。全家族の実行区間は487.3秒（queue/build/監査時間を含まない）。旧boxplotの注釈・ラベル修正では34001個の観測値、四分位点・ひげ、描画範囲をHPC版と完全一致させている。平均DCSへの指標更新は別記した追加集計であり、元の推定結果と履歴は保存している。

生の実行receipt・出力・buildと初回失敗ログはshirokaneの`~/benchmark_work/aioi-rf-power-20261027-v1/`に保存する。
