# CSUBSTを参考にしたaioi性能検証（2026-10-26 JST）

CSUBSTの固定実装を調査し、連続アクセスと計算配置の3案を独立に試した。
汎用3案は不採用。AAの20状態へ限定した2案を追試し、伝播＋射影の組合せが独立確認で11.5%/10.5%短縮した。
AA限定の変更を採用し、全テスト・実CLI・常設5手法の監査まで完了した。AA1家族の実推論は7.3–8.7%短縮した。JC実推論には最大4.1%の遅延も観測した。

## 公開版への移植：0.1.16-dev

公開済み main `44c2fed7a4949dca11471a2b8bd0d0119127bc36` を比較基準に、今回の2箇所だけを移植した。
公開版のx86専用行カーネル・観測leaf処理・キャッシュ・public APIを保持し、20状態のARM／汎用経路へ限定した。
未コミット作業を含む元実験のsourceとは別の検証epochである。製品各出力のversionも0.1.16-devへ揃えた。

Release native 64/64、追加reference 10/10、
Debug-O1 ASan/UBSan 64/64が通過した。Macのleak検出はoff。
install後のCLI/JSON/trace/history version契約、元bundle21ファイルのhashも通過した。
install時のMach-O RPATH変更によりbinary hashは別だが、全code/data sectionとzero-fill layoutは一致した（[照合](csubst_performance_20261026/publication/installed-identity.json)）。
8モデル×2樹形の全profile 8,861,832値が比較基準とbit一致した。
公開版2条件・各5対応組の固定work量確認は以下（時間中央値同士の比ではない）。

| 条件 tips/sites | before秒中央値 | after秒中央値 | 対応inner wall比 [repeat95%] |
|---|---:|---:|---:|
| LG+G4+I 16/512 | 0.6298 | 0.5484 | 0.8656 [0.8399, 0.8857] |
| LG+G4+I 64/1024 | 0.5943 | 0.5450 | 0.9171 [0.8961, 1.0197] |

64/1024は1反復の遅延を含み、repeat95%区間が1をまたぐ。追加5組だけからこの条件の確実な短縮は主張しない。
1 processにつき同じwarmupを1 round除外。C++20/AppleClang21/arm64/Releaseのflagsは両coreで一致。
この追加確認は局所profile workloadであり、下記の旧snapshotに対するAA実推論7.3–8.7%を最新公開baseの実推論短縮率とみなさない。
共有M2 Maxホストには別の長時間計算があり、専用CPU/idle hostは主張しない。Linuxは公開時点で未実行。

実際の公開候補binary SHA256 `aed908f9787406140fcb7598160e97bcfbc6fa28110bfe3fff91f9e3ee1f35b4` で常設全5手法を新規実行した。
560/560成功、112共通入力/20家族、再利用0。全status：`{'success': 560, 'partial': 0, 'failed': 0, 'timeout': 0, 'missing': 0, 'unavailable': 0, 'late-output': 0, 'cache-error': 0}`。
partial/failed/timeout/missing/unavailable/late-output/cache-errorは記録内の該当件数で扱い、欠損を成功へ置換しない。
各入力1反復、CPU1、60秒whole-command上限、native総評価500000/100rounds/K24/SPR5/seed0。
family内平均の後に20家族を等重みで集計。共通上限は同じ消費時間・CPU・評価回数ではない。
この1反復表はツール間の速度優越性を示さず、生のjoint likelihoodでも順位付けしない。

| Method | Success/planned | Common RF | Family-mean wall s | Peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.12999 | 0.17964 | 11.27 |
| GeneRax_DTL | 112/112 | 0.09807 | 0.18762 | 11.32 |
| aioi_DL | 112/112 | 0.13355 | 0.31746 | 6.64 |
| aioi_DTL | 112/112 | 0.10458 | 0.31840 | 6.66 |
| aioi_DTLX | 112/112 | 0.08661 | 0.96587 | 8.31 |

[公開検証receipt](csubst_performance_20261026/publication/receipt.json)・
[全5手法readout](csubst_performance_20261026/publication/five-comparison.md)・
[protocolと実binary/library hashes](csubst_performance_20261026/publication/five-protocol.json)・
[独立key/inventory/RF/schema監査](csubst_performance_20261026/publication/five-audit.json)。
最初の5手法起動は入力symlinkの相対path検証で測定開始前に失敗した。
同じ1065検証assetをhash一致で実ファイル配置へ直し、この段階だけ再実行した。
製品source/binary・入力内容・選択・上限は不変。元の失敗logと[fixture補修記録](csubst_performance_20261026/publication/fixture-repair.json)を保持し、native/reference/sanitizerの成功検査は再実行していない。
raw証拠は `.validation/csubst-push-20261026/` に保存した。

## 元の凍結workspace実験

以下の測定は元のsource/binary hashesに対応する履歴であり、公開移植後の測定と区別する。

## 調査と変更の範囲

[詳細ソース監査](../benchmarks/csubst_20261026/csubst_audit.md)はCSUBST 1.17.0、commit `a1f4c63b6af622d2adf7cafc3aa71f8fbbbaa478`（MIT）に固定した。
行列の連続アクセス、射影、変換の再利用、疎データの保持、バッファ寿命をaioiへ対応付け、既存実装と過去の棄却案も確認した。
Python/NumPy/BLAS依存や科学モデルの変更は導入しない。元の仕様bundleと既存worktree変更を保全している。

## 第1段階：汎用ループ3案

現在の未コミット変更を含む536ファイルを不変baselineとして保存し、同一AppleClang21・C++20・`-O3 -DNDEBUG`・arm64・SDK・BEAGLEで比較した。
Apple M2 Maxの共有ホストで、別の長時間aioi計算とデスクトップ/VM負荷が存在する。専用CPU、idle host、CPU pinningは主張しない。
build/test/audit/timingは共有gatewayで直列化し、他の計算を停止していない。

64比較の全profile値・尤度・一階/二階微分、計35,447,328値がbit単位で一致。
8モデル×balanced/ladder、cached/uncached、zero/denorm枝、workspace再作成、モデル変更、独立pruningと有限差分を確認した。baselineのCTestは60/60通過。

6条件×3案×7組の126対応比較（252新規process）が全数成功し、全digest・作業量が一致した。
各processは同一scheduleのwarmupを1 round除外し、baselineだけで作業量を校正した。
表はcandidate/baselineの対応inner wall比の中央値で、1未満が短縮を表す。process全体のwall/CPU/RSSは別に保存している。

| 案 | JC 16/512 | JC 64/1024 | GTR+G4+I 16/512 | GTR+G4+I 64/1024 | LG+G4+I 16/512 | LG+G4+I 64/1024 | 採否 |
|---|---:|---:|---:|---:|---:|---:|---|
| 伝播の状態ループ | 0.9456 | 1.0501 | 1.1075 | 0.9960 | 0.9949 | 0.9201 | 不採用 |
| site/category行順 | 1.1161 | 1.1711 | 0.9593 | 1.0011 | 1.0502 | 0.8387 | 不採用 |
| 射影の状態ループ | 0.9063 | 0.9423 | 0.9683 | 0.9902 | 0.9274 | 0.9831 | 不採用 |

採用基準は「少なくとも1条件で中央値0.95以下かつrepeat bootstrap95%上限1未満、全条件で中央値1.05以下」。
速度だけを理由に数値検証を弱めない。汎用伝播はGTR/DNAでCPU比1.083/1.074、行順変更はAA64のwall比0.839に対してCPU比0.969にとどまる。
短いround（およそ0.1–0.4秒）では一部のwall区間が広く、見かけ上の最良値だけで採用しなかった。
射影は全条件の中央値が1未満でも、5%以上短縮と区間上限の両条件を満たすセルがなく、採用条件を満たさない。
組合せ99は数値検証だけを実行し、独立3案に合格がないため速度測定・確認を実行していない。

原登録・修正記録、全source/flag/binary hash、全raw transcript/receipt、planned枠は `benchmarks/results/csubst-20261026/` に保存した。
原stageの失敗・partial・timeout・missingは0。toolingの順番待ちcancelは測定前で、空logと理由を保存した。
事前のstdlib名衝突・fixture coverage修正と、実行されなかった付加hash編集/復元は登録修正1–4に明記している。

## 追試の事前登録

[追試登録](../benchmarks/csubst_20261026/followup/registration.json)はDNAの元の計算を保持し、20状態の伝播単独と伝播＋射影を比較する。
元の同一baseline binary/harness object、同じ6条件を使用。baseline-onlyで約1秒を目標に校正し、上限8192 edits、9組、warmup1 roundとする。
同じ数値・性能gateで選別し、合格案のAA2条件の幾何平均比、次にIDで1案を選び、独立9組で再確認する。
事前計画は選別108組と合格時の確認54組だった。実際に両方を完了し、確認通過後に統合・native/reference・sanitizer・実CLI・常設5手法比較を実行した。

追試の選別108組と確認54組、計162組/324processが全数成功し、全digest/作業量が一致した。
2案とも選別gateを通過し、AA2条件の比の幾何平均で伝播＋射影案を選び、独立確認でも同じgateを通過した。
32の全profile比較、17,723,664値もbit一致。DNA計算の元のbodyを保持し、20状態の固定幅ループだけを追加した。

| 独立確認の条件 | baseline秒中央値 | candidate秒中央値 | 対応wall比中央値 [repeat bootstrap95%] | process CPU比 |
|---|---:|---:|---:|---:|
| JC-16-512 | 0.8869 | 0.8998 | 1.0111 [1.0072, 1.0246] | 1.0106 |
| JC-64-1024 | 0.7591 | 0.7737 | 1.0222 [0.9809, 1.0515] | 1.0122 |
| GTR+G4+I-16-512 | 0.8614 | 0.8809 | 1.0196 [0.9989, 1.0365] | 1.0231 |
| GTR+G4+I-64-1024 | 0.6883 | 0.7093 | 1.0212 [0.8796, 1.0715] | 1.0210 |
| LG+G4+I-16-512 | 0.9057 | 0.7959 | 0.8846 [0.8655, 0.9043] | 0.8804 |
| LG+G4+I-64-1024 | 0.8360 | 0.7494 | 0.8948 [0.8793, 0.9108] | 0.9146 |

比は対応比の中央値で、時間中央値同士の比ではない。AA16/AA64のinner wall短縮は11.54%/10.52%。
DNAのinner wallは約1.1–2.2%遅く、事前の5%回帰上限内。CPU比もすべて記載し、トレードオフを隠さない。
これは枝profile作成と評価・導関数の固定workloadであり、全推論の短縮率ではない。

## 統合の確認：完了

元baseline凍結後、別タスクが20状態の遷移行列へweighted-product再利用を追加した。これを保全し、実CLIの比較基準・候補の両方へ含めた。両者のsource差は今回のlikelihood.cppの2箇所だけ。
各541ファイル、同時変更と今回のpatch、全SHAは[integration](csubst_performance_20261026/evidence/integration.json)に記録した。
比較基準 `build-csubst-common-baseline-20261026/aioi` のSHA256は `b6c58835c79c3d5ee6bc7e418a048f0d7c1a2a99f62de3cde61a5a35005790b8`。
実候補 `build-csubst-20261026/aioi` は `792f3fcae2c8730fc104fe972facaf5fccab6f29ad529de5072be90eb0ff9231`。両coreのcompiler/flags一致も独立照合した。
元の独立マイクロベンチbaselineは更新せず、共通変更を含む別baselineをビルドした。

### ビルド・数値検証

ネイティブ52/52、参照は初回9/10＋fixture補修後1/1が通過した。最初の61/62 logを保存し、成功済み検査を再実行していない。
失敗1件は元bundleの同梱漏れ（FileNotFoundError）。元bundleを変更せず22ファイルを両snapshotへ同内容で追加し、[全SHA](csubst_performance_20261026/evidence/validation-support.json)を検証した。C++コード、バイナリ、検査は変更していない。
ASan/UBSanは対象4/4通過。Macのleak検出はoff。通常nativeビルドはreferenceOFFで独立し、Python oracleは明示した開発用referenceONのみ。
全profile比較値は2stage合計53,170,992、全bit比較が一致した。固定workloadは合計288対応組/576processが全数成功した。
[原stage監査](csubst_performance_20261026/evidence/initial-audit-final.json)は349receipts、[追試監査](csubst_performance_20261026/evidence/followup-audit-final.json)は382receiptsを照合した。536元source、541×2統合payload、22×2検証asset、元bundle21ファイルも全て一致した。

### AAの実推論：既存8配列・固定256サイト

[明示した追加suite](../benchmarks/csubst_20261026/aa_suite.json)は既存AA入力を配列数・サイト数・IDだけで選び、先頭256サイトを使用した。元1,024サイト入力/hashは保持し、測定やaccuracyによる選択はしていない。
全native法の変更前後とGeneRax DL/DTLを実行し、warmup1回＋5反復の48/48コマンドが成功した。native測定15対応組＋warmup3対応組のモデル・樹・trace・作業量が完全一致した。

| 法 | baseline秒中央値 | candidate秒中央値 | 対応wall比 [repeat95%] | 短縮 | CPU比 | peak MiB before→after |
|---|---:|---:|---:|---:|---:|---:|
| aioi_DL | 3.8168 | 3.4841 | 0.9128 [0.8780, 0.9166] | 8.72% | 0.9127 | 15.78→15.91 |
| aioi_DTL | 4.3153 | 3.9855 | 0.9274 [0.8790, 0.9459] | 7.26% | 0.9271 | 16.03→16.03 |
| aioi_DTLX | 8.9334 | 8.3216 | 0.9264 [0.9212, 0.9636] | 7.36% | 0.9258 | 17.47→17.75 |

全48 key/inventory/resource、96独立RF、36 native schema/AA/Gamma/最終dense、12 GeneRax契約を監査した。独立Pade pruning最大誤差3.18e−12、Gamma/I4.44e−16。
5反復は5独立家族ではない。既存1家族のタイミング対照であり、AA一般の速度・accuracy優越性は主張しない。
[全AA監査/対応値](csubst_performance_20261026/evidence/aa-cli-audit.json)・[登録protocol](../benchmarks/csubst_20261026/aa_protocol.json)。

### JCの実推論：6条件・全18セル

入力情報だけで6/9/20配列×100/500サイトを選び、全DL/DTL/DTLXをwarmup1組＋5対応組で実行した。216/216成功、測定90組＋warmup18組は全て科学的に一致した。

| 配列/サイト | 法 | wall比中央値 | CPU比中央値 | 成功/予定コマンド |
|---|---|---:|---:|---:|
| 6/100 | aioi_DL | 1.0173 | 1.0000 | 12/12 |
| 6/100 | aioi_DTL | 1.0055 | 1.0000 | 12/12 |
| 6/100 | aioi_DTLX | 1.0104 | 1.0000 | 12/12 |
| 6/500 | aioi_DL | 1.0125 | 1.0000 | 12/12 |
| 6/500 | aioi_DTL | 1.0166 | 1.0000 | 12/12 |
| 6/500 | aioi_DTLX | 1.0085 | 1.0000 | 12/12 |
| 9/100 | aioi_DL | 1.0115 | 1.0000 | 12/12 |
| 9/100 | aioi_DTL | 1.0109 | 1.0000 | 12/12 |
| 9/100 | aioi_DTLX | 1.0409 | 1.0333 | 12/12 |
| 9/500 | aioi_DL | 1.0274 | 1.0000 | 12/12 |
| 9/500 | aioi_DTL | 1.0093 | 1.0000 | 12/12 |
| 9/500 | aioi_DTLX | 1.0208 | 1.0141 | 12/12 |
| 20/100 | aioi_DL | 1.0098 | 1.0000 | 12/12 |
| 20/100 | aioi_DTL | 1.0013 | 1.0000 | 12/12 |
| 20/100 | aioi_DTLX | 1.0030 | 1.0070 | 12/12 |
| 20/500 | aioi_DL | 1.0152 | 1.0140 | 12/12 |
| 20/500 | aioi_DTL | 1.0347 | 1.0250 | 12/12 |
| 20/500 | aioi_DTLX | 1.0244 | 1.0179 | 12/12 |

観測中央値は約0.1–4.1%遅延した。3%超の2セルは全5対応値を点検した：9/100 DTLXのrepeat区間[0.9925,1.1455]、20/500 DTLは[1.0200,1.0777]。
中央値は事前の5%上限内だが、短いcommandの広い区間とCPU計測の丸めがあり、DNAの無回帰・普遍的高速化は主張しない。このトレードオフを含めてAA向け変更を採用した。
[JC監査](csubst_performance_20261026/evidence/jc-cli-audit.json)・[全対応値](csubst_performance_20261026/evidence/jc-cli-pairs.json)・[3%超セルの検討](csubst_performance_20261026/evidence/jc-regression-review.json)。

### 常設5手法：560/560成功

実候補binaryで112共通入力/20家族、全560実行が成功。再利用0、partial/failed/timeout/missing/unavailable/late-outputは各0。
各入力1反復、CPU1、60秒whole-command上限、native総評価500000/100rounds/K24/SPR5/seed0。共通wall上限は同じ消費時間・CPU・尤度評価回数ではない。GeneRax固有の停止規則を保持し、raw joint likelihoodでツールを順位付けしない。

| 法 | 成功/予定 | 共通RF | family平均wall秒 | peak MiB |
|---|---:|---:|---:|---:|
| GeneRax_DL | 112/112 | 0.12999 | 0.18561 | 11.28 |
| GeneRax_DTL | 112/112 | 0.09807 | 0.19300 | 11.31 |
| aioi_DL | 112/112 | 0.13355 | 0.33152 | 6.85 |
| aioi_DTL | 112/112 | 0.10458 | 0.32557 | 6.87 |
| aioi_DTLX | 112/112 | 0.08661 | 0.97444 | 8.58 |

family内平均の後に20家族を等重みで集計。全560 key/inventory/resource、1120独立RF、224 GeneRax契約、336 native schema/既定JC/最終DTLを監査し、独立JC最大誤差は1.18e−11。
この1反復表からソフトウェア間の速度優越性を主張しない。
[全readout](csubst_performance_20261026/evidence/five-comparison.md)・[protocol/実engineとlibrary hashes](csubst_performance_20261026/evidence/five-protocol.json)・[独立監査](csubst_performance_20261026/evidence/five-audit.json)。

### 証拠・制限

原登録・修正記録、全source/flags/binary hashes、全IEEE transcript、計画枠、失敗/中断logとreceiptsは保持した。最初の監査filter不備も失敗certificateを残し、修正した独立監査が全件を通過した。
ユーザーの途中指示後はサブエージェントとその未実行監査jobを停止し、以後はこのチャットだけで完了した。
共有M2 Max64GiB・AppleClang21・single workerの検証。Linux、他compiler、multiworker、最大family規模は未検証。元bundleは不変。
同時進行の他変更があるため、この報告のbuild/test/timingは指定した凍結source/binary hashesに対応する。後から加わった変更まで同じepochで計測済みとは扱わない。
[完了summary](csubst_performance_20261026/evidence/final-summary.json)・[検証記録一覧](csubst_performance_20261026/evidence/README.md)。

## 再現

[実行手順と制限](../benchmarks/csubst_20261026/README.md)。全historical directoryを保持し、新しいepochで実行する。
数学Python oracleは開発専用で、製品native build/runtimeの依存にしない。
