# GeneRaxとの大きい入力での実行時間比較（2026-10-27）

50種・100遺伝子の固定入力では、GeneRax DTLの完了時間がaioi DTLより短かった。
200種・500遺伝子と1000種・10000遺伝子では、GeneRax DTL、aioi DTL、aioi DTLXはいずれも
共通60秒上限内に完了せず、完了時間の速度比は判定できない。
以下の遺伝子数は、単一family内の配列数を表す。

| 種数 / 遺伝子数 | GeneRax DTL | aioi DTL | aioi DTLX | 反復 |
|---|---:|---:|---:|---:|
| 50 / 100 | **1.56秒** | **2.34秒** | **8.20秒** | 各3、全て完了 |
| 200 / 500 | 60秒超・未完了 | 60秒超・未完了 | 60秒超・未完了 | 各1 |
| 1000 / 10000 | 60秒超・未完了 | 60秒超・未完了 | 60秒超・未完了 | 各1 |

50/100行は3回の中央値。同じ反復番号の時間比の中央値は、aioi DTL/GeneRax DTLが1.480、
aioi DTLX/GeneRax DTLが5.411である。これは各時間中央値の商とは別の統計量である。
GeneRax DTLが約1.5倍速いという結論は、この固定入力・設定・機械に限る。
時間切れの60秒を完了時間として平均したり、同じ速度と解釈したりしない。

## 条件と対象範囲

- Apple M2 Max / macOS27.0.1 arm64、1 CPU worker。共有実行ロックで全コマンドを直列実行。
- 各100 aligned sitesのDNA JC、unique patternsも各100。サイズごとに固定した1組のbalanced種樹・遺伝子樹。
- 同一の配列・対応表・初期樹・枝長を全5手法へ渡す。初期樹は生成樹そのもので、NJではない。
- 全手法complete observation。生成されたquality.tsvはどの方法にも入力しない。
- 単一familyのML、inference seed0、SPR半径5。aioiはK24、100 rounds、評価上限10^9。
- 全手法のwhole-command上限60秒。起動、入力、最適化、最終検証、通常出力までを測る。
- aioiのcacheは既定root128/inside64MiB、root support off、GeneRaxは履歴復元off。

GeneRaxは2.1.3の既存single-processビルド。aioiは前回検証済みのinstalled artifact
`7fa4ae40e81bb7f391bc3659d5f246b92c4536c39993e0777788fdb8efe8d199`を明示した。
その完全な作業ソース・依存物のhashは[DTLX検証の記録](validation/dtlx-speed-validation-20261027/final-source.json)にある。
最小LRU修正をlocal commit53f1ab6として分離し、独立したHEAD+fixでも新規回復試験を通した。
このartifactには、別途保持している既存の未commit作業も含まれるため、commit53f1ab6単独のバイナリとは区別する。

GeneRaxとaioiは尤度・率の意味や探索・停止規則が同一ではない。共通のwall上限は、同じ消費CPU、
評価回数、探索量を意味しない。今回の10^9上限は、小さい評価予算での途中終了を完了速度と混同しないための設定である。
以前の通常回帰suiteの500000評価・既存timingと直接混ぜていない。

これはサイズ別の合成sequenceシミュレーションによる性能用入力であり、DTL/DTLXの生物学的精度評価ではない。
各サイズ1つの樹形・100サイトなので、長い配列、AA、複数family、別樹形や別CPUへの一般化は未検証。
別の長時間1000/10000推論は停止・再起動せず、共有hostで継続していた。

## 全5手法と全状態

S=完了、T=60秒timeout。50/100の時間は3反復の中央値、他は1反復。

| 方法 | 50 / 100 | 200 / 500 | 1000 / 10000 |
|---|---:|---:|---:|
| GeneRax DL | 1.452秒・S3/3 | 49.662秒・S1/1 | >60秒・T1/1 |
| GeneRax DTL | 1.563秒・S3/3 | >60秒・T1/1 | >60秒・T1/1 |
| aioi DL | 2.922秒・S3/3 | >60秒・T1/1 | >60秒・T1/1 |
| aioi DTL | 2.342秒・S3/3 | >60秒・T1/1 | >60秒・T1/1 |
| aioi DTLX | 8.204秒・S3/3 | >60秒・T1/1 | >60秒・T1/1 |

正式25/25枠を全て実行し、16 success / 9 timeout。
partial/failed/missing/unavailable/late-output/cache-error/output-errorは各0、再利用0。
完了出力の共通全5手法組は50/100の3反復だけであり、独立3familyではない。
timeoutの途中ファイルから推定値や精度を採用していない。

1000/10000の打切り時までのprocess peak RSSは以下の通り。

| 方法 | 観測peak MiB |
|---|---:|
| GeneRax DL | 2547.30 |
| GeneRax DTL | 3906.27 |
| aioi DL | 473.45 |
| aioi DTL | 430.23 |
| aioi DTLX | 444.52 |

到達した最適化段階や実作業が異なり、完了までのpeakでもないため、これだけで一般的なRAM優位を主張しない。

## 初回失敗、修正と監査

初回はnative exporterのquoted NewickをGeneRaxが読み込めず、GeneRax10枠が入力エラーだった。
同じ初回のaioi9枠はsuccess、大きい2条件のaioi6枠は500000評価上限のpartialだった。
初回の全25枠、入力、出力、コマンドと実行keyは別ディレクトリに保全した。

正式再実行前にsafeな葉名の引用符だけを全手法共通入力から取り除き、独立parserで変換前後の木が完全一致することを確認した。
同時にnative上限10^9を記録し直し、同じサイズ・同じ反復・全5手法で新規実行した。
GeneRax DTLの修正後preflightも正常終了した。初回の時間は正式25枠へ再利用していない。

独立監査は25 execution key / output inventories / resource receiptsを全て検証し、
独立RF32、GeneRax出力契約7、native schema/JC/最終DTL9件を通過した。
timeout9件も監査・母数に含む。独立JCとの差は最大0だった。
数学モデルや製品の既定設定を変更する実験ではないため、native/reference/sanitizerの再全実行は行っていない。
同一artifactに対する前回の71 native / 12 reference / 71 sanitizer試験は別記録として保持している。

[再現手順](../benchmarks/large_runtime_20261027/README.md) ·
[正式typical suite](../benchmarks/large_runtime_20261027/typical_suite.json) ·
[正式scale suite](../benchmarks/large_runtime_20261027/scale_suite.json) ·
[集計・監査・入力hash](validation/large-runtime-20261027/summary.json)。
全raw dataと失敗を含む履歴は`benchmarks/results/large-runtime-20261027/`に保存している。
