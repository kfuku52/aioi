# DTLXの処理別計測と規模別ベンチマーク

2026-10-13。MSC正則化を保留し、計測だけを追加した。DTL/X1の確率モデル、
目的関数、探索候補、率・枝長最適化、評価回数の数え方を変更していない。

**通常規模では枝長計算を先に改善する。** 84入力・30familyの全3方法で
樹、model、score、探索回数・履歴が完全一致した。family平均の解析時間割合は
枝長最適化47.27%、DTL率/η更新21.81%。差25.46 percentage pointsの95% family
bootstrap区間は18.96～31.75 pointsである。次は根側部分尤度の依存関係に沿った
再利用と、部分尤度準備時の依存キー再構築を減らす。1000種への拡張には、
それとは別にDTL・根探索・入力読込・メモリ制約の対策も必要。

## 測定結果と優先順位

全448実行（CLI312＋kernel136）を終了した。通常84入力のCLI252実行は240成功・
12部分結果。規模別20入力のCLI60実行は48部分結果・6入力失敗・6timeout。
失敗は2つの深い1000葉ladder入力で、全3方法が同じNewick深さ512上限に達した。
timeoutは256/256 ladderと1000/1000 balancedの全3方法で、30秒上限に達した。
通常入力と規模別で返却された100入力・300結果は、旧版/off/onの状態が完全一致。
時間上限や読込失敗で返却されなかった4入力の状態を補完していない。

| 通常84入力・30familyの処理 | family平均の時間割合 |
|---|---:|
| 枝長最適化（包括時間） | 47.27% |
| DTL率/η更新（包括時間） | 21.81% |
| 枝長profile準備（枝長最適化の内側） | 27.95% |
| その内側の根側経路・係数計算 | 18.28% |
| その内側のnative部分尤度準備 | 7.71% |
| 全世代DTL backend構築 | 2.92% |
| 全世代DTL有限性証明 | 1.25% |

表の内訳には入れ子があり、全行を足さない。枝長と率fitの2行だけは互いに重ならない。
今回の通常入力では密行列の有限性証明は全体の1.25%で、ここだけを先に速くしても
解析全体への寄与は限られる。一方、枝長profile準備は27.95%あり、root-to-edge計算を
再利用する余地が大きい。native準備には毎回の依存キー作成・照合も含まれるため、
時間を全てpartialの数値更新と解釈しない。

通常入力の対応wall比medianは、新版off/旧版1.002595（約0.26%増）、on/off1.008142
（約0.81%増）。無効時にも分岐・hookの小さい負荷が残る。有効時のsidecar IOまで
含む外部wallの記述統計であり、全ての規模・入力でこの負荷率を保証するものではない。
計測器そのものを精度向上・速度向上とは扱わない。

固定作業量の下表は計測offのsample中央値、JC100 sites。枝長workはsequence初期化と
全辺profile作成・2つの試行、率workは初期backendと3再構築・3評価を含む。異なる
作業量の列同士を直接比較して1fitの優劣を決めず、規模・樹形による変化を読む。

| 種 / gene葉 | 樹形 | 枝長work秒 | 率work秒 |
|---|---|---:|---:|
| 32 / 32 | balanced | .00212 | .00543 |
| 50 / 100 | balanced | .01292 | .01621 |
| 128 / 128 | balanced | .01944 | .09861 |
| 128 / 128 | ladder | .08709 | .17511 |
| 128 / 1000 | balanced | .81198 | .54046 |
| 256 / 256 | balanced | .06391 | .48334 |
| 512 / 512 | balanced | .22901 | 2.47070 |
| 512 / 512 | ladder | 5.68503 | 4.22495 |
| 1000 / 1000 | balanced | .97841 | 14.73739 |
| 1000 / 1000 | ladder | process60秒上限 | process60秒上限 |

kernel136実行は124成功・12timeout、62/68caseのon/off checksumが完全一致。
1000葉ladderのbranch work（128/1000および1000/1000、100/500 sites）、
1000/1000 ladderのrate/evaluate workが全てのtimeoutに対応する。
timeoutのsample中央値やphase時間を捏造せず、上限にはwarmupと全repeatを含む。

512/512 ladder・100 sitesのbranch workは、計測windowの61.0%がnative準備、38.7%が
根側計算だった。深い樹では、下向きcacheを数値的に再利用できても、依存キーを
全木で作り直す処理が大きくなる。1000/1000 balancedのrate workでは有限性証明が
38.56%、調停評価が61.19%を占めた。大規模では密行列処理も優先課題になるが、
certificateの高速化だけでrate work全体を解決できるわけではない。

上限付きCLIでは128/128 ladder・JCの調停評価が89.8%、GTR+G4では48.6%だった。
これらではDTL率fitのcallsは0で、探索の途中段階で評価上限に達している。
128/1000 balancedは約3.55秒で部分結果、512/512 balanced/ladderは約11.33/19.55秒で
部分結果を返したが、1000/1000 balancedは30秒で返却まで終わらなかった。
256 ladderのtimeoutと512 ladderの部分結果は異なる探索停止段階の結果で、
上限付きCLIの秒数から計算量の次数・完全収束時間を推定しない。

![Timing and fixed-work scaling](figures/dtlx_timing_scaling.png)

次の実装は、現在の枝長試行・演算順・探索順を保ったまま、根側メッセージと
部分尤度の依存キーを再利用することから始める。branch/root/NNI/SPR/rollbackと
Q/Gamma変更でfull BEAGLEと照合した後、新規familyで同一評価回数の結果維持と
同一時間予算の精度を分けて評価する。全枝一括最適化など探索手順を変える案は、
この再利用の検証と別の変更として扱う。続いて大規模のroot/調停評価・DTL有限性
証明を改善し、深いNewick読込、メモリ上限、checkpoint/resumeも整備する。

集計は[analysis](validation/timing-scaling-analysis.json)、凍結条件は
[protocol](validation/timing-scaling-protocol.json)、独立監査は
[verification](validation/timing-scaling-verification.json)に保存する。

## 計測の使い方と読み方

`infer`と`evaluate`の任意option `--profile-timing JSON_PATH`を指定すると、
通常の結果とは別に処理別のwall時間と全世代のcounterを保存する。既定は無効。
指定先の既存fileを更新するには`--force`が必要で、入力や通常出力と同じpathは拒否する。

```sh
build-timing/aioi infer \
  --species-tree examples/species.nwk --gene-tree examples/initial_gene.nwk \
  --alignment examples/family.dna.fasta --mapping examples/gene_to_species.tsv \
  --datatype dna --model JC --reconciliation DTLX --parameter-mode ml \
  --profile-timing .validation/example-timing.json
```

大規模な非年代付き・定率DTLで `infer --threads 4` を指定すると、最終照合と率の診断で複数のworkerを利用できる。workerの実行時間が重なる場合は `exclusive_sum_includes_overlapping_workers` が真になる。利用者が待つ時間はプロセス全体の経過時間で比較する。 [10,000先端での計測](validation/parallel-dtl-verification-20261123/README.md)

`steady_clock`の時間を秒で出力する。各処理の`calls`、`inclusive_seconds`、
`exclusive_seconds`、`max_seconds`、例外で終了した`unwound_calls`を記録する。
inclusiveは子処理を含むため重なる。全exclusiveの和は`run`のinclusiveと一致する。
inclusive同士を合計して解析時間と比較しない。

`branch_optimization`と`dtl_parameter_fit`は互いに入れ子にならない。
前者には候補の枝長更新・解析的微分・full BEAGLE検算を含め、後者にはD/T/L/ηの
trial、バックエンド構築、調停評価を含める。DNA/ASRVパラメータのfitは別処理。

枝長準備は`edge_prepare`の内側を`native_prepare`と`edge_outside`に分ける。
前者は依存キー・transition・下向き部分尤度の確認と更新、後者は根側の経路計算と
edge係数作成である。DTLは共有context、率別backend、有限性証明、観測・生物学的
extinction、hidden system準備、必要時のhidden LUを分ける。候補生成、根/η評価、
最終検算、診断、通常出力も別に記録する。

counterは廃棄された率世代、secondary start、最終dense backend、診断を含む。
backend完成数、全iterative/dense/triangular solve数、最大反復数、F/raw cache hit・
join・clear、extinction反復数、根側経路のhopとpattern×category作業数、BEAGLE/native
のmatrix/partial更新数、生成した候補数を記録する。従来のrun JSON内のsolver/cache
統計は引き続き「返却時の率世代」であり、この全世代counterと意味が異なる。

CLI計測windowは`run_analysis`入口から通常出力を終えるまで。process起動/終了、
最後のobject破棄、計測sidecar自体のserialization/writeは含めない。外部wall測定は
これらも含む。計測値を尤度、候補順、収束、評価予算へ使用しない。

## 凍結した比較設計

`benchmarks/results/timing-scaling-v2/`にsource snapshot、source/binary/library/input/
原本bundleのSHA-256、protocol、全command、stdout/stderr、結果を保存する。
凍結旧版は087d5fdの`build-dtlx-reuse-final/aioi`。比較は旧版、新版計測off、新版計測on。
同じApple M2 Max上で1thread・serial実行し、入力ごとに方法順を回す。

- 既存の独立30familyから、結果を見る前にNJ・100/500 sites・既知η=0/.3または
  η未定義というmetadataだけで84入力を選ぶ。純X1/DTLX/MSC/MLMSC-IIを含む。
  同じfamilyのη/site条件を独立familyと数えない。総評価200,000回、探索199,971回、
  最終検算1回と診断最大28回、process wall60秒、SPR5/K24/全根/100roundsを共通にする。
  この再利用入力は性能診断用で、新しい精度優越のheldoutとは呼ばない。
- 規模別CLIは20入力。32/32、50/100、128/128、128/1000、256/256、512/512、
  1000/1000（種/遺伝子葉）、balanced/ladder、JC100 sites、通常規模のGTR+G4・500 sites。
  総評価20,000回、探索19,971回、process wall30秒、10rounds。それ以外の探索条件を揃える。
  固定のG上で配列をnativeで生成した性能用入力で、DTLX生成からの精度評価ではない。
- 固定作業量のnative kernelは68case×on/off。8/16から1000/1000まで、branch全辺profile、
  3回の率backend再構築＋調停評価、η=0/.3/1/.3の調停評価を別に測る。1warmupと規模で決めた
  2～5sampleを使い、各process上限60秒。profileにはwarmupも含み、sample中央値には含めない。
  branchは100/500 sitesとbalanced/ladder、50/100と128/128ではGTR+G4も測る。
  全辺の現枝長尤度をwhole-tree BEAGLEと照合する。

率kernelは初期D/T/L=.020/.010/.300から、.020/.010/.300、.022/.011/.303、
.024/.012/.306の3backendを明示的に作り、各η=.3で評価する。初回は同率の再構築で、
1repeat当たり共有context1個、backend4個、調停評価3回である。実際の率推定では
同率backend再利用が既にあるため、このworkloadをそのまま1fitの時間とは解釈しない。
near-critical域や全MLパラメータ範囲を網羅したsolver benchmarkでもない。

部分結果・失敗・timeoutを残し、返却した状態だけの比較と時間上限による欠落を区別する。
外部CPUは`time -l`の0.01秒分解能。通常規模の枝長/率時間比はfamily単位の平均と
5,000回bootstrapで評価する。off/旧版は無効時の実装負荷、on/offは有効時の負荷を測る。

最初のsetupはdeep ladderがNewickの深さ512上限に当たって中断したため、v1を保存した。
native kernel用の木はC++で直接構築するようにし、v2へ生成し直した。共通の65入力fileは
byte一致する。CLIには同じ深いNewickを渡し、読込制約を結果へ残す。parserの上限や本体を
変更していない。seedの入力範囲とCMake testの文字列policyも測定開始前に修正した。

## 正確性とビルド

Release/reference CTest26/26、ASan/UBSan native18/18成功。新しいnative testは無効時、
入れ子のexclusive分割、例外、破棄済み世代のcounter、尤度不変を確認する。CLI testは
infer/evaluateのon/offでmodel、score、tree、探索回数・履歴を照合し、入力/出力衝突を拒否する。

最初のsanitizer実行はmacOSで未対応の`detect_leaks=1`設定により開始時に停止した。
そのログも保持し、`halt_on_error=1:detect_leaks=0`とUBSanの`halt_on_error=1`で全件再実行した。
追加したevaluate testのCMake policy問題を修正した後の最終全suiteの成功である。

reference/benchmark/testを無効にした通常native buildはPython探索なしで成功。
環境を空にしPATHを無効にしたauto-DTLXの80評価推論はexit6の部分結果と計測sidecarを返した。
Python/Rust/nwkitをruntimeへ追加していない。原本21fileのmanifestとZIP内容も一致する。

測定後の独立監査は300 run契約、100計測window/全世代counter、100入力の3方法状態、
62 kernelのchecksum・実作業数を確認した。全辺の尤度とwhole-tree BEAGLEの最大差は
1.08e-9（既存許容差1e-7以内）。58 source、9 binary/library、328入力、23原本bundle/ZIP
記録のhashが一致し、計測windowが外部wallを超える例はない。タイマーのexclusive和も
全profileでrun時間と一致する。今回、別の新規SciPy全score再検算は追加していない。

## 再現

通常buildの例（保存済み測定buildを上書きせず、別workspaceで実行する）:

```sh
.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake \
  -S . -B build-timing -DCMAKE_BUILD_TYPE=Release -DAIOI_BUILD_BENCHMARKS=ON
.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake --build build-timing -j4
python3 benchmarks/generax/timing_study.py setup --directory benchmarks/results/NEW-TIMING
python3 benchmarks/generax/timing_study.py run --directory benchmarks/results/NEW-TIMING
python3 benchmarks/generax/timing_study.py analyze --directory benchmarks/results/NEW-TIMING
```

study helperは開発専用の標準Python libraryで、native build/CLIの依存ではない。
旧版binary/libraryと以前の入力cohortが必要。別workspaceではhelper内の固定pathを
調整してから新しいprotocolを作る。測定中・測定後に固定sourceを更新して再開しない。
1000葉の固定作業量や上限付き部分推論の結果を、1000種10000配列の受入完了とは扱わない。
