# DTL率更新の計算再利用・速度・メモリ

2026-10-13。前回の根側尤度・依存キー再利用版`de4797f`を基準に、
DTL率fitの再構築と作業領域を改善した。M3の確率核、コピー係数、検出確率、
起源、ascertainment、η prior、M4のoptimizer・候補枠・評価課金は維持する。
MSC正則化・局所MSC誘導はoffのまま。

## 実装と依存範囲

- 同じ率を再訪したときに、extinction、有限性certificate、hidden coefficients、
  同じ率のLU/inside状態を再利用する。backendを別の率へ書き換えない。
  率keyはD/T/Lのdouble bit列で、近似・丸め・warm startを用いない。
- 使用中のtrial backend1件は従来と同じく保持する。追加のretired backendは
  最大3件・会計上4MiBに制限し、LRUで追い出す。合計4slot。
  追加保存の上限にactive/current incumbent、immutable context、構築中の
  transientやallocator分は含めず、解析全体のRSS上限とは呼ばない。
- scalarスコアは率・ηのbit列で最大512件。同じ演算順のmapped gene topology
  の間だけ保持し、枝長やQ変更をまたいで利用する。根・樹形変更では消去する。
  起源・観測確率・mappingはestimatorの固定family設定。priorとsequence項は
  毎回現在値から計算する。infeasible入力のtrialも従来どおり課金・計数する。
  数値エラーは伝播し、代用スコアに置き換えない。
- incumbent backendには介在する根/候補scanのF cacheがあり得るため、
  その評価経路を維持する。scalar memoはcold non-incumbent rate trialだけ。
  backend pool自体はfitの終了で破棄する。別familyの数値状態は共有しない。
- recipient平均のsubtree/ancestorと、extinction/Neumann反復のmean vectorを
  再利用する。各呼び出しで上書き・zero初期化し、元の演算順と停止条件を保つ。
- certified Neumannを使えるbackendはdense hidden行列を先に作らない。
  同じ式のdense fallbackが必要になった時点で、元と同じ要素を生成してLUを
  作る。dense/triangular referenceは保持する。mean-progeny行列の逆変換は
  vectorをmoveし、不要な全行列コピーを除いた。

率が異なるcertificate、extinction、LUを流用しない。新しい率の有限性証明は
依然としてdense LUを使い、大規模ではO(S³)の費用が残る。ηの統計的識別性や
MSC/DTLのモデル不一致をこの高速化で解決する変更ではない。

`working_memory_bytes()`はshared contextを除くvector capacities、LU、
既存F/raw cacheの会計値を数える。retired limitの維持に使う推定で、RSSでは
ない。diagnosticsのbackend builds/reusesと`DTL_rate_*`は実計算の統計であり、
新旧で変わる。結果一致はそれらだけを除外し、推定値・尤度・探索・trial数・
infeasible/improving数・conditional slices・traceを比較する。

## 検証

最終Release/reference CTest **27/27**、ASan/UBSan native **19/19**成功。
追加rate suiteは**1,026 checks**。48組のfull/reuse fitについて、DL/DTLX、
η0/1、penalty/hint、multi-copy、検出率、起源、8つの中断予算で推定率・η・
score・評価回数・完了状態がbit単位で一致。次の別rootのfitは独立に再評価する。
score hit109、retired backend hit24、eviction9,779を実際に通過した。

128種・rare detectionで3dense backendが4MiBを超えるfixtureと、32種の
遅延dense allocation/反復solver・conservative-bound dense fallbackを検証した。
既存10,000 move/rollback/Q/ASRVとDTL/X1全履歴和・dense/Neumann参照試験を継続。
初回ビルドのmutable/const vector pointerのinitializer-list型不一致を修正し、
初回ログも残す。仕様原本には変更を加えていない。

reference/benchmark/testをoffにした独立ReleaseビルドはPythonを探さない。
clear environment/unavailable PATHでのauto-DTLX smokeも別に確認した。
最終smokeは期待どおりexit6、search80trials、1threadで返却した。
通常製品はC++20/BEAGLE/OS runtime。Python・msprime・SciPy・DendroPyと
macOS libprocは開発側の生成/監査/計測だけで使う。

## 比較設計

新しいseed **2026121401**、16独立family・104入力。
pure-X1 4family、DTLX 8familyはη0/.15/.3/.6、100/500 sites、NJ初期樹。
MSC対照4familyにはηの真値を置かない。DTLXのcopy6..24/観測種>=4という
生成条件以外に、結果を見た選別や精度による調整は行わない。
source/archive/binary/library/originalをデータ生成前に凍結した。
1host Apple M2 Max/1thread、方法順を交替し、主測定を直列に行う。
追加smokeと重なった固定kernel1対の扱いは下記に明記する。

同評価上限は総**60,000**（探索59,971、final dense verification1、
parameter diagnostics最大28）、SPR5/K24/all roots/100rounds、60s watchdog。
同時間上限は**2.0s・2反復**。両版に同じ256/1024/4096/16384/65536/262144
checkpoint列を使い、時間内に最終検証・出力済みの最高joint objectiveを選ぶ。
初期化・全rate fit・探索・診断・出力・restart・打ち切った仕事も時間へ数える。
cleanup20msを確保し、実elapsedとoverrunを記録する。truth/精度による選択は
しない。これは共通の開発用portfolioで、native --time-limit/resumeではない。
未出力の途中incumbentは回収できない。family内のη/site/2反復を平均してから、
独立family単位の5,000 paired bootstrapを用いる。

20固定kernel caseを両版で比較する。8/16、32/32、50/100、128/128、
512/512、1000/1000 species/genes、balanced/ladder。
`rates`は初期+3率backend rebuild/3DTLX score、`rate-fit`は128genes以下の
固定樹で実際のcoupled rate/η fitとconditional diagnosticsを含む。
小さいfitは1,000、それ以外は200のsearch trial上限。JC100sites。
1warmup、100genes以下3測定反復、超過1反復、全process30s cap。
kernelは数値処理の比較で、生成ηの推定精度や大規模推論完走試験ではない。

## メモリ測定

`/usr/bin/time -l`のwait4によるprocess peak RSSを使用する。
期限にはtime wrapperの所有childだけをSIGKILLし、wrapperを生かしてreapと
ピーク出力を完了させる。libproc APIは実SDKヘッダーで確認し、32MiBを確保した
sleep childの中断でも48.9MBのRSSを得るfixtureを実行した。
sampling threadや追加の解析workerは使わず、wrapper/cleanupの費用も共通予算。

時間portfolioのピークは採用されたcheckpointだけでなく、未採用・中断を含む
全childの最大値。resource回収失敗時は欠測として保持し、値を補完しない。
current runtime記録のピークも別に残す。同じ評価数/時間とkernelで条件を分け、
cache会計値と実process RSSを混同しない。

## 結果

同評価上限の208runは180success/28partial。**104組すべてで科学的stateと
traceがexactに一致**した。全体wallのmedian paired ratioは**0.949491**
（約5.05%短縮）、family geometric ratioは**0.951684**、95%CI
**[0.938802,0.966264]**。同評価上限のη MAE0.282437、unrooted normalized
RF0.055695は両版で同じ。完了前に予算を使い切る28runも一致確認へ含めた。

2秒の416portfolio/2,119childはすべてverified incumbentを返した。
記録上のoverrun0、実elapsed平均は旧0.749155s/新0.722311s、最大は
旧1.985432s/新1.985138s。収束したportfolioは2秒未満で終了する。

|同2秒予算のfamily平均|旧版|再利用版|新−旧の95%CI|
|---|---:|---:|---:|
|η MAE（真値既知12family）|0.279365|0.278671|[-0.002083,0]|
|unrooted normalized RF（全16family）|0.054969|0.054969|[0,0]|
|joint objective（全16family）|-2090.370740|-2090.328832|[0,0.125725]|

208比較対のうちobjective改善は1、同値207。η誤差は192対のうち1改善・
191同値、RFは208対すべて同値。改善はpure-X1の1familyに限られ、DTLX生成
8familyのη誤差/RFは同じ。η差のCIは0を含み、精度優越は確立していない。
completed試行数の平均差は新−旧−184.14で、checkpointでの早期終了と
未出力の中断があるため、これを効率や精度の順位づけに使わない。

![速度と同時間精度](figures/dtlx_rate_reuse.png)

固定kernelの選択40runは38success/2timeoutで、共通完了の**19caseすべてで
checksum・fit評価回数・科学的fit diagnosticsがexactに一致**した。
実rate-fit8caseのsample中央値は旧0.0352..6.7083s、新0.0337..6.4750s、
すべて短縮し、ratio0.8781..0.9652（約3.5..12.2%短縮）。一方、未訪問の
3率を毎回構築する`rates`kernelは大規模の速度改善が一貫しない。
512balancedは2.6324→2.8893s、1000balancedは13.7480→14.0911s。
1000ladderは両版とも30s capに達し、途中値を成功として扱わない。

追加の0.12s native smokeが128/128ladder rate-fitの1runと重なったため、
元の対と記録を保持し、全主測定後に両版を直列で再測定した。
本文はその対の再測定だけを採用する。結果を基準に選別していない。
実施kernel processは元40+再測定2=42。主208run/416portfolioには重複なし。

process peak RSSの中央値は、同評価上限で**6.359→6.281MiB**、同時間
portfolio全child最大で**6.320→6.281MiB**。family平均の差CIはそれぞれ
[-0.043091,0.001953]MiB/[-0.037476,0.014587]MiBで、低減は確立していない。
固定kernelの代表的な**全process peak RSS**は次のとおり。sample時間は
warmup/終了を除いた固定workの時間で、RSSはそれらを含む。

|kernel・species/gene・形状|旧時間→新時間(s)|旧RSS→新RSS(MiB)|
|---|---:|---:|
|rate-fit32/32 balanced|0.6887→0.6083|5.813→7.750|
|rate-fit50/100 ladder|2.2331→1.9974|9.375→11.453|
|rate-fit128/128 balanced|5.1234→4.8536|25.781→22.391|
|rate-fit128/128 ladder（再測定）|6.7083→6.4750|24.766→26.719|
|rates512/512 balanced|2.6324→2.8893|90.313→74.547|
|rates1000/1000 balanced|13.7480→14.0911|264.844→203.141|
|rates1000/1000 ladder|両版30s timeout|325.891→291.938|

固定32/32balanced rate-fitでは追加backend保存でRSSが増え、
50/100の両形状でも増加した。追加4MiBの上限はactive backendや一時的構築を
含むprocess RSSの上限にはならない。

独立監査は2,300recordの契約・課金・monotonicity、416選択、1,248独立RF
比較、110unique-stateのSciPy sequenceと旧`d70679f`dense/raw DTLX replayを
確認した。最大誤差はsequence**5.46e-12**、dense score**9.09e-13**。
2,367process（208同評価+2,119同時間child+40選択kernel）のRSSは中断を含め
元stderrと一致し、416portfolio最大値も一致、欠測0。追加retired cacheの
会計上限も1,150返却recordで確認した。141source/12binary-library/380input/
23original hash、原本21manifest file/22ZIP entryも一致する。

主比較後、metadataで先に選んだ6入力/12processを単独で追加profileした。
科学的state/diagnostics/traceは主比較のtiming-off結果と一致。paired phase
時間比の中央値はrate-fit**0.9121**、backend**0.8806**、observed extinction
**0.8203**、biological extinction**0.7241**、certificate**0.9880**。
完成backend7,348→6,679、score hit1,122、retired hit21を記録する。
これは6入力の補助計測で、主比較の約5%短縮を置き換える数値ではない。

新しい率のdense有限性certificateは依然として重い。1000balanced ratesの
exclusive時間比率は新certificate37.11%、reconciliation評価62.75%。
小familyの補助profileでは新certificate1.30%、reconciliation評価30.61%で、
通常の探索ではroot/inside評価の再利用も次の候補となる。今回の方針は通常の
率fitに小さな速度改善を得るが、1000葉の完全推論を現実的にしたとは言えない。
大規模化の次の対象はcertificateとinside評価の数学的に同値な高速化、途中incumbentを
保存するnative時間制限である。ηの識別性を改善する別の統計的変更は未実装。

## 再現・保存

旧build/cohortを上書きせず、新しいdirectoryを使用する。
基準coreを共通kernelへlinkするときは`git archive de4797f include`のheaderを
使い、現行headerと混用しない。C++20/O3/arm64/同じSDK/BEAGLEを使用する。

```sh
CMAKE=.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake
CTEST=.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/ctest
BENCH_PYTHON=/opt/benchmark/python/bin/python3
PYTHONPATH=/opt/benchmark/user/repos/aioi/.bench-deps/dtlx-python:/opt/benchmark/user/repos/aioi/.bench-deps/python
export PYTHONPATH
```

今回のbuild/test実行記録（凍結buildを再実行で上書きしない）：

```sh
"$CMAKE" -S . -B build-rate-reuse -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DPython3_EXECUTABLE="$BENCH_PYTHON"
"$CMAKE" --build build-rate-reuse -j 8
"$CTEST" --test-dir build-rate-reuse --output-on-failure -j 8
"$CMAKE" -S . -B build-rate-sanitize -DCMAKE_BUILD_TYPE=Debug \
  -DAIOI_ENABLE_SANITIZERS=ON -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF
"$CMAKE" --build build-rate-sanitize -j 8
ASAN_OPTIONS=halt_on_error=1:detect_leaks=0 UBSAN_OPTIONS=halt_on_error=1 \
  "$CTEST" --test-dir build-rate-sanitize --output-on-failure -j 8
"$CMAKE" -S . -B build-rate-native -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_BUILD_BENCHMARKS=OFF -DBUILD_TESTING=OFF
"$CMAKE" --build build-rate-native -j 8
```

新しいcohortへの再実行：

```sh
"$BENCH_PYTHON" benchmarks/generax/rate_reuse_study.py setup --directory benchmarks/results/NEW-RATE
"$BENCH_PYTHON" benchmarks/generax/rate_reuse_study.py run --directory benchmarks/results/NEW-RATE
"$BENCH_PYTHON" benchmarks/generax/rate_reuse_study.py analyze --directory benchmarks/results/NEW-RATE
"$BENCH_PYTHON" docs/validation/rate_reuse_audit.py benchmarks/results/NEW-RATE
"$BENCH_PYTHON" docs/validation/rate_reuse_profile.py benchmarks/results/NEW-RATE
"$BENCH_PYTHON" docs/validation/rate_reuse_figure.py benchmarks/results/NEW-RATE
```

凍結raw一式は`benchmarks/results/rate-reuse-heldout/`（git ignored）へ保持。
git管理する要約は[protocol](validation/rate-reuse-protocol.json)、
[analysis](validation/rate-reuse-analysis.json)、
[独立監査](validation/rate-reuse-verification.json)、
[追加profile](validation/rate-reuse-profile-serial.json)、
[再測定理由と両方の記録](validation/rate-kernel-serial-recheck.json)、
[native smoke](validation/rate-native-smoke.json)。analysis要約は巨大なphase
配列を省き、kernelのnative自己記録RSSとexternal全process peakを別々に保持。
rawの全ファイルhashは`result-sha256.json`、照合結果は
[preservation](validation/rate-reuse-preservation.json)に保存する。

原本・SHA manifestの保持、native build independence、数学的検証、局所探索の
返却state、固定workloadの大規模処理完了を区別する。full1000-leaf推論、
1000species/10000gene受け入れ、native memory/time limits、checkpoint/resume、
全datatype・配布T-B01..08は引き続き未達。公開/remote作成/pushは行わない。
