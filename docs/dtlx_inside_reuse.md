# root/inside評価の計算再利用・速度・1000葉への拡張

2026-10-13。DTL率再利用版`47a3695`を固定し、M3/M4/M6のroot/inside評価を
改善する。DTLX/X1、コピー係数、検出・起源・ascertainment、optimizer、
候補選択・順序・評価課金、MSC offの条件は維持する。

## 実装

- 毎回のcanonical部分樹文字列を、種leaf IDと子の構造IDの組で置き換える。
  ハッシュ値だけの一致や近似を用いない。構造は旧文字列と同じunorderedな
  mapped topologyの同値類だが、数値joinの左右の演算順は変更しない。
- node配列・root・ordered child IDs・mapped leafを検査し、同じlayoutなら
  postorderと構造planをη/枝長の変更をまたいで再利用する。再根付け、NNI/SPR、
  NodeIdの再割り当て、mapped種の変更ではplanを再構築する。gene labelが
  変わってもmapped種が同じならDTL依存範囲は同じ。種樹・quality・mapping・
  起源・率はbackendの固定状態で、別rate generationの数値状態は混用しない。
- F（X適用済みinside）とraw Bは別の数値tokenとcache。cached stateはimmutable
  shared ownerで保持し、F hit/raw hit/仮想NNI項をvectorコピーなしで読む。
  cache clearの途中もローカルownerが数値状態を保持し、dangling referenceを
  作らない。重みのlog/exp、項の加算・normalization順は旧経路のまま。
- canonical shape internerはweak。liveの親は子shapeを保持し、退避後に使われ
  なくなった候補は解放される。weak metadataが8192entryを超えたplan再構築時に
  expired entryを掃除する。8192は掃除開始点で、live metadataの上限ではない。
- 数値cacheは4096entry/64MiBの**旧canonical文字列相当の会計**で退避する。
  旧版と同じ退避タイミングにして、過去のcached operandの由来による丸め差を
  保つ。実keyは固定サイズ。これは実RSS上限ではない。`working_memory_bytes()`
  はplan・shape metadataの会計も追加する。率fitの追加retired4MiB上限は従来の
  active/incumbent/context/transientを含まない。モデルのメモリ上限機能は未実装。
- native constructorの`reuse_inside=false`で旧文字列・コピーの経路を残す。
  `optimized=false`の独立dense/full再計算も旧経路。with_parametersは選択を
  保持する。新しいCLI選択肢やfallbackモデルは導入しない。

根付きX1を配列尤度の再根付け不変性で代用せず、各候補のDTLXを評価する。
全root候補treeの生成と、未訪問率のdense有限性certificateは今回の変更外。

## 検証とnative依存

最終Release/reference CTest **28/28**、ASan/UBSan native **20/20**成功。
新suiteは**160,300 checks**、10,000 move/root/SPR/rollback sequence。
旧optimized経路とlikelihood・bilinear数・cache hit/clear/entry/byteがexactに
一致した。η0/1/連続値、DL/DTLX、検出.2/1、crown/uniform、枝長、再parse、
mapped-equivalent label、mapped種変更、escaped species label、rate clone、
64回の退避を検証。topology build29,313/reuse10,787を実際に通過する。
独立dense再計算も継続し、既存全潜在H和/Neumann/dense/10,000 sequence move/
rate fit・部分予算の試験も通過した。原本は変更しない。

reference/benchmark/test-off独立Release buildはPythonを探さない。
clear environment/unavailable PATHの80trial auto-DTLX smokeは期待どおりexit6。
通常CLIはC++20/BEAGLE/OS runtimeだけで動作し、Python/msprime/SciPy/DendroPy/
macOS libprocの利用は開発用データ生成・測定・監査に限る。

## 凍結比較

新seed2026121501、16独立family/104入力。pure-X1 4、DTLX 8、MSC対照4。
真値η0/.15/.3/.6、100/500sites、同じNJ初期樹。MSCにη真値を与えない。
旧cohort/buildは上書きしない。source/binary/library/original hashとsnapshotを
生成前に凍結する。Apple M2 Max/1thread、方法順を交替し主計測は直列。

同評価allowance60,000にはsearch59,971、dense final verification1、parameter
診断最大28を含む。同2.0s予算は2反復、両版共通の256/1024/4096/16384/
65536/262144のrestart portfolio。初期化・全fit/search・最終検算・診断・出力・
restart・打ち切りも課金し、出力と検算を終えた最高objectiveのstateを選ぶ。
cleanup20ms。収束時は早期終了。開発用portfolioでありnative time-limit/resume
ではない。未出力の途中incumbentは回収できない。精度差は独立familyを単位に
5000 paired bootstrapで評価し、η/site/timing replicateを別標本にしない。

38固定case×2版。8/16、32/32、50/100、128/128、8/1000、50/1000、512/512、
1000/1000 species/gene、balanced/ladder、JC100sites。
inside kernelはη0/.3/1/.3の4評価、root-profileは全候補treeを生成した上で、
32genes以下8根/以外4根へ実root/η optimizerを適用する。profile予算は128genes
以下32trial/それ以上8trial。固定樹のrate-fitは100genes以下。1warmup、100genes
以下3sample/以外1sample、process30s cap。成功値とchecksum・root状態・試行数
を比較し、timeoutの未出力値を補完しない。固定kernelに真値精度は主張しない。

1000葉CLI補助実験は種数8/50/1000×balanced/ladder×fixed/MLの12case×2版。
32search trial/1round/60s watchdog、全root/NNI/候補refinement1/root-support off。
固定率.02/.01/.3、固定η.3またはauto。native生成した同じtree/alignment/qualityを
実CLIへ渡す。parser制限・watchdog・部分返却・全推論収束を区別する。

メモリは`/usr/bin/time -l`のwait4によるprocess peak RSS。期限にはwrapperの
所有childだけを止め、wrapperを残してreap/ピーク出力する。sampling threadは
追加せず、時間portfolioでは未採用・中断を含む全childの最大RSSを使う。
resource回収の失敗は欠測として保持する。cache会計・native自己記録RSS・
external全process peakを区別する。

## 結果

同評価allowanceの208runは154success/54partial。**104組すべてでmodel・推定値・
樹形・score・search・科学的diagnostics・traceがexactに一致**した。
実wallのmedian paired ratioは**0.955933**（約4.41%短縮）、family geometric
ratioは**0.953700**、95%CI**[0.944216,0.962804]**。partial返却も含む。
backend/cacheのoperational counterだけは一致条件から除く。

2秒の416portfolio/2,138childはすべてverified incumbentを返し、記録overrun0。
実elapsed平均は旧0.875934s/新0.858155s、最大旧1.988900s/新1.984695s。
早期収束したものは2秒未満で終了する。

|同2秒のfamily平均|旧版|再利用版|新−旧の95%CI|
|---|---:|---:|---:|
|η MAE（真値既知12family）|0.241021|0.239601|[-0.003965,0]|
|unrooted normalized RF（全16family）|0.116185|0.116415|[0,0.000689]|
|quartet error（全16family）|0.054913|0.055291|[0,0.001134]|
|joint objective（全16family）|-2438.316521|-2438.248719|[0,0.184381]|

objectiveは208対のうち4改善/204同値。η誤差は192対のうち2改善/190同値。
RFは1悪化/207同値。ηは微改善し、樹形は微悪化した点推定だが、CIは0を含み、
精度優位を確立していない。尤度で選ぶstateが真値に近づくとは限らない。

![速度と同時間精度](figures/dtlx_inside_reuse.png)

process RSS中央値は同評価**6.477→6.984MiB**、同時間全portfolio最大の中央値
**6.406→6.930MiB**。paired median ratio1.0893/1.0814。family平均の増分は
0.8676MiB（CI[0.5814,1.1593]）/0.8333MiB（CI[0.5575,1.1034]）。
小familyではshape/weak metadataとshared ownerの追加分が現れ、メモリ低減を
主張しない。大規模のコピー削減は条件によってこれを上回る。

固定76processは68success/8timeout。共通完了の**34/38caseでchecksum・
fit評価数・科学的diagnostics・root/η状態と評価数がexactに一致**。
大きい場合は1sampleだけなので、個別値は記述的比較である。

|固定work、species/gene、形状|旧sample→新sample(s)|比（新/旧）|
|---|---:|---:|
|inside8/1000 balanced|0.003090→0.001768|0.5723|
|inside8/1000 ladder|0.021982→0.012716|0.5785|
|root-profile50/1000 balanced|0.912160→0.831372|0.9114|
|root-profile50/1000 ladder|3.290229→3.266706|0.9929|
|root-profile512/512 balanced|14.104395→14.233614|1.0092|
|inside1000/1000 balanced|10.101552→10.921087|1.0811|

1000/1000balancedのinsideは約8.1%遅い。root-profile512ladder、1000balanced/
ladder、inside1000ladderの4caseは両版とも30s timeout。未完の値を成功として
扱わない。単純な固定rate-fit6caseのratioは0.9170..1.0146で一様改善ではない。

固定workの全process RSSも一様には減らない。inside8/1000ladderは
**16.078→5.641MiB**、root-profile50/1000balancedは**521.328→420.797MiB**、
同ladderは489.516→390.047MiB。inside1000balancedは207.906→186.734MiB。
一方root-profile512balancedは193.188→221.766MiBへ増える。warmupを含む
processのピークであり、単独CLIの値と混同しない。

## 1000葉の到達範囲

通常の予算付きCLI24processは**8partial/4timeout/12input failure**。
8/50speciesのbalanced各fixed/ML4caseは、32search trial後の検算済み状態を
返し、**4対すべてで科学的state/traceがexactに一致**。固定はtotal33、MLは
total58（診断25を含む）。ただしbranch更新3回で予算を使い、root_candidates0。
root探索やη推定の収束を達成したとは呼ばない。

|通常CLI、1000gene balanced|旧wall→新wall(s)|旧RSS→新RSS(MiB)|
|---|---:|---:|
|8species fixed|0.0524→0.0514|39.875→40.188|
|8species ML|0.0673→0.0618|40.797→40.734|
|50species fixed|0.2129→0.3429|43.766→44.047|
|50species ML|0.6394→0.4902|49.641→47.781|
|1000species fixed|両版60s timeout|288.141→302.766|
|1000species ML|両版60s timeout|288.906→302.391|

全ladder6case×2版は既存のNewick512-depth制限によりexit2。native kernelは
同じ深さを直接構築できても、CLIがその入力を受け付けるとは言えない。
1000species/1000geneの通常CLIは固定率でも60秒以内にverified出力を返せない。

通常CLIのroot_candidates0を確認した後、同じ凍結balanced入力で両版共通の
**branch-optimization off/fixed率・η/32trial**のroot-only補助計測を追加した。
条件とhelper hashは計測前に別protocolへ固定し、精度や速度を基準に選ばない。
6processのうち4partial/2timeout。8/50speciesはroot候補count32、root move1、
final dense検算済みtotal33の部分状態を返し、**2対ともstate/trace exact**。

|root-only、1000gene balanced|旧wall→新wall(s)|旧RSS→新RSS(MiB)|
|---|---:|---:|
|8species|0.4368→0.4179|396.141→395.203|
|50species|0.6972→0.6012|402.344→399.359|
|1000species|両版60s timeout|526.375→501.375|

全候補treeを保持する現状では、1000葉・少数種でもroot prefixに約400MiBが
必要。固定kernelの多η/warmupではコピー削減によるRSS差がより大きい場合も
あるが、実CLIの低減幅は小さい。全根・全率・ηの探索収束、1000species/
10000gene受け入れは未達。現実的な拡張には、候補生成の逐次化、根の依存plan
更新、有限性certificate、独立dense最終検算の費用をさらに扱う必要がある。
最終検算の負担は実装から分かる課題で、timeoutの途中phaseを測定したとは
主張しない。

## 独立監査と保存

独立監査は2,268record契約/課金/monotonicity、416選択、1,248DendroPy RF、
118unique-stateのSciPy sequenceと旧`d70679f`dense/raw DTLX replayを確認。
最大誤差sequence1.18e-11/dense score1.82e-12。2,452processのRSSは中断を
含めstderrと一致し、416全portfolio最大値も一致、欠測0。通常1000葉の
8record/4state対、root-only4record/2state対も契約・taxa・結果一致を検査。
143source/12binary-library/416input/23original hash、原本21manifest file/
22ZIP entry、2snapshot合計286source fileのhashも一致した。

固定パラメータの診断欄がnullになる集計処理をscale実行前のpreflightで修正。
旧protocol/source snapshot、collectorだけのpatch、新snapshotをすべて保持。
推論バイナリ・入力・primary計測・計算予算は変更しない。補助profile・数値監査
はすべてtimed workの終了後、同時CPU計測を避けて実行する。

metadataで先に選んだ6入力/12processの追加profileは、科学的state/diagnostics/
traceが主比較timing-offと一致。paired inclusive phase比の中央値は
root/η profile**0.7627**、root scoring**0.6928**、reconciliation評価**0.8798**、
rate fit0.9757、run0.9706。新plan build35,040/reuse2,604を記録する。
新inside準備2.201%/再帰26.092%（各exclusive/runの6入力平均）、旧
reconciliation評価31.575%。小familyのcertificateは旧1.041%/新1.080%。
主比較の4.4%短縮と、大規模での新率certificate/最終検算の問題を区別する。

## 再現と保存

CMake3.31.8、Apple clang/C++20/O3/arm64/macOS27 SDK。旧coreへの共通kernel
linkは`git archive 47a3695 include`の旧headerを使い、現行headerと混ぜない。
凍結buildを再実行して上書きしない。今回実行したbuild/test：

```sh
CMAKE=.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake
CTEST=.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/ctest
BENCH_PYTHON=/opt/benchmark/python/bin/python3
export PYTHONPATH=/opt/benchmark/user/repos/aioi/.bench-deps/dtlx-python:/opt/benchmark/user/repos/aioi/.bench-deps/python
"$CMAKE" -S . -B build-inside-reuse -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_ENABLE_REFERENCE_TESTS=ON -DAIOI_BUILD_BENCHMARKS=ON \
  -DPython3_EXECUTABLE="$BENCH_PYTHON"
"$CMAKE" --build build-inside-reuse -j 8
"$CTEST" --test-dir build-inside-reuse --output-on-failure -j 8
"$CMAKE" -S . -B build-inside-sanitize -DCMAKE_BUILD_TYPE=Debug \
  -DAIOI_ENABLE_SANITIZERS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BUILD_BENCHMARKS=ON
"$CMAKE" --build build-inside-sanitize -j 8
ASAN_OPTIONS=halt_on_error=1:detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 \
  "$CTEST" --test-dir build-inside-sanitize --output-on-failure -j 8
"$CMAKE" -S . -B build-inside-native -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BUILD_BENCHMARKS=OFF -DBUILD_TESTING=OFF
"$CMAKE" --build build-inside-native -j 8
```

新しいdirectoryへの再実行：

```sh
"$BENCH_PYTHON" benchmarks/generax/inside_reuse_study.py setup --directory benchmarks/results/NEW-INSIDE
"$BENCH_PYTHON" benchmarks/generax/inside_reuse_study.py run --directory benchmarks/results/NEW-INSIDE
"$BENCH_PYTHON" benchmarks/generax/inside_reuse_study.py scale --directory benchmarks/results/NEW-INSIDE
"$BENCH_PYTHON" benchmarks/generax/inside_reuse_study.py analyze --directory benchmarks/results/NEW-INSIDE
"$BENCH_PYTHON" docs/validation/inside_root_scale.py benchmarks/results/NEW-INSIDE
"$BENCH_PYTHON" docs/validation/inside_reuse_audit.py benchmarks/results/NEW-INSIDE
"$BENCH_PYTHON" docs/validation/inside_reuse_profile.py benchmarks/results/NEW-INSIDE
"$BENCH_PYTHON" docs/validation/inside_reuse_figure.py benchmarks/results/NEW-INSIDE
```

凍結rawは`benchmarks/results/inside-reuse-heldout/`（git ignored）へ保持。
git管理する[protocol](validation/inside-reuse-protocol.json)、
[analysis](validation/inside-reuse-analysis.json)、
[root-only protocol](validation/inside-root-only-protocol.json)、
[root-only結果](validation/inside-root-only-analysis.json)、
[独立監査](validation/inside-reuse-verification.json)、
[追加profile](validation/inside-reuse-profile-serial.json)、
[native smoke](validation/inside-native-smoke.json)、
[保持・hash照合](validation/inside-reuse-preservation.json)を参照。
analysis要約では巨大なphase配列を省き、kernelのnative自己記録RSSと
external全process peakを分けて保存する。元のログ・中断結果・2source snapshot・
collector修正前protocol/patchを残す。全raw hashは`result-sha256.json`。

native時間/メモリ制限、checkpoint/resume、1000species/10000gene受け入れ、
全datatypeと配布T-B01..08は引き続き未達。公開・remote作成・pushは行わない。
