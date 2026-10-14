# 全ML最適化の大規模改善と検証

2026-10-14。基準は3939dc0のSHA確認済み `build-recipient-nni/aioi`、
実測する新版は `build-tree-transfer/aioi`。同じ主checkoutでdated対応が進行しているため、
この変更と実測は添付worktree `full-ml-60s/aioi` に隔離した。
原本bundle・ZIP・SHA manifestと歴史的測定を保持する。

**1000種・1000葉modulo7で全パラメータMLを60秒内に収束させる目標は未達。**
新しい3配列反復の全ML実行は両版とも0/3完遂、3/3 timeoutだった。
同じ約60000評価の途中状態は約51.05秒から9.63秒へ短縮し、
推定値・木・最終尤度を維持した。途中返却を全ML収束とは数えていない。

## 実装と精度の扱い

32種以上のundated DTLでは、隠れイベントの線形方程式を種樹上で消去する。
従来と同じ係数の方程式

`a_i x_i − l_i x_left − r_i x_right − c_i Σ_incomparable x_j = b_i`

を解く。`c_i`は一様recipientの個数で割った係数であり、転送先を削減しない。
部分木の総量を`T_i=A_i z_i+B_i`、節点量を`x_i=C_i z_i+D_i`と表し、
`z_i`を祖先と自身の部分木以外から来る量とする。両子の相互作用を
`1−A_left A_right`で消去し、根の`z=0`から解を戻す。
factorizationと一つの右辺のsolveはO(S)の仕事・scratchである。
**全モデルがO(S)メモリになったという主張ではない。** recipientリスト、
O(GS) insideと独立最終検証の密行列は残る。

返したdouble値から別の部分木・兄弟和を作り、元の方程式の残差を確認する。
探索のsolveは従来と同じ1e-12、証明用solveは1e-10を使う。
不安定・不確かな消去は元のNeumann／LUで同じ方程式を再計算する。
非subcriticalの率は、非正対角または外向き丸めintervalで証明できる場合に早く拒否する。
不確かな境界は旧密行列判定に戻す。これは数値解法の再試行であり、生物モデルを替えるfallbackではない。
Eの最小固定点、許容誤差、X1項と分母、origin、検出率、ascertainmentを維持する。

大きいgene treeではcached Fの子孫を毎回辿らず、X1に必要な孫を明示的に取得する。
raw Bとchannel適用済みFは別tokenのまま扱う。率変更ではfactorとscratchを作り直し、
ηはexact bitsでkeyを分ける。小さい既存cohortは旧traversal／算術を維持する。
大規模cache traversalの省略はeviction時期を変え得るため、全入力のbit同一保証はしない。
独立数値照合と実際の探索結果を以下の範囲で確認する。

SPRはsourceと一つの候補を持ち、影響を受けた最大6節点をrollbackする。
候補順・radius・枝長算術とdedupは旧版と同じ。canonical topologyを子tokenの完全な組でinternするため、
hash衝突で候補を捨てない。未精緻化候補はmoveとscoreで保持し、必要になった木だけを構築する。
visited topology／shape metadataは候補数に応じて増え、nativeのhard memory limitは追加していない。
NNIも自己逆操作で戻し、候補ごとの全木copyを省く。旧完全生成器を試験oracleとして残す。

候補採否閾値、shortlist、SPR5、K24、全根scan、η profile、warmup5roundsと
ML fit、枝長optimizer、評価課金、停止条件を減らしていない。
最終出力はfresh sequence計算とuncached batched dense LU8／別positive recipient実装で検証する。

## 正しさとnative契約

- Release／数学参照36/36、通常native23/23、ASan／UBSan native23/23。
- tree-transfer15,775 checks。独立明示密行列に対する最大scaled error1.98882e-15。
  signed／zero／1e-200／1e100右辺、balanced／ladder、pivot、率gridとrate generationを照合。
  64種64葉modulo7でη0/.3/1の全根・NNI・SPRをeagerとfresh scalar denseで再計算し、
  最大対数尤度差3.41061e-13。
- streamed SPR1,001,926 checks。候補順、全layout、枝長、重複label、3次数root、
  early prefix、所有／rollbackと16探索設定を旧完全生成と照合。
- 追加6組のJC／GTR+G4×DL／DTL／DTLX、ML・全根・SPR・conditional supportで、
  旧版と実評価数、fit/search状態、tree/trace bytes、最終scoreが一致（最大差0）。
- Python参照をOFFにした通常ビルドはPython／Rust／nwkitを探索しない。
  `env -i PATH=/nonexistent`でDTLX fixed評価が独立最終検証付きで成功し、run schemaも検証。
  archived MSC数学参照の一件だけは既存`build-local-msc` binaryをdev symlinkで参照する。

最初の開発試験で、旧Neumann／密行列を直接観測する2fixtureと参照binaryのpathが失敗した。
fixtureは明示的にlegacy solverを選び、参照pathは既存dev binaryへ接続して再実行した。
数値assertionは弱めていない。追加CLI試験の最初の呼び出しではDLに未対応の`--x-rate`を付けて
exit3となったため、そのoptionをDTLXだけへ付けて6組を再実行した。初回logも保存した。

## 固定した測定設計

source208ファイル・製品binary・linked libraries・generator・原本を凍結後、
seed2026122301でpure-X1 4／DTLX8／MSC4／DL4の20family・112入力を生成した。
採用はコピー数6～24／観測種数4以上等の事前metadataのみで、精度を見て選ばない。
η0/.15/.3/.6、100／500site prefix、NJ開始を使う。η／prefix／反復はfamily内で平均し、
独立標本数を増やさない。MSCにη真値はない。

旧版と新版のpaired panelは、共通60秒上限・total500000評価上限、auto η／ML DTL率／
枝長／樹形・根all／SPR5／K24／100rounds／seed0／1worker。
実評価数が一致した組の推定状態・tree・trace・scoreを別途比較する。
同じwall上限と、同じ消費時間または尤度計算回数は区別する。

大規模panelは1000種／1000葉、balanced、JC100sites、`g_i→S_(7i mod1000)`、
検出率`.75+.03*(i mod8)`。凍結後の新しい配列seed3反復は一つのtopology／mappingを共有し、
3独立進化familyではない。同work panelはtotal60000、全ML panelはtotal5000000の安全上限。
どちらもauto η／ML率／枝長／全根／SPR5／K24／100roundsと60秒wall上限を使う。
この人工mapping fixtureには生成η／DTL率の真値がなく、固定評価用の率を真値とは扱わない。

完遂は期限内のexit0、`stop_reason=no-improving-tested-move`、feasibleな独立検証済み出力。
これは設定した探索での局所収束であり、大域ML最適の証明ではない。
partial、max-evaluations、max-rounds、timeout、失敗、期限後出力を別に数える。
kill後のincumbentを回収せず、出力のないrunのRF／η誤差を0にしない。

全5手法は[明示suite](../benchmarks/generax/fair_full_ml_fresh_suite.json)の全入力で各3反復、
同60秒wall上限で新規実測する。3循環反復は5positionを完全には均衡化しない。
専用cacheを使い、歴史的timing importは行わない。
自身のbuild／test／auditとtimed processを重ねず、実行は直列化する。
同じhostは別chatと共有されるため、CPU負荷・thermal条件の完全な一致は保証しない。

実行コマンド（このworktreeのrootから。setupは新しいdirectoryだけを作り、既存結果を上書きしない）:

```sh
"$CMAKE" -S . -B build-tree-transfer -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DPython3_EXECUTABLE="$BENCH_PYTHON" -DAIOI_BEAGLE_SOURCE_DIR="$BEAGLE_SOURCE"
"$CMAKE" --build build-tree-transfer -j6
export PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python
"$CTEST" --test-dir build-tree-transfer --output-on-failure -j6

"$BENCH_PYTHON" benchmarks/generax/full_ml_study.py setup benchmarks/results/full-ml-heldout
"$BENCH_PYTHON" benchmarks/generax/full_ml_study.py run benchmarks/results/full-ml-heldout
"$BENCH_PYTHON" benchmarks/generax/fair_compare.py --aioi build-tree-transfer/aioi \
  --suite benchmarks/generax/fair_full_ml_fresh_suite.json \
  --directory benchmarks/results/fair-full-ml-fresh \
  --cache benchmarks/results/fair-full-ml-cache --no-import
"$BENCH_PYTHON" docs/validation/full_ml_root_agreement.py

# All timed commands finish before analysis/audit.
# Primary analyze's diagnostic bit assertion is preserved; see amendment below.
"$BENCH_PYTHON" docs/validation/full_ml_analysis_amendment.py
"$BENCH_PYTHON" benchmarks/generax/full_ml_verify.py benchmarks/results/full-ml-heldout \
  --output docs/validation/full-ml-independent-verification.json
"$BENCH_PYTHON" benchmarks/generax/fair_compare_verify.py \
  --directory benchmarks/results/fair-full-ml-fresh \
  --cache benchmarks/results/fair-full-ml-cache \
  --output docs/validation/full-ml-five-independent-verification.json
"$BENCH_PYTHON" docs/validation/full_ml_parameter_metrics.py
```

実測で使った`CMAKE`／`CTEST`は主repoの`.tools/cmake-3.31.8-macos-universal/`、
`BENCH_PYTHON`はCodex bundled dev Python、BEAGLEは不変commit
`615c85312953c7febffc0d79b213d060e5302412`の主repo内source。
dev package path、実際のabsolute paths、source／binary SHAは
[protocol](validation/full-ml-protocol.json)とbuild／test logsに残す。
比較baselineは主repoの3939dc0の保存binary／librariesを指し、現在のdirty sourceをビルドし直さない。
通常ビルドとsanitizerは別build directoryでreference OFF、sanitizer側だけ
`AIOI_ENABLE_SANITIZERS=ON`。CLIの実行にこれらdev Python依存はない。

## 同評価数・同60秒上限の結果

未使用20family／112入力、native各112実行。各版success112、partial／timeout／failed／
late-output／missing／unavailable／cache-errorはすべて0、完遂112/112。
全112組で実評価数・fit/search状態・diagnostic状態・tree/trace bytesが一致し、
最終score最大差0。算術を維持した小さいcohortで精度低下は観測していない。

| 指標 | 3939dc0 baseline | tree-transfer版 | 母数・条件 |
|---|---:|---:|---|
| normalized unrooted RF | 0.092307 | 0.092307 | 20family |
| η MAE | 0.197615 | 0.197615 | 真値がある16family／104入力 |
| duplication MAE | 0.045539 | 0.045539 | 同じundated生成率がある16family |
| transfer MAE | 0.017858 | 0.017858 | 同上 |
| loss MAE | 0.090206 | 0.090206 | 同上 |
| wall秒 | 0.826460 | 0.821214 | 20family平均、各60秒上限 |
| peak RSS MiB | 7.866504 | 7.560840 | 20family平均 |
| 完遂 | 112/112 | 112/112 | exit0／既存の収束判定／独立最終検証 |

family幾何wall比（新版／旧版）1.001398、探索的95%CI[0.994223,1.009265]。
小さい入力の速度向上は示せない。率は同じundated dimensionless propensitiesだけを比較し、
GeneRax率やMSCに率真値を割り当てない。コピー数／観測種数で採用した単一family推定であり、
短い配列からの生成率の一致・識別可能性を保証するものではない。

### 1000種・1000葉modulo7

| panel | baseline 返却／完遂 | 新版 返却／完遂 | baseline mean秒 | 新版 mean秒 | baseline mean peak MiB | 新版 mean peak MiB |
|---|---:|---:|---:|---:|---:|---:|
| total60000上限・auto全ML途中 | 3/3・0/3 | 3/3・0/3 | 51.050829 | 9.631256 | 424.083333 | 339.182292 |
| total5000000上限・全ML／60秒 | 0/3・0/3 | 0/3・0/3 | 60.282195 | 60.005892 | 8249.359375 | 200.526042 |
| 固定率η=.3・1997根補助比較 | 3/3・対象外 | 3/3・対象外 | 31.234544 | 13.536117 | 349.708333 | 354.526042 |

60000上限の実計数は両版それぞれ59996／59995／59996（探索59971／59970／59971、
診断24、独立最終検証1）。全3組でfit/search状態、枝長を含むtree bytes、
最終尤度は完全一致し、traceは1e-7以内。速度比は約5.30、peak RSS平均は約20%減。
停止は初期枝長段階、rounds0／根候補0／topology候補0／η0／初期DTL率のまま。
従って**η・率・枝長・樹形をすべて最適化した結果ではない**。

診断の条件付き尤度だけに最大1.8189894035458565e-12の丸め差がある。
primary分析のbit比較はここで失敗し、失敗logと208ファイルの凍結sourceを保持した。
[report-only amendment](validation/full-ml-analysis-amendment.json)で、この
`conditional_slices[*].points[*].log_reconciliation`だけに既存1e-7のscore数値比較を適用した。
fit値・座標・search計数・その他stateはexact、final score差0。
診断bit完全一致の要求は満たしていない。この検証を数値一致へ変更したことを明示する。
native／binary／測定raw出力、solver残差許容差、fit／探索の閾値は変更していない。
この区別を含む[診断差](validation/full-ml-diagnostic-agreement.json)を保存した。

全MLの両版は3/3 timeout。η／率／枝長／樹形を有効にした同じ設定のrunであり、
verified出力がないため大規模全MLのRF・η／率誤差・実計数をNAとする。
60秒のwatchdog後の終了処理もwallに含めた（旧60.147–60.378秒、新60.005–60.007秒）。
timeout RSSは停止までの進行量・最終検証の有無が揃わず、同work memory差ではない。
配列3反復は同一樹形／対応を共有するため、独立family bootstrapはしない。

固定率の補助比較は全3組1997根・計1999評価を完了し、同じtree・state・final score差0、
traceは1e-7以内。D=.02／T=.01／L=.3、η=.3、branch/support offである。
新版は約2.31倍速い一方、RSS平均は約4.82MiB増加した。全条件でメモリ減とは主張しない。
全パラメータ推定や樹形収束の代わりには扱わない。

### 未使用familyの5手法

GeneRax DL／DTL、aioi DL／DTL／DTLX、全112入力×3反復、1680/1680 success、
過去timing再利用0。各336実行、partial／timeout／failed／late-output／missing／
unavailable／cache-errorはすべて0。共通336組は20独立familyを等しく重み付けする。
family RFは順に0.0875／0.0810／0.0882／0.0878／0.0923。
詳細は[5手法表](five_method_comparison.md)。

このcohortではDTLXの全体RFがDTLより高く、差+0.0045、探索的95%CI[-0.0058,0.0173]。
DTLX生成／pure-X1では0.0276／0.0279、MSC controlでは0.3558。
精度による入力・手法の選別は行っておらず、全条件でのDTLX優位は示さない。
MLモデル・origin／ascertainment・探索規則はツール間で違い、生のjoint likelihoodと率を
共通尺度として順位付けしない。新版対旧版の数値一致と、5モデル間の精度差を区別する。

## 独立検証・保存・残る制限

native236測定の全output inventory／RSS／commandを独立確認し、230返却出力のschema・
実計数・収束ラベル、6timeoutの精度NAを検証した。未使用alignment112、
modulo7／quality3、208snapshot member、原本manifest21／ZIP22が一致した。
歴史的7inventoryの延べ206001 hash項目を個別確認した（重複を含み、uniqueファイル数ではない）。
新primary studyの2770ファイルもSHA inventoryを保存した。
5手法は1680inventory／RSS／command、1008 native schema/budget/trace、
DendroPyによる3360 RFチェック、5family平均を独立検証した。

- [primary独立検証](validation/full-ml-independent-verification.json)
- [5手法独立RF／schema／RSS](validation/full-ml-five-independent-verification.json)
- [全raw解析](validation/full-ml-analysis.json)、[率誤差](validation/full-ml-parameter-accuracy.json)
- [全根照合](validation/full-ml-root-agreement.json)、[dev環境](validation/full-ml-environment.json)
- [報告表・115組の状態・2770＋43636保存ファイル検証](validation/full-ml-delivery-verification.json)

生の出力、command、time/RSS log、snapshotとinventoryは
`benchmarks/results/full-ml-heldout`、`full-ml-root-agreement`、
`fair-full-ml-fresh`、`fair-full-ml-cache`に保存する。歴史的cohortは上書きしない。
旧5手法表は[保存版](validation/full-ml-prior-five-method-comparison.md)とGit履歴に保持する。

現時点で1000/1000全MLの60秒収束、1000種/10000葉acceptance、native deadline／
memory limit／checkpoint-resume、deep>512 CLI parserは未達。
開発samplingではSPR候補の大量inside再計算がhot pathだった。
全根η profileや率generationも残るが、kill後にphase時間やincumbentを捏造していない。
精度を維持した探索のさらなる再利用が必要であり、候補やfitを減らして目標達成とはしない。
この証拠は3939dc0ベースのundated topology単位のworktreeに限り、並行dated変更へ自動的に外挿しない。
publication、remote作成、pushは行っていない。
