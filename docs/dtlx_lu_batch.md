# 独立最終検証のLU代入・残差確認のバッチ処理

2026-10-14。旧版は凍結した `build-final-aggregation/aioi`（791817e）、
新版は `build-lu-batch/aioi`。M3/M4/M6の性能改善として、独立最終検証の複数右辺をまとめる。

## 実装と数値的独立性

`DenseLu` は従来のscalar解法を保持し、最大8右辺の連続tileを追加する。
LU分解・pivotの選択と順序は共通。前進／後退代入と元行列による残差確認では、
行列係数を一度読み、右辺の方向に処理する。各右辺の係数の加算順は従来通り。
残差は右辺ごとの `1e-10 * max(norm(rhs),1e-100)` で判定し、最大の右辺で小さい右辺を救済しない。
端数tileの未使用列はゼロで上書きし、1右辺はscalar解法を使う。factorizationは高速化していない。
返却ベクトルは呼び出し側が所有し、保持scratchを別の呼び出しで上書きしても変わらない。

最終検証は評価ごとに独自の依存scheduleを構築する。同じ高さの独立gene nodeを最大8ノードずつ処理し、
基本Bと内側の仮想Bを先に、依存する外側Bを次のバッチで評価する。
元の左右のoperand、X1項の和の順序、潜在Hのeligible childに基づく分母、コピー数の階乗係数を維持する。
η=1でも元のゼロ重みの基本Bを計算し、全leaf／Bの論理solve数を維持する。
raw BにXを再適用せず、clade dedup、optimized inside plan、数値cache、warm startを使わない。
新しいscheduleは同じ評価内で依存関係を管理するだけで、別評価のinsideを再利用しない。

消滅確率、subcritical certificate、hidden行列、positive recipientの初期化はscalar版と同じ。
新規sequence pruningと独立dense reconciliationによる最終照合は必須のまま。
native APIの既定は `ReferenceSolve::scalar` で、batchは独立reference経路だけに限定する。
CLIの `solver.final_reconciliation_verifier` は
`fresh_uncached_batched_dense_LU8_positive_sibling_subtree_sums` を記録する。
最適化された探索のモデル、候補順、評価課金、収束判定は変更しない。

scratchは最大 `16 * species_nodes` doublesを保持し、`working_memory_bytes` にcapacityを含める。
評価中には最大40の第一段階Bと32の外側Bを保持する。全FのO(GS)収納、dense行列・LUのO(S²)収納は残る。
owned storageの見積りと、評価中の一時値も含む外部peak RSSを区別する。

## 正しさと独立パッケージ

Release／数学参照 **32/32**、ASan／UBSan native **19/19** が通過した。
新しい **54,391 checks** はpivotを伴うsigned RHS、0／1／2／3／7／8／9／16／19列、
ゼロ、1e-280と1e100の混在、独立long-double残差、返却値の所有、scratch上書き、
shape mismatch／singular matrix拒否、balanced／ladder、同一種コピー、率／η／origin／ascertainmentを確認する。
scalar-positiveとbatched-positiveの最大log-score差は **0**、論理leaf／join solve数も一致した。
既存model testには、1～6葉・4η・4280樹形条件で、実DTLを用いた全潜在Hの前向き和との照合を追加した。
追加12組／24 CLI実行でDL／DTL／DTLX、JC／GTR+G4、rooted／unrootedとconditional root JSONも一致する。

test/reference/benchmark-off通常ビルドはPythonを探索せず、空の環境・PATH=/nonexistentで80試行auto-DTLXが
検証済みpartial（終了6）を返した。Python、msprime、DendroPy等はsimulation／audit専用で、製品から呼ばない。
build／test／native smokeの実行記録は `docs/validation/lu-batch-*.log` と `lu-batch-native-smoke.json` に保存する。

## 同じ評価回数

source／binary／dependencyを凍結した後にseed2026121901で16独立family／104入力を生成した。
pure-X1 4、DTLX 8、MSC 4、100／500sites、既知η0／.15／.3／.6、同じNJ開始、CPU1 worker。
DTLXの採用はコピー数6～24・観測種数4以上のmetadataだけに基づき、精度や不一致度で選ばない。
MSCにはη真値を割り当てない。

探索59971＋診断最大28＋独立最終検証1、計60000の共有上限。
208実行は **152 success／56 partial／0 timeout／0 failed**。
104/104組で推定値・科学状態・探索履歴・実際の評価数・木bytes・trace bytesが一致する。
final scoreは全104組で一致し、最大差0（事前の許容差1e-7）。
resource項目 `parameter_diagnostics.DTL_rate_cache_peak_accounted_bytes` は比較から除外して別記録し、
他の診断・探索項目は比較に残す。final verifierの方式識別はそれぞれ確認する。

新版／旧版のwall比は中央値 **1.003243**、family幾何平均 **1.002581**、
対応付きfamily bootstrapの探索的95%区間 **[0.997644,1.007762]**。
この小規模コホートで全体の速度優位は確認できていない。

## 同じ2秒予算

104入力×2反復×2版、416 portfolios。計数上限
[256,1024,4096,16384,65536,262144]を同じ順に再試行し、起動、初期化、fit、探索、
独立最終検証、診断、出力、中断、再起動を課金する。
時間内に完全出力した検証済み結果から、最高の自分自身のobjectiveを選ぶ。truthは選択に使わない。
416/416返却、記録overrun0。これは共有wall上限であり、実消費時間／評価回数の一致、native deadline／resumeではない。
採用出力は143 success／273 partial。子実行2176件は342 success／1760 partial／74 timeoutで、
中断した仕事の時間とRSSも含め、timeoutから結果を回収しない。

| family平均 | 旧版 | 新版 | 新−旧の探索的95%区間 |
|---|---:|---:|---:|
| η MAE（12 known-η families） | 0.219233 | 0.219233 | [0,0] |
| 正規化unrooted RF（16 families） | 0.071620 | 0.071620 | [0,0] |
| 全portfolio peak RSS MiB | 8.133362 | 8.189575 | [-0.014160,0.136108] |
| wall秒 | 0.885532 | 0.885045 | [-0.004671,0.002702] |

5000回の対応付きfamily bootstrap。η、site prefix、反復を独立familyとして数えない。
η誤差・RFは同じで、精度改善は確認されていない。小規模のメモリ削減も確認できていない。
以前の別cohortのη誤差と比較して改善を主張しない。早期収束する入力は2秒を使い切らない。

## 規模別と処理別の測定

実CLIはJC100sites、固定D=.02／T=.01／L=.3、固定η=.3、branch-off、root all、
32探索試行＋独立最終検証1、60秒watchdog。
11条件×2版＝22実行は18 partial／2 parser failure／2 timeout。
返却した9/9組で科学状態・木・traceが一致する。完了出力は終了6の部分解析で、η推定や全探索収束を意味しない。
deep1000 ladderは512 parser depthを超え、両版で入力時に失敗する。

1000種・100葉ではwall **8.533139→5.154961秒**、peak RSS **189.703→192.031MiB**。
約39.6%のwall短縮を観測したが、保持するbatch／frontierのためメモリは約2.33MiB増えている。
1000種・1000葉の固定32試行は、この測定では両版60秒timeoutだった。
より大きな規模への速度・メモリ値の外挿は行わない。

| 種／葉・形 | 旧wall秒 | 新wall秒 | 旧peak MiB | 新peak MiB | 各版status |
|---|---:|---:|---:|---:|---|
| 50／100 balanced | 0.030004 | 0.023782 | 8.047 | 8.359 | partial |
| 50／100 ladder | 0.034270 | 0.032663 | 8.188 | 8.422 | partial |
| 50／500 balanced | 0.123039 | 0.100334 | 20.547 | 21.000 | partial |
| 50／500 ladder | 0.114897 | 0.100259 | 23.406 | 22.578 | partial |
| 50／1000 balanced | 0.193104 | 0.131162 | 34.375 | 34.469 | partial |
| 50／1000 ladder | 0.007541 | 0.008661 | 2.656 | 2.656 | failed（parser depth） |
| 8／1000 balanced | 0.051866 | 0.048848 | 31.047 | 29.875 | partial |
| 100／100 balanced | 0.075991 | 0.052779 | 12.172 | 12.453 | partial |
| 500／100 balanced | 1.778992 | 0.907968 | 59.453 | 60.672 | partial |
| 1000／100 balanced | 8.533139 | 5.154961 | 189.703 | 192.031 | partial |
| 1000／1000 balanced | 60.004734 | 60.004831 | 196.812 | 196.797 | timeout |

## 検証kernelとLUの内訳

同じ新coreのscalar-positive／batched-positiveを、fresh process、同じspecies／gene shape／mapping／率／ηで比較する。
6条件×（paired warmup1＋計測2反復）、18/18組でスコア、join数、論理solve数が一致した。
下表はwarmupを除いたsetup＋scoringの内部時間中央値。sequence／探索／CLI出力は含まない。
tileの未使用列の計算も実時間に含み、実FLOP数の一致を主張しない。

| kernel 種／葉 | scalar秒 | batch秒 |
|---|---:|---:|
| 50／100 | 0.009031 | 0.003596 |
| 50／500 | 0.043891 | 0.014127 |
| 50／1000 | 0.087116 | 0.027394 |
| 100／100 | 0.038244 | 0.013649 |
| 500／100 | 1.561781 | 0.585623 |
| 1000／100 | 6.975950 | 3.485796 |

主測定とは別のcomplete opt-in profile（1000種・100葉）。以下はexclusive phase時間。
kernel run全体はscalar7.370794秒／batch3.570377秒。

| 処理 | scalar秒 | batch秒 |
|---|---:|---:|
| LU factorization（certificate＋hidden） | 2.600879 | 2.554759 |
| forward substitution | 1.025363 | 0.201726 |
| backward substitution | 1.466711 | 0.204873 |
| 元行列による残差確認 | 2.045680 | 0.382615 |
| explicit recipient（初期化） | 0.180823 | 0.179705 |
| positive recipient（join） | 0.006712 | 0.005815 |
| batch pack／unpack | 0 | 0.002096 |

代入＋残差は約82.6%短縮し、kernel全体は約51.6%短縮した。この条件の独立検証kernelで約半減を観測している。
batchではLU factorizationがrunの約71.6%を占める。factorizationを省略・近似・探索cacheから流用していない。
83 tilesに591論理右辺、最大8右辺。pivot、certificateの単一右辺、その他のscopeもraw profileに保存する。

新版の実CLI profile（同じ固定率32試行）はrun5.046472秒中final verification3.405820秒（約67.5%）。
sequence setup0.000414秒、reconciliation setup2.597065秒、scoring0.808340秒。
500種・100葉はrun0.887326秒中0.581663秒、50種・1000葉はrun0.122246秒中0.036131秒が最終検証。
これらは完了した固定率prefixのprofileであり、ML探索やtimeoutの全実行割合へ外挿しない。

## 1000種・1000葉の60秒内返却

同じbalanced topology／mappingを共有する3つのalignment seed。3独立進化familyではない。
固定木evaluate、固定率32試行root prefix、1024総計数上限MLを別母数で扱う。MLは最初のalignmentだけで1反復。
全14実行のコマンド、status、RSS、返却条件を監査した。

| 条件 | 旧版の検証済み返却 | 新版の検証済み返却 | 旧／新wall秒 | 旧／新peak MiB |
|---|---:|---:|---:|---:|
| 固定木evaluate | 3/3 success | 3/3 success | 49.423～51.931／13.807～14.779 | 271.906～302.625／293.031～307.234 |
| 固定率root prefix32 | 0/3 | 0/3 | 両版60秒timeout | 196.641～196.953／195.844～196.734 |
| ML・総上限1024 | 1/1 partial | 1/1 partial | 56.603896／46.294694 | 400.016／411.344 |

両版ともsuccess3／partial1／timeout3、failed／late／missingは各0。
返却率の改善は確認できていない。固定木評価は時間を大きく短縮するが、推定・探索収束ではない。
ML partialは初期枝長更新までの出力であり、η・樹形精度の改善や1000葉のML完了を示さない。
両版とも77 branch updates、994 search evaluations、診断と最終検証を含む実際の計数は1019。
root／topology candidates、root-eta evaluations、roundsは0である。
メモリは固定木評価の配列条件で増減し、MLの1組では約11.33MiB増えた。大規模メモリ削減は主張しない。

時間内に返った4/4旧新組でモデル／fit／探索状態／出力とscoreが一致する。
追加でevaluate-0とML-0の新しい返却状態を、凍結した従来explicit dense版
`build-solver-layout/aioi` で再評価し、score差0を確認した。
これらの追加2件は180秒の診断watchdogであり、主測定の時間・返却率に混ぜない。
元の14件のstatusとstdout／stderr／RSSを保存する。

## 保存と残る範囲

raw資料、source snapshot、全コマンド、出力、partial、timeout、profileは
`benchmarks/results/lu-batch-heldout/`。compact証拠は `docs/validation/lu-batch-*`。
独立監査はschema／budget／trace2310、DendroPy RF1248、実process RSS2442（中断を含む）、
portfolio最大416、大規模prefix18、source186／binary10／input464／original23 SHAを確認した。

共通固定回帰112入力／20familyの[5手法表](five_method_comparison.md)を、実際の新版で更新した。
GeneRax DL／DTL224件は完全一致execution keyと出力inventoryを検証して再利用し、
aioi DL／DTL／DTLX336件は新規測定。全560 success、partial／failed／timeout／missing／lateは各0。
全336 native組で科学状態／木／traceが旧版と一致し、score最大差0。
RFは .1300／.0981／.1336／.1046／.0866、family平均wall秒は .1847／.1917／.2969／.2983／.9142。
この固定回帰コホートのRF・η誤差は変わらず、新規heldoutでの全手法優位は主張しない。
共通60秒上限の比較であり、同じ実消費時間やGeneRaxとの同じ尤度評価回数の比較ではない。

GeneRax原測定は2026-10-13 17:18:28～17:19:23 JST、新aioiは2026-10-14 06:23:22～06:26:28 JST。
記録OSはmacOS27.0.1 arm64、CPU Apple M2 Max、1 worker、同collector／入力／設定。
負荷・熱状態の一致は保証できない。cache再実行は560/560再利用、追加inference0、
keys／status／metrics／wall／RSSは同じ。独立auditはRF1120／native schema336／GeneRax契約224／inventory560。

元bundle21 manifest files／22 ZIP members、以前のroot19627／five-cache14000／solver19878／
positive-aggregation20101ファイルのinventoryを検証し、今回20256ファイルのinventoryも保存した。
再集計・Markdown表・hashの最終確認は [delivery verification](validation/lu-batch-delivery-verification.json)。
以前のcohort、build、表、タイムアウトを上書きしていない。

## 再現コマンド

```sh
CMAKE=.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake
CTEST=.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/ctest
BENCH_PYTHON=/opt/benchmark/python/bin/python3
export PYTHONPATH="$PWD/.bench-deps/dtlx-python:$PWD/.bench-deps/python"
"$CMAKE" -S . -B build-lu-batch -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_BEAGLE_SOURCE_DIR="$PWD/build-inside-reuse/_deps/aioi_beagle_source-src" \
  -DBUILD_TESTING=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON -DAIOI_BUILD_BENCHMARKS=ON \
  -DPython3_EXECUTABLE="$BENCH_PYTHON"
"$CMAKE" --build build-lu-batch -j 4
"$CTEST" --test-dir build-lu-batch --output-on-failure
"$BENCH_PYTHON" benchmarks/generax/lu_batch_study.py setup benchmarks/results/NEW-LU-BATCH
"$BENCH_PYTHON" benchmarks/generax/lu_batch_study.py run benchmarks/results/NEW-LU-BATCH
"$BENCH_PYTHON" benchmarks/generax/lu_batch_study.py analyze benchmarks/results/NEW-LU-BATCH
"$BENCH_PYTHON" benchmarks/generax/lu_batch_verify.py benchmarks/results/NEW-LU-BATCH
"$BENCH_PYTHON" benchmarks/generax/lu_batch_profile.py benchmarks/results/NEW-LU-BATCH
"$BENCH_PYTHON" benchmarks/generax/lu_batch_returns.py run benchmarks/results/NEW-LU-BATCH
"$BENCH_PYTHON" benchmarks/generax/lu_batch_returns.py analyze benchmarks/results/NEW-LU-BATCH
"$BENCH_PYTHON" benchmarks/generax/fair_compare.py --aioi build-lu-batch/aioi
```

再現時はfresh directoryと対応する凍結source／binaryを使う。
timed runとbuild／test／auditを重ねない。新しい実装・scope・timing epochは別protocolで記録する。
1000種・1000葉のML収束、1000種・10000葉受入、deep>512入力、native時間／メモリ制限、
checkpoint／resumeは未達。次の候補は、支配費用となった独立LU factorizationと根候補間の方向別inside再利用。
これらは今回実装していない。モデルfallback、publication、remote作成、pushは行わない。
