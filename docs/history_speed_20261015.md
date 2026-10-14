# Native代表履歴の高速化（2026-10-15）

`traceback_history`の固定イベント確率・部分木キャッシュを再利用し、同じ履歴を
選択したまま復元を高速化した。固定作業の18条件すべてで時間を20.1〜51.9%短縮。
50種・100遺伝子のDTLXではbalancedが208.202→102.488ms、ladderが201.590→97.014ms。
総和尤度・探索・収束・予算は変更していない。default traceback offの推定全体が
2倍速くなるという結果ではない。

## 変更と不変性

native source commitは `34b80141ae925568dd400f44f4c6b3ea7ba06ec3`。
変更前はcommit `1fe1c82`のRelease core/binaryを保存した。
変更前binary SHA-256は `1697581208d286c883d142e2d0c512ce03214898bb0c3445c1a799072a74caaf`、
変更後は `e35bd568c6dc04fb542fc3e63124d9c4935170d325d29e77ec4ef962a5b75e05`。

50種・100遺伝子DTLXのsamplingでは`log`とそのstubが目立った。固定された
ps/pd/pt/E/rhoの対数を、全イベント候補・隠れ経路の内側で繰り返し計算していた。
対数は同じlibmの値を一度だけ計算し、スコアの加算順を維持して再利用する。
species childの既存ID順と不変なE recipient平均も一度だけ計算する。

部分木のValuesは不変であり、`std::map`は挿入時にも既存要素への参照を維持する。
再帰中はこの参照を使い、cacheへの保存はmoveする。隠れ経路の同期snapshotは
毎回保持し、vectorの領域だけを再利用する。同率時の比較`>`、候補順、origin、
X1チャネル、backpointer、cell accounting・終了コードは変えていない。
独立replayは変更せず、backendの情報を渡していない。

## 固定作業の比較

同一の`benchmarks/history_speed.cpp`を旧・新coreにlinkし、Apple ARM64/Clangの
`-O3 -DNDEBUG -std=c++20 -arch arm64`で比較した。species/genesは8/16・32/32・
50/100、balanced/ladder、DL/DTL/DTLX。D=.08/L=.15、DTLのT=.04、DTLX eta=.3、
uniform origin・at-least-one、detection=.7+.03*(species_index%8)、
mapping=species[(gene_index*7)%species_count]。入力は速度・accuracyを見て選んでいない。

各条件5組、before/afterの順を条件・反復ごとに交替し、全プロセスを直列実行した。
各プロセスは1 warmupと1測定。history18条件、未変更のsummed-reference18条件、
合計360プロセス・180組。スコア180組、独立履歴再スコア90組、実履歴文書SHA-256
90組が完全一致した。summed modeのdocument digestは空で、実文書の検証数に含めない。

以下はhistory+independent replayの5組の中央値。起動・入力生成・文書serializeは
時間から除外する。peak RSSはwarmup・serializeも含むプロセス全体の値。

| 種/遺伝子 | 樹形 | モデル | 前 ms | 後 ms | 時間短縮 |
|---|---|---|---:|---:|---:|
| 8/16 | balanced | DL | 0.276 | 0.215 | 22.0% |
| 8/16 | balanced | DTL | 0.377 | 0.286 | 24.1% |
| 8/16 | balanced | DTLX | 0.860 | 0.514 | 40.2% |
| 8/16 | ladder | DL | 0.288 | 0.230 | 20.1% |
| 8/16 | ladder | DTL | 0.384 | 0.275 | 28.4% |
| 8/16 | ladder | DTLX | 0.819 | 0.522 | 36.3% |
| 32/32 | balanced | DL | 6.308 | 4.483 | 28.9% |
| 32/32 | balanced | DTL | 9.796 | 4.991 | 49.0% |
| 32/32 | balanced | DTLX | 24.316 | 12.142 | 50.1% |
| 32/32 | ladder | DL | 9.693 | 6.435 | 33.6% |
| 32/32 | ladder | DTL | 8.370 | 4.439 | 47.0% |
| 32/32 | ladder | DTLX | 23.146 | 11.591 | 49.9% |
| 50/100 | balanced | DL | 51.035 | 35.275 | 30.9% |
| 50/100 | balanced | DTL | 79.798 | 38.907 | 51.2% |
| 50/100 | balanced | DTLX | 208.202 | 102.488 | 50.8% |
| 50/100 | ladder | DL | 92.768 | 59.426 | 35.9% |
| 50/100 | ladder | DTL | 66.645 | 32.908 | 50.6% |
| 50/100 | ladder | DTLX | 201.590 | 97.014 | 51.9% |

historyのafter/before比は0.481〜0.799、条件ごとの比の中央値0.617。
未変更のsummed-referenceは0.970〜1.058、中央値1.003で、速度改善を主張しない。
history peak RSS比は0.919〜1.083、中央値0.994で、一貫したmemory改善は確認していない。
固定対数等にO(species nodes)の領域を追加する。総RSS上限や最大規模保証ではない。

本タスクのbuild/testは測定と重ねていない。他タスクの既存長時間ジョブは保全し、
無負荷ホストを主張しない。5組の直列・交替測定による今回の固定作業の結果で、
全推定の収束・accuracy・全OS・1000種/10000遺伝子を保証しない。

## 再現

`AIOI_BUILD_BENCHMARKS=ON`でdevelopment-only target
`aioi_history_speed_benchmark`をbuildできる。各版のcoreに同じbenchmark sourceをlinkする。

```sh
python benchmarks/history_speed.py --before /path/to/history-before \
  --after /path/to/history-after --directory /fresh/evidence/directory
```

実測は `benchmarks/results/history-speed-20261015/` に保存した。全command・測定UTC・
binary/source SHA・個々のphaseとRSSをprotocol/resultsに記録した。以前のbenchmark、
build、原本bundleを保持し、nwkitの変更は加えていない。push・公開はしていない。

## 検証と5手法

最終Release **30/30**、対象ASan/UBSan **5/5**（JSON・復元・実filesystem障害・
generic履歴・DL履歴）。LeakSanitizerはmacOS未対応で実行を主張しない。
exact Fraction **1500/1500**、最大log差8.881784197001252e-15。
**48 CLI/Decimal80/固定状態復元**で旧・新・traceの科学的score・solver・探索counterが
完全一致、最大wire replay差3.552713678800501e-15。保存した旧binaryは最初copyで
実行権限が落ちて起動前に停止したため、権限だけを修正し、新しい別dirで48条件を
再実行した。初回のscaffoldingも保持した。

新suite `benchmarks/generax/fair_history_speed_20261015_suite.json`を記録し、同じ
112入力・20 familyのGeneRax DL/DTL、aioi DL/DTL/DTLXをfresh epochで実行した。
**560/560 fresh success、再利用0**。partial/failed/timeout/late-output/output-error/
missing/unavailable/cache-errorはすべて0。共通wall上限60秒、aioi総評価上限500000で、
実消費時間・評価回数は一致させていない。推定時間は2026-10-15の新規観測であり、
速度向上・新cohortの優越性を主張しない。

独立inventory/command/RSS audit560、RF1120、native schema/budget336、
GeneRax model224、family平均5を検証した。前回監査IIと**全560推定樹・accuracy指標**、
**全336 native科学的recordと固定状態**が完全一致した。

前回監査IIの保存済みrunから、新binaryで**336履歴**を探索・再推定なしに復元した。
全336の`.reconciliation.json`・`.events.tsv`・`.latent_tree.nwk`がbyte単位で一致。
224 GeneRax履歴は明示的missing、224推定樹は保持する。履歴の推定時間は以前の記録を
日付・条件付きで保持し、今回の復元時間とbinary hashは別に記録した。上記fresh推定の
時間とは混ぜていない。最終viewerで112 manifest・560 sourceをhash/構造/view検証した。

最終binary・61 source hash・原本21 SHAを再照合。空の環境・PATH=/nonexistentで
復元exit0、completion inventoryの4 payload hashを照合した。停電atomicity、
dated/posterior/checkpoint、極小の非自明な正規化の制限は前回監査から変えていない。

証拠:
[固定作業protocol](validation/history-speed-20261015-protocol.json)、
[要約](validation/history-speed-20261015-summary.json)、
[全測定・RSS](validation/history-speed-20261015-results.json)、
[source freeze](validation/history-speed-20261015-source-freeze.json)、
[Release](validation/history-speed-20261015-native.log)、
[sanitizer](validation/history-speed-20261015-sanitize.log)、
[exact](validation/history-speed-20261015-exact.json)、
[CLI](validation/history-speed-20261015-cli.json)、
[5手法監査](validation/history-speed-20261015-five-method.json)、
[出力一致と全履歴](validation/history-speed-20261015-equality-history.json)、
[viewer](validation/history-speed-20261015-viewer.json)、
[原本保全/runtime](validation/history-speed-20261015-preservation-runtime.json)、
[他タスクの負荷](validation/history-speed-20261015-concurrent-host-jobs.txt)。
sampling・途中試験・archived core/binaryはtaskの`validation/speed-20261015/`に保持した。
