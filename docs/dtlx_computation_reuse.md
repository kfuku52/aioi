# DTLX計算の再利用と高速化

2026-10-13。MSC正則化と局所MSC候補選択はoffのまま、undated DTLXの
計算だけを変更した。X1核・目的関数・率/枝長/根/樹形の最適化・候補枠・
評価回数の数え方は維持する。

**同一総予算の264対で、樹・推定値・スコア・評価回数を完全に保ち、
解析全体の対応時間比medianは0.964588（約3.5%短縮）だった。**
family幾何平均では約4.1%短縮、95%区間は約2.3～5.9%短縮。
精度を改善する変更ではなく、同じ解へ少ない時間で到達する変更である。

## 再利用するもの

- 固定種樹、gene-to-species mapping、観測確率、起源分布、postorder、
  転送recipient集合をimmutableな共有contextへ分離した。祖先判定はDFS区間。
  `UndatedDtl::with_parameters`はこれらだけを共有し、新しい率のextinction、
  ascertainment、有限性証明、線形solver、insideキャッシュを再構築する。
- X適用済みFと、Xを追加適用しないraw Bを別に保存する。Fには種へのmappingを
  含む部分木形とηの正確なbit表現、raw Bには引数insideの一意な依存tokenを使う。
  葉insideはηから独立なので、同じ率でηを変えても再利用する。率を変更した
  backendへ数値insideは移さない。
- raw Bの引数の順序もkeyへ含める。対称性を使って浮動小数の演算順を変えない。
  一致する結合値の再利用は、同じGへ至る複数の履歴を確率和から除く操作ではない。
- F/raw B合計4,096 entry・会計上64MiBを上限にし、満杯なら両cacheを破棄する。
  tokenは破棄後も再使用しない。会計値はmap/node/string/vectorの推定を含み、
  allocatorや解析全体のRSS上限ではない。`--memory-limit`の実装ではない。
- η=0では仮想結合がなくFのcacheで足りるため、raw B mapを使わない。
  多コピーの階乗係数は、片方の種copy数が0なら厳密にlog(1)=0なので計算を省く。
  それ以外は固定contextに保存した同じlibmのlgamma値を使う。mapping数を超える
  public joinは元のlgamma計算へ戻り、近似的なlog-factorial漸化式は使わない。
- 条件付きη診断と、現在率を再評価する診断では、同じbackendを使う。
  診断の各評価も従来と同じく計算予算へ数える。

設定を変更するCLI optionや暗黙のモデル切替は追加していない。MSC機能は既存の
実験optionとして保持し、既定off。新しい統計量は返却時の現在の率generationの
cache hit/実計算join/破棄/entry/会計bytesで、全探索を合算した値ではない。
数値最適化に関わる世代と独立な参照経路を保持する。

## 正確性とビルド

Release/reference CTest24/24、ASan/UBSan native16/16成功。最終版で両方を実行した。
新しいnative testは38,880回のscore照合と54 rate generationで、η境界、
根・樹形・枝長変更、rollback、同一種多コピー、観測確率、起源分布、元backend
破棄後のcontext寿命、cache破棄を確認する。raw B hit104,405・cache破棄54回を
実際に通過した。既存10,000 moveのcache/dense試験と、小さい全H和を使うX1の
数学試験も維持する。追加で、1copyのmappingから20copyまでjoinを重ね、
事前計算範囲を超える階乗係数もdense計算と一致することを検証した。
許容差を今回緩めていない。

初版では、以前の6入力を使った開発用回帰で、推定model・score・評価回数が全て完全一致。
この段階の時間はbuild/testと重なったため速度の証拠に使わない。
最初の参照CTestは開発SciPyのPYTHONPATH不足で3件失敗した。
絶対pathで再実行し、最後の全24件が成功した。

Pythonを探索しないreference-off/native buildも成功し、PATHを無効にした
環境で80評価のauto-DTLXが正しいexit6の部分結果を返した。依存linkはBEAGLE、
C++/systemのみ。Python/Rust/nwkitをnativeへ追加していない。
新しい配布installや、コンパイラもない独立containerのT-B01..08全監査は行っていない。

## 初版と改良判断

初版の新規seed2026103101・30family/264入力/528実行も保存する。
446 success/82 partialで、264対のtree/model/scoresが完全一致した。
263対は評価回数も一致し、1対だけ148,069→148,068だった。
wall ratio median .989758、family幾何平均 .989050、95%区間
[.976200,1.002010]、CPU ratio median1.0で、解析全体の速度優位は確認できなかった。
528 dense旧版replay（最大1.82e−12）、528 SciPy（1.27e−11）、1056 RFを検算済み。

これを受け、η=0で冗長なraw-cache操作を省き、繰り返す階乗係数を再利用した。
目的関数や探索候補は変更せず、通常/参照・sanitizerを再実行した後に改良版を固定し、
別seed2026110101で最終比較する。初版の実行ファイル・source archive・入力・全結果を
上書きせず保持する。最終比較後の調整は行わない。

## 同一総予算の主比較

既存版はd70679fの保存済み `build-msc-eta-v2/aioi`、比較版は
`build-dtlx-reuse-final/aioi`。旧buildを再ビルドしない。両方のMSC機能とη penaltyはoff。
ソース・分析helper・実行ファイル・native library・外部生成器・protocolを固定し、
新規seed2026110101から入力を作った。生成器の開発依存pathが外部processの作業
directoryから相対解決される問題で最初の生成が中断したため、それを保持し、
同じ固定コード・seedで絶対pathの環境から生成し直した。推論や精度の集計前であり、
生成条件・方法・判定法を変更していない。

30独立family・264入力・528実行。純X1は4H、DTLXは8H、MSCは12 genealogy、
MLMSC-IIのDTL+ILSは6family。純X1/DTLXのηは0/.15/.3/.6、100/500 sites、
NJ/random。MSCは8/16/32種、2population、balanced/ladder。DTLX/jointの選別は
6..24コピー・4観測種以上のみで、全attemptを保存する。真のX実現や精度で選別しない。
同じHからのη/配列prefix/開始樹を独立familyとして数えない。

各実行の共通上限は総評価200,000回・wall60秒・1thread。探索199,971回と、
最終dense検算1回＋条件付きparameter診断最大28回のreserve29を合わせて確認する。
キャッシュhitでも評価trialを無料にしない。SPR radius5・候補K24・全根探索・
開始した探索ごと100roundsを揃え、同じApple M2 Maxで方法順を入力ごとに回し、
serial実行する。時間は起動・探索・検算・診断・出力まで含み、CPUも記録する。
正常終了の入力へ追加の空回しはしない。部分結果、失敗、timeout、欠落を全て保持する。

η誤差は生成ηが定義される12familyだけで測る。MSC/jointにX1の真のηを捏造しない。
主指標はfamily平均η MAE/RMSE/biasと正規化未根付きRF。対応差と95%区間は
family単位の10,000回bootstrap。速度は対応wall ratio中央値と、family平均log比から
得る幾何平均・区間を示す。CPUは`time -l`の0.01秒分解能に注意する。

| 条件 | family / 入力 | η MAE 既存→再利用 | RF 既存→再利用 | 対応wall比median |
|---|---:|---:|---:|---:|
| pure-X1 | 4 / 64 | 0.200104 → 0.200104 | 0.043750 → 0.043750 | 0.973 |
| DTLX | 8 / 128 | 0.267836 → 0.267836 | 0.021621 → 0.021621 | 0.961 |
| MSC | 12 / 48 | — | 0.210776 → 0.210776 | 0.961 |
| MLMSC-II | 6 / 24 | — | 0.187500 → 0.187500 | 0.965 |

全528実行は448成功・80評価上限による部分結果。欠落ペア0。最大総評価回数は199,999、最大wall時間は20.092秒。部分結果を主集計へ含めた。

既知η全体のfamily MAEは0.245258527→0.245258527、RMSEは0.350875214→0.350875214。全family RFは0.133409348→0.133409348。

264対中、返却treeの文字列一致264、model完全一致264、scores完全一致264、総評価回数一致264。最大η差0、最大目的関数差0。

対応wall比medianは0.964588。family幾何平均wall比0.958716、95%区間[0.940911,0.977275]。CPU比medianは0.958261。wall総時間は650.573→618.761秒。
主比較のprocess peak RSS中央値は6,201,344→6,791,168 bytes（約0.6MB増）、
最大値は23,953,408→24,756,224 bytes。cacheによる少量のメモリ増加を伴う。

独立検算は528件の旧版dense再評価（最大差3.64e-12）、528件のSciPy配列尤度（8.19e-12）、1056件のRF。schema、全総予算、traceの単調性、MSC/penalty off、入力・source・binary・libraryのhashを確認した。

速度比1未満は短縮を表す。有限の同じ評価上限で到達した解の精度比較であり、浮いた時間を追加評価へ再配分する探索変更は今回含めない。

![Precision and paired speed](figures/dtlx_reuse_comparison.png)

## 調停単体の固定作業量とメモリ

同じC++ workloadを旧coreと新coreへそれぞれlinkし、方法順を反転した2runで、
各規模・各方法10sampleを測った。1warmupを除き、各sampleは4rate generation×
4η×8根候補=128評価。immutable context、raw B、階乗係数の再利用を合わせた比較で、
それぞれの寄与を単独に同定するablationではない。

| 種 / gene葉 | 既存median秒 | 再利用median秒 | 時間比 | 実計算B回数比 |
|---|---:|---:|---:|---:|
| 8 / 16 | .001853 | .001648 | .889 | .923 |
| 32 / 32 | .032061 | .022538 | .703 | .960 |
| 50 / 100 | .074543 | .062430 | .837 | .901 |
| 128 / 128 | .994824 | .855537 | .860 | .960 |

全caseのscore checksumが旧版と完全一致。process peak RSSの最大値は
28,229,632→32,456,704 bytes（約4.2MB増）。RSSは全caseとsetupを含みphase別ではない。
これは調停単体の固定作業量であり、128葉の完全推論や1000葉対応の証拠ではない。

## 再現と限界

通常nativeはC++20/CMakeのみ。開発用の参照・生成・分析では隔離したPython依存を
使い、MLMSC-IIは外部GPL生成器として別processで呼ぶ。nativeへcopy/翻訳/linkしない。

以下のbuildコマンドは保存snapshotから作った別の再現workspace向けであり、
測定済みbuildへ再実行しない。比較helperの固定pathと外部生成器pathは、
その再現workspaceで調整してから新しいprotocolを作る。

```sh
CMAKE=.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/cmake
BENCH_PYTHON=/opt/benchmark/python/bin/python3
export PYTHONPATH=/opt/benchmark/user/repos/aioi/.bench-deps/dtlx-python:/opt/benchmark/user/repos/aioi/.bench-deps/python
"$CMAKE" -S . -B build-dtlx-reuse-final -DCMAKE_BUILD_TYPE=Release \
  -DAIOI_BUILD_BENCHMARKS=ON -DAIOI_ENABLE_REFERENCE_TESTS=ON \
  -DPython3_EXECUTABLE="$BENCH_PYTHON"
"$CMAKE" --build build-dtlx-reuse-final -j4
.tools/cmake-3.31.8-macos-universal/CMake.app/Contents/bin/ctest \
  --test-dir build-dtlx-reuse-final --output-on-failure -j4
"$BENCH_PYTHON" benchmarks/generax/dtlx_reuse_final_study.py setup --directory benchmarks/results/NEW-REUSE
"$BENCH_PYTHON" benchmarks/generax/dtlx_reuse_final_study.py run --directory benchmarks/results/NEW-REUSE
"$BENCH_PYTHON" benchmarks/generax/dtlx_reuse_final_results.py analyze --directory benchmarks/results/NEW-REUSE
"$BENCH_PYTHON" benchmarks/generax/dtlx_reuse_final_results.py verify --directory benchmarks/results/NEW-REUSE
```

固定済みの測定buildと結果directoryを上書きせず、再現には新しいprefixと、
保存された旧版の実行ファイル・libraryを使う。記録した外部生成器の版も必要。
数学Pythonは開発専用で、通常native buildの条件には含まれない。

率generationごとの有限性証明のdense LU、近接超臨界過程、全根候補列挙、樹のcopy、
配列計算などの費用は残る。大域最適性やη/転送/ILSの識別を解決する変更ではない。
探索強化で誤答の目的関数が上がる問題も解消していない。dated/AA/codon/FreeRate/
resume/完全event tracebackと1000葉推論の完遂は、この作業で達成したとしない。
原本bundle・manifest・旧比較・旧buildを保持し、外部公開・remote作成・pushは行わない。
