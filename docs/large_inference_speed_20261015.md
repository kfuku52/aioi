# 大規模入力の独立最終検証を高速化（2026-10-15）

推定後に必ず行う独立した密行列検証を、計算式・係数順序・pivot選択・残差許容値を
維持して高速化する。探索で使う木構造solver/cacheを検証側へ流用しない。
変更前HEAD `1c897a4` の実binary/coreを保存した。旧binary SHA-256:
`6358fb8615cebeba2b679d8184b28724c380506b588922623e2f002755ac15ac`。
既存worktree・main checkout・測定・実行中の別タスク・原本を保全し、push・公開しない。

## 大規模で実測したボトルネック

変更前に種数/配列数/shape/seedを記録した。DNA JC100 sites、seed2026101504、
検出確率.75+.03*(species_index%8)、D=.02/T=.01/L=.3、eta=.3。
種数/配列数は50/1000、128/128、256/256、512/512、1000/1000 balancedと
256/256 ladder。native generatorが配列をsimulationし、mappingはgene_index%species。
既知の初期樹を使う合成scalingで、accuracyや観測結果から入力を選ばない。
固定32 search trials、branch off、root all、NNI/K1/round1で解析全体をprofileする。
探索prefixは予算切れexit6であり、ML収束した結果と呼ばない。

| 種/配列 | shape | profile run s | 独立最終検証 s |
|---|---|---:|---:|
| 50/1000 | balanced | .101 | .046 |
| 128/128 | balanced | .046 | .028 |
| 256/256 | balanced | .253 | .208 |
| 512/512 | balanced | 1.752 | 1.624 |
| 1000/1000 | balanced | 12.042 | 11.226 |
| 256/256 | ladder | .462 | .414 |

1000/1000のexclusive内訳は残差検査3.831s、LU分解2.724s、後退代入2.127s、
前進代入2.078s。独立最終検証はrunの93.2%。包括時間は入れ子であり合算しない。
profile hookの負荷を含み、速度効果の主測定には使わない。

## 実装と数値契約

`src/numerics/dense_lu.cpp`のみ製品コードを変更する。

- LU分解でpivot行・作業行を直接参照し、一行で固定のmultiplierを保持する。
  各行列要素のk順序、division、pivotの選択/交換、singular判定は元のまま。
- 8 RHS同時の前進/後退代入は作業行をlocal arrayで保持し、一度だけ格納する。
  各RHSのj順序、正規化、返却データの独立所有を保つ。
- 残差dot productは4行ずつ独立accumulatorで計算し、同じRHSを共有する。
  各dot productのj順序と各RHSの最大残差を保持する。末尾1〜3行も評価する。
  pooled normへ変更せず、全RHSに元の `1e-10*max(norm,1e-100)` を適用する。

fast-math/近似、BLAS/外部runtime、探索予算削減、独立検証の省略を導入しない。
heap構造・working-memory容量accounting・公開API・schema・LU8というpolicyも保つ。
定数個のstack accumulatorを増やすため、heap削減や全規模のメモリ削減は主張しない。

## 検証

初回追加テストは、既存のscalar/SIMD batch間にbit同一を要求して失敗した。
既存契約は両経路間の数値許容差であり、その比較は維持する。旧scalar loopを保存した
独立factorizationとのexact比較を追加し、旧実coreと新coreへ同じ拡張テストをリンクした。
107,012 checks、最大scalar reconciliation差0、全行列解のbit digestは両方
`3111526775499759017`。1〜257次元、row/RHS tail、pivot交換、ゼロ/1e-280/1e100 RHS、
long double独立残差、scratch再利用、返却snapshot、X1の論理solve数を検証する。



Release native **30/30**、ASan/UBSan対象 **7/7**（LU batch、model、history、tree transfer、
reconciliation reuse、timing、analysis CLI）。全sanitizer suiteを完遂したという意味ではない。
macOS非対応のLeakSanitizerは主張しない。旧版との48条件のCLI/trace/fixed-stateが完全一致し、
48件の独立Decimal80 wire replayの最大絶対差3.552713678800501e-15。
厳密Fraction oracle **1500/1500**、最大log差8.881784197001252e-15。
空環境/PATH=/nonexistentでJC+G4/DTLX MLが独立ネイティブ実行でき、指定80 trialsで
feasibleなbudget_exhausted exit6を返す。原本21ファイルのSHA-256は不変。

実装freezeは `7a9a539c63a90907556ab3ea1aeee37a54fec38e`、実binary
`build-dl-traceback-native/aioi` SHA-256:
`4ffc29f4c56168d7fd13d56a497751bb1770aa71e5a6cdfee109cd13f29aed4e`。
製品source53ファイル、旧新binary・非system library/plugin hashを記録した。

## 速度測定の範囲と再現

`benchmarks/generax/large_inference_speed.py`は、事前に保存したprofile commandとinput
inventoryから全条件を再実行する。旧新それぞれ1 warmup、その後3組、実行順を交替する。
全条件のDL/DTL/DTLXを測り、実測成績で手法を選ばない。DLだけ転送率0、DTLはeta0、
DTLXはeta.3とする。起動・入力・探索・独立最終検証・出力を含むwall/CPUと、macOS
`time -l`のwait4 peak RSSを取得する。profile off、1 worker、60秒のprocess wall上限。
実行前後のbinary/library hashを照合する。

本タスクのbuild/test/profile/後検証はprimary timingと重ねない。別タスクの既存長時間
ジョブは変更せず、primary開始時にはそのPID群が終了していることを観測した。
無負荷ホストや同じ熱状態を保証しない。profileと主測定、過去のreadoutとの単純なwall比を
効果量にしない。合成6入力を独立した生物学的familyと数えず、family confidence intervalを
付けない。返却値のあるpartialも、成功/失敗/timeout/欠損と区別した母数で示す。

```sh
python benchmarks/generax/large_inference_speed.py \
  --baseline-profiles /saved/profiles-before.json \
  --before /saved/before/aioi --after build-dl-traceback-native/aioi \
  --directory /fresh/paired-fixed --repetitions 3
python benchmarks/generax/large_inference_speed_verify.py \
  --baseline-profiles /saved/profiles-before.json \
  --directory /fresh/paired-fixed --output /fresh/audit.json
```

補助ML試験は同じ生成入力の256/256・1000/1000 balancedをmetadataで固定し、DTLXの
率・枝長・etaを推定する。SPR5/K24/100 rounds、総trial60000（探索59971、診断最大28、
最終検証1）、60秒wall。初期樹は同じ生成樹で、NJからの未見family精度試験ではない。
元のML profile commandを保存し、同じrunnerへ `--models DTLX` を渡し、primaryはprofile
を無効化する。収束・budget_exhausted・timeoutは実際のstatusで判断する。


## 確定した対応測定

固定率は主測定108プロセス、warmup36。すべてpartial、success/failed/timeout/missingは0。
全54 measured pairsと18 warmup pairsで、17科学的field・推定樹byte・探索trace byteが完全一致。
科学的fieldはscore、model、search、solver、parameter diagnostics、固定state/hash等を含む。

各行3組、wallの旧/新はそれぞれの中央値、短縮率は対応wall比の中央値から計算する。
行内のstatusは6/6 partial。単位は秒。

| 種/配列 | shape | model | 旧wall | 新wall | 時間短縮 | 旧/新peak RSS MiB |
|---|---|---|---:|---:|---:|---:|
| 50/1000 | balanced | DL | 0.0632 | 0.0622 | 1.43% | 34.17/33.22 |
| 50/1000 | balanced | DTL | 0.0640 | 0.0623 | 2.61% | 33.69/33.77 |
| 50/1000 | balanced | DTLX | 0.0869 | 0.0826 | 4.86% | 35.66/36.08 |
| 128/128 | balanced | DL | 0.0292 | 0.0249 | 15.46% | 11.81/11.59 |
| 128/128 | balanced | DTL | 0.0302 | 0.0253 | 16.42% | 11.81/11.72 |
| 128/128 | balanced | DTLX | 0.0492 | 0.0405 | 17.68% | 14.91/14.80 |
| 256/256 | balanced | DL | 0.1245 | 0.0869 | 29.67% | 31.05/27.11 |
| 256/256 | balanced | DTL | 0.1323 | 0.0919 | 29.28% | 31.17/31.03 |
| 256/256 | balanced | DTLX | 0.2397 | 0.1718 | 28.40% | 36.55/40.34 |
| 256/256 | ladder | DL | 0.2127 | 0.1833 | 14.62% | 26.19/26.22 |
| 256/256 | ladder | DTL | 0.2156 | 0.1866 | 14.25% | 26.27/26.45 |
| 256/256 | ladder | DTLX | 0.4616 | 0.3201 | 30.65% | 34.91/38.81 |
| 512/512 | balanced | DL | 0.7932 | 0.4888 | 38.45% | 80.53/80.45 |
| 512/512 | balanced | DTL | 0.8278 | 0.5080 | 38.24% | 80.59/80.42 |
| 512/512 | balanced | DTLX | 1.5961 | 1.0487 | 34.83% | 111.36/111.20 |
| 1000/1000 | balanced | DL | 5.3325 | 3.1071 | 41.30% | 268.11/267.69 |
| 1000/1000 | balanced | DTL | 5.4633 | 3.2169 | 41.15% | 268.41/268.23 |
| 1000/1000 | balanced | DTLX | 11.3004 | 7.2426 | 35.91% | 303.62/295.09 |

補助MLは主測定12プロセス、warmup4。すべてpartial、success/failed/timeout/missingは0。
全6 measured pairsと2 warmup pairsで17科学的field・樹・trace byteが完全一致。
両入力とも探索59971回でmax-evaluationsとなる。1000種では5101、256種では1976の同じbranch updatesを返すが、
採択topology/root moveは0。予算内の初期fit/探索prefixの検証であり、
大規模topology探索の完遂やML収束を実証する試験ではない。

| 種/配列 | model | 旧wall | 新wall | 対応時間短縮 | 旧/新CPU | 旧/新peak RSS MiB |
|---|---|---:|---:|---:|---:|---:|
| 256/256 | DTLX | 6.7151 | 6.6438 | 1.23% | 6.66/6.61 | 68.53/81.56 |
| 1000/1000 | DTLX | 8.6126 | 6.0207 | 28.02% | 8.43/6.00 | 339.14/358.19 |

1000/1000 MLは約28%短縮し、CPU中央値も8.43→6.00秒。256/256は約1.2%差で、
3反復・単一合成入力から安定した改善を主張しない。旧版profileでは前者の独立検証が
63.7%、後者は1.4%。後者の主コストはinside再帰・inside準備・木構造solveである。

MLのprocess peak RSSは1000/1000で339.14→358.19 MiB（約5.6%増）、256/256で
68.53→81.56 MiB（約19.0%増）を観測した。追加コードは定数個のstack領域だけを使い、
科学的cache容量accountingも完全一致するが、RSS増の原因は特定していない。
3反復のRSS範囲は1000種で旧335.48〜350.83/新338.67〜358.53 MiB、256種で
旧68.34〜83.88/新79.92〜82.11 MiBと重なる。メモリ削減を主張せず、原因未確定の
この実測差を残す。固定率のRSSは同じ増え方を
示さず、すべての規模・allocator状態に適用できる結論ではない。

## 残る制限

独立dense LUは引き続き種node数Sに対してfactorizationがO(S³)、G個程度のRHS検証が
O(S²G)。科学的検証の独立性と判定を保ったメモリアクセス改善であり、漸近計算量の改善
ではない。1000種/10000配列のML完遂、全樹形・全置換モデル・別OSでの速度は未確認。
深いladderのCLI入力上限も変更していない。全探索の大域最適性を主張しない。

## 5手法回帰と独立監査

`fair_large_inference_speed_20261015_suite.json`で、既定112入力/20 familyのGeneRax DL/DTL、
aioi DL/DTL/DTLXを新epochで全実行。**560/560 fresh success、再利用0**。
partial/failed/timeout/late-output/output-error/missing/unavailable/cache-errorはすべて0。
全560推定樹byte・accuracy指標、および336 nativeの17科学的field・固定state・探索trace
byteが直前のinference-speed版と完全一致した。RF平均も順に.0810/.0461/.0753/.0488/.0388。
共通wall60秒、native総trial500000はツール間で同じ実消費時間・評価数を意味しない。
新しい時間は2026-10-15の1反復の観測であり、旧readoutとの単純比やGeneRaxへの
速度優位を主張しない。大規模性能の効果量は上記の旧新対応測定を使う。

独立した大規模監査は全160プロセスのschema/score/budget/command/input/hash/RSS/status、
60 measured pairsと20 warmup pairsの一致、全20条件の集計・母数を検証した。
5手法監査は560 cache inventory/command/RSS、336 native schema/budget/trace、
224 GeneRax model、1120 RFと5 family平均を検証した。
[更新した5手法比較](five_method_comparison.md)。

## 証拠と保全

完全なinput・command・stdout/stderr・native旧新実core/binary・途中案・失敗した追加test・
全profileを `/opt/benchmark/user/worktrees/snapshot/validation/large-inference-speed-20261015/`
に保持する。全5手法raw/cacheは `benchmarks/results/fair-large-inference-speed-20261015*`。
本タスクの既存ジョブ・以前のraw・原本・main checkoutの未追跡assetsは変更していない。

- [事前design](validation/large-inference-speed-20261015-design.json)、[ML補助design](validation/large-inference-speed-20261015-ml-design.json)
- [全8条件の旧新profile](validation/large-inference-speed-20261015-profiles.json)
- [固定率protocol](validation/large-inference-speed-20261015-fixed-protocol.json)、[summary](validation/large-inference-speed-20261015-fixed-summary.json)、[全144測定](validation/large-inference-speed-20261015-fixed-results.json)、[独立監査](validation/large-inference-speed-20261015-fixed-audit.json)
- [ML protocol](validation/large-inference-speed-20261015-ml-protocol.json)、[summary](validation/large-inference-speed-20261015-ml-summary.json)、[全16測定](validation/large-inference-speed-20261015-ml-results.json)、[独立監査](validation/large-inference-speed-20261015-ml-audit.json)
- [Release30](validation/large-inference-speed-20261015-native.log)、[sanitizer7](validation/large-inference-speed-20261015-sanitize.log)、[exact1500](validation/large-inference-speed-20261015-exact.json)、[CLI48](validation/large-inference-speed-20261015-cli.json)
- [旧LU試験](validation/large-inference-speed-20261015-lu-before.log)、[新LU試験](validation/large-inference-speed-20261015-lu-after.log)、[source/binary](validation/large-inference-speed-20261015-source-freeze.json)、[原本/native実行](validation/large-inference-speed-20261015-preservation-runtime.json)
- [5手法独立監査](validation/large-inference-speed-20261015-five-method.json)、[全560/336結果一致](validation/large-inference-speed-20261015-five-equality.json)、[直前readout保全](validation/large-inference-speed-prior-five-method-comparison.md)
