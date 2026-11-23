# 実データで比較した +R4 の根推定

DNA・タンパク質・コドンの各形式で、既定の根の採点と、非可逆な配列情報も使う根の採点を比較した。左が既定、右が配列とreconciliationを組み合わせた設定。後者はDNAで3-cycle、タンパク質でNQ.PFAM、コドンで同義サイクルを使う。

**推奨は、+R4の3形式とも現行の自動設定を維持すること。** DNAで根の一致に出入りがあっても純増はなく、タンパク質で既知方向の回収が1件減り、コドンでは根一致の増加を確認できなかった。これは最終根の重みの判断で、通常の樹形・枝長探索には引き続き各形式の配列尤度を使う。

## 根の位置と自然転移の向き

| 入力 | 酵母の参照根に一致 ↑ | 割合の対応差［95%区間］ポイント | イネ科の外群根に一致 ↑ | イネ科の正方向回収 ↑ | タンパク質限定パネルの正方向回収 ↑ |
|---|---|---|---|---|---|
| DNA | 7 → 7 / 65 | +0.0 [-7.7, +7.7] | 58 → 57 / 58 | 1 → 1 / 1 | — |
| Protein | 7 → 5 / 78 | -2.6 [-6.4, +0.0] | 7 → 7 / 7 | — | 11 → 10 / 20 |
| Codon | 2 → 2 / 43 | +0.0 [+0.0, +0.0] | 7 → 7 / 7 | — | — |

![実データの根位置と方向付き転移](validation/real-matched-cds-20261121/accuracy.png)

酵母は全ゲノム重複後の11種で、独立に取得したシンテニーによる2群が推定根の両側に完全に分かれるかを評価した。POInTの割当ては種樹と重複・喪失モデルにも依存する。イネ科の垂直継承対照はイネ（Osat）外群との一致。いずれも根の代理指標である。比較対象は最終根サポートが最大の辺。+R4の通常探索で返す主樹・主尤度・候補根ごとのreconciliation尤度は、両方が完了した全ペアで一致した。[POInTの参照作成法](https://wgd.statgen.ncsu.edu/help.html)

| 酵母 | 参照辺を含む推定樹 / 完了数 | 参照辺が存在する場合の一致 ↑ | 最上位の辺が変わった家族 | 一致への変更 / 不一致への変更 |
|---|---|---|---|---|
| DNA | 21 / 65 | 7 → 7 / 21 | 26 | 3 / 3 |
| Protein | 28 / 78 | 7 → 5 / 28 | 4 | 0 / 2 |
| Codon | 13 / 43 | 2 → 2 / 13 | 2 | 0 / 0 |

| 入力 | イネ科対照の転移陽性 ↓ | タンパク質限定対照の転移陽性 ↓ | 同じ家族での酵母根一致 ↑ | 同じ家族でのイネ科正方向回収 ↑ | 同じ家族でのイネ科対照陽性 ↓ |
|---|---|---|---|---|---|
| DNA | 0 → 0 / 58 | — | 3 → 3 / 39 | — | 0 → 0 / 7 |
| Protein | 0 → 0 / 7 | 23 → 23 / 131 | 2 → 1 / 39 | — | 0 → 0 / 7 |
| Codon | 0 → 0 / 7 | — | 2 → 2 / 39 | — | 0 → 0 / 7 |

非可逆情報の追加で失われた既知の正方向は、植物からコナジラミへのBta08293だった。ネナシカズラのCYP81Qは両方で回収した。最後の3列は当該集団で3形式・両条件すべてが完了した家族のみ。実データの転移正例は既知の供与系統、受容系統、受容コピーに一致する支持付きT2を1件以上報告した家族を数える。対照陽性率は垂直継承対照でT2を1件以上予測した家族の割合。全イベントの真値が必要なmicro-F1はシミュレーションの指標とした。

### 自然転移の正例別の結果

| 家族 | 入力 | 既定 | 非可逆情報を追加 |
|---|---|---|---|
| dodder-CYP81Q | Protein | correct_direction | correct_direction |
| dodder-carrot | Protein | no_transfer | no_transfer |
| grass-A | DNA | partial | partial |
| grass-A | Protein | partial | partial |
| grass-A | Codon | partial | partial |
| grass-B | DNA | partial | partial |
| grass-B | Protein | partial | partial |
| grass-B | Codon | partial | partial |
| grass-C | DNA | correct_direction | correct_direction |
| oro-2270 | Protein | correct_direction | correct_direction |
| oro-4067 | Protein | correct_direction | correct_direction |
| oro-806 | Protein | correct_direction | correct_direction |
| whitefly-Bta01560 | Protein | correct_direction | correct_direction |
| whitefly-Bta02746 | Protein | no_transfer | no_transfer |
| whitefly-Bta06115 | Protein | correct_direction | correct_direction |
| whitefly-Bta06453 | Protein | other_transfer | other_transfer |
| whitefly-Bta07117 | Protein | correct_direction | correct_direction |
| whitefly-Bta07668 | Protein | other_transfer | other_transfer |
| whitefly-Bta07786 | Protein | reverse_direction | reverse_direction |
| whitefly-Bta08104 | Protein | correct_direction | correct_direction |
| whitefly-Bta08293 | Protein | correct_direction | other_transfer |
| whitefly-Bta08851 | Protein | no_transfer | no_transfer |
| whitefly-Bta11221 | Protein | reverse_direction | reverse_direction |
| whitefly-Bta11842 | Protein | correct_direction | correct_direction |
| whitefly-Bta13961 | Protein | other_transfer | other_transfer |
| whitefly-Bta14372 | Protein | no_transfer | no_transfer |
| whitefly-Bta15659 | Protein | correct_direction | correct_direction |

タンパク質限定パネルには植物からコナジラミへの15家族、ハマウツボ科への3家族、ネナシカズラ属への2家族を含む。方向ラベルの解像度は原著の系統単位に従った。同じ受容系統に属する15家族を15回の独立な系統間再現とは解釈しない。[正例根拠と垂直継承対照](distant_hgt_20261119.md)

## 計算量と完了率

酵母の3形式共通の完了家族は39。下表はこの同じ家族における中央値。全工程はNNI・枝長探索、固定樹形でのML推定、根採点とイベント判定を含む。各段階のwallとCPUを足し、最大RSSを取った。データ準備と初期樹生成は計時外。各プロセス1スレッド、最大8家族並列の共有ホストで測定した。

| 入力 | 全工程 wall 秒 ↓ | 最終判定 wall 秒 ↓ | 全工程 CPU 秒 ↓ | 全工程 peak RSS MiB ↓ |
|---|---|---|---|---|
| DNA | 1.690 → 1.707 | 0.020 → 0.046 | 1.630 → 1.650 | 20.109 → 20.109 |
| Protein | 4.719 → 4.724 | 0.027 → 0.029 | 4.620 → 4.620 | 27.875 → 27.875 |
| Codon | 134.168 → 134.353 | 0.131 → 0.325 | 132.650 → 132.850 | 91.453 → 91.453 |

![同じ完了家族での全工程の実時間](validation/real-matched-cds-20261121/wall.png)

箱は四分位範囲、ひげは1.5 IQR以内の観測範囲。各パネルは0から始まる線形軸で、目盛りは配列型ごとに異なる。個別点と外れ値記号は表示しない。要約には全対象観測を使用した。

| 集団 / 配列 | 計画 | 共通準備完了 | partial | 失敗 | timeout | 未記録 | 既定と非可逆条件の両方が完了 |
|---|---:|---:|---:|---:|---:|---:|---:|
| grass_control/aa | 7 | 7 | 0 | 0 | 0 | 0 | 7 |
| grass_control/codon | 7 | 7 | 0 | 0 | 0 | 0 | 7 |
| grass_control/dna | 58 | 58 | 0 | 0 | 0 | 0 | 58 |
| grass_positive/aa | 2 | 0 | 2 | 0 | 0 | 0 | 0 |
| grass_positive/codon | 2 | 0 | 2 | 0 | 0 | 0 | 0 |
| grass_positive/dna | 3 | 1 | 2 | 0 | 0 | 0 | 1 |
| protein_control/aa | 132 | 131 | 1 | 0 | 0 | 0 | 131 |
| protein_positive/aa | 20 | 20 | 0 | 0 | 0 | 0 | 20 |
| yeast/aa | 100 | 78 | 22 | 0 | 0 | 0 | 78 |
| yeast/codon | 100 | 43 | 37 | 0 | 20 | 0 | 43 |
| yeast/dna | 100 | 65 | 35 | 0 | 0 | 0 | 65 |

DNAの酵母で完了 / 未完了のアラインメント長中央値は 486 / 476 コドン。

Proteinの酵母で完了 / 未完了のアラインメント長中央値は 488.5 / 474 コドン。

Codonの酵母で完了 / 未完了のアラインメント長中央値は 392 / 547 コドン。

準備が未完了の家族は両方の採点が未実行。失敗や部分完了を陰性として計上しなかった。全条件の状態と実測時間を家族別に保存した。

## 一定サイト率のDNAで既に使われている既定処理

JCの直接ML探索で、通常探索のみと、現行の通常探索後の非可逆NNIを同じ入力から比較した。この表の根はCLIが実際に返した主樹の根。+R4で比較した最終根の順位とは区別した。

| 集団 | 計画 / 両方完了 | 主樹の根一致 ↑ または正方向回収 ↑ | 対照の転移陽性 ↓ | 全工程wall 秒 ↓ |
|---|---|---|---|---|
| yeast | 100 / 74 | 2 → 2 | — | 2.34 → 2.75 |
| grass_positive | 3 / 1 | 1 → 1 | — | 0.77 → 0.89 |
| grass_control | 58 / 58 | 43 → 43 | 0 → 0 | 0.09 → 0.09 |

## 公開CLIでの +R4 通常探索

一定率DNAについては、以前の真値付き432家族の通常探索で、終端NNIにより主樹の根正解が312から328に増え、方向付きT2のF1は0.3731で同じだった。今回の実データで主樹の参照根一致に差は出なかった。[一定率DNAのシミュレーション比較](terminal_nni_default_20261120.md)

## 公開CLIでの +R4 通常探索

分割手順に加え、事前選定した実CDS 8家族×3形式を、交互MLによる通常のinferで両条件とも最初から実行した。両方が完了した家族・配列型の組合せでは、主樹と各主尤度が一致し、イベントは根を混合するCLI経路を通った。

| 入力 | 完了ペア / 8 | 根の順位1位が変化 | T2呼び出し集合が変化 |
|---|---|---|---|
| DNA | 5 / 8 | 1 | 0 |
| Protein | 4 / 8 | 0 | 0 |
| Codon | 2 / 8 | 0 | 0 |

直接inferではDNAのgrass-Aで既知方向を両条件とも回収した。grass-BはDNAで両条件ともpartial。コドンでは2正例とも両条件でtimeoutとなった。

## イネ科の既知転移を供給樹で評価した感度分析

同じCDSで3形式すべてを試せるgrass-A・Bの通常NNIは、主比較で回数上限に達した。探索で未完了になったケースの仕組みを調べるため、既存の配列由来の同一遺伝子樹を供給し、パラメータを形式ごとにML推定して再評価した。これは探索後に追加した固定樹診断で、通常探索とは別に示す。

| 入力 | grass-A・Bの正方向回収 ↑ | 垂直継承対照の転移陽性 ↓ |
|---|---|---|
| DNA | 2 → 2 / 2 | 0 → 0 / 7 |
| Protein | 2 → 2 / 2 | 0 → 0 / 7 |
| Codon | 2 → 2 / 2 | 0 → 0 / 7 |

## 入力と再現条件

313家族のうち、酵母100、イネ科9の計109家族ではDNA・コドンのFASTAがバイト単位で一致し、標準遺伝暗号で翻訳したFASTAの全1,627配列がタンパク質入力と一致した。ギャップと曖昧な列を含む800,513コドン位置を独立に照合した。3形式共通の翻訳配列NJから各形式で通常NNI・枝長探索を実行し、その樹形でサイト速度・重みとDTLXパラメータを推定した。イネ科ではフレーム検査を通らなかった52家族をDNAだけで評価し、もともとタンパク質しかない152家族はそのまま評価した。酵母のタンパク質アラインメントは再作成した。以前のアラインメントと一致するのは99/100で、pillar154でも今回は同じ再作成CDSを3形式に使用した。

DNA JC+R4、タンパク質 LG+R4、コドン GY94+F3X4+R4。予算は探索50万評価、各プロセスの上限180秒。支持付きT2を出力するため全条件で event-support dtx を明示し、256標本・seed 0・閾値0.35を使用した。根は最上位重みの対数差1e-8までを同点とし、同点ではCLI順を用いた。対応差の区間は家族の対応を保持した4,000回の再抽出。種樹、共有する全ゲノム重複、複数家族に共通する系統や参照誤差の不確かさは区間に含まれない。今回の実データは過去の評価にも使用した。

[事前設計と再現コマンド](../benchmarks/real_matched_cds_20261121/README.md) · 全家族・両条件の結果 (`results.jsonl.gz`) · [集計・全ステータス](validation/real-matched-cds-20261121/summary.json) · [一定率DNA](validation/real-matched-cds-20261121/constant-summary.json) · [直接ML探索](validation/real-matched-cds-20261121/cli-summary.json) · [真値付き同一CDSの結果](matched_cds_20261121.md)

完了した最終採点820件は再実行でも全T2呼び出しが一致し、実際の根サンプリング条件と重みも照合した。[イベント再現検査](validation/real-matched-cds-20261121/event-check.json)

入力と実行記録の保存先は[原稿ベンチマークの目録](manuscript_benchmark_archives_20261123.md)を参照。
