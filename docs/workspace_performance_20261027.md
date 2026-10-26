# 数値最適化とscalar DNA pruningの改善（0.1.21）

0.1.20（`c555fc397ffe8c4fc795f820dd08e52e7941e2c5`）を比較元に、
BFGSの残る作業配列とscalar DNAの4状態loopを改善した。
既存のworkspace、compact tip、AA/SIMD、候補選択の改善は両側に共通で、今回の効果に再計上しない。
尤度・モデル・加算順・探索順・停止規則・保存形式は保つ。

[全条件・秒数・CPU/wall/RSS](validation/workspace-delivery-20261027/readout.md)、
[機械可読の証拠](validation/workspace-delivery-20261027/readout.json)、
[再実行方法](../benchmarks/workspace_performance_20261027/README.md)。

## 採用した変更と測定

| 変更 | 独立した2系列の結果 | 判断 |
|---|---|---|
| BFGSのnext/step/次勾配を呼出し内で再利用 | 6条件でCPU7.4〜29.4%減、各系列・各条件7/7組改善 | 採用 |
| scalar DNA4の固定loop | 全枝変更CPU23.4〜24.4%減、1枝変更7.3〜8.1%減、各7/7組改善 | 採用 |
| メモリ確保中断後の所有権・再初期化 | 実失敗注入とstrict sanitizerで復旧・解放を確認 | 安全性修正 |

BFGSは既存のprojected/direction/y/hy再利用に加え、残る3配列のcapacityを保つ。
解析勾配callbackへ渡す配列は毎回clearし、push_backで埋める契約も保つ。
0反復・停留点で不要なheap確保を追加せず、作業領域を呼出し間で共有しない。
DNA4は既存のzero-rate分岐の後に置き、各状態のj=0..3加算、最大値、正規化、log scale順を保つ。
既存のx86固定幅経路を置き換えず、scalar fallbackを改善する。

Apple M2 Max / macOS arm64 / Apple Clang21 / C++20 / Release O3で測定した。
optimizerは二次・解析勾配・曲面の4/12次元、配列はDNA64/128葉・AA32葉、256/512site。
baselineだけでCPU1秒以上へbatch長を較正し、全11条件で除外warmup1回＋7対応組を2系列実行した。
全352processの対応digest・評価数・matrix更新数が一致。BEAGLE DNA/AAとnative AA対照に
一貫した3%超のCPU退行はなかった。wall、CPU、process peak RSSは別々に保存した。
割当probeはoptimizerの計時binaryから分離し、配列の割当probeも計時区間外に置いた。

optimizerは安価な合成目的関数、配列の性能入力は確定tipである。
局所倍率を推論全体へ読み替えず、曖昧tipが多い入力、他CPU、最大規模へ同率改善を保証しない。
共有ホストの負荷とprocess全体のRSSを含む条件も保存している。

## 推論全体の対応比較

メタデータだけで選んだ既存の20遺伝子100site入力を、DL/DTL/DTLXのすべてで比較した。
各warmup1組＋7組、全48commandが成功。最終木bytes、科学的JSON、探索履歴、整数仕事数、
終了状態が一致した（浮動値だけatol1e-8/rtol1e-11）。

| 手法 | wall中央値比 after/before | CPU中央値比 | peak RSS中央値比 |
|---|---:|---:|---:|
| aioi DL | 0.9487 | 0.9531 | 1.0050 |
| aioi DTL | 0.9782 | 0.9655 | 0.9966 |
| aioi DTLX | 0.9875 | 0.9857 | 0.9837 |

wall中央値はこの1入力で5.1/2.2/1.3%短縮した。これは小さい入力の記述的な結果であり、
一般的な推論速度、異なるモデルや最大規模の収束を確証する比較ではない。

## 安全性と公開前の検証

- Release native72/72、reference込み87/87、SIMD-OFF72/72が合格。
  実行ファイルのインストールとversion契約も確認した。
- Linux arm64のASan/UBSan/LeakSanitizer68/68が合格。
  `detect_leaks=1:halt_on_error=1`を保持し、UBSanも最初のエラーで停止する。
- DarwinのASan/UBSan補完7件もすべて合格。実malloc/posix_memalign失敗を消費したこと、
  resource error、再試行、独立尤度への復帰を確認する。
  最初の補完実行では既存target1件のbuild指定が漏れたため、その実行不能を保存し、
  targetをbuildして別途1/1合格を確認した。注入なしの実行を成功と数えない。
- 旧新720個のbit/評価点列、105個のappend-gradient列が一致。
  sequence digestもbit一致し、モデル更新・0枝・root/subset・曖昧/空mask・workspace再作成を検証した。
- 再作成試験は6条件で最初の160個のC++確保ordinalを中断する。
  2058項目の数値/境界照合と、実際に消費された失敗の復旧が合格。
  Linux sanitizerでは468回、macOS Releaseでは459回の中断を復旧した。

初回Linux検査は候補リストの途中構築で2784bytes/96確保のリークを検出した。
[失敗ログ](validation/workspace-delivery-20261027/linux-sanitizer-initial-failure.log)と
[symbol化した位置](validation/workspace-delivery-20261027/leak-symbols.log)を保持した。
生成するBEAGLE overlayでresource/rankingリストをscope所有にし、instance registryへ登録できるまで
CPU instanceも所有する。途中作成destructorのnull owner検査、pointer表のzero初期化、
aligned allocationのエラー返却、aioiのmetadata初期化完了後だけのcertificate公開も含む。
固定依存物の原本・license、元仕様bundleを変更せず、尤度の代替値や例外の握りつぶしは使わない。

## 常設5手法

同じ最終installed binaryを使い、既存112入力/20familyの全入力にGeneRax DL/DTLと
aioi DL/DTL/DTLXを実行した。全560成功、再利用0。全statusと費用は
[5手法比較](five_method_comparison.md)と[全結果](validation/workspace-delivery-20261027/five-comparison.md)にある。

独立監査は560実行key/inventory、RF1120、GeneRax model/rate224、native schema/budget/trace/final DTL336、
独立JC336、fresh固定状態336、元bundle21ファイルに合格。最大尤度差はJC1.19e-11、fresh1.82e-12以下。
worker1・各1反復・command全体60秒上限・native総500000評価・seed0・SPR半径5。
同じwall上限は等しい実消費時間や評価数を意味しない。既知cohortの回帰確認で、
新しい精度cohortや単一反復からの他手法への速度優位は主張しない。
