# 真の樹との再最適化診断と精度を保つ大規模改善

2026-10-14。添付worktree `full-ml-60s/aioi` で、保存した055c7a7の
`build-tree-transfer/aioi` と新しい `build-ml-gradient/aioi` を比較する。
主checkoutのdated対応・原本bundle・ZIP・過去の測定を変更しない。

**1000種・1000葉の全パラメータMLを60秒以内で完遂する目標は未達。**
旧版・新版・解析方式はすべて0/3完遂、3/3 timeout。精度を維持した既定版は
約60000trialの途中状態を9.3230→8.0625秒へ短縮したが、peak RSSは増加した。

## ① 固定樹形での再最適化

以前の未使用cohort seed2026122301は今回から開発用とする。
全MSC4 familyの100/500site、およびmetadata順の最初のpure-X1・DTLX familyの
η0/.3とDL familyの100/500siteを使う。18入力・真の樹と推定樹の36組。
精度による採用ではない。推論製品には真の樹を渡さない。

JC・undatedでは、固定unrooted topologyの枝長項とreconciliation項を別々に
最適化できる。枝長は全辺の開始値.01/.1/1、最大128座標sweep、目的関数の
改善1e-7以下で停止。全根位置に対しη0/.2/.5/1から既存の結合DTL率/η
multistartを最大64pass繰り返す。各樹形に同じ500万評価上限・240秒watchdog。
終了後は独立native sequenceとfresh uncached dense LU8/positive recipientで検算。
unrooted splitを保存していることも確認する。

36/36は設定した停止条件に到達した。推定樹の再fit改善は最大3.3903e-8。
真の樹が明確に高いjoint尤度を持つ例はなく、異なる樹形のMSC6入力では
真の樹のjoint尤度が低かった。以下は真の樹−推定樹の再最適化後の差。

|family/site|joint差|sequence差|reconciliation差|
|---|---:|---:|---:|
|MSC01/100|−12.679220|+6.560540|−19.239761|
|MSC01/500|−4.026339|−3.370601|−0.655738|
|MSC02/100|−0.359060|−0.244764|−0.114296|
|MSC02/500|−2.655634|−2.645476|−0.010158|
|MSC03/100|−26.154034|+11.501129|−37.655163|
|MSC03/500|−9.283731|+11.793373|−21.077104|

この範囲では、真の樹の探索漏れという説明を支持しない。有限配列とDTLXの
目的関数・モデル適合性の影響を示す。生成樹が常にML解になるわけではなく、
すべての樹形の大域最適性や、誤差の唯一の原因を証明する実験ではない。
X1は完全MSCではなく、MSCのη真値・ILS率は定義しない。

## ② 同じ尤度の解析勾配と計算再利用

`UndatedDtl::evaluate_gradient` はD/T/L propensityとηのforward derivativeを
計算する。観測絶滅の最小固定点をimplicit differentiationし、hidden system
`M x=b` の微分を `M dx=db−dM x` で解く。leaf/raw B/X1の和、同一種コピーの
階乗係数、originとat-least-one補正を保つ。符号付きrecipientの和はdisjoint
sibling sumsで求める。η=0/1でもゼロ重みのX項の微分を消さない。
raw Bの内部に追加Xを適用しない。スケーリングは評価点での定数として扱う。

`--rate-optimizer analytic` は結合simplexを解析勾配付きprojected BFGSへ替える
明示的な実験機能。従来の開始点と座標Brent・率/ηの厳密境界・最良incumbent・
共通評価上限・独立最終検証は保つ。ML目的関数とX1モデルは同じである。
fixed/evaluate/sequence-onlyへの指定や不明なmodeはexit3。既定は`legacy`。
gradient付き1点は1論理trialとし、内部の追加signed solveは別に測る。
同trial数を同じ物理計算量と呼ばない。
勾配APIの`score.bilinear_operations`は未集計（0）であり、物理仕事の比較に
使わない。各generationの実際のsigned/ordinary linear solveはTimingSessionで集計する。

開発用modulo7固定樹の200trial比較では、16/64種とも両方式がpartial。
解析方式のjoint値は既存方式をそれぞれ約2.10235/6.17814下回った。
1000/1000の固定樹parameter fitは両方式とも60秒timeout。forward derivativeの
検算成功を、最適化・精度・速度の改善とは扱わない。この観測のため既定値を
変更せず、後述する新規cohortを見てから設定を調整することもしない。

既定の探索を変えず、32種以上かつ64gene以上のcompact inside/raw B cacheに
LRUを使う。一括消去を個別退避に替え、4096entry/64MiBのaccounting上限は
維持する。LRU metadataもentryごと128byteを計上する。値の再計算・operandの
来歴は変わり得るため、全入力でbit同一とは主張しない。root direction cacheの
128MiB/8192entry上限、率/ηのexact key、raw BとFの区別、全候補の採点を保つ。
directionのiteratorは再帰中の退避前に存在判定を保存する。

配列backendは既存の正確なtip dependencyからBEAGLE buffer番号を取得し、
毎回のtip map構築を省く。枝長採否は同じ全体BEAGLE計算で検証し、更新時の
全Tree copyを一つのlength更新とrollbackへ替える。候補・root・SPR radius・
shortlist・warmup・停止閾値・尤度の誤差許容を削減しない。

## 検証・測定設計

Release/数学参照37/37、reference OFF通常native24/24、ASan/UBSan native24/24。
勾配296項目は独立denseの有限差分と一致（最大scaled差1.73873e-5）。
追加12組は解析optimizerの境界・penalty微分・incumbent・予算をdenseで検証。
240個の大規模cache/root/η操作は実際のLRU退避を起こし、独立dense値・上限を
検証する。製品build/runtimeにPython・Rust・nwkitを加えていない。
`env -i PATH=/nonexistent`の通常native DTLX fixed評価も、独立最終検証と
schema検査に成功。初回は必要な`--dtl-parameters`を省いて明示的に拒否され、
率JSONを指定して再実行した。CLIの暗黙model/率fallbackは加えていない。

最初の有限差分試験のη0ではh=1e-5による片側2次差分の打切り誤差が閾値を
超えたため、hを1e-6へ縮小して再検算した。assertionの閾値は緩めていない。
参照試験の初回は開発用SciPy/PYTHONPATH不足で3件失敗し、独立dev directoryの
SciPy1.18.1と絶対PYTHONPATHを設定して37/37成功。失敗logも保持する。

source/binary/librariesを固定してからseed2026122401の20family/112入力を生成。
DL4/pure-X1 4/DTLX8/MSC4、η0/.15/.3/.6、100/500site、同じNJ開始。
metadataによる6..24gene/観測4種以上等の採用のみ。すべての5手法を全入力で
3循環反復、新しい専用cacheで実測する。旧timingをimportしない。
既定の旧/新版と解析実験は全112入力に同じ60秒・500000trial上限を使う。
大規模は新しい3配列seed、一つのbalanced1000/1000 topology、JC100site、
modulo7 mapping、検出率.75+.03*(i mod8)。η/DTL生成真値はない。
60000trial panelと全ML/5000000trial/60秒panelを分け、partial/timeoutを残す。
全ML完遂は期限内exit0・feasible・独立検証・no-improving-tested-moveであり、
設定した局所収束を意味する。全root固定率の補助panelをML収束とは数えない。

## 確定結果

既定の旧/新版は、全112組で実評価数・model/search状態・branch/tree/trace bytes・
最終scoreが一致（最大差0）。共通diagnostic scalarも差0。誤差許容を緩めた
report-only補正は今回不要だった。既定のmatched actual-count証拠は、以下の
大規模3組と合わせて115組である。

|未使用cohortの指標|旧版055c7a7|新版既定legacy|解析方式（実験）|母数|
|---|---:|---:|---:|---|
|RF|0.03880389|0.03880389|0.03880389|20family|
|η MAE|0.17876721|0.17876721|0.17876754|既知16family/104入力|
|D MAE|0.04984082|0.04984082|0.04984173|同じnative生成率の16family|
|T MAE|0.03143873|0.03143873|0.03143897|同上|
|L MAE|0.07084302|0.07084302|0.07084060|同上|
|family平均wall秒|0.802856|0.796365|0.723729|各入力60秒上限、一反復|
|family平均peak MiB|7.780859|7.969824|7.914746|同上|
|正常完遂|112/112|112/112|112/112|configured local convergence|

各方式のpartial/failed/timeout/late/missing/unavailable/cache-errorは0。
既定のfamily幾何wall比は1.000322、探索的95%CI[0.988173,1.017209]で、
小規模の速度改善を示さない。解析方式の比は0.868255、同CI[0.842753,0.894206]。
解析方式は112/112でRF同値、joint差[−1.24555e-8,+1.31753e-8]だが実評価数の
一致は0/112。平均trialは既定87791.857、解析90465.813。少ない仕事で同じ解を
得たとは呼ばず、同じwall上限下の小規模実験とする。生成率はnative単位のみ。

|1000/1000 modulo7 panel|方式|返却/全ML完遂|状態|mean wall秒|mean peak MiB|
|---|---|---:|---|---:|---:|
|約60000trial|旧版|3/3・0/3|partial3|9.323045|344.625000|
|約60000trial|新版既定|3/3・0/3|partial3|8.062512|359.869792|
|全ML/60秒/500万trial|旧版|0/3・0/3|timeout3|60.005601|201.541667|
|全ML/60秒/500万trial|新版既定|0/3・0/3|timeout3|60.005243|215.651042|
|全ML/60秒/500万trial|解析方式|0/3・0/3|timeout3|60.005066|215.375000|
|固定率η=.3/全1997根|旧版|3/3・対象外|partial3|14.235844|346.968750|
|固定率η=.3/全1997根|新版既定|3/3・対象外|partial3|14.105856|346.802083|

約60000trialの実総数は59996/59995/59996で旧/新版が一致。丸めた上限から
推定した計算回数ではない。時間は13.5206%短縮、RSSは4.4236%増加。
model/search/tree/trace/final scoreは同一だが、round/root/topologyは0、η0と
初期DTL率のまま、initial branchの途中である。全ML推定の精度評価ではない。
全ML timeoutには検証済み出力・実評価数・RF・η/率MAEを補わずNAとする。
timeout RSSは進捗不一致のshared-wall観測。3配列seedは独立familyではない。
固定率/branch-offの根panelは1999trial、最終score差0、tree/trace/状態一致。
その時間差は小さく、根の選択が終わっても次のNNI評価上限でpartialになる。

全五手法は1680/1680 success、reuse0、common336組/20family。
RFはGeneRax DL/DTL、aioi DL/DTL/DTLXの順に
0.0810/0.0461/0.0753/0.0488/0.0388。
DTLX−DTLは−0.0100、探索的family bootstrap95%CI[−0.0177,−0.0034]。
今回DTLXが低いRFでも、旧版が同じ入力で同じ0.03880389を返すため、実装の
精度改善と解釈しない。違うcohortの過去順位と今回順位を変更効果にしない。
[五手法表](five_method_comparison.md)と保存した前表を合わせて参照する。

独立監査は215 snapshot/source、原本manifest21/ZIP22、未使用alignment112、
modulo7入力3、native351 inventory/command/RSS、342 schema/count/停止状態、
336 DendroPy RF、9 timeoutのNA、固定樹36の停止/形状、過去2829ファイルを検証。
五手法は1680 inventory/RSS/command、3360 RF、1008 native schema/count/trace、
5 family集約を別に確認。詳細は
[独立監査](validation/ml-gradient-independent-verification.json)、
[五手法監査](validation/ml-gradient-five-verification.json)、
[parameter/resource集約](validation/ml-gradient-parameter-metrics.json)。

再現コマンドは新しいdirectoryを使い、保存済み測定を上書きしない。
dev PythonはCodex bundled runtime、package pathは絶対指定、CMake/CTestは
主repoのCMake3.31.8、BEAGLEは既存不変commit615c8531のsourceを使った。

```sh
# source/binaryの当該versionを構築した後、新規ディレクトリでのみsetupする。
"$BENCH_PYTHON" benchmarks/generax/ml_gradient_study.py setup NEW_STUDY
"$BENCH_PYTHON" benchmarks/generax/ml_gradient_study.py run NEW_STUDY
"$BENCH_PYTHON" benchmarks/generax/ml_gradient_study.py analyze NEW_STUDY
"$BENCH_PYTHON" benchmarks/generax/fair_compare.py --aioi build-ml-gradient/aioi \
  --suite benchmarks/generax/fair_ml_gradient_fresh_suite.json \
  --directory NEW_FIVE --cache NEW_CACHE --no-import
# 固定樹診断・根補助・監査には保存したprotocol/sourceを使う。
```

当該studyのraw入力/outputs/source snapshotは`benchmarks/results/ml-gradient-heldout/`、
根補助は`ml-gradient-root-agreement/`、診断は`ml-gradient-diagnosis-v2/`に保存。
初回診断driverのdirectory二重作成assertも失敗logを保持してv2で復旧し、
nativeコードや予算を変更していない。
