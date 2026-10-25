# 樹形探索の性能改善12案（2026-10-25）

12案をそれぞれ別のサブエージェントに検討させ、7案を単独試作し、組合せを再比較した。最終的に **01・02・06・08・09の5案**を採用した。候補順・樹形・枝長・尤度・評価回数を維持し、1000葉平衡木の有限半径SPR候補生成を最大52.49%短縮した。今回の小規模な実CLI比較では推論全体の速度改善は確認できなかった。

初期試作の比較元は `2814e623f442e142275b6ba9ccd88cc2b7c87614`。別チャットがsequence candidate frontierを公開したため、最終比較元を `3d825c9b5753b2a47c93d69879f5966c7b5d1ee8`（0.1.7-dev）へ更新した。新実装は0.1.8-dev。frontier改善は比較元から継承し、今回の成果に数えない。既存の未コミット変更を除いたclean exportを構築・測定した。

| 案 | 内容 | 最終判断 |
|---|---|---|
| [01](idea01.md) | 半径0のSPRで不要な距離BFSを省く | **採用**。1000葉の先頭候補で平衡木31%、梯子木22%短縮 |
| [02](idea02.md) | BFSのFIFOを再利用し、隣接を直接走査、直前の到達点だけreset | **採用**。単独効果は小さいが局所列挙の作業領域を再利用 |
| [03](idea03.md) | NNIのeligible nodeを事前選択 | 見送り。単独確認で平衡木はほぼ同等、梯子木は約3.4%遅い |
| [04](idea04.md) | pruned部分木DFSをpostorder区間へ | 見送り。前処理と保持領域に見合う一貫した効果を確認できず |
| [05](idea05.md) | frontierの重複prepareを除去 | 見送り。想定した重複処理が現行経路に存在しない |
| [06](idea06.md) | SPRのNode保存を最大6個のundo IDへ | **採用**。immutable sourceから同じ親・枝長・childrenを復元 |
| [07](idea07.md) | rescue/refinementを上位k部分選択へ | 保留。stable sortのtie順とNaNを含む専用検証・計測が不足 |
| [08](idea08.md) | root候補の旧childrenを固定配列へ | **採用**。1000葉全root候補で5.16%/6.61%短縮 |
| [09](idea09.md) | 有限半径SPRの到達targetだけを元のpostorder順で列挙 | **採用**。局所targetの位置をsortし候補順を保つ |
| [10](idea10.md) | 配列尤度にtopology frontierを渡す | 初期検討では保留。その後別チャットが検証・公開済みで最終比較元に継承 |
| [11](idea11.md) | root eta反復の共通inside演算を再利用 | 主要部分は実装済み。追加memoは失効・順序の検証不足で保留 |
| [12](idea12.md) | 候補採点をCPU workerで並列化 | 保留。cache所有、view寿命、決定的予算・期限・順序・RSSの設計が必要 |

[単独案の確認値](evidence/isolated-summary.json)、[SPR 5案版](evidence/five-spr-summary.json)、[最小3案版](evidence/minimal-summary.json)を保存した。04を外し、06を残した最終SPR 4案版に08を組み合わせて再測定した。初期統合版は担当2名が追加レビューし、BFSのenqueue成功前に距離を更新する割当例外時の不整合を修正した。[最小版の追加レビュー](minimal_review.md)も実施した。

## 最終性能測定

Apple M2 Max / macOS 27.0.1 arm64 / Apple clang 21 / CMake 3.31.8、C++20 Release `-O3 -DNDEBUG`。両版の全27 public headerと、sourceパス以外のnative coreコンパイル設定は一致した。測定はCPU 1 worker、warmup 1組と7組のAB/BA交互反復。入力構築は内部timer外、iterator構築・列挙・宣言したchecksumはtimer内。

初回704実行は全成功・checksum一致だったが、短い測定と別buildとの重複を観測したため採用根拠から除外した。確認測定は既存の共有execution lockとround2 lockを保持し、他のaioi build・試験・監査と直列化した。他のhost処理まで完全には管理できない。初回の比較元時間だけから250ms以上を目標に反復数を固定したが、全batchが250msを超える保証ではない。

下表は7組の **after/before比の中央値**。短縮率は `1 − 比`。勝数はafterが速い組数。RSS比はprocess peak RSS中央値の比であり、内部timer中だけのメモリではない。全320実行（warmup込み）が成功し、候補数・checksumは全て一致した。

| move | 葉数 | 形 | 半径 | 範囲 | 時間比 ↓ | 短縮率 | 勝数 | RSS比 |
|---|---:|---|---:|---|---:|---:|---:|---:|
| spr | 64 | balanced | 0 | 全候補 | 0.9329 | +6.71% | 7/7 | 1.018 |
| spr | 64 | balanced | 2 | 全候補 | 0.8378 | +16.22% | 7/7 | 0.975 |
| spr | 64 | balanced | 5 | 全候補 | 0.9064 | +9.36% | 7/7 | 0.984 |
| spr | 64 | ladder | 0 | 全候補 | 0.9676 | +3.24% | 6/7 | 1.026 |
| spr | 64 | ladder | 2 | 全候補 | 0.9255 | +7.45% | 7/7 | 0.985 |
| spr | 64 | ladder | 5 | 全候補 | 0.9499 | +5.01% | 7/7 | 0.987 |
| spr | 1000 | balanced | 2 | 先頭4096 | 0.4751 | +52.49% | 7/7 | 1.050 |
| spr | 1000 | balanced | 5 | 先頭4096 | 0.7779 | +22.21% | 7/7 | 0.991 |
| spr | 1000 | ladder | 2 | 先頭4096 | 0.9591 | +4.09% | 5/7 | 0.999 |
| spr | 1000 | ladder | 5 | 先頭4096 | 0.9832 | +1.68% | 5/7 | 1.000 |
| spr | 1000 | balanced | 0 | 先頭1 | 0.6900 | +31.00% | 7/7 | 0.964 |
| spr | 1000 | balanced | 2 | 先頭1 | 1.0013 | -0.13% | 3/7 | 0.982 |
| spr | 1000 | balanced | 5 | 先頭1 | 1.0093 | -0.93% | 3/7 | 0.996 |
| spr | 1000 | ladder | 0 | 先頭1 | 0.7799 | +22.01% | 7/7 | 0.946 |
| spr | 1000 | ladder | 2 | 先頭1 | 1.0037 | -0.37% | 2/7 | 0.983 |
| spr | 1000 | ladder | 5 | 先頭1 | 1.0105 | -1.05% | 2/7 | 0.979 |
| root | 1000 | balanced | — | 先頭32 | 0.9641 | +3.59% | 6/7 | 0.989 |
| root | 1000 | ladder | — | 先頭32 | 1.0026 | -0.26% | 2/7 | 1.010 |
| root | 1000 | balanced | — | 全候補 | 0.9484 | +5.16% | 7/7 | 0.989 |
| root | 1000 | ladder | — | 全候補 | 0.9339 | +6.61% | 7/7 | 0.990 |

[全反復・status](evidence/final-kernel-attempts.json)、[集計](evidence/final-kernel-summary.json)、[固定workload・hash](evidence/final-kernel-protocol.json)。64葉全候補では全節点checksum、1000葉ではmoveと関係節点の局所checksumを使う。大規模の局所checksumを全木同値性の証明とはせず、独立したSPR互換性試験で補った。

有限半径の先頭1候補は0.1〜1.1%遅いケースがあり、梯子木のroot先頭32候補もほぼ同等。有限半径ではO(N)のpostorder順位・再利用領域を追加するため、一般的なRSS削減は主張しない。1000葉prefixは完全な1000葉推論の測定ではない。

## 実CLIと五手法

入力のgene数とIDだけで事前選択した既存100サイト入力 `inside:dtlx-03-eta0-n100`（20 genes）へDL/DTL/DTLXの全3モデルを適用した。各7組＋warmup1組、48実行全成功。樹形byte列、科学JSON、trace・評価回数は全て一致した。比較から除いたのはsoftware version、git/argument/path情報、runtime seconds/RSS、profile secondsだけで、backend・pattern・threadや出力内容は照合した。

after/before時間比中央値はDL **1.0061**、DTL **1.0132**、DTLX **1.0050**。この小規模入力では全体の高速化を示せず、約0.5〜1.3%長い記述的結果だった。[全反復](evidence/final-cli-attempts.json)・[比較結果](evidence/final-cli-summary.json)・[事前条件](evidence/final-cli-protocol.json)。

標準の `benchmarks/generax/fair_compare.py --aioi <実際の新installed binary>` で全5手法・112入力・20既存familyを再実行した。新しいaccuracy cohortではない。**560/560 success、partial/failed/timeout/missing/unavailable/late-output各0、過去結果再利用0**。全手法が揃った共通組112、各入力1反復。60秒whole-command上限、aioi総評価上限500000、SPR半径5、100 rounds/K24、CPU1、seed0。共通wall上限は同じ消費時間・CPU時間・評価回数を意味しない。

[五手法の全readout](evidence/five-comparison.md)と[集計](evidence/five-summary.json)を保存した。平均はfamily内平均後にfamilyを等重み付けする。生joint尤度でツール間の順位を付けない。モデル・停止規則・origin/ascertainmentなどの違いが残る。

独立監査は560 execution keyと出力inventory、1120 rooted/unrooted RF、224 GeneRax model/rate契約、336 native schema/予算/trace/最終DTL、336独立JC尤度、336 fresh fixed-state replayを検証し全通過。最大絶対差は独立JC `1.1824e-11`、fresh replay `1.8190e-12`。[監査記録](evidence/five-audit.json)。

## 検証・範囲

- CMake/CTest Release **69/69**（native 56＋独立reference 13）。[log](evidence/selected-final-tests.log)
- Debug `-g -O1`、assert有効のASAN/UBSAN **56/56**。[log](evidence/selected-safety-tests.log)
- installed版の空PATHでversion/validate/evaluate/infer、installed version/metadata/history/trace契約が成功。
- Apple `leaks --atExit` のSPR互換性試験で0 leaks。元仕様bundleの21ファイルがSHA-256一致。
- 実行コマンドと終了値は[validation](evidence/final-validation-commands.json)・[計測と監査](evidence/final-series-commands.json)・[postcheck](evidence/final-postchecks.json)、測定対象sourceの全hashは[manifest](evidence/selected-final-source-manifest.json)。

初期5-SPR版もnative55/reference13/sanitizer55と7独立試作の互換性試験を通過したが、上記は最新mainを比較元にした最終採用版の結果。macOS ASANは `detect_leaks=1` 非対応のため、初回失敗logを残し、ASAN/UBSANとApple leaksを別実行した。Linuxでのローカル検証は未実施で、既存CIに委ねる。変更は候補生成の内部処理に限定し、公開API・saved format・モデル・停止規則は維持する。M4/M6等の実装全体の完了や全探索の最適性を新たに主張しない。

## 再実行・保存先

[benchmark手順](../../benchmarks/tree_search_kernels_20261025/README.md)と[採用patch](../../benchmarks/tree_search_kernels_20261025/adopted.patch)。新しい出力先を使い、歴史的run/cacheを上書きしない。生出力、正確なcollector snapshot、command、実行key、inventory、試作・探索的結果は `benchmarks/results/tree-search-kernels-20261025/` に保存し、レビューに必要な集計・最終反復・hashを本ディレクトリへ複写した。[由来と限界](evidence/provenance.json)。
