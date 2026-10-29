# n≥100のRF比較：事前設計（2026-10-27）

主評価は**独立120家族を全6手法で比較**する。各家族から情報量の異なる2つのalignmentを作るため、各パネルのnは120、独立家族の総数も120である。反復や240 alignmentを独立標本として水増ししない。

## 比較条件を先に固定する

| 項目 | 設計 |
|---|---|
| 手法 | GeneRax DL/DTL、aioi DL/DLX/DTL/DTLX |
| aioi | 現在の公開最新版0.1.24-dev、commit `354f58aae045f08a61220539c7e462933005a6c9` |
| DTLX | 標準ML・X罰則0・追加イベント推定OFFの1設定 |
| 生物学的生成条件 | S、DL、DTL、X、DLX、DTLXを均等に含める |
| 生成機構 | 独立undated forwardとAsymmeTree finite-time DTL、各条件10家族ずつ |
| 規模 | 16種、観測12–24 gene、8種以上を観測 |
| 共通入力 | 同じ種樹・alignment・mapping・配列だけから作るNJ初期木 |
| 計算条件 | 1 worker、SPR半径5、同じ120秒whole-command上限。native総評価10000000、max rounds1000 |
| 実行 | 新入力のためGeneRaxも新規実行。各入力/手法1 warmup＋3反復、計4320計測＋1440 warmup |
| 順序 | 家族順をseed固定でshuffle。情報量条件と6手法の順を交代し、各家族を通して全6位置を均衡させる |

前回の1000 sites・小規模条件ではRF=0の床効果が強かった。今回は配列情報を弱めた条件を主評価にし、情報量がやや多い条件を同じ家族の対照にする。確率モデルまで同一とは扱わず、転移recipient・origin・停止規則等の差を明記する。

## 難度はNJだけで選ぶ

本評価とseedを分けた24 pilot家族を生成し、sites=50/100/200/500、branch scale=0.5/1.0の8条件で**共通NJ初期木**のnormalized RFを調べる。主評価の目標中央値は0.25、情報量対照は0.10。同一branch scale、短い/長いalignmentのprefixを組にする。

選定はこの2つの目標への距離だけで決める。主評価の中央値0.10–0.50、RF=0が半数以下、RF>0.8が2割以下等の規則をJSONで先に固定した。各生成機構についても極端な易しさ・難しさを避ける。6手法のRFや勝敗は難度選びに使用しない。適格な条件が無ければ、理由と設計改訂を先に記録する。

pilotの選定後に条件を凍結し、新しい120家族を生成する。個々の本評価家族について、RF・実際に起きたD/T/X・推定DCSを使った採否選択はしない。遺伝子数・観測種数・binary構造によるadmissionと全棄却理由を保存する。

## n、欠測、推測を区別する

- 主指標はnormalized unrooted RF。raw RFも併記し、各手法の完成率を全予定数で表示する。
- 正確度は事前指定した反復0の全6手法共通成功入力で比較する。失敗・partial・timeout・missingを表から消さず、RFや樹形を補完しない。共通成功が100家族を下回れば未達と明記し、成功例だけで補充しない。
- 主要4対比はDTLX対DTL、DLX対DL、aioi DTL対GeneRax DTL、aioi DL対GeneRax DL。paired family bootstrap10000回で95%区間と、主要4対比用98.75% Bonferroni区間を示す。情報量対照は副次的に読む。
- 2つのalignmentと全手法を同じfamily indexで再標本化する。イベント再現率では真イベントのある家族数を別記し、分母を120と偽らない。
- 有意差の出るまで家族を追加することや、成績を見た条件・手法の選び直しは行わない。差が小さい結果もそのまま示す。

## 図と検証

RF、D/T/X精度、低DCS選択性、実行時間をboxplotで示す。個別点・外れ値は非表示、描画範囲は1.5 IQRのひげから決め、wall timeは0始まりの線形軸にする。統計・CSVには全データを残し、betterの方向を記す。

入力・ソース・binary/library・実コマンド・出力inventoryをhashで固定する。RFは独立実装でも再計算し、event truthの生成履歴からの再構成、native尤度、GeneRaxのXML/counts、反復間の状態一致を確認する。計測中の同一ノードでのbuild/test/解析を避ける。

## 実行環境の追記（本評価開始前）

利用者の指定によりshirokaneで実行する。SlurmがなくGrid Engineが利用可能なことを確認し、利用者がGrid Engineの使用を明示的に選択した。したがってローカルの直列gatewayに代わり、`mjobs.q@pc061i`で120 family tasks、最大24並列、各task 1 slot・4 GB・`linear:1` bindingを使う。各家族内の全6手法は直列、各プロセスの上限120秒、array taskの上限2時間とする。ノードは推定結果や速度を測る前に稼働状態と空き容量で選定した。

両ソフトは同じGCC 13.2.0・Release設定で新規ビルドする。Linux用のnative/reference/install/version検証と全6手法のfeasibilityを完了してからexecution protocolを凍結する。Mac上のprototype feasibilityは本評価の時間にも成功率にも混ぜない。科学的な設計JSONとpilot選定は変更せず、実行環境の変更は独立した`execution-amendment.json`に記録する。

pilotはbranch scale 0.5、50 sites（challenging）と100 sites（moderate）を選んだ。NJ normalized RF中央値はそれぞれ0.2330と0.1000、50 sitesでRF=0は1/24家族。192ケースをDendroPyで独立照合した。本評価120家族・240入力の生成も完了したが、この段階では本評価6手法の推定結果を選定に使用していない。

仕様は[登録JSON](../benchmarks/generax/rf_power_design_20261027.json)に保存する。この設計は生成過程へのモデル適合性も評価する小規模simulationであり、実データ全般の優越性や完全なモデル同一性を主張するものではない。
