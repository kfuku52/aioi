# Intel向けnative AA枝準備の追加高速化

登録2026-10-25、測定・整理2026-10-25〜26。**Intel Xeon 6966P-C・CPU1で、枝準備APIの32条件集計を5.6%、AA条件を10.7%短縮した。完全なAA推論の2条件では1.2〜2.1%短縮した。** メモリはほぼ同程度。科学JSON・最終樹・探索履歴・処理量は一致した。追加改良を0.1.13-devへ収録する。Intelの実測sourceは0.1.12-devであり、公開版との差はバージョン表記のみである。

先行compact/AVX改良はmainへプッシュ済み。[0.1.12-dev `b3469e4`](https://github.com/kfuku52/aioi/commit/b4e883df81f6dd875bb8bab3e530e74de3eb67d2)の[GitHub CI全4ジョブ](https://github.com/kfuku52/aioi/actions/runs/40206185188)が成功した。初回0.1.11のGCC15/FMA環境でのコンパイル失敗と、その修正も[別途記録](beagle_gcc15_repair_20261026.md)した。今回の比較元・候補には同じ0.1.12互換修正を入れ、その効果を追加最適化の短縮率に数えていない。

[機械可読の全記録](validation/intel-native-leaf-20261026.json)、[登録条件・再現driver](../benchmarks/intel_native_leaf_20261025/README.md)、[実測sourceと公開baselineの照合](validation/intel-native-leaf-20261026/source-closure.json)。先行0.1.8-devのcompact測定とはsourceが異なり、短縮率を掛け合わせない。Intel上のGeneRaxとの同条件速度比較は行っておらず、同等速度に達したという結果ではない。

## 変更

`prepare_edge_likelihood`は、確定した葉のinsideが厳密なone-hotである場合にも、20状態の基底との積を毎回計算していた。x86の既存native経路で、20状態AAの該当するpatternを基底の列参照へ置き換えた。left側の加算順を保ち、`+0.0`で旧dot積のsigned zeroを維持する。曖昧・欠損pattern、内部枝、DNAは既存の密な演算を使う。

新しいcache・heap領域・worker・ISA要件を追加しない。公開API、モデル、入力形式、候補順、評価予算、停止規則は維持する。Apple Silicon固有の最適化は追加しておらず、実測時の0.1.12候補同士でarm64のexecutable/libraryがbyte一致することも確認した。

## 測定条件と固定仕事

Intel Xeon 6966P-C、RHEL8.10、GCC13.2.0 Release、CPU1にaffinity固定。node-2f398で計時し、node-d614eでbuild/testを行った。globalな`-march=native`は使わず、両者のFP contractionを同じ設定にした。他利用者のnode/filesystem負荷は制御していない。各条件1 warmup pair＋交互順5 measured pairs、各process120秒上限。

8/32/100/1000 taxa、100/128/128/17 sites、DNA GTR+G4+I／AA LG+G4+I、平衡／ladder、確定／曖昧・欠損混在の32条件。両者とも同じpublic API、cache設定、木と枝変更順、driverで比較した。各枝の準備時間だけをsteady clockで積算し、初期独立pruning・warm準備・profile全体のchecksum・評価と微分の照合はinner計時外。process wall/CPU/RSSにはそれらも含む。1000 taxaでは既存のnative root共有経路を選ぶ。

384/384 process success、64 warmups、320 measured process＝160 pairs、checksum/work差0。partial/failed/timeout/missing/not-run各0。

| 条件群 | 条件数 | inner時間比（改良/比較元、条件中央値の幾何平均） |
|---|---:|---:|
| DNA、確定 | 8 | 0.9976 |
| DNA、混在 | 8 | 0.9977 |
| AA、確定 | 8 | 0.8897 |
| AA、混在 | 8 | 0.8974 |
| 全体 | 32 | **0.9441** |

AAの16条件の集計は0.8935、DNAは0.9976でほぼ横ばい。全process wallの集計は0.9755（2.5%短縮）。最も悪い条件のinner中央値は1.0055（0.55%増）、peak RSS対応比の最大中央値は1.0002。登録したinner集計3%以上改善、条件別5%超の悪化なし、RSS10%超増加なしを通過した。[全反復・条件](validation/intel-native-leaf-20261026/fixed-v3-summary.json)、[全384枠](validation/intel-native-leaf-20261026/fixed-v3-attempts.json)。

## 完全推論

事前登録した既存DNA JCの20genes/100sites `inside:dtlx-03-eta0-n100`をDL/DTL/DTLX、既存AA LG+G4+Iの8/16 taxaをDLで実行。ML、SPR半径5/K24、100 rounds、総評価上限500000（探索499971＋最終予約）、seed0。60/60 success、10 warmupsと50 measured process＝25 pairs。全30組で科学JSON・最終樹・trace・評価回数が一致した。partial/failed/timeout/missing/not-run各0。

| 条件 | baseline wall中央値 s | 改良 wall中央値 s | 対応wall比 | 対応CPU比 | 対応RSS比 |
|---|---:|---:|---:|---:|---:|
| DNA DL | 1.0768 | 1.0763 | 1.0003 | 1.0000 | 1.0000 |
| DNA DTL | 0.5648 | 0.5522 | 0.9776 | 0.9815 | 1.0000 |
| DNA DTLX | 2.9833 | 2.8671 | 0.9619 | 0.9626 | 1.0000 |
| AA8 DL | 13.1394 | 12.8812 | 0.9790 | 0.9793 | 0.9930 |
| AA16 DL | 25.5566 | 25.1891 | 0.9876 | 0.9869 | 1.0001 |

比は各対応組から計算した中央値であり、別々のwall中央値の比ではない。AA8は約2.1%、AA16は約1.2%のwall短縮。DNA DTL/DTLXでも表の短縮を観測したが、固定仕事のDNAはほぼ同等であり、この1入力・5反復から一般のDNA高速化を主張しない。CPU比も併記し、RSSの小差をメモリ改善には数えない。[全反復](validation/intel-native-leaf-20261026/whole-v3-summary.json)、[全60枠・CPU/RSS](validation/intel-native-leaf-20261026/whole-v3-attempts.json)。

## 先行variantも保持

V1は1000葉のtextual ladderが既存M0 parserの深さ上限512に達し、warmupで停止した。予定384枠中52 success、2 failed、330 not-run。全測定反復とwhole60枠は未実行で、速度値へ加えていない。V2/V3ではdeepなsynthetic fixtureだけをpublic Treeで直接構築し、全32条件を維持した。製品parserの上限は変更していない。[失敗と未実行枠](validation/intel-native-leaf-20261026/fixed-v1-attempts.json)。

V2はDNA/AA両方へ適用し、固定384/384・whole60/60が成功して数値も一致した。登録gateは通過したが、DNA確定/混在のinner集計は1.0056/1.0237と悪化した。マスク判定・分岐負担が小さい4状態計算に見合わないため、実装を20状態へ限定したV3を全条件で新規確認して採用した。入力や対象手法を精度・速度結果から削っていない。[V2固定](validation/intel-native-leaf-20261026/fixed-v2-summary.json)、[V2推論全体](validation/intel-native-leaf-20261026/whole-v2-summary.json)。

## 検証・五手法・限界

Intel Release62/62、Mac native63/63と開発用reference13/13、installed version契約を通過。reference登録前後のbinaryも同一。GCC15.2・x86-64-v3のDebug-O1 ASan/UBSan/LSanで関連6/6が通過した。密な独立referenceで782400係数をbit単位比較し、曖昧/欠損、zero/tiny枝、NNI/root、NodeId逆順、モデル更新、workspace解放・rollbackを含む。x86専用変更なので全Mac sanitizerは繰り返さず、実x86候補の関連検査を行った。公開baselineの全CI成功は追加候補のCI成功とは区別する。

実installed候補で全五手法も更新した。standing112入力/20family＝560 success、partial/failed/timeout/missing/other各0、共通success112/112。V3を再buildしてexecutable/librariesのbyte一致を確認し、同じ調査のV2で新規取得した2026-10-26・Mac M2 Max/CPU1の560厳密key/inventoryを再利用した。Intel計時の再利用は0。AA2入力の10枠は新規で9 success・1 AA16 aioi-DTLX 60秒timeout、再利用0、共通success1/2。timeoutを検証済みsuccessへ読み替えていない。

570 key/inventory、1138独立RF、228 GeneRaxモデル契約、341 native schema/budget/trace/最終DTL、336独立JC、5独立AA/Gamma-I、341 fresh最終状態の監査が通過した。[監査](validation/intel-native-leaf-20261026/five-audit.json)、[byte一致](validation/intel-native-leaf-20261026/mac-equivalence.json)、[全五手法readout](five_method_comparison.md#native-aa-leaf-20261026)。共通60秒wall上限は同じ消費CPU・評価回数を意味せず、Macの値をIntelの予測へ使わない。

結果は1種類のIntel・CPU1と既存の小さい推論controlに限る。大規模完全推論、別の本番機種、複数worker、WAGの速度、物理pre-AVX CPU、Linux再配置配布は未検証。WAG等は正しさのみ確認した。元の仕様bundle21 hashesとbaseline snapshotは維持している。

## 0.1.13-devの公開検証

公開版は上記Intel実測sourceからバージョン表記だけを更新した。全product/testファイルの正規化後hash一致を確認した。required delivery entrypointでRelease63/63、reference込み76/76、installed version/history/trace契約、Debug-O1 ASan/UBSan63/63（Mac、leak検査off）を通過した。実x86の関連sanitizer6/6とIntel Release62/62は元の0.1.12実測候補の検証として保持する。

実0.1.13のstanding全五手法560/560を新規実行し、reuse/import0、共通112/112・20family、partial/timeout/failed/missing/other各0。独立監査と336組のバージョン正規化後の科学JSON・樹・trace・処理量一致も通過した。Macの新規計時をIntelの短縮率へ使わず、既存AA計時の9success/1timeoutは元の0.1.12記録として区別する。[公開検証の全コマンド・証拠](validation/intel-native-leaf-push-20261026.json)、[最新版の五手法表](five_method_comparison.md)。
