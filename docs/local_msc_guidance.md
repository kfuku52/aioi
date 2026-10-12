# 局所MSCによるDTLX診断・候補選択

2026-10-13。初版は **DNA・JC・DTLX** の明示的な追加機能で、既定値はoff。
全体の目的関数は従来の `log_sequence + log_summed_DTLX` のままである。
MSCの値を目的関数へ追加せず、X1の生成核・非重複条件・逆再帰・ηの意味も
変更しない。ηの局所化、ILS/Tイベントposterior、完全なDTL＋MSCではない。

**今回の同一予算比較では精度・速度の改善を確認できなかった。**
136入力でRF改善0、同値134、悪化2。局所診断は実装・検算済みだが、
候補選択は実験用のoff既定として保持する。以下に主比較・追加監査・再現方法を記す。

## 診断の定義

観測配列のある種だけを固定種樹から誘導し、単分岐を抑制する。その未根付き
種樹の内枝に接する4領域から、各領域の辞書順最初の種と、その種の辞書順
最初の遺伝子を選ぶ。重複するquartetを除き、辞書順で並べた候補から均等な
位置を最大16個選ぶ。候補の遺伝子樹や真値によって診断領域を変えない。
4種を観測できない場合、diagnosticは0領域を報告し、selectは終了コード3。

数値種樹枝長は一切使わない。誘導quartetの有効内部枝長t（coalescent単位）に
明示的な指数事前分布 `t ~ Exp(mean=μ)` を置く。MSCの3つの未根付き樹形確率を
積分すると、種樹一致確率は `1−2/[3(1+μ)]`、各代替樹形は `1/[3(1+μ)]`。
既定μ=1では2/3、1/6、1/6となる。μは推定人口史ではなく、感度を持つ仮定。

各quartetの配列で3樹形のJC枝長を別々に局所最適化する。未根付き5枝のうち
根位置による冗長性を除き、各樹形最大96回の配列評価、最大4座標パスで
最良の検証済み値を保持する。大域最適性は保証しない。
`MSC_prior × exp(profile_sequence_log_likelihood)` を3樹形間で正規化する。
これは **診断・探索用の正規化指標** で、枝長を積分したposteriorや
ILS/T/Xイベント確率ではない。返却遺伝子樹の誘導quartetも表示する。

同一家族のquartetは相関するため、独立な観測数・標準誤差として扱わない。
多コピー種も代表1コピーを使うが、orthologyや単一locusは保証されない。
`multicopy_species` とコピー規則を出力する。この場合の純MSCは近似診断であり、
重複・transfer・lossを条件にした局所coalescent尤度ではない。

## 候補選択と予算

selectでは各候補の誘導quartetに対応する指標の平均対数値で順位を付ける。
従来のjoint上位K・sequence上位4・reconciliation上位4を保ち、探索的4候補の
枠をMSC指標上位4に置換する。全候補の初回DTLX評価、stall時の広い救済候補、
根・D/T/L・ηの更新は保つ。候補の採否と最終検算は必ず本来のDTLXスコア。
同じ評価上限内で、旧方式の探索的候補を保持した保証や精度優位はない。

診断プロファイルは一度だけ作り、selectではその配列評価回数を共通探索上限に
含める。割当上限は `min(8192, max_evaluations/10)`。その分を全探索段階の
共通予算から引き、traceの評価番号にも加算する。候補順位の計算回数・cache hit・
選択した追加候補数・プロファイル時間を別に記録する。
プロファイル配列評価と本体のjoint/branch/parameter評価は単位費用が異なるため、
実時間も別に比較する。

diagnosticでは探索後にプロファイルを作り、既存の探索結果・評価回数を変えない。
この診断費用は探索外の費用として報告するが、全体の実行時間に含める。
短い予算でのプロファイル打切りは出力に明示する。現在の新規候補選択は
初回の全NNI/SPR候補評価を省略しないため、それ自体を高速化する機能ではない。

## 使用例

通常のC++20/CMakeビルドで利用でき、Python/Rust/nwkitは不要。
比較用ビルドは旧prefixを変更しない `build-local-msc` に作成した。

```sh
build-local-msc/aioi infer \
  --species-tree S.nwk --gene-tree initial.nwk --alignment family.fasta \
  --mapping mapping.tsv --datatype dna --model JC --reconciliation DTLX \
  --parameter-mode ml --x-rate auto --local-msc select \
  --local-msc-mean 1 --local-msc-windows 16 \
  --root-search all --topology-moves spr --spr-radius 5 \
  --candidate-refinements 24 --max-evaluations 200000 --max-rounds 100 \
  --prefix results/family
```

`--local-msc diagnostic` はinfer/evaluateの診断のみ、offは従来の動作。
selectはbranch-refining inferと正の候補枠、30以上の評価上限が必要。
JC以外や、offへのMSC補助オプション指定は明示的に終了コード3。
平均値・領域数の不正入力はコード2。上限打切りは通常と同じコード6で
最良の検証済み樹を残す。研究指標はrun JSONの `local_msc` に出力する。

## 検証と比較設計

Native testsは、MSC事前分布、独立native pruning、根位置・入力枝長・子順序への
不変性、観測しない種の誘導、配列証拠が種樹事前を上回る例、予算・unsupported
契約を確認する。独立Python oracleは27の局所配列尤度を再計算し、最大差
5.12e-13。指数事前の数値積分、3樹形の正規化も確認する。通常・参照CTest
**21/21**、ASan/UBSan native CTest **14/14** 成功。

X1・MSC・MLMSC-II各1入力で、offの新ビルドと保存済みDTLXのスコア・モデル・
樹・評価回数が完全一致する。diagnosticの追加もDTLXスコアを変えない。
保存済みbaselineはGit9793b0f、`build-coalescent/aioi` を保持する。

開発用seed2026101801の6ファミリー・32入力・64実行で動作と候補選択の
実行を確認した。mainの選択規則・μ・領域数はここから精度で調整していない。
別seed2026101701でsource/binary/library/protocolを凍結してから新規生成する。
初期setupの外部simulatorパス不足もログに保持し、復旧後は元workspaceの
MLMSC-IIを読み取り専用で参照する。GPL実装は開発生成専用で、native製品へ
コピー・翻訳・リンクしない。

主比較は26独立ファミリー・136入力・272実行。X1は8個のH、η=0/.3、8/16種、
4組のD/T/L propensity。MSCは8/16/32種×N=.05/.5×balanced/ladderの12 genealogy。
MLMSC-IIはcoalescent rate1/10、timed D/T/L=.05/.2の6家族。100/500 sites、NJ/random。
X/jointの6..24コピー・4種以上という生成選別は全attemptを記録し、真の不一致・
推論結果では選別しない。copy-count選別はnativeのN≥1補正と同じ条件ではない。

両方法は同じJC・ML D/T/L/η・SPR5/K24・全根・200,000評価・100rounds・60秒・
1thread。serialで方法順を交代し、診断費用を含めた実時間・RSSも測る。
主指標はsuite別のunrooted RF。初期樹・配列長・ηが同じHを共有するため、
family単位で平均し、10,000回のpaired family bootstrapを用いる。partialも保持。
欠落樹へRFを補わず、全終了状態と欠落ペアを表示する。
η誤差はX1生成時だけ測り、MSCのηをILS率と呼ばない。真のT=0での正の
transfer propensityも、イベント検出の指標とは区別する。

詳細記録は `benchmarks/results/local-msc-heldout/`、source snapshotと
`evaluation-protocol.json`、結果・独立検算を保持する。

## 新規比較の結果

272実行すべてが樹を返した。既存DTLXは正常114・partial22、局所MSC選択は
正常115・partial21、合計正常229・partial43。失敗・timeout・欠落ペアは0。
partialはすべて評価上限で、主評価から除外していない。

|生成suite（独立家族／入力）|既存DTLX 平均RF|局所MSC選択 平均RF|改善／同値／悪化|ペア実時間比の中央値|
|---|---:|---:|---:|---:|
|X1（8／64）|0.042708|0.042708|0／64／0|0.993|
|MSC（12／48）|0.206001|0.207438|0／46／2|1.018|
|MLMSC-II（6／24）|0.175397|0.175397|0／24／0|1.002|

RFは正規化unrooted RF、低いほど良い。実時間比は局所MSC選択／DTLXで、
診断・候補順位付け・全探索を含む。1より小さいほど速い。単一ホストの小さな
比の差を速度優位と解釈しない。全136ペアの実時間比中央値は1.006、平均時間は
DTLX2.330秒、局所MSC2.369秒。メモリ平均は7.87／8.13MB（bytes/10^6）。

suite内の入力数は家族間で等しく、上表の平均はfamily平均と一致する。
MSCのfamily平均差（局所−従来）は+0.001437、95% family bootstrap区間は
[0, +0.003592]。X1／jointは差0・区間[0,0]。全suiteを家族均等でまとめると
0.148695→0.149358、差+0.000663、区間[0,+0.001658]。入力均等の平均
0.123757→0.124264とは重みが違うため区別する。未探索の条件への同値保証ではない。

DTLX目的関数は改善3・同値130・悪化3で、RFの改善は0。X1でのη MAEも
両方式0.223304で変わらない。真T=0のMSCで正のtransfer propensity（>.001）の
割合は両方式29/48。これはイベントの誤検出率ではなく、ILS/Tの識別改善は
示していない。2431追加候補・2240選択roundsを記録しているため、比較中に
機能が実行されなかったわけではない。

![精度差と全入力ペアの実時間比](figures/local_msc_comparison.png)

左は家族平均RF差と95%区間。右は全入力の実時間比で、橙点は少なくとも
片方が評価上限に達したペア。菱形はペア比の中央値。全結果を保持する。

## 悪化例の追加監査

主結果を変更せずに、32種・N=.05・500sites・random初期樹のbalanced/ladder
2入力を調べた。RFはそれぞれ .482759→.517241、.965517→1.000000。
両方式とも200,000評価の上限に達している。主結果の目的関数差は
−18.689／−24.775。双方の返却樹・枝長を、双方の最終D/T/L/ηで保存済み
DTLXに再評価すると、どちらのパラメータでも旧返却樹のスコアが高い。
この2例の悪化は、MSCを目的関数に加えた結果やスコアの誤算ではない。

追加監査では旧方式の上限を195,440、新方式を204,560に変更する。
4,560回の局所プロファイル費用を差し引くため、後者の本体予算は200,000。
新方式に費用分を追加すると2例とも旧方式の主結果と同じRF・目的関数に
戻った。旧方式の減額版はbalancedのRFも.517241へ悪化、ladderのRFは同値で
スコアが低下した。限られた予算の配分がこの2例へ影響しているという証拠である。
この追加予算比較を主比較の置換や、新方式の精度優位の根拠にはしない。
μ・領域数・候補数の再調整やheldout入力の再抽選は行っていない。

局所プロファイル作成時間の比率はnative実行時間の中央値0.35%と小さいが、
評価回数の予算単位は本体と同じ費用ではない。32葉では4,560/200,000=2.28%を
割く。さらに全候補への順位付け費用もある。現在の選択規則は既存の広い候補枠を
補助するだけで、全候補のDTLX初回評価を減らさない。このため速度改善の仕組みは
まだない。診断を使った安全な枝・候補の絞り込みや、ηへの校正済み情報の導入は
別の実装・新規評価が必要である。

## 局所診断だけのスケーリング

独立したnative診断targetでbalanced単コピー樹・JC・100/500sitesを生成し、
32/128/1000葉の各セルを3回、計18回測った。最大16領域・8192評価の上限を固定。
候補領域は29/125/997だが、プロファイルする領域は16。

|葉数|100sites 実時間中央値|500sites 実時間中央値|500sites 最大RSS|
|---:|---:|---:|---:|
|32|0.0174秒|0.0261秒|4.41MB|
|128|0.0169秒|0.0302秒|5.23MB|
|1000|0.0397秒|0.0721秒|13.50MB|

プロセス起動・入力・診断出力までを含む。初回の32葉100sitesは0.316秒で、
初回起動の遅い値もraw記録へ残す。全反復の診断JSONは同一、追加288局所配列
プロファイルを独立検算し、最大差3.64e-12。これは **局所診断の範囲** であり、
1000葉でのDTLX尤度・全候補探索・精度を測っていない。選んだ16領域の代表性も
保証しない。完全MSC／DL+MSC／DTL+MSCの1000葉対応を意味しない。

## 検算記録と再現

272件を保存済みdense DTLXで再評価し、目的関数・sequence・reconciliationの
最大差1.82e-12。独立SciPy sequence272件は1.46e-11、DendroPy RF544件を
照合。局所プロファイル2664件は3.64e-12。MSC値が目的関数に入らないこと、
事前・指標の正規化、誘導樹形、全評価上限・単調trace・source/binary/library/
input hashesも検証した。出力の枝長をBEAGLEから別実装へ渡して照合している。

通常CMakeビルドはC++のみ。以下は開発検証の実際のコマンド例で、ローカルの
CMake/Python runtimeをPATH・`PYTHONPATH`で用意する。参照試験時だけPythonを使う。

```sh
cmake -S . -B build-local-msc -DCMAKE_BUILD_TYPE=Release \
  -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=ON -DPython3_EXECUTABLE=/path/to/python3
cmake --build build-local-msc --parallel 4
ctest --test-dir build-local-msc --output-on-failure
cmake -S . -B build-local-msc-sanitize -DCMAKE_BUILD_TYPE=Debug \
  -DBUILD_TESTING=ON -DAIOI_BUILD_BENCHMARKS=ON \
  -DAIOI_ENABLE_REFERENCE_TESTS=OFF -DAIOI_ENABLE_SANITIZERS=ON
cmake --build build-local-msc-sanitize --parallel 4
ctest --test-dir build-local-msc-sanitize --output-on-failure
```

ビルドprefixは凍結binaryを保持するため再ビルドしない。再検証用ビルドは別名を
使い、研究cohortの再生成も既存出力へ上書きしない新しいdirectoryを渡す。
study scriptは凍結baseline `build-coalescent/aioi`（9793b0f）と新binaryを使い、
MLMSC-II sourceは既存workspaceの読み取り専用パスを記録する。

```sh
python3 benchmarks/generax/local_msc_study.py setup --directory benchmarks/results/NEW-STUDY
python3 benchmarks/generax/local_msc_study.py run --directory benchmarks/results/NEW-STUDY
python3 benchmarks/generax/local_msc_study.py analyze --directory benchmarks/results/NEW-STUDY
python3 benchmarks/generax/local_msc_results_verify.py --directory benchmarks/results/NEW-STUDY
python3 benchmarks/generax/local_msc_scaling.py --directory benchmarks/results/NEW-SCALING
python3 benchmarks/generax/local_msc_posthoc.py \
  --study benchmarks/results/local-msc-heldout --directory benchmarks/results/NEW-AUDIT
```

Versioned summaries: [protocol](validation/local-msc-heldout-protocol.json),
[build/test commands](validation/local-msc-build-commands.json),
[analysis](validation/local-msc-heldout-analysis.json),
[independent verification](validation/local-msc-heldout-verification.json),
[oracle](validation/local-msc-oracle.json),
[post-hoc audit](validation/local-msc-posthoc-summary.json),
[diagnostic scaling](validation/local-msc-scaling-summary.json),
[preservation](validation/local-msc-preservation.json)。全raw出力・source snapshot・
SHA-256 manifestsはignored `benchmarks/results/` に保持する。
元bundle21件・ZIP22entriesと既存3研究のsource/binary/input/resultを照合し、
元版Gitを参照して新しい実装とのhash差を区別する。remote作成・公開・pushは行わない。

M4の追加探索・診断とM6の限定的計測が今回の実装範囲。T-B01〜08のうちnative
build/runtime独立性は再確認したが、今回の差分で新規配布・container・全install
監査は行っていない。dated、AA/codon/FreeRate、resume、イベントtraceback、
大規模DTLX全体解析や推定精度保証は引き続き未達である。
