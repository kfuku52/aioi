# DTLXの根側部分尤度と依存キーの再利用

2026-10-13。MSC正則化は保留し、DNAの枝尤度準備だけを改善した。
DTL/X1の確率核、ML目的関数、η・率・枝長の最適化、候補枠、評価回数の
課金は変更していない。**同じ評価上限の104入力で結果・探索ログが完全一致し、
解析全体の対応時間比median0.782989（約21.7%短縮）を得た。**
同じ2秒上限でηとRFは少し改善したが、family bootstrap区間は差0を含む。
速度改善は確認でき、精度優位は追加の独立familyでの確認が必要。

## 実装

`src/sequence/likelihood.cpp`の部分樹文字列を、各ノードの正確な依存tuple
と単調増加する64bit tokenへ置き換えた。内部ノードのtupleは子のtoken、
子枝長のdouble bit列、演算順を保持する。葉は固定alignmentのtaxon index。
ハッシュ衝突に依存せず、rollback、ノード数変更、モデル変更でもtokenを
再使用しない。BEAGLEのbuffer配置変更では従来どおりそのcacheを無効化する。
同一taxon labelのlookupとpostorderの重複作成も減らした。

根側の計算は、親から到着したmessageと、兄弟のinside・枝長を掛けた
messageに分け、必要な根から枝へのpath上だけ更新する。根での初期値は
置換モデルの定常頻度。兄弟側更新には親message token、兄弟inside token、
兄弟枝長のbit列を、下向き伝播にはそのmessage tokenと自分の枝長を使う。
profileする枝自身の長さは、その枝を通過する前の根側messageに含めない。
したがって枝長trialから独立な根側部分を再利用できる。

乗算、和、最大値によるnormalization、log scaleの加算順は維持した。
Q・頻度・Gamma/+I変更時はmatrix/inside/messageを無効化する。
完全再計算経路`SequenceLikelihood(..., false)`には、従来の根までの
逐次計算を残した。opt-in profilerには`outside_messages`と`outside_reused`
を追加し、要求されたpath hop数と実際のmessage計算数を区別する。

依存metadataはO(G)、数値messageは必要になった各ノード当たり最大2組で
O(G × 圧縮pattern数 × ASRV category数)。探索履歴数に比例して増えるmapは
作らない。一方、各呼び出しでO(G)の依存確認とO(depth)のpath確認は残る。
message用メモリが増えるため、短いbalanced treeではRSS増加があり得る。
これは解析全体のメモリ上限や大規模推論の受け入れ保証ではない。

## 正確性・実行環境

Release/reference CTest **26/26**、ASan/UBSan native **18/18**成功。
model testは**77,874 checks**。既存10,000回のSPR/root/length/rollback/Q/ASRV
変更に、inside/outside/log scales/係数の完全再計算とのbit単位一致を追加した。
別の境界試験は0/1e-12/0.1/10の枝長、ambiguity、Gamma/+I、極端な短枝、
枝自身・根の長さ変更、兄弟更新、全根、ノード再割当て、ノード数変更、
葉label交換、置換モデル変更と実際のcache hitを確認する。

追加試験の初回には、Newick再parse後に古いNodeIdで葉labelを交換する
試験側の誤りがあった。葉labelからIDを選び直して修正した。初回ログと
最終ログを保持する。macOSでは対応するASan設定
`halt_on_error=1:detect_leaks=0`とUBSan `halt_on_error=1`を使用した。

reference/benchmark/testをoffにした独立ReleaseビルドはPythonを探さない。
`env -i PATH=/unavailable`でauto-DTLXの80-evaluation解析を実行し、期待した
部分結果のexit6を得た。製品はC++20、BEAGLE、OS/runtimeのみ。
数学Pythonとmsprime、SciPy、DendroPyは開発用比較・監査だけで使う。
downloaded original21-file manifestとZIPの照合は独立監査に含める。
T-B01..08の全面的な配布監査、checkpoint/resume、他datatypeや
1000species/10000geneの受け入れを新たに達成したとは主張しない。

## 事前固定した比較

基準は凍結した`6b0ce77`の`build-timing/aioi`、改善版は
`build-sequence-reuse/aioi`。source snapshot、binary/library、original hashesを
新しいseed **2026121301**のデータ生成前に固定した。
**16独立family・104入力**：pure-X1 4family、DTLX 8family、MSC対照4family。
既知ηは0/.15/.3/.6、100/500 sites、NJ初期樹。MSCにはηの真値を置かない。
8/16種、DTLXには6..24 copiesかつ4以上の観測種という生成側の条件だけを
使い、結果やdiscordanceによる選別を行わない。MSC対照は2人口サイズと
balanced/ladder形状。単一Apple M2 Max上、1thread、入力・反復ごとに方法順を
交替し、測定は直列。MSC誘導・η penaltyはoff。

同じ評価上限は**総60,000**、探索59,971＋最終dense verification1＋
条件付きparameter diagnostics最大28。100rounds、SPR5/K24/all roots、
root support off、60s process watchdog。部分結果もすべて残す。
樹・model・score・search・parameter diagnostics・traceの完全一致を検査する。

同じ時間上限は**2.0s・2反復**。両版とも256/1024/4096/16384/65536/262144
という同じ総評価上限列を、同じ入力から順に実行する。各実行は初期化、
モデルfit、探索、最終検証、診断と通常出力まで行う。時間内に検証・出力が
完了したincumbentのうち、実際のjoint objectiveが最大の結果を採用する。
同点は先の結果。convergenceで終了し、期限には実行中のchildを打ち切る。
初期化のやり直しと打ち切った仕事も時間に含め、無課金のpilotは使わない。
cleanup用20msを確保し、実際のelapsedとoverrunも記録する。

この共通portfolioは既存CLIをそのまま比較する開発用の時間制限であり、
製品のgraceful `--time-limit`やresumeの実装ではない。中断したchild内の
未出力のbest treeは回収できない。原データ生成と事後の精度計算・数値監査は
両版とも計算予算の外。family内でη/siteと2反復を平均してから、独立family
を単位とする5,000回のpaired bootstrapを使う。

固定workloadは36case：32/32、50/100、128/128、128/1000、512/512、
1000/1000 species/genes、balanced/ladder、JC100sites、一部GTR+G4 500sites。
同じ固定樹の全枝profileと、各枝を順に.051へ変更しBEAGLEで確認する
coordinate workloadを分ける。1warmup、128genesまでは3測定反復、それより
大きいものは1反復、30s cap。native treeを直接作り、CLIの512 nesting制限を
変更しない。両版のkernel driverは同じsourceを各版のheader/coreとlinkする。

## 結果・原データ

同評価上限は**208実行、160 success/48 partial**。
**104対すべてで樹・推定値・スコア・評価回数・parameter diagnostics・
探索traceが完全一致**した。η MAE0.235149、全familyの正規化unrooted
RF0.092590も両版同じ。局所探索・有限予算の部分結果を含む。
対応wall ratio median **0.782989**、family幾何平均 **0.742364**、
95%区間 **[0.668611,0.791598]**。中央値で21.7%、family平均で25.8%の
短縮である。入力規模やfamilyの重みが異なる指標を混同しない。

同時間上限は**416 portfolio、2,120 child実行**。すべてverified resultを
返し、記録されたoverrunは**0**、最大elapsedは両版とも2s未満。
208 paired input/replicateのうち、objectiveは15改善/193同じ、悪化0。
採用したcheckpoint上限は15対で大きくなり、193対で同じ。
known-η192対でη errorは10改善/182同じ、RF208対で3改善/205同じ。
これらを独立反復数として信頼区間へ入れず、family内で平均する。

| 2秒上限のfamily平均 | 基準 | 改善版 | 差（改善版−基準）、95%区間 |
|---|---:|---:|---:|
| η MAE、known-η12family | 0.260142 | 0.248977 | −0.011164 [−0.025748, 0] |
| unrooted RF、全16family | 0.094078 | 0.093033 | −0.001045 [−0.002833, 0] |
| η MAE、pure-X1 4family | 0.229339 | 0.198971 | −0.030368 [−0.060737, 0] |
| η MAE、DTLX 8family | 0.275543 | 0.273980 | −0.001563 [−0.004688, 0] |
| RF、MSC対照4family | 0.244231 | 0.244231 | 0 [0, 0] |

速くなって同じ時間内に先まで到達する例はあるが、精度差は少数familyへ
集中する。ηの識別性、短い配列、率・根・樹形との交絡、モデル不一致を
このcache変更で解決したとは言えない。高いobjectiveを真値への近さと
同一視せず、η/RFを別に測った。2秒portfolioの結論を他の時間上限や
native resume、独立多startへそのまま一般化しない。

![Measured speed and equal-time errors](figures/dtlx_sequence_reuse.png)

固定kernelは**72実行、68 success/基準4 timeout**。改善版は全36case完了。
両版が完了した**32対はchecksumとedge/full BEAGLE errorが完全一致**し、
全成功caseが既存1e−7 toleranceを満たす。timeoutの基準sample medianや
速度倍率は作らない。下表の単位は秒、warmupを除く同じworkloadのmedian。

| species/genes、shape、model/sites | 固定全枝：基準→改善 | 逐次枝更新：基準→改善 |
|---|---:|---:|
| 50/100 balanced JC/100 | .013206 → .002892 | .027220 → .009496 |
| 50/100 balanced GTR+G4/500 | .115948 → .031017 | .168537 → .074426 |
| 50/100 ladder GTR+G4/500 | .812843 → .031618 | 1.224389 → .351508 |
| 512/512 balanced JC/100 | .239242 → .026157 | .629299 → .180669 |
| 512/512 ladder JC/100 | 3.660856 → .033107 | 7.539002 → .734897 |
| 1000/1000 balanced JC/100 | .870124 → .071889 | 2.745088 → .632190 |
| 1000/1000 ladder JC/100 | 基準30s process cap、改善.097367 | 基準30s process cap、改善2.930728 |

30s capは初期化＋warmup＋全測定反復を含み、単一枝更新の時間ではない。
1000葉ladderはnative kernelで作成した。既存CLI parserの512 nesting制限、
全根/候補のDTLX計算、dense rate certificationなどは改善していないため、
大規模解析全体の完走を保証しない。

メモリには交換条件がある。50/100 balanced GTR+G4の固定全枝はpeak RSS
約36.9→64.3MiB、同ladderは55.9→100.7MiB。
1000 balanced JCの固定全枝は28.6→40.5MiB。
一方512 ladder JCの逐次更新は、深い依存文字列を除いた効果もあり
73.8→22.1MiB。peakには同じwarmupと反復を含む。RSSの低下を全条件に
一般化せず、site/category数が大きい場合にはmessage保存量が課題となる。

6入力を生成metadataだけで選んだ追加profileの**直列再測定12実行**は、
全て主比較の未profile state/traceと完全一致した。
median inclusive time ratioはnative_prepare **.707453**、edge_outside
**.257871**、edge_prepare **.332812**、branch_optimization **.503751**。
改善版のoutside実計算29,189、再利用141,886を観測した。
最初の追加profileは事後SciPy監査と重なったため、`profiles/`へ保持し、
速度判断には使わない。監査終了後の`profiles-serial/`だけを上記の値に使う。
これは6選択例の処理別診断であり、主比較のfamily速度区間とは別である。

独立監査は**2,251 recordのschema/予算/単調trace、416 portfolioの選択規則、
2,120 child、104 exact-state pairs**を確認した。
624 equal-work/selected記録に対してDendroPy RF1,248 checks、重複を除く
**126推定状態**にSciPy独立pruningと凍結`d70679f`のdense raw DTLX replayを
実施した。最大sequence error **9.09e−12**、最大dense score error
**9.09e−13**。139source/12binary-library/380input/23original hashes、
original21 manifest files・22ZIP entriesも一致した。
未完了・timeoutを削除せず、事後監査の費用をaccuracy budgetへ混ぜない。

versioned evidenceは`docs/validation/sequence-reuse-{protocol,analysis,
verification,profile-serial}.json`、build/test/監査ログとこの図のPNG/SVG。
生データ、command/stdout/stderr、source snapshot、全checkpoint、失敗も
`benchmarks/results/sequence-reuse-heldout-v2/`に保持する。
生成前にoriginal SHAファイルのパスを誤って指定した最初のsetupは、空の
`sequence-reuse-heldout/`と初回ログを残した。データ生成や精度分析の前に
修正してv2を凍結した。公開、remote作成、pushは行っていない。

## 再現

今回実行したRelease/referenceとsanitizerの主要commandは以下。
これは実行記録であり、凍結済みbuildを上書きする再実行には使わない。
新しい検証には別のbuild名を選ぶ。実ログは`docs/validation/sequence-*.log`。

```sh
CMAKE=.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake
CTEST=.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/ctest
BENCH_PYTHON=/opt/benchmark/python/bin/python3
PYTHONPATH=/opt/benchmark/user/repos/aioi/.bench-deps/dtlx-python:/opt/benchmark/user/repos/aioi/.bench-deps/python
export PYTHONPATH
"$CMAKE" -S . -B build-sequence-reuse -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DPython3_EXECUTABLE="$BENCH_PYTHON"
"$CMAKE" --build build-sequence-reuse -j 8
"$CTEST" --test-dir build-sequence-reuse --output-on-failure -j 8
"$CMAKE" -S . -B build-sequence-sanitize -DCMAKE_BUILD_TYPE=Debug \
  -DAIOI_ENABLE_SANITIZERS=ON -DAIOI_BUILD_BENCHMARKS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF
"$CMAKE" --build build-sequence-sanitize -j 8
ASAN_OPTIONS=halt_on_error=1:detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 \
  "$CTEST" --test-dir build-sequence-sanitize --output-on-failure -j 8
"$CMAKE" -S . -B build-sequence-native -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BUILD_BENCHMARKS=OFF -DBUILD_TESTING=OFF
"$CMAKE" --build build-sequence-native -j 8
```

既存の凍結build・cohortを上書きせず、新しい出力directoryを使う。
開発用Pythonへの絶対PATHと、依存ライブラリへの絶対PYTHONPATHを設定する。

```sh
PYTHONPATH=/opt/benchmark/user/repos/aioi/.bench-deps/dtlx-python:/opt/benchmark/user/repos/aioi/.bench-deps/python
export PYTHONPATH
BENCH_PYTHON=/opt/benchmark/python/bin/python3
"$BENCH_PYTHON" benchmarks/generax/sequence_reuse_study.py setup --directory benchmarks/results/NEW-SEQUENCE
"$BENCH_PYTHON" benchmarks/generax/sequence_reuse_study.py run --directory benchmarks/results/NEW-SEQUENCE
"$BENCH_PYTHON" benchmarks/generax/sequence_reuse_study.py analyze --directory benchmarks/results/NEW-SEQUENCE
"$BENCH_PYTHON" docs/validation/sequence_reuse_audit.py benchmarks/results/NEW-SEQUENCE
"$BENCH_PYTHON" docs/validation/sequence_reuse_profile.py benchmarks/results/NEW-SEQUENCE
```

root-side reuseを含まない基準coreには、現行headerを混用しない。
`git archive 6b0ce77 include`で基準headerを別build directoryへ展開し、
`benchmarks/timing_scaling.cpp`をそのheaderと凍結`build-timing/libaioi_core.a`、
同じBEAGLE libraryへlinkする。Release C++20/O3、同じarchitecture/SDKを使う。
source/headerのABIを揃えた共通kernelが必要な点に注意する。
