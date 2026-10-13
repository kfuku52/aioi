# 局所MSCを用いたη推定補助

2026-10-13。DNA JC・undated DTLX・auto ηのML inferenceへ、明示的な
実験機能 `--msc-eta proposal|regularized` を追加した。既定off。
以前の局所MSC候補選択とは別で、NNI/SPR候補枠は従来方式を保つ。
X1核・summed DTL reconciliation・種樹・観測過程は変更しない。

**新規30 family・264入力で、η精度・樹形精度・速度の全般的な改善は確認できなかった。**
純X1だけでは正則化のη MAEが下がるが、D/T/Lを含む条件では逆方向となり、
既知ηの全条件をまとめるとほぼ同値。大きいηの過小推定や、真η=0の誤差増加がある。
実験機能を既定offで保持し、η推定の一般的な改善策として推奨しない。

## 何を推定補助へ渡すか

[局所MSC診断](local_msc_guidance.md)と同じ、固定種樹とmappingから定めた
最大16領域のquartetを使う。種樹の数値枝長は使わず、有効内部coalescent枝長に
Exp(mean=μ)事前を置く。各3樹形の局所JC profile値をℓwjとする。
MSC事前を重ねて使わないよう、ここでは配列だけから
`qwj = exp(ℓwj) / Σj exp(ℓwj)` を計算する。これはprofile指標で、
樹形posterior・bootstrap support・独立観測ではない。

種樹一致splitをswとして、

```
d = mean_w(1 − q_w,sw)
d0 = 2 / [3(1+μ)]
a = 1 − 3d0/2 = μ/(1+μ)
h = clip((d−d0)/a, 0, 1)
c = mean_w[1 − entropy(q_w)/log(3)]
κ = λ × c × a²
```

d0はMSC事前でのquartet不一致確率。hは、MSC分布へ対称な単一内枝NNIを
加えた代用チャネル `d(h)=d0+a*h` による残差指標である。
**hは、根付きfamily X1のηへ厳密に換算した値ではない。** 実際、潜在樹
`((a,b),(c,d))` に根付きX1を作用させると、η=0/1/3/1でもunrooted splitの
不一致確率は0だが、単一unrooted内枝NNIでは0/1/3/1となる。正確な有理数
forward kernelでこの反例を検算している。局所射影とX1の違いを隠さない。

全regionに均等な重みを使い、その平均を取る。region数をκへ掛けない。
多コピー種の代表1コピーを使う領域は従来通り明示し、orthology・同一locusや
純MSCの妥当性を保証しない。κのcは配列profileの識別度であり、推定分散ではない。
μが小さく代用チャネルの傾きが弱い場合もa²で正則化を弱める。

## 2つの実装

`proposal` はhを初回のD/T/L/η結合simplexの追加startと、root/η profileの
追加評価点へ渡す。既存の初期値・0/1端点・.2/.5点を保持し、同じD/T/L/ηの
初期状態が既にある場合は追加しない。新たな試行は
実際のDTLX尤度で評価し、共通予算へ数える。目的関数は従来のMLと同じ。

`regularized` は同じ追加候補に加えて、

```
objective = log_sequence + log_summed_DTLX − κ(η−h)²
```

を使う。配列を使って作った **データ依存の経験的正則化** で、別の独立尤度や
Bayesian prior/posterior・完全MSC統合とは呼ばない。schema上の
`scores.log_parameter_prior` に項を分離し、`objective_kind=penalized_joint_tree`、
`model.criterion=local_MSC_empirical_eta_penalty` を出力する。正規化定数は含まない。
単純にMSCの尤度をDTLXへ足す手法ではない。regularizedの目的関数と旧MLを
そのまま尤度差として比較しない。λ=0でも指定modeを保持し、暗黙のモデルfallbackはしない。

正則化は、初期樹・branch trial・候補樹・root/η・D/T/L・sequence seed/probe・
最終dense再評価まで同じκ/hを使う。hとκは探索前に一度作り、候補G・真値・
推定結果から更新しない。η=0境界のincumbentも同じcriterionで保持する。
条件付きparameter診断のsliceは従来通りraw reconciliationで、MAP profileではない。

`--msc-eta-strength` はregularized専用、[0,10^6]、初期既定16。
`--local-msc-mean` [.01,10]と`--local-msc-windows` [1,64]はこの機能でも使える。
初版はinfer・ML・JC・DTLX・x-rate auto・4観測種以上・30評価以上が必要。
evaluate/fixed η/HKY/GTR、局所候補選択との同時使用、正の線形x-penaltyとの
同時使用は終了コード3。入力数値の不正は2。通常の予算打切りは6で返却樹を保持する。

## 総予算と比較の事前定義

保存済みbaselineはd758f49の `build-local-msc/aioi`（局所機能off）。新buildは
`build-msc-eta-v2`。X1/MSC/MLMSC-II各1例で、新機能offの新buildのスコア・model・
返却樹・評価回数がbaselineと完全一致する。旧buildは再ビルドしない。

両方法へ **総評価上限200,000回、60秒、1thread** を与える。探索用CLI上限は
199,971とし、最終dense再評価1回＋条件付きparameter診断最大28回の枠を確保。
局所profileの評価は `min(8192, search_cap/10)` 内で作り、その分を探索上限から
引く。全NNI/SPR/root/rate/branchの試行も既存の共有枠を使う。返却時に
`search.evaluations + final_verification + parameter_diagnostic_evaluations <= 200000`
を検証する。各評価の単位費用は異なるため、時間上限も同じにし、診断・順位付け・
全探索・最終検算を含む実時間とCPU時間を報告する。正常終了が早い入力へ空回しはしない。

SPR radius5・joint候補K24・全根・max rounds100／開始したsearch・JC・D/T/L/η推定・
root support offを揃える。同一ホストでserial実行し、方法の順序を入力ごとに回す。
PIPE/communicateで終了を待ち、sub-second実時間へtimeout waitのpolling粒度を混ぜない。

開発用seed2026102001は4独立H/枝長draw、η=0/.15/.3/.6、100/500sites、NJの
32入力・160実行。λ=0（proposal）/4/16/64を比較する。家族平均η MAEが最小で、
家族平均RFがbaseline+.01以下の強さを採用する。同値は弱い方を選ぶ。
ここで決めたλとsource/binary/libraryを、新規heldout生成前に凍結する。
この事前calibrationの計算費用は別に記録し、入力ごとの速度から隠さない。

修正前prototypeの開発cohortではλ=64が選ばれた。family平均η MAEはbaseline/proposal
0.185692、λ4=0.184592、λ16=0.180105、λ64=0.163640。
RFはbaseline/proposal0.045353に対しλ64で0.050561と少し悪化するが、事前guard
+.01以内である。これは開発データでの選択結果で、heldoutの優位とは区別する。
160実行の合計wall時間は197.80秒。これを含む研究開発全体の費用と、同じ
上限を与えた入力ごとの推論費用は異なる。calibration込みで旧方式と同額とは
主張しない。特定条件で校正した値を一般データの既定値へ昇格させない。

最初の比較は追加初期値の重複により中断し、source snapshot・binary・途中の結果を
保存した。修正はheldout精度集計を読む前のcode reviewによるもので、μ・λ選択規則・
候補枠・評価上限は変更しない。修正後は同じ開発seedで再校正し、別の新規seedで主比較する。

修正版の開発160実行でもλ64が選ばれ、上記のη MAE・RFは同一だった。
修正版calibrationのwall合計は201.73秒。修正後の回帰試験では、重複した第一startと
他の既存startの両方について、追加しない場合との評価回数・η・scoreの完全一致を確認した。

heldout seed2026102301は、純X1の4H、undated DTLXの8H、MSCの12 genealogy、
MLMSC-IIの6 familyの計30 family。X1/DTLXはη=0/.15/.3/.6、全て100/500sites・
NJ/random。合計264入力、baseline/proposal/regularizedの792実行を行った。
DTLX/jointの生成選別は6..24コピー・4観測種以上のみで、全attemptを記録する。
実現した不一致・η推定・RFでは選別しない。外部GPL MLMSC-IIは開発生成専用で、
元workspaceを読み取り専用で参照し、nativeへコピー・翻訳・リンクしない。

η精度の主評価は、生成ηが既知の純X1/DTLXだけでMAE・RMSE・biasを測る。
MSC/jointではDTLX ηのパラメータ真値が定義できないため、η値を記述するに留める。
ηをILS率や実現X block割合に読み替えない。樹形の真値は観測G。
主比較はsuite別family平均のpaired RF・η MAEと10,000回family bootstrap。
同じHを共有するη・サイト長・初期樹を独立なfamilyとして数えない。
partialを主集計へ残し、失敗・timeout・欠落ペアを表示し、欠落RFは補わない。

## 検証済み範囲

通常・参照CTest23/23、ASan/UBSan native CTest15/15成功。
新しいnative testsは、正確なX1 kernelでの二次正則化の解析的極値、profileや
結合rate fittingの各打切り予算でのη/score対応とincumbent保持、指標の式・
入力枝長/子順序不変性、樹形を区別できない配列でκ=0、unsupported契約を検証。
初回native試験のall-missing入力fixtureは既存入力契約に従って拒否されたため、
1つの観測siteを持つ無情報fixtureに修正した。入力の拒否規則は変更していない。

独立Python oracleはμ=.1/1/10 × 2modeの6入力で、36局所profile・指標・κ・
正則化項を再計算し、最大配列差2.27e-13。保存済みDTLXで返却樹のraw likelihoodを
再評価し、明示正則化だけを加えて最終objectiveとの一致を確認した。根付きX1と
単一内枝NNIの射影反例も有理数で確認。native runtimeからPythonを呼ばない。

今回の開発用reference test・研究再現は保存済みbaseline binaryを必要とする。
native通常build/reference-offにはその依存もない。過去binaryがないclean cloneでの
この参照studyの実行や、新規install/container配布監査は今回の検証範囲外。

## 利用と再現

```sh
build-msc-eta-v2/aioi infer --species-tree S.nwk --gene-tree initial.nwk \
  --alignment family.fasta --mapping mapping.tsv --datatype dna --model JC \
  --reconciliation DTLX --parameter-mode ml --x-rate auto \
  --msc-eta regularized --msc-eta-strength 64 \
  --local-msc-mean 1 --local-msc-windows 16 \
  --root-search all --root-support off --topology-moves spr --spr-radius 5 \
  --candidate-refinements 24 --max-evaluations 199971 --max-rounds 100 \
  --prefix result/family
```

上の64は今回の開発calibrationで選んだ値で、CLIの初期値16とは異なる。比較用の採用値は
protocol/calibrationを参照する。proposalならstrength指定を省く。
通常buildはC++20/CMakeとnative BEAGLEのみで、Python/Rust/nwkitは不要。
以下は開発用の生成・集計・検算。既存の出力directoryへ上書きしない。

```sh
python3 benchmarks/generax/msc_eta_study.py setup --development --directory benchmarks/results/NEW-DEV
python3 benchmarks/generax/msc_eta_study.py run --directory benchmarks/results/NEW-DEV
python3 benchmarks/generax/msc_eta_study.py calibrate --directory benchmarks/results/NEW-DEV
python3 benchmarks/generax/msc_eta_study.py setup --directory benchmarks/results/NEW-HELDOUT \
  --calibration benchmarks/results/NEW-DEV/calibration.json
python3 benchmarks/generax/msc_eta_study.py run --directory benchmarks/results/NEW-HELDOUT
python3 benchmarks/generax/msc_eta_results.py analyze --directory benchmarks/results/NEW-HELDOUT
python3 benchmarks/generax/msc_eta_results.py verify --directory benchmarks/results/NEW-HELDOUT
```

source snapshot、入力・結果SHA-256、各command・全状態はignored
`benchmarks/results/msc-eta-{development-v2,heldout-v2}/` に保持し、小さなprotocol・
集計・検算とbuild/test logsはversion管理する。現時点の実装範囲はM4の推定補助と
M6の限定的比較であり、完全DTL+MSC、event posterior/traceback、dated、AA/codon、
FreeRate、resume、1000葉全体解析、人口史推定や一般的精度優位は含まない。

## 新規heldoutの結果

30 family・264入力・792実行すべてが樹を返した。合計正常664、評価上限partial128。
baselineは正常219/partial45、proposal221/43、regularized224/40。
失敗・timeout・欠落ペアは0。上限到達した結果も下表・信頼区間へ含める。

|生成suite（家族／入力）|DTLX η MAE|proposal η MAE|正則化 η MAE|DTLX RF|proposal RF|正則化 RF|
|---|---:|---:|---:|---:|---:|---:|
|純X1（4／64）|.203889|.203889|.164028|.019471|.019471|.025721|
|DTLX（8／128）|.277132|.277132|.297478|.026426|.026426|.023301|
|MSC（12／48）|—|—|—|.265241|.268115|.265385|
|MLMSC-II（6／24）|—|—|—|.218056|.218056|.197222|

全てfamily平均。RFは正規化unrooted RFで低いほど良い。η MAEは生成ηが既知の
2suiteに限定する。生成ηを揃えて純X1+DTLXをまとめると、MAEは
**.252718 → .252994**、差+.000277、95% family bootstrap区間
**[−.034515,+.036870]**。RMSEも.352083→.352026とほぼ同じ。
η誤差は192入力で改善36・同値113・悪化43（差の許容1e-6）。

純X1だけのMAE差は−.039862、区間[−.089995,−.002458]だが、4 familyに限られる。
DTLXだけでは+.020346、区間[−.018054,+.065463]。
この違いを隠して、すべてのη精度が向上したとはしない。
proposalのη MAE/RMSEは全192入力でbaselineと同値だった。

|生成η|DTLX MAE|正則化 MAE|DTLX bias|正則化 bias|
|---:|---:|---:|---:|---:|
|0|.083333|.142171|+.083333|+.142171|
|.15|.185213|.192243|−.021164|+.003379|
|.3|.344863|.277323|−.062919|−.118793|
|.6|.397461|.400240|−.064441|−.331471|

条件別ではη=.3の誤差低下がある一方、η=0は悪化し、η=.6の過小推定が強まる。
hが正ならηを上げる方向にも働くため、全条件でηをゼロへ縮める処理ではない。
通常のX1推定値へ、この指標を因果的なILS/X分解として入れる根拠は得られていない。

樹形について正則化は264入力中改善5・同値253・悪化6。
全30 family均等の平均RFは.159351→.155241、差−.004109、95%区間
[−.014713,+.003391]で0を含む。既知ηの12 familyでは平均RF.024108のまま、
差0、区間[−.006250,+.006250]。suite別の効果を考えると一般的な樹形精度向上は
示していない。proposalは改善0・同値261・悪化3で、MSCの上限到達入力で悪化する。

|生成suite|proposal／DTLX ペア実時間比中央値|正則化／DTLX 同比|
|---|---:|---:|
|純X1|1.014|1.038|
|DTLX|1.029|1.020|
|MSC|1.027|1.017|
|MLMSC-II|1.044|1.017|
|全264入力|1.027|1.025|

同じ上限内での実測。1より小さいほど速い。全入力の算術平均時間はDTLX1.869秒、
proposal1.855秒、正則化1.855秒と近い。平均時間とペア比の中央値は別の指標で、
少数の遅い入力の寄与も異なる。単一ホストの数%差や平均時間の僅かな低下から
高速化を主張しない。正則化の正常終了数増加も、η・樹形の改善保証ではない。
全返却結果の総評価数は上限以内で、local profile・最終検算・parameter診断も含む。

![η誤差・樹形誤差・実時間比の比較](figures/msc_eta_comparison.png)

棒と点は点推定。家族単位の信頼区間は上記と分析JSONに記す。JointはMLMSC-II。
MSC/Jointのηにはパラメータ真値が定義できず、η精度の棒には含めない。

## 追加診断と解釈

探索結果を再調整せず、transfer propensityと根の正答率を記述した。
純X1の根正答率は.625→.8125だが、DTLXでは.351563→.3125。
MSCは.395833→.479167、jointは.583333→.666667。
これらは追加診断の点推定で、独立な優位性検定として扱わない。
MSCの平均transfer propensityは.108956→.131886、jointは.029638→.045574。
ηの正則化で他のパラメータも動くため、η値だけを見て生物学的誤推定が減ったとは
判断しない。propensity値や>.001の割合はイベント検出率・event posteriorではない。

局所quartetと根付きX1の対応が近似であること、D/T/L・paralogの影響、未知人口史を
μ=1で代表させることが、この初版の制約である。μ・λ・条件の再選択をheldout結果に
合わせて行わない。現在の結果は **一般的なη推定改善を支持しない**。
今後の設計ではrooted X1の局所射影の扱いと、D/T/L・copy/locusを条件にした
η情報の校正を検証する必要がある。今回の機能は実験用off既定で保存する。

## 最終検算と保存

全792件のraw DTLXを保存済みdense実装で再評価し、最大差1.82e-12。
そのraw値に記録された二次項だけを加えると正則化のobjectiveが一致する。
独立SciPy sequence792件は最大6.37e-12、DendroPy rooted/unrooted RF1584件一致。
局所JC profile10128件は最大4.10e-12。η指標・κ・正則化式・生成真値・schema・
予算・単調trace・source/binary/library/input hashesを検証した。
環境を消去しPATHをunavailableにしても、native η補助・profile・最終検算を実行し、
80評価のpartialを正常に出力する。Python/Rust/nwkitのruntime依存はない。
新規install/containerや完全なT-B01〜08配布監査とは区別する。

記録: [protocol](validation/msc-eta-heldout-protocol.json)、
[analysis](validation/msc-eta-heldout-analysis.json)、
[verification](validation/msc-eta-heldout-verification.json)、
[calibration](validation/msc-eta-calibration.json)、
[additional diagnostic](validation/msc-eta-posthoc.json)、
[build/test commands](validation/msc-eta-build-commands.json)、
[oracle](validation/msc-eta-oracle.json)、
[preservation](validation/msc-eta-preservation.json)、
[prototype interruption](validation/msc-eta-prototype-interruption.json)。
元bundle21/21、ZIP22/22、既存4研究のsource/binary/input/resultを保存版Gitと照合。
中断prototypeは、そのsource snapshotと残したbinaryを照合し、protocolを上書きしない。
raw出力・hash manifests・source snapshotsはignored resultsに保持する。
公開・remote作成・pushは行っていない。
