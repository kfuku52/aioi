# 正しい入力72ファミリーの評価上限比較

2026-10-14。**6千評価では探索の多くが途中だった。6万評価で通常停止は増えるが、RF・根精度の一律改善や、datedの一律優位は確認できない。** DTLXには改善例がある一方、数値エラー、時間上限、評価配分による悪化も残る。

[主要数値・全9設定](dated_budget_ladder_overview.md)、[種数別・対応差の全表](dated_budget_ladder_tables.md)、[元の入力誤差研究](dated_exposure_expanded_evaluation.md)、[既存五手法](five_method_comparison.md)。

## 条件と停止率

既存72独立ファミリーをすべて使用した。8/16/32種は32/32/8ファミリー、生成群はDL/DTL/DTLX/MSC、コピー数4–52。**追加の独立ファミリーは0**で、3段階は同じファミリーの対応観測である。正しい年代・枝長入力だけを使用し、精度・失敗・コピー数による選別はしていない。

全ファミリーでdated、constant-undated、scaled-undatedのDL/DTL/DTLXを6千・2万・6万評価で測り、**1,944/1,944新規実行、再利用0**。すべて同じ初期木から独立に開始した。全段階とも300秒のコマンド全体wall、200 rounds **per search start**、NNI/K4、all-root eligibility、ML、sequence seed/root-eta profile/support off、CPU 1 worker。最終・診断用29評価を予約し、探索上限は5,971/19,971/59,971。27条件の順はファミリーごとに循環する。同じ上限の比較であり、同じ実消費時間・評価数ではない。

通常停止はsuccessかつ`no-improving-tested-move`。これは試した候補での停止で、大域最適性や全候補の列挙を意味しない。今回のsuccessはDTLXのη=0境界段階も通常停止していた。partialは完了率に加えず、期限内の最終検証を通った出力としてRF・根精度に含める。failed/timeout/late/missingの木は採用しない。

| counted上限 | success/partial/failed/timeout/late/missing | 通常停止/予定 | 出力/予定 | 全実行wall合計 | 最大process RSS |
|---:|---|---:|---:|---:|---:|
| 6,000 | 32/591/25/0/0/0 | 32/648 (4.9%) | 623/648 | 26.95分 | 747.02 MiB |
| 20,000 | 344/262/42/0/0/0 | 344/648 (53.1%) | 606/648 | 78.90分 | 958.77 MiB |
| 60,000 | 581/23/41/3/0/0 | 581/648 (89.7%) | 604/648 | 103.55分 | 935.75 MiB |

推論wall合計は**209.40分（3.49時間）**、CPU合計3.45時間。実測期間は15:12:47–18:45:12 JST、約3時間32分（収集・保存も含む）。6千→2万で通常停止が312件、2万→6万で237件増えた。後段階の独立再実行と前段階の合計差は51.94分、24.65分で、optimizerを継続した時間ではない。2万で止まったケースが6万でも同じ消費評価数で止まるため、上限倍率と時間倍率は一致しない。

各段階の最大wallは43.70/149.85/300.01秒だった。最後の値は時間上限で止めた実行である。

| 種数 | 予定/段階 | 6千 通常停止/partial/failed | 2万 通常停止/partial/failed | 6万 通常停止/partial/failed/timeout |
|---:|---:|---|---|---|
| 8 | 288 | 26/250/12 | 244/26/18 | 270/0/18/0 |
| 16 | 288 | 0/280/8 | 90/181/17 | 264/6/18/0 |
| 32 | 72 | 6/61/5 | 10/55/7 | 47/17/5/3 |

32種は各生成群2ファミリー、計8という小さいstress panelである。species数に加えてコピー数・推定率も資源量に関係するため、この表から50種100配列や最大目標へ外挿しない。

![通常停止と全status](validation/dated-budget-figures/completion.png)

## RF・根精度と追加計算

RFは非根付き正規化RF、根正解は真の根の二分割一致。差は大きい上限−小さい上限で、RFは負が改善。ファミリー対応bootstrap 5,000回、seed451の探索的95%区間を使用し、多重比較補正はしていない。全72の平均はファミリー等重みで、種数等重みではない。

6千→6万のDTLXは次の通り。DL/DTLや種数別の全比較も別表に保持した。

| 設定 | 対応/72 | RF差 [探索的95%区間] | RF改善/同/悪化 | 根正解率差 [区間] |
|---|---:|---|---|---|
| dated DTLX | 44/72 | −0.02867 [−0.05128, −0.00952] | 9/34/1 | +0.02273 [0, +0.06818] |
| constant DTLX | 72/72 | −0.01003 [−0.02042, −0.00071] | 10/58/4 | −0.01389 [−0.06944, +0.04167] |
| scaled DTLX | 72/72 | −0.01107 [−0.02203, −0.00160] | 10/59/3 | 0 [−0.05556, +0.05556] |

**dated DTLXの対応44例の改善を全72へ一般化しない。** 出力数は60→46→44に減少した。未出力のRFを[0,1]とした全72の6千→6万差の最良・最悪範囲は[−0.19440,+0.36115]で、符号は未確定。これは欠損の代数的範囲で、信頼区間ではない。

2万→6万では、dated DTLの58対応例はRFも根も全て同じ。dated DLは69対応例中RFが1例改善、68例同じ、根変化0。dated DTLXは44対応例中RFが2例改善、42例同じ、根変化0で、追加wallはそれぞれ5.00/5.98/13.03分だった。constant/scaled DTLXにはさらにRF改善例があるが、悪化例もある。根精度の変化は少なく、停止率の増加を根精度の改善と同一視できない。

dated DTLXの返った出力の根精度は2万で31/46、6万で31/44と上がるが、同じ44ファミリーの根は全て同じ。この平均変化には未出力の影響がある。

![RFの限界効果](validation/dated-budget-figures/RF-marginal.png)
![根精度の限界効果](validation/dated-budget-figures/root-marginal.png)

## 大きい上限で悪化した具体例

`DTLX-s16-06`は両段階でpartial。2万→6万でconstant DTLXのjoint objectiveが−4.95421、RFが+0.11538悪化した。scaled DTLXでもobjectiveが−1.58158、RFが+0.03846悪化した。根は両者とも変わらない。4つの保存最終状態を固定パラメータで再評価し、最大誤差9.09e−13で元スコアを再現した。[確認記録](validation/dated-budget-objective-decrease-probe.json)

探索ログは各実行内で単調だった。DTLXは探索上限の約3/4をη=0境界に配分する。2万ではηが0.12499/0.06250まで適合したが、6万では境界に44,977/41,169評価を使い、返ったηは0で、X段階が上限に達した。**独立再開始の段階配分が変わり、小さい上限の最終状態を引き継がない**ことが、上限増加でも結果を悪化させ得る実装上の理由である。配分変更の単独因果効果までは実験していない。今回の比較中にnative実装や初期化方針を変更していない。

108失敗はすべてdatedで、inside非有限/負が103、最終score検証失敗が5。3タイムアウトもdatedで、`DTLX-s32-01`の6万DL/DTL/DTLXが各300秒に達した。下段階の出力による置換・数値fallback・失敗を置き換える再試行はしていない。失敗箇所の全実行内phase instrumentationや数値修正は今回の範囲外。

## dated・枝長拡張の比較と資源

6万でdated DTLXとconstant DTLXのRF差は、双方が返った44/72で−0.00024 [−0.01063,+0.00909]。16種では20/32対応例のRFは全て同じで、前の6千評価におけるRF悪化の結果を、探索後の差へそのまま適用できない。ただしdatedの12欠損は残り、優位も確立していない。32種は4/8対応例でRF差+0.03987、2例悪化・2例同じ。

dated DTLXの根は全44対応例でconstantより4例改善・0悪化（差+0.09091、探索的95%区間[+0.02273,+0.18182]）。dated DLは69対応例で根が5例悪化・0改善だった。したがって全モデルに共通の根改善ではない。

scaled DTLX−constant DTLXの6万RF差は全72で−0.00044 [−0.00653,+0.00408]、1改善/69同/2悪化。根は3例改善・0悪化だが、16種は全32例で同じ根、32種も全8例で同じ根。種数・モデルによって効果が異なり、scaledやdatedの一律優位・default採用は支持されない。

dated DTLXの時間・RSS中央値（失敗/timeoutを含む全試行）は次の通り。

| 種数 | 6千 wall / RSS | 2万 wall / RSS | 6万 wall / RSS | 6万 出力 / 通常停止 / 予定 |
|---:|---|---|---|---|
| 8 | 6.36s / 58.90MiB | 8.81s / 58.90MiB | 16.71s / 67.91MiB | 20/20/32 |
| 16 | 6.73s / 128.53MiB | 29.84s / 144.84MiB | 38.10s / 150.05MiB | 20/20/32 |
| 32 | 19.27s / 467.20MiB | 76.47s / 467.15MiB | 124.87s / 497.80MiB | 4/2/8 |

6万のconstant/scaled DTLXは8/16/32種でwall中央値0.105–1.502s、RSS中央値5.06–15.49MiB。この時間差には、datedの全時間関数再計算、実評価数、初期化・適合段階の差も含まれる。全予定実行の資源、status別資源、実評価数、最大RSSを主要数値/全表/JSONに保存した。速い失敗を高速化の根拠にはしない。

![wall時間](validation/dated-budget-figures/wall.png)
![process peak RSS](validation/dated-budget-figures/memory.png)
![RFと欠損範囲](validation/dated-budget-figures/RF-coverage.png)
![根精度と欠損範囲](validation/dated-budget-figures/root-coverage.png)

## 検証・保存と解釈の限界

- 全1,944のexact execution key、command、output inventory、`time -l`のprocess RSS、全1,833出力のschema・実モデル・評価上限・各実行内の単調traceを検証した。DendroPyで根付き/非根付きRFと根二分割を全1,833で独立照合した。scaled重みも648出力で独立再計算した。
- 固定最終状態の尤度再計算81**標本**は最大4.55e−13。上記悪化例の4追加確認は最大9.09e−13。全出力の独立ODE尤度検証ではない。configured-half検査が同じhazard制約格子になる既知の限界は残るが、今回の返ったdated出力で内部hazard≥10となる例は0だった。大域的数値誤差保証・全率域の正値性を主張しない。
- `parameter_diagnostics.fit_trials`は最終estimatorの値。DTLXは境界後にestimatorを作り直すので、0を全先行段階も未適合と読まない。parameter-fit trace stageも別途集計した。6万の全dated出力には適合stageがあるが、partialの完了を意味しない。
- native39 source hash、実測binary/libraries、コピーした正しい入力の元データとのbyte一致を検証した。nativeコードを変えず、再build/CTestはしていない。同じ実装のRelease23/23、ASan/UBSan/reference27/27は既存証拠である。Python/DendroPy/Matplotlibは開発用でnative依存ではない。
- 旧20秒/40 rounds/6千の両方返った617組はRF/根・率・η・評価数が全て一致した。旧8タイムアウトは新300秒下で6partial・2failedになった。旧測定を今回のタイミングへ再利用していない。
- 1 timing repeat、外部の同一ホスト仕事・負荷・温度は統制していない。start load averageを記録した。72は以前のコホートを再使用しており、未使用cohortの追試ではない。年代誤差・置換速度差条件の大きい上限での再検証はしていない。origin priorはdatedのuniform branch-timeとundatedのuniform species branchesで異なり、生成のstem-top点起源とも異なる。

主な機械可読証拠は`docs/validation/dated-budget-{protocol,provenance,analysis,verification,objective-decrease-probe,five-method-verification,readout-QA,preserved-spec,artifact-freeze}.json`。全raw input/output/measurementと実行順は`benchmarks/results/dated-budget-ladder-v1/`に保存する。元の4-family/拡張/chronology研究は保存したまま。

既存五手法は**560/560 success、560 exact-key/inventory再利用**で維持した。GeneRax DL/DTLとaioi DL/DTL/DTLXは全112入力/20独立ファミリーに残る。元タイミングは14 Oct10:58 JST開始sessionで、今回の再測定ではない。新しい72-family/9設定研究とは別suiteで、GeneRaxを72へ追加したという主張ではない。[全560監査](validation/dated-budget-five-method-verification.json)、[前回の五手法表](validation/dated-budget-prior-five-method-comparison.md)。原本bundleとSHA manifestは保持し、publication/remote creation/pushは行っていない。
