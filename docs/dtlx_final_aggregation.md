# 独立最終検証の転送先集約と処理別計測

2026-10-14に引き継ぎ確認・文書反映。旧版は凍結した `build-solver-layout/aioi`
（64bbd3a）、新版は `build-final-aggregation/aioi`。今回の変更はM3/M4/M6の性能改善であり、
仕様全体や最大規模の受入完了を意味しない。

## 実装と数値的独立性

独立最終検証の転送先平均を、donorの祖先経路で分かれる兄弟側の部分木の正の和で計算する。
postorderで部分木和を作り、親から子へ「親の非比較部分木和＋兄弟部分木和」を渡す。
各転送先は一度だけ現れ、総和から祖先・子孫を引く桁落ちを避ける。1回の集約は種枝数に線形。
`PositiveRecipients` は種樹から独自の走査と転送先数を構築し、明示recipient集合との個数一致を検証する。
探索側の集約、inside plan、numeric状態、cacheを使わない。

最終検証では新しいsequence pruningとuncached reconciliationを計算する。
消滅確率、有限性certificate、hidden行列の初期化は従来の明示和の演算順を維持し、
初期化後のjoin sourceだけを正の部分木集約へ切り替えた。
pivoted LU、全右辺の前進／後退代入、元の行列による残差検査、許容誤差は維持する。
従来の `RecipientAggregation::explicit_sum` は独立oracleとして残し、native APIの既定値も維持する。
CLIのrun JSONは `solver.final_reconciliation_verifier` に使用方式を記録する。
保持するO(S)配列を `working_memory_bytes` に計上する。dense行列とLUのO(S²)収納は残る。

opt-in timingはverification sequence setup／reconciliation setup／scoring、
LU factorization／pivot適用／forward／backward／residual、explicit／positive recipientを分ける。
referenceと探索側のLUも分ける。inclusive時間は重なり、合算しない。

Release／数学参照 **31/31**、ASan／UBSan native **18/18** が通過した。
新しい **93,715 checks** は1～1000種のrecipient集合、ゼロ、整数和、1e-280や広い指数幅、
scratch上書き、率／η／root／NNI／origin／検出確率、oracleとの一致、検証のcache不使用、timing partitionを確認する。
dense oracleとの最大log-score差は **1.42109e-14**。
追加12組／24 CLI実行でDL／DTL／DTLX、JC／GTR+G4、rooted／unrooted、conditional root JSONも一致した。
native test/reference/benchmark-off buildはPythonを探索せず、空環境・PATH=/nonexistentの80試行auto-DTLXが期待する終了6で返る。

2026-10-14の同じReleaseバイナリの再実行も31/31。
初回は開発用PYTHONPATH未設定のためSciPyを使う3参照テストが失敗し、以前と同じ開発用依存パスで再実行した。
初回・修正後のログをともに保存する。製品の実装・依存要件は変更していない。

## 同じ評価回数での比較

source/binary/dependenciesを凍結してからseed2026121801で新規生成した16独立family／104入力。
pure-X1 4、DTLX 8、MSC 4、既知η0/.15/.3/.6、100/500sites、同じNJ開始、CPU1 worker。
DTLXの採用はコピー数6～24・観測種数4以上のmetadataだけに基づき、推定精度や不一致度で選ばない。
MSCのη真値は未定義。

探索59971＋診断最大28＋独立最終検証1、計60000の共有上限。
208実行は **180 success／28 partial／0 timeout／0 failed**。
104/104組で実際の評価数、探索状態、推定値、木bytes、trace bytesが一致した。
final scoreは103組でbit一致し、残る1組の最大差は **1.42109e-14**（事前の許容差1e-7）。
`solver.final_reconciliation_verifier` の方式識別を別に確認し、
`parameter_diagnostics.DTL_rate_cache_peak_accounted_bytes` だけを科学的比較から除外する。
このresource差とraw JSONは保存し、他の診断・探索項目は比較対象に残す。

新版／旧版のwall比は中央値 **1.002189**、family幾何平均 **1.007041**、
対応付きfamily bootstrapの探索的95%区間 **[0.998425,1.020990]**。
この小規模コホートで全体の速度改善は確認できていない。

## 同じ2秒予算でのη・樹形精度

104入力×2反復×2版、416 portfolios。計数上限
[256,1024,4096,16384,65536,262144]を同じ順に再試行し、起動・初期化・fit・探索・最終検証・診断・出力・中断も課金する。
時間内の完全出力かつ検証済み結果から、最高の自分自身のobjectiveを選ぶ。truthは選択に使わない。
416/416返却、記録overrun0。採用した出力は184 success／232 budget-exhausted partial。
子実行2124件は396 success／1708 partial／20 timeoutで、timeoutから結果を回収しない。
これは同じwall上限の比較であり、実消費時間や評価回数の一致、native time-limit／resumeではない。

| family平均 | 旧版 | 新版 | 新−旧の探索的95%区間 |
|---|---:|---:|---:|
| η MAE（12 known-η families） | 0.269603 | 0.269603 | [0,0] |
| 正規化unrooted RF（16 families） | 0.071646 | 0.071646 | [0,0] |
| 全portfolio peak RSS MiB | 7.895569 | 7.724548 | [-0.270325,-0.078674] |
| wall秒 | 0.707119 | 0.707946 | [-0.001389,0.003305] |

5000回の対応付きfamily bootstrap。η、site prefix、反復を独立familyとして数えない。
η誤差・RFは同じで、精度改善は確認されていない。平均portfolio peak RSSは約0.171MiB減ったが、
大規模のdense収納削減を意味しない。早期収束する入力は2秒を使い切らない。

## 規模別wallとメモリ

実CLIはJC100sites、固定D=.02/T=.01/L=.3、固定η=.3、branch-off、root all、
32探索試行＋独立最終検証1、60秒watchdog。完了出力は終了6の部分解析で、η推定や探索収束を意味しない。
11条件×2版＝22実行は18 partial／2 parser failure／2 timeout。返った9/9組で科学状態・木・traceが一致した。

| 種／葉・形 | 旧wall秒 | 新wall秒 | 旧peak MiB | 新peak MiB | 各版status |
|---|---:|---:|---:|---:|---|
| 50／100 balanced | 0.035900 | 0.029662 | 8.062 | 8.172 | partial |
| 50／100 ladder | 0.037585 | 0.035326 | 8.297 | 8.172 | partial |
| 50／500 balanced | 0.155972 | 0.128390 | 20.797 | 20.609 | partial |
| 50／500 ladder | 0.124843 | 0.115343 | 23.609 | 23.531 | partial |
| 50／1000 balanced | 0.229957 | 0.187856 | 33.797 | 34.500 | partial |
| 50／1000 ladder | 0.007516 | 0.009349 | 2.656 | 2.719 | failed（512 parser depth） |
| 8／1000 balanced | 0.053362 | 0.050427 | 30.500 | 30.484 | partial |
| 100／100 balanced | 0.106957 | 0.080594 | 12.156 | 12.188 | partial |
| 500／100 balanced | 2.605585 | 1.783065 | 59.578 | 59.453 | partial |
| 1000／100 balanced | 11.979581 | 8.572394 | 189.812 | 189.812 | partial |
| 1000／1000 balanced | 60.005181 | 60.004861 | 196.641 | 196.703 | timeout |

500種・100葉で約31.6%、1000種・100葉で約28.4%のwall短縮を観測した。
ここでは大規模peakメモリの削減は確認していない。タイムアウトのwallにはkill／回収費用も含む。

## 最終検証の内訳

同じ新coreのexplicit／positive uncached dense kernelをfresh processで比較する。
6条件×（paired warmup1＋計測2反復）、18/18組でjoin数・dense solve数・スコア許容差が一致。
下表はwarmupを除いたsetup＋scoringの内部時間中央値で、sequence／探索／CLI出力を含まない。

| kernel 種／葉 | explicit秒 | positive秒 |
|---|---:|---:|
| 50／100 | 0.013861 | 0.009157 |
| 50／500 | 0.068434 | 0.043311 |
| 50／1000 | 0.132625 | 0.085059 |
| 100／100 | 0.064692 | 0.038962 |
| 500／100 | 2.297164 | 1.450268 |
| 1000／100 | 10.274469 | 6.907982 |

主測定とは別のcomplete opt-in profile（1000種・100葉）は次の通り。
数値はexclusive phase時間であり、kernel run全体はexplicit10.291711秒／positive6.895445秒。

| 処理 | explicit秒 | positive秒 |
|---|---:|---:|
| LU factorization（certificate＋hidden） | 2.447840 | 2.414208 |
| pivot適用 | 0.000424 | 0.000431 |
| forward substitution | 0.966896 | 0.955908 |
| backward substitution | 1.381089 | 1.373933 |
| 元行列による残差確認 | 1.943611 | 1.936095 |
| explicit recipient（初期化を含む） | 3.508394 | 0.168436 |
| positive recipient（初期化後のjoin） | 0 | 0.006128 |

positive kernelではLU分解・pivot・代入・残差確認の合計がrunの約96.9%を占める。
新版の実CLI profileでもrun8.526456秒中final verification6.900209秒（約80.9%）、
sequence setup0.000399秒、reconciliation setup2.626558秒、scoring4.273252秒。
500種・100葉はrun1.883949秒中1.569426秒、50種・1000葉はrun0.181591秒中0.095641秒が最終検証。
これらは固定率32試行の完了profileであり、ML探索やtimeout全体へ外挿しない。
1000種・100葉の独立検証時間は約33%短縮したが、先の計画の「半減」目標は未達。

## 1000種・1000葉の60秒内返却

balanced topology／mappingを共有する3つのalignment seed。3独立進化familyではない。
固定木evaluate、固定率32試行のroot prefix、1024総計数上限のMLを別母数で扱う。
MLは最初のalignmentだけで1反復。全14実行のstatus・RSS・コマンド・返却条件を監査した。

| 条件 | 旧版の検証済み返却 | 新版の検証済み返却 | 新版のstatus | 旧／新peak MiB |
|---|---:|---:|---|---|
| 固定木evaluate | 0/3 | 3/3 | success 3 | 265.906～281.125／272.219～288.016 |
| 固定率root prefix32 | 0/3 | 0/3 | timeout 3 | 196.469～196.781／196.625～196.922 |
| ML・総上限1024 | 0/1 | 1/1 | partial 1 | 424.781／395.766 |

旧版は全7件timeout。新版はsuccess3／partial1／timeout3、failed／late／missingは各0。
固定木evaluateは新版49.785～49.842秒、ML partialは56.429秒。
ML partialは初期枝長更新で予算を使い切り、η・樹形探索の完了や推定精度向上を示さない。
固定木successもパラメータ既知の評価の成功であり、infer収束ではない。

両版が時間内に返ったpaired large出力は0組。
新版evaluate-0とML-0の返却状態を、従来explicit denseの別development helperで再評価し、スコア差0を確認した。
この2件は180秒の診断watchdogであり、60秒の旧版timeoutを置き換えない。
evaluate-1／2はschema・有限性・検証記録を監査したが、旧denseの追加replayは実施していない。
原タイムアウト、stdout/stderr、resource peakを保存する。

## 5手法と保存証拠

同じ固定回帰112入力／20familyを、実際の新版で更新した。[共通5手法表](five_method_comparison.md)。
GeneRax DL／DTL 224件は完全一致execution keyと出力inventoryを確認して再利用し、aioi DL／DTL／DTLX 336件は新規測定。
560/560 success。新版336件は旧版と推定値・科学状態・木・traceが一致し、最大score差1.42109e-14。
RFは .1300／.0981／.1336／.1046／.0866、family平均wall秒は .1847／.1917／.2981／.3000／.9172。
固定回帰コホート・共通60秒上限の結果であり、新規heldoutの全手法優位、同消費時間／同評価回数を意味しない。

GeneRax原測定は2026-10-13 17:18:28～17:19:23 JST、新aioiは同日21:42:02～21:45:07 JST。
記録OSはmacOS27.0.1 arm64、CPU Apple M2 Max、1 worker、同collector・入力・設定。
負荷・熱状態の一致は保証できない。cache再実行560/560再利用、追加inference0、keys／metrics／wall／RSSは同一。
以前のstudy・表・cacheは保持する。

独立auditはschema／budget／trace2312、RF1248、RSS2390（中断を含む）、portfolio最大416、
大規模prefix18、source179／binary10／input464／original23 SHAを確認した。
5手法はRF1120／native schema336／GeneRax契約224／全inventory560。
元bundle21 manifest files／22 ZIP membersはbyte一致。
以前のroot-study19627、five-cache14000、solver-study19878ファイルと、今回のstudy20101ファイルのinventoryを保持する。

raw資料は `benchmarks/results/final-aggregation-heldout/`、5手法は
`benchmarks/results/fair-final-aggregation/`、compact証拠は `docs/validation/final-aggregation-*`。
引き継ぎ後のhash・raw集計・Markdown表の再確認は [handoff verification](validation/final-aggregation-handoff-verification.json)。

## 再現コマンドと残る範囲

実行したconfigure／build／testのログは `docs/validation/final-aggregation-{configure,build,ctest,sanitize-configure,sanitize-build,sanitize-ctest,native-configure,native-build}.log`。
CMakeはlocal `.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/`、
数学参照・simulationのPythonはdevelopment-onlyのbundled3.12と `.bench-deps` を用いた。

```sh
CMAKE=.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake
CTEST=.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/ctest
BENCH_PYTHON=/opt/benchmark/python/bin/python3
export PYTHONPATH="$PWD/.bench-deps/dtlx-python:$PWD/.bench-deps/python"
"$CMAKE" -S . -B build-final-aggregation -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_BEAGLE_SOURCE_DIR="$PWD/build-inside-reuse/_deps/aioi_beagle_source-src" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON -DAIOI_BUILD_BENCHMARKS=ON \
  -DPython3_EXECUTABLE="$BENCH_PYTHON"
"$CMAKE" --build build-final-aggregation -j 4
"$CTEST" --test-dir build-final-aggregation --output-on-failure
"$BENCH_PYTHON" benchmarks/generax/final_aggregation_study.py setup benchmarks/results/NEW-FINAL-AGGREGATION
"$BENCH_PYTHON" benchmarks/generax/final_aggregation_study.py run benchmarks/results/NEW-FINAL-AGGREGATION
"$BENCH_PYTHON" benchmarks/generax/final_aggregation_study.py analyze benchmarks/results/NEW-FINAL-AGGREGATION
"$BENCH_PYTHON" benchmarks/generax/final_aggregation_verify.py benchmarks/results/NEW-FINAL-AGGREGATION
"$BENCH_PYTHON" benchmarks/generax/final_aggregation_profile.py benchmarks/results/NEW-FINAL-AGGREGATION
"$BENCH_PYTHON" benchmarks/generax/final_aggregation_returns.py run benchmarks/results/NEW-FINAL-AGGREGATION
"$BENCH_PYTHON" benchmarks/generax/final_aggregation_returns.py analyze benchmarks/results/NEW-FINAL-AGGREGATION
"$BENCH_PYTHON" benchmarks/generax/fair_compare.py --aioi build-final-aggregation/aioi
```

再現はfresh directoryを使い、timed runにbuild／test／auditを重ねない。
凍結sourceやbuildを更新した再実験は別protocolで記録する。
次の改善候補は独立LUの複数右辺のbatch処理と、根候補間の方向別inside再利用。
今回これらは未実装。1000種・1000葉のML収束、1000種・10000葉受入、
native期限／メモリ上限／checkpoint-resume、512を超える深い入力木は未達。
AA／CODON推論・dated DTL等の未対応範囲は [implementation status](implementation_status.md) に従う。
モデルfallback、検証省略、publication、remote作成、pushは行っていない。
