# 案07: 候補選択を全stable_sortから上位k選択へ

状態: 静的検討のみ。本体編集、build、性能計測はしていない。
推奨: 第2優先の実測候補。既存の単純なSPR候補生成改善より複雑で、全推論への効果は未確定。

## 現状

`src/search/nni.cpp` のrefinementとrescueで、同じindex vectorをobjective→sequence→reconciliationの順に3回stable_sortする。
一度に使うprefixはrefinement K/最大4/最大4、rescue32/8/8で、N全体の順序は最終的には不要。
SPRでNが多いほどO(N log N)とstable_sortのscratchコストを削減できる余地がある。

## 厳密なtie順序

前のsortの順序を引き継ぐため、各criterionを単独でpartial_sortし最後にindexでtie breakするだけでは同値でない。
非NaN scoreの正確な比較キーは次のとおり。各scoreは降順、元候補indexは昇順。

- criterion0: (objective, index)
- criterion1: (sequence, objective, index)
- criterion2: (reconciliation, sequence, objective, index)

各criterionでiotaから作ったindicesへpartial_sort(begin, begin+min(K,N), end, 上記比較)を実行し、prefixだけを従来の順序でaddする。
比較は `x>y`, `y>x` の両方向で優劣を決め、両方falseなら次keyへ進む。これにより±0と±infinityの同値性も維持できる。
`selected`/`rescue` の重複除去と追加順は従来どおり。exploratory候補はranked元indexから選ぶため一切変更しない。
local-MSC分岐は独立にiotaへ戻してから別キーをsortしており、この変更と混ぜない。
K=0なら全criterion sortを省略できる。

計算量は3回のO(N log K)、追加配列のサイズは従来と同じO(N)。
KがNに近い場合、full stable_sortからの改善は期待できない。

## NaNについて

現在の `score > score` comparatorはNaNを含むとstrict weak orderingを満たさず、元のstable_sort自体の結果が契約上未定義となる。
SequenceLikelihoodはNaN/+infinityを明示的に拒否するが、SearchModelが受ける任意のReconciliationBackend全体について非NaNは型で保証されない。
したがってNaN込みで「旧結果と厳密一致」と主張できない。新たなsilent orderingやmodel fallbackで隠さない。
製品の全score producerが非NaNであることを確認するか、別の正確性修正として非NaN検証を明示的に設けてから採用を判断する。

## 検証

- 独立した選択試験: 元の3回stable_sortとlexicographic partial_sortを比較。大量tie、±0、±infinity、K=0/1/4/8/24/32/N/>N、all-equal、互いに異なる各criterionの順位、重複selected union。
- tests/unit/spr_compatibility_tests.cpp の既存比較は同じ新search_jointをstream/nonstreamで呼ぶため、これ単独では前後の選択順変更を検出できない。immutable baselineとのtrace/予算/counter/結果比較が必要。
- NNI/SPR、root固定/all、branch最適化on/off、local-MSC on/off、評価予算途中終了、rescue発生ケースを含む前後native driver/CLI比較。
- 比較計測は選択kernelと実推論を別記。kernelでN=100/1000/10000/100000とK=4/24/32を交互反復。全推論wall/RSSを同じ入力・binary構成で交互反復し、規定の5手法比較を実施する。

## dirty/HEAD

現在のdirty nni.cppはdeadlineとprogressive SPR等を含む。候補選択ブロック自体はHEADと同じ。
採用差分はHEADにも独立に適用可能だが、dirtyファイル全体をstage/pushしてはいけない。
