# 案05: 同一編集状態のfrontier準備再利用

結論: 現状の実装では二重prepareは確認できず、この名目の変更は不採用を推奨。性能計測・ビルド・本体変更はしていない。

## 呼出経路

- `NniCandidates::next()` は候補を生成した後に `traversal_.prepare(candidate_)` を1回だけ呼ぶ。`view()` はready確認と借用view作成だけで、prepareしない。
- `SprCandidates::Impl::shape()` は初回にfull postorder、その後に `traversal_.prepare(candidate_)` と `changed_` を使う。成功してnextがreturnした後の `SprCandidates::view()` はprepareを呼ばない。
- `RootCandidates::next()` は初回/各成功候補でprepareを1回。viewはprepareしない。
- 同じSPR next内にshapeを複数回呼ぶ経路は重複候補の棄却を挟む。その都度rollback/applyがあり、同一revisionでも木の状態は変わる。
- `UndatedDtl::evaluate_optimized()` は同一producer/revisionを認識済みで、同じ候補を複数etaで評価するとき `prepare_frontier(tree,{})` を使う。これも公開frontierを再構築する処理ではなく、空changedの確認は定数時間。

## 採否と代案

revisionだけをキーにprepare結果を再利用する変更は誤り。touch時のdirty bitも追加できるが、現行呼出経路にcache hitがなく、分岐/状態更新だけ増える。

実際に重複棄却中の形状計算コストが大きいことをプロファイルで確認できた場合は、shape計算用の直前編集frontierと、前回公開候補からの累積frontierを分離する案がある。しかしrollbackによる差分も両方に記録し、copy/move/借用view失効とordered postorderを維持する必要がある。これは小変更ではなく、今回の採用優先度は低い。

## 将来変更する場合の検証

`candidate_dp_correctness` の同一view反復eta、skip、copy/move/lifetimeおよび独立dense比較を維持する。さらに、同一next内に重複棄却を何回も通るSPRを固定し、全ordered tree/node/lengthと全changed frontierのpostorder同値を検証する。`spr_public_compatibility` の全5葉樹形・強制hash衝突・重複ラベル・探索予算/trace一致が必要。性能は既存SPR生成ベンチと実探索を分けて測定する。
