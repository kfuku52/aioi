# 配列・枝長・率推定を含む全推定の計測（2026-10-16）

## AA枝長尤度の追加検証（2026-10-22）

Fig.5既存入力から事前に選んだ最初の2family（36/35遺伝子、246/51sites）、
LG+G4+IとWAG、ML evaluate / full DTL SPR5/K24/root-allを比較した。
1 CPU、1 warmup対＋5交互反復、外側watchdog600秒、実質的に到達しない評価・round上限。
同じ対内ではCPU・compiler設定とBEAGLEの固定ソースを揃え、scores/parameters/tree/trace/探索量をexact照合する。
小さい固定DP kernelの時間を、推定完了までの速度と混同しない。

| 候補 | 全推定のwall幾何平均比（小さい方が速い） | 科学出力 | 判定 |
|---|---:|---|---|
| A1: 不変categoryのedge式だけを簡略化 | 0.9790 | exact | 不採用：3%短縮基準に未達、短いevaluateの回帰基準も未達 |
| B: 小さい一時vectorをstackへ移す（A1比） | 1.0016 | exact | 不採用：全推定の短縮なし |
| C: 8個の完全一致遷移行列memo（A1比） | 0.9905 | exact | 不採用：3%短縮基準に未達、短いevaluateの回帰基準も未達 |

計画288/288実行success、推定時間の比はwarmupを除く各候補20対から計算した。
failure/partial/timeout/missingは各0。初期arrayの1件は推定12実行完了後のCPU比集計が
0.00秒の丸めで失敗した。生出力を保全し、再集計で修正した。pending array20要素は
schedulerの並列制限が解放されなかったため取り消し、同じ条件を4依存laneへ再投入した。
このscheduler attemptと推定実行の母数は区別する。
短いCPU測定は一方でも0.00秒なら比をnullとし、0秒の計算や100%短縮とは扱わない。

NIG EPYC9654、GCC13.3、同一対内は同じnode/library、1 CPU/2GiB、同時4セル以下。
複数nodeのsystem C++ libraryはhashが異なるため、library照合は測定nodeごとに行う。
共有ホスト負荷と2familyの範囲を超えた普遍的な速度改善を主張しない。
MacのC再確認も96/96success/exactだが、LG family2のmedian wall比1.0664で基準に未達。
旧20-state lane案のFMA/非融合演算の診断もbit gateを満たさず、製品へ入れない。

A2は旧layoutの5反復では全推定wall比0.9699966と閾値近傍で通ったが、
実際の0.1.3-dev CMakeバイナリの追加2反復では0.9724779だった。
48/48の科学出力はexact、メモリ基準も通ったものの、短いWAG評価のmedian対比は
1.0578/2.0323で回帰基準を満たさなかった。全48件と生のCPU/wallを保持し、A2を採用しない。
A3はゼロcategory判定をstate loopの外へ出し、通常categoryのscalar loopを保つ。
初回の手動object control対CMake candidateでは96/96success/exact、全推定wall比0.9498だったが、
短いWAG評価のmedian比1.0931/2.0987が回帰基準に未達だった。この失敗は保全する。

切り分けの同一ソース対照でも短いWAG条件に1.0570の差が出たため、controlの構成を是正した。
これは構成差が全悪化の原因だと証明する結果ではない。診断96実行を採用統計から除外し、
実行前に[構成を揃えたprotocol](../benchmarks/edge_speed_20261022/invariant3-matched-protocol.json)を登録した。
両側とも同じGCC13.3/CMake Release/BEAGLE設定で、runtimeソース差はlikelihood.cppだけ。
同じEPYC a026、1CPU/2GiB、元の全8条件・1warmup対＋5交互反復・600秒watchdogと元のgateを使った。
4件canary成功後に全セルを投入した。

最終比較は96/96success、failed/partial/timeout/missingは各0。科学出力・樹・trace・評価数はexact。
全推定20対のwall幾何平均比は**0.9654373（3.46%短縮）**で、事前基準0.97以下を満たした。
LG+G4+I推定のmedian対比は2familyで0.9252/0.9277、WAG推定は1.0042/1.0034。
全8条件のmedian wall比は最大1.0216、median RSS比は最大1.00011で、1.05/1.1のgateも通った。
共有ホストの2familyから一般的な速度倍率は主張しない。A3だけを採用し、他4案は取り込まない。

全96行を独立Pade尤度/schema/Gamma/+Iと最終reconciliationで検証し、最大AA尤度差1.82e-11。
実行後16engineと両sourceを照合し、回収1883ファイルとセル内888hashを確認した。
過去528＋最終96＝624 native実行はすべてsuccess。診断96件、MacのC確認96件、canaryは別枠で保持する。
12,966,720のnative/profile/微分bit比較はMacとGNUの両方で不一致0。
常設C++回帰テストも48,384件を照合する。

別の1回の計時ON実行は科学出力とcounterが一致した。edge微分10.75→3.87秒、枝長最適化63.51→47.83秒に
対し、BEAGLE配列評価は100.98→101.77秒で依然大きい。これらは包含時間であり加算しない。
この1回の内訳を反復した全推定の速度効果とは扱わず、次の制約が配列全体の評価にあることの診断とする。

[機械可読の全結果](validation/edge-speed-readout.json)、
[診断用calibration](validation/edge-speed-calibration.json)、
[別計測の内訳](validation/edge-speed-profile.json)と
[初回protocol](../benchmarks/edge_speed_20261022/protocol.json)に負の結果も保存する。

## 以下は2026-10-16の測定

前版cbc6d42の凍結実行ファイルed7472を基準に、実CLIの入力読込、配列尤度、枝長、
置換・DTL率のML推定、樹探索、独立最終検証、出力を含めて計測した。
従来の固定reconciliation DP測定とは別の範囲である。現在の1000種・10000配列の
full MLはc824のまま継続させ、停止・再起動・実行ファイルやlibraryの差替えを行わない。
定期自動実行は削除済みで、今回も再開しない。

## 実測から採用した変更

1. 枝長最適化では候補の一本の枝長だけが変わるのに、native partial準備とBEAGLE評価の
   両方が樹全体の接続・依存tokenを走査していた。search_joint内のprivate RAII scopeで
   最初の完全検査を行い、以後の長さ変更を専用setterに限定する。枝から根までの
   dirty nodeを元のpostorderに並べ、元のtoken・matrix・partial更新を実行する。
   採用・不採用・予算終了時のrollbackも同じsetterを使う。
2. native側の遷移行列は、同じ固有値と枝長のexpを行列要素ごとに再評価していた。
   一回のtransition呼出内で固有値ごとに一度求める。各要素の積・和の順序、
   ゼロ枝長のidentity、確率の検査は維持する。4状態はstack、それを超えるalgebra helperはvector。
3. 大規模CLIではfreshな独立dense LU検証も大きな割合を占めた。LU8の前進代入を4行ずつ
   処理し、完了済みRHSの読込を共通prefixで共有する。各行のjは従来と同じ昇順で、
   block内依存を解いてからその行を保存する。pivot・後退代入・元行列からの独立残差・
   RHSごとの許容誤差を維持する。検証の省略や高速backendの状態流用は行わない。

scopeは公開APIから作れない。別Treeとのinterleave、root/size/model変更、scope終了、
workspace解放でcertificateを失効させる。公開APIによる返却Treeの直接変更も再検査する。
新作業領域はO(nodes)で、release_workspaceは全追加vectorを解放する。
BEAGLEのscale累積などは全node処理が残るため、配列評価全体がO(depth)になったとは呼ばない。
追加counterのchecked_rows/branch_rowsは準備対象row数であり、全演算の訪問数ではない。

目的関数、branch line search、置換/DTL率optimizer、候補・根の列挙、探索順、評価予算、
採否・停止基準は変更しない。通常root128/inside64MiB、大規模7168/1024MiBとrate backendの
accounting上限を維持する。これらのcache上限をprocess RSS上限とは扱わない。

## 入力と測定範囲

変更前にサイズ・モデルから選んだ3つの開発用合成入力と、変更しない既存の1000種・10000配列を
使う。accuracyを見て条件を選び直さない。すべて100sites、1worker/seed0、枝長最適化ON、
NNI、candidate refinements4、root support OFF、ML。初期D=.02/T=.01/L=.3、qualityは各固定入力。

| 入力 | モデル | 根 | 評価/round上限 | 実行範囲 |
|---|---|---|---:|---|
| 16種・32配列 | JC/DTLX、eta auto | all | 200000/20 | 率推定を含む返却探索の完了 |
| 8種・16配列 | GTR+G4/DTLX、eta auto | all | 200000/20 | 置換・DTL率推定を含む返却探索の完了 |
| 64種・256配列 | JC/DTL | fixed | 200000/6 | 率推定を含む返却探索の完了 |
| 1000種・10000配列 | JC/DTLX、eta auto | fixed | 20000/1 | 初期枝長探索のpartial prefix |

前三条件のexit0/no-improving-tested-moveは設定した探索近傍に対する停止で、大域MLの証明ではない。
最後はexit6/max-evaluationsであり、DTL率・置換パラメータfitまで到達していない。
1000種での率推定完了や完全収束の速度比を、このprefixから推測しない。
継続中full MLの全根/SPR5/K24/1兆評価/100000roundsとは別scopeである。

Darwin27.0.1(26A434)/Apple M2 Max/arm64、Release -O3 -DNDEBUG、BEAGLE source
615c85312953c7febffc0d79b213d060e5302412を固定する。旧新実行ファイル/core/libraryと
各入力6hash、元bundle21ファイル、変更前header一式を保存・照合する。
build-joint-inference-nativeとbuild-joint-inference-sanitizeは既存buildとは別に作る。

primaryはprofiling/progressをOFFにした実CLI。条件・engineごとにprocess全体のwarmupを1回、
続けて各5回の旧新交互serial対応測定を行う。変更前の当初計画3回から、初回測定前に5回へ
増やした。主測定40process/20対応組、別のwarmup8processを保存し、warmupを中央値へ入れない。
process wall/CPU/wait4 peak RSSは入力・初期化・探索・独立検証・出力を含む。
計時ONの内訳は別実行で、速度比の分母へ混ぜない。primary中に今回のbuild/test/oracleを
重ねないが、元のc824 full MLとfinite samplerは同じhostで継続する。hostの並行負荷や
allocatorの変動を除去した専有機実験ではなく、普遍的な倍率やRSS差の単一原因を断定しない。

## 数値とAPIの検証

通常nativeはPython/Rust/nwkitに依存しない。開発用Decimal80 oracleは別途実行する。
追加169項目はJC/HKY/GTR、G4+I、ゼロ/極小/大枝長の遷移行列を凍結scalar実装とbit照合し、
独立scaled pruning、balanced/ladder、評価上限1/13/2000、枝長rollback、返却Treeの直接変更、
対象枝から離れた末尾tipの不正、workspace解放後のnative/BEAGLE再生成、model変更を検査する。
準備row削減48443件を確認するが、counter自体を目的関数のoracleには使わない。
既存LU試験はn1..257、pivot、row tail、RHS幅0/1/2/3/7/8/9/16/19、符号/極値を含み、
scalar/legacy/元行列の独立残差と比較する。旧新解digestは3111526775499759017で一致する。
digestはこのbuild/hostの照合値で、architecture非依存のgolden値とは扱わない。

原本CLI48条件を実旧版と比較し、17科学field groups、推定樹、探索traceを照合する。
さらに新版のwire尤度を48件Decimal80で独立再計算し、48件の保存状態を復元する。
最終test追加前after-v1とafter-v2は製品binary/core/libraryが同一で、after-v2ではAPI試験だけを
拡張した。CLI/oracleのafter-v1 pathと最終測定のafter-v2 pathを同一と偽らず、hash同一性を記録する。

## 再実行と保存先

raw root:
`/opt/benchmark/user/worktrees/snapshot/validation/full10k-ml-20261015/joint-inference-20261016/`。
baseline.json/source-before/before-headersが変更前、after-v1/v2が製品と試験の凍結版、
finalが最終log・測定・audit。現在のfull MLは別directoryのまま保つ。

cmake/ctestはvenv/lib/python3.14/site-packages/cmake/data/binの実体を使用した。
以下は実コマンドの短縮表記で、rawにconfigure/build/test logと各CLIのcommand.jsonを保存する。

```sh
cmake -S . -B build-joint-inference-native -DCMAKE_BUILD_TYPE=Release -DAIOI_BEAGLE_SOURCE_DIR=/opt/benchmark/user/repos/aioi/.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412 -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DBUILD_TESTING=ON
cmake --build build-joint-inference-native -j 4
ctest --test-dir build-joint-inference-native --output-on-failure
cmake -S . -B build-joint-inference-sanitize -DCMAKE_BUILD_TYPE=RelWithDebInfo -DAIOI_BEAGLE_SOURCE_DIR=/opt/benchmark/user/repos/aioi/.deps/beagle-lib-615c85312953c7febffc0d79b213d060e5302412 -DAIOI_BUILD_BENCHMARKS=OFF -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_ENABLE_SANITIZERS=ON -DBUILD_TESTING=ON
cmake --build build-joint-inference-sanitize -j 4
ASAN_OPTIONS=detect_leaks=0 ctest --test-dir build-joint-inference-sanitize --output-on-failure
```

final/primary.pyは実CLI、primary-protocol/results/summaryは設定・全試行・集約、audit.pyは
command/入力/engine/time -l/科学出力の独立再構成を保存する。profile_before.pyと
profiles-before/profiles-after-v1は別計時。correctness.py、cli-summary/oracle-summaryと
native/sanitize詳細logが数値/API試験の証拠となる。

5手法はfair_compare.py --aioi <actual-after-v2/aioi>を使い、GeneRax DL/DTLとaioi DL/DTL/DTLXを
全件表示する。fair_joint_inference_20261016_suite.jsonとscale版は従来cohortを引き継ぐ明示suite。
exact execution keyとoutput inventoryを検証した過去GeneRaxだけを再利用し、新nativeは全件fresh。
原commandはfinal/five-standing-command.jsonとfive-scale-command.json、再構成はfive-*-audit。
旧readoutはvalidation/solver-traversal-five-method-comparison-20261016.mdへ保全する。
shared wall ceilingは同じ実消費時間・尤度評価回数を意味せず、過去GeneRaxとの因果速度比も作らない。

## 最終実測と試験結果

実binary SHA-256: `2310db79b83c2cd33870d69440566497d70bf09da2cf45bc48dd1b8fde12b064`。集約日時2026-10-16 23:46 JST。
Release41/41（通常native36＋研究benchmark5）、ASan/UBSan36/36（detect_leaks=0、LSanは未実施）、
48旧新CLI/816科学field groups、48 Decimal80 replay/48保存状態復元を通過。
独立wire尤度の最大誤差は3.552713678800501e-15。最終169項目のAPI試験も両buildで通過。

各5反復の中央値。時間は全CLI process、RSSはprocessごとのpeakである。
対応wall比は各組の新/旧比の中央値なので、時間中央値の単純比とは異なり得る。

| 入力 | wall秒 旧→新 | 対応wall比 | CPU秒 旧→新 | peak RSS MiB 旧→新 | status/測定process数 |
|---|---:|---:|---:|---:|---|
| 16種/32配列 JC・DTLX | 0.7489→0.7322 | 0.9776 | 0.74→0.72 | 9.66→10.12 | success:10 |
| 8種/16配列 GTR+G4・DTLX | 0.7343→0.6608 | 0.9013 | 0.72→0.65 | 7.83→7.94 | success:10 |
| 64種/256配列 JC・DTL | 0.7738→0.6619 | 0.8565 | 0.76→0.65 | 21.42→21.39 | success:10 |
| 1000種/10000配列 JC・DTLX（partial） | 24.6470→19.7520 | 0.7953 | 24.59→19.72 | 1617.75→1778.47 | partial:10 |

各条件のwall最小..最大秒と5対応比をすべて残す。少数反復・共有hostの観測であり、統計的な一般化はしない。

- 16種/32配列 JC・DTLX: 旧0.7454..0.7626、新0.7296..0.7358、対応比0.9788, 0.9776, 0.9852, 0.9632, 0.9620。
- 8種/16配列 GTR+G4・DTLX: 旧0.7274..0.7464、新0.6514..0.7350、対応比0.8854, 1.0071, 0.9013, 0.9041, 0.8854。
- 64種/256配列 JC・DTL: 旧0.7727..0.7847、新0.6602..0.6632、対応比0.8565, 0.8570, 0.8567, 0.8457, 0.8420。
- 1000種/10000配列 JC・DTLX（partial）: 旧23.9039..26.3927、新19.4580..20.6484、対応比0.8197, 0.7953, 0.8263, 0.7878, 0.7824。

測定40processは30success/10partial、warmup8processを含む全48processの24対応組で、
尤度・置換/DTLパラメータ・根/η・探索counter・17科学field groups・樹・探索traceがexact。
全48件がfresh_uncached_batched_dense_LU8_positive_sibling_subtree_sumsを使う。
独立auditは全command/settings/input/engineとtime -lのCPU/peak RSS、出力を再構成した。

### 計時ONの別診断

| 入力 | sequence evaluate排他秒 旧→新 | native prepare排他秒 旧→新 | 枝長fit包含秒 旧→新 | DTL率fit包含秒 旧→新 | 置換fit包含秒 旧→新 |
|---|---:|---:|---:|---:|---:|
| 16種/32配列 JC・DTLX | 0.0491→0.0411 | 0.0498→0.0399 | 0.2245→0.2027 | 0.4190→0.4039 | 0.0000→0.0000 |
| 8種/16配列 GTR+G4・DTLX | 0.2863→0.2138 | 0.1020→0.0938 | 0.3544→0.3365 | 0.0799→0.0785 | 0.2955→0.2324 |
| 64種/256配列 JC・DTL | 0.1092→0.0883 | 0.1304→0.0366 | 0.4061→0.2890 | 0.3013→0.2880 | 0.0000→0.0000 |
| 1000種/10000配列 JC・DTLX（partial） | 0.7886→0.3459 | 0.3472→0.0500 | 1.1284→0.3923 | 0.0000→0.0000 | 0.0000→0.0000 |

包含時間は入れ子のphaseを含むため、列を足し合わせてtotalにはしない。DTL率fitは元からのDP/backend
再利用が効いており、今回の追加短縮は小さい。JCの置換率fitは実質的な探索パラメータがない。

| 入力 | 準備row数の全走査相当→実訪問 | 評価数 | 停止理由 | fit後D/T/L |
|---|---:|---:|---|---|
| 16種/32配列 JC・DTLX | 1320984→172350 | 117786 | no-improving-tested-move | .019323222285900884 / 0 / 0 |
| 8種/16配列 GTR+G4・DTLX | 585156→215365 | 91859 | no-improving-tested-move | .03966733540462227 / 0 / 0 |
| 64種/256配列 JC・DTL | 14963613→1436376 | 141950 | no-improving-tested-move | .007099159555562128 / 0 / 0 |
| 1000種/10000配列 JC・DTLX（partial） | 61856907→181087 | 20000 | max-evaluations | .02 / .01 / .3（未fit） |

大規模prefixのfresh独立最終検証は18.5605→14.5563秒、
LU前進代入の排他時間は6.1039→2.0549秒。
旧版のLU後退代入6.220秒、独立残差4.064秒、factorization 1.268秒も残る。
4診断でmatrix/partial更新数など全既存timing countersはexact。新counterだけを追加した。
計時phaseの排他的分割も独立確認した。大規模で率fitが未到達という制限を隠さない。

5手法standingは560/560 success（336 fresh native/224 exact GeneRax reuse）、scaleは2 GeneRax
timeout/3 native partial、共通0/1を維持した。全native17科学field groups・樹・traceと全手法metricsが
前版とexact。rate-cache peak byte fieldも別照合して全件同じで、差を除外した事例はない。
両panelの独立inventory/RSS/command/schema/budget/RF監査を通過した。

新たなworkspaceは線形量追加される。RSSの増減は上表の実測値として扱い、cache accountingや
row削減率からprocessメモリ削減を推論しない。残る主な候補はBEAGLE scale累積、メッセージ構築、
率optimizer内の未再利用DPと独立LUの後退代入/残差である。今回の数値契約を保ったまま
追加profileが必要で、収束条件や独立検証を弱めて短縮しない。

[集約証拠](validation/joint-inference-20261016.json)、[全5手法の結果](five_method_comparison.md)を参照。

### RSS増加の補助診断と残る制限

主測定では1000種prefixのpeak RSS中央値が1617.75→1778.47MiB（約9.9%増）となった。
その増加を速度改善の陰に隠さない。新rank/bitmap/frontierはO(nodes)だが、それだけで約161MiBを
説明できない。primary/5手法/独立auditの後、同じCLIを計6回、serialのprogress/vmmap付きで調べた。
これらの時間は主速度比へ加えない。実行中c824へのvmmap/信号/停止は行わない。

| 補助実行 | 旧新 | 独立検証開始RSS MiB | 検証後・診断開始RSS MiB | process peak MiB |
|---|---|---:|---:|---:|
| 1 | before | 357.47 | 806.94 | 1620.64 |
| 2 | after | 358.59 | 807.80 | 1776.98 |
| 3 | after | 357.38 | 810.97 | 1805.14 |
| 4 | before | 356.17 | 805.27 | 1621.38 |
| 5 | before | 356.77 | 806.27 | 1615.73 |
| 6 | after | 356.69 | 805.73 | 1774.28 |

全6件の科学出力・樹・traceと論理cache計上値は主測定と同じ。枝長処理終了時/独立検証後のRSSは
近く、大きな差は続くparameter diagnostics中に生じる。vmmapでは数百MiBのempty malloc領域が
残り、物理footprintとRSSは異なる。採取時のswapは0だが、phase内の細かい進度が異なるため、
一つのallocationやallocator挙動が差の全原因だと断定できない。漏れがないことや無制限増加しない
ことを、この有限測定だけから証明もしない。今回の採用は速度改善であり、RSS削減は達成していない。
メモリ増加原因のallocation別追跡が残る課題で、RSSを下げるための検証省略やallocator強制purgeは導入しない。

raw: final/rss_diagnostic.py/rss_diagnostic_late.py、rss-diagnostic*/各progress/vmmap/time-l、
独立再構成はrss_audit.py/rss-audit.json。complete直後の1 snapshotは対象native終了との競合で
vmmapがexit255となり、未取得として原logを残す（他の14 snapshotは取得成功）。
これらは有限診断で、自動実行の再開ではない。
