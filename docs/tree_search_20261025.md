# 樹形探索の調査と候補評価（2026-10-25）

基準は main `2814e623f442e142275b6ba9ccd88cc2b7c87614`。元の作業ツリーの未コミット変更を
取り込まず、独立したworktreeで調べた。外部ソフトウェアのコードは参照のみで、製品へのコピー・
翻訳・リンクは行わない。候補・採否はaioi自身の尤度で評価する。

## 一次資料と候補の絞り込み

| 参考にした方針 | aioiでの評価 | 今回の扱い |
|---|---|---|
| IQ-TREE: 候補木集合、乱択NNI摂動、NNI局所探索 | 局所解からの脱出には有望。探索開始点と予算配分が変わり、尤度改善と真の木への近さは別に検証する必要がある | 今回の採用候補から除外。単一familyの共同尤度に対する独立の確認実験が必要 |
| RAxML-NG: Fast/Slow SPR、選別後の枝長最適化 | aioiにも全候補の共同尤度採点、複数基準の候補和集合、局所枝長調整、停滞時rescueがある。枝長の詰め方を粗くすると候補の順位が変わる | 既存の採点・枝長調整を維持 |
| RAxML-NG: SPR間のCLV更新の再利用 | aioiの候補生成器は編集frontierを持つが、配列尤度の依存関係確認は全nodeを再走査していた | 最優先の実装・測定候補。探索する候補と尤度の計算順序を保てる |
| GeneRax: SPR半径を段階的に拡張 | 遠い候補を初回から生成する費用を減らせる。一方で採択順・率の適合時点・有限予算内の到達点が変わる | 既定変更を保留。半径制限を性能改善と同一視しない |
| RAxML-NG: 尤度低下に基づくSPR打切り・難易度依存停止 | 配列だけの尤度低下でreconciliationの改善を切り捨てる危険がある。Pythiaの配列用難易度も共同目的関数の較正ではない | 今回は導入しない |

IQ-TREEの方針は[原著](https://doi.org/10.1093/molbev/msu300)と
[IQ-TREE 2の実装](https://github.com/iqtree/iqtree2/blob/a00094e03d1ae984e1497e16738f91514df8c366/tree/iqtree.cpp)、
RAxML-NGのFast/Slow SPRと難易度依存探索は
[原著](https://academic.oup.com/mbe/article/40/10/msad227/7296053)と
[Optimizer](https://github.com/amkozlov/raxml-ng/blob/d396351ee1263b704adb135edd6a4a84522dbd5b/src/Optimizer.cpp)、
CLV再利用オプションは
[CommandLineParser](https://github.com/amkozlov/raxml-ng/blob/d396351ee1263b704adb135edd6a4a84522dbd5b/src/CommandLineParser.cpp)、
GeneRaxの半径拡張は
[2.1.3 GeneRaxCore](https://github.com/BenoitMorel/GeneRax/blob/2.1.3/src/GeneRax/GeneRaxCore.cpp)
で確認した。これは各ツールの探索全体の再実装・同等性を主張するものではない。

## 試作した変更

`SequenceLikelihood::evaluate(CandidateTreeView)`を追加し、同じ生成器の同一または連続revisionだけで
編集frontierを利用する。初回、読み飛ばし、他生成器との混在、通常のTree評価、モデル変更、
edge profile作成、workspace解放・例外後は全走査する。失効したviewは明示的に拒否する。

BEAGLE経路では依存key・行列・partialsの確認範囲を縮小するが、スケール係数の加算順序は
従来と同じ全postorderに保つ。大きいfamilyの既存native共用経路ではその走査もfrontierにできる。
rootの不変性だけを仮定した近似、尤度項の省略、候補の打切り、評価数の節約は行わない。
現在の探索本体への接続はNNI/SPR候補採点。root scanは既存の配列尤度不変性を使うため、
今回のroot kernel結果をそのまま探索全体の速度改善とは呼ばない。

## 比較手順

[事前プロトコル](../benchmarks/tree_search_20261025/protocol.json)は測定前に固定した。
固定候補kernel8条件と配列のみの探索2条件で、1 warmupと5回の交互ペア。候補数と全尤度値のbit checksumを比較し、
候補生成を含むscan時間、プロセスwall/CPU、peak RSSを記録する。
10000-tip条件は128候補×3 scanのprefixで、最大規模推定の完遂試験ではない。
大きい木の反復測定はbalanced形であり、深い木や長距離SPRでfrontierが広がる場合の速度を保証しない。

別の長時間inferenceが1 CPUを使用中であり、停止していない。共通の実行ロックで他の性能研究と
直列化するが、マシン全体が無負荷だったとは主張しない。build/test/auditと測定は重ねない。

standing比較は既存112入力・20独立familyを全件使い、GeneRax DL/DTLとaioi DL/DTL/DTLXを
新旧それぞれ実行する。共通wall上限60秒、aioi全体500000評価、CPU1 worker、各1反復。
既存入力は元inventoryのhashと照合して独立ディレクトリへ複製した。真値による候補選別はしない。
共通wall上限は同じ消費時間・尤度評価回数を意味しない。各1反復の全推定時間は記述値とし、
一般的な速度優位を主張しない。全status、partial/failed/timeout/missing、母数を報告する。

再現用driver: [study.py](../benchmarks/tree_search_20261025/study.py)。
元データ・監査用Python環境は開発専用で、native build/runtimeの依存には追加していない。

## 実測結果と採用判断

固定した採用基準を通過した。候補採点と探索本体の10条件・120プロセス（warmupを含む）は全件成功し、
全ペアで評価数・尤度checksum・探索停止状態が一致した。10条件×5ペアのscan時間比の幾何平均は
0.6049（新/旧）。以下は条件ごとの5ペアの比の中央値。
探索本体は配列のみ、根固定・枝長最適化offで、共同ML推定の速度を表す値ではない。

| 種類 / tips / sites | work数 | 旧scan秒 | 新scan秒 | 新/旧の中央値 | 5ペアの範囲 | 新/旧 peak RSS | 探索停止 |
|---|---:|---:|---:|---:|---:|---:|---|
| nni / 32 / 32 | 3000 | 0.009009 | 0.008190 | 0.9140 | 0.7330..1.1086 | 1.0173 | 固定候補走査 |
| spr / 32 / 32 | 5580 | 0.046883 | 0.045104 | 0.9549 | 0.9309..1.1060 | 0.9750 | 固定候補走査 |
| nni / 128 / 32 | 2520 | 0.015804 | 0.011991 | 0.7608 | 0.7422..0.7647 | 0.9951 | 固定候補走査 |
| spr / 128 / 32 | 1536 | 0.019542 | 0.017120 | 0.8882 | 0.8495..0.8915 | 0.9903 | 固定候補走査 |
| nni / 1000 / 32 | 1536 | 0.040461 | 0.014034 | 0.3469 | 0.3336..0.3537 | 0.9938 | 固定候補走査 |
| spr / 1000 / 32 | 1024 | 0.055587 | 0.038105 | 0.6906 | 0.6773..0.7029 | 0.9943 | 固定候補走査 |
| root / 1000 / 32 | 128 | 0.071225 | 0.068281 | 0.9658 | 0.9539..0.9821 | 0.9996 | 固定候補走査 |
| nni / 10000 / 1 | 384 | 0.071745 | 0.009227 | 0.1285 | 0.1279..0.1321 | 0.9971 | 固定候補走査 |
| search / 128 / 32 | 30233 | 0.228372 | 0.176593 | 0.7733 | 0.7525..0.8278 | 0.9950 | max-rounds |
| search / 1000 / 1 | 50000 | 1.257746 | 0.600493 | 0.4802 | 0.4606..0.4892 | 1.0069 | max-evaluations |

work数はscan行では候補数、search行では実際の尤度評価数。RSS比は各プロセスのpeakで、キャッシュ容量の理論値ではない。
32配列の2条件は反復間の変動が大きく、一部ペアでは旧版が速かった。小さい条件の速度優位は確定しない。
10000-tip行はprefix。search行のmax-rounds/max-evaluationsはpartialで、収束として数えない。

### 最終バイナリのstanding 5手法比較

実測バイナリ: `04c86051ee2e1c0de154ed678140a0a3c8ffe85aab2e06973340f015a5394cf8`、version `0.1.7-dev`。
112入力 / 20 family、共通出力組 112、全手法success組 112。
既存入力の回帰比較であり、未使用の精度確認データではない。両版とも新規測定し、旧測定の再利用・importは0。
全推定時間は各1反復の記述値で、kernelから全推定の速度優位へ外挿しない。

| 手法 | success / partial / timeout / failed / missing / other | 共通組 RF↓ | 共通組 平均wall秒 | 共通組 平均peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.129993 | 0.185876 | 11.269531 |
| GeneRax_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.098071 | 0.193222 | 11.317676 |
| aioi_DL | 112 / 0 / 0 / 0 / 0 / 0 | 0.133551 | 0.323723 | 6.727734 |
| aioi_DTL | 112 / 0 / 0 / 0 / 0 / 0 | 0.104577 | 0.327535 | 6.744824 |
| aioi_DTLX | 112 / 0 / 0 / 0 / 0 / 0 | 0.086614 | 0.975489 | 8.345020 |

平均は入力をfamily内で平均し、familyを等重みとする。全試行・非successを含むstatusはevidence JSONに残す。
全試行を含むwall/CPU/peak RSSの測定母数・平均・中央値もevidence JSONのall_attempt_resourcesに別掲する。
同じ60秒上限は同じ消費時間・同じ評価数を意味しない。GeneRaxとaioiの生の尤度をツール間で順位付けしない。

### 正しさ・配布検証

Release native56/56、開発専用reference13/13、Debug ASan/UBSan native56/56が成功。
macOSではLSanを無効にしており、Linux CI/LSanの成功とは呼ばない。
Python参照試験を有効化してもnative binaryのhashは変わらない。
別prefixへのinstall後、PATH=/nonexistent・loader/Python環境変数なしでversion/help/JSON/history/trace契約を通過。
元仕様bundle21ファイルとmanifestを保全した。

新旧監査: `{"exact_gene_tree.nwk": 336, "exact_scores_models_counters_diagnostics": 336, "exact_search.jsonl": 336, "fresh_fixed_state_replay": 336, "independent_SciPy_sequence": 336, "same_status": 560}`。
独立SciPy配列尤度と新規fixed-state replayの最大絶対誤差: `{"fresh_state": 1.8189894035458565e-12, "independent_sequence": 1.1823431123048067e-11}`。
新旧の樹ファイルはbyte一致。探索traceはsoftware_versionだけを正規化し、数値文字列・順序・評価数を比較した。
kernel測定時と最終配布検証時の全product/test sourceを照合し、版表示以外が一致することも確認した。
同じrevision番号で枝長状態の異なる2生成器を交互に評価する追加監査も、ReleaseとASan/UBSanで各32件のビット一致比較に成功した。
全5手法の実行key・全出力inventory・schema・独立RFも検証した。

以上から編集frontierの再利用を採用する。探索戦略の変更によるRF精度向上、共同ML全推定の一般的な速度優位、
1000種10000配列での全ML収束はこの結果から主張しない。

[機械可読evidence](validation/tree-search-20261025.json)。初回の測定ヘルパーは依存inventoryの段階で失敗し、
タイミング行は0件。元のcompile receiptと失敗記録を保持し、ライブラリ隣の実行ファイルへ配置を直して測定した。

続く最初の120行は96 success / 24 failed。1サイト条件2件に全欠損tipが混ざり、両版とも入力検証で拒否した。
全120行・入力生成コード・バイナリを保存し、1サイトのalphabetだけをACGTに制限して全10条件を再実行した。
採用基準、条件数、入力サイズ、実行順、反復数は変えていない。最終表の120行とは別の試行として保持する。

初回driverの監査reportとコマンドreceiptが同名だったため、監査の成功・件数は保存済みのJSON stdoutから収録した。
元receipt/stdoutを保全し、再現用driverのファイル名を分離した。推定・採点・監査判定の結果は変更していない。
