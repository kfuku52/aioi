# 案04: SPR部分木所属をpostorder区間で判定

静的検討のみ。本体編集・build・性能測定なし。

## 推奨

実測候補。source_はconstructorで所有コピー後に不変で、現在のpruned_は各cutでsource_の子孫を表す。既存order_はDFS postorderであり、uの部分木は[subtree_begin_[u], cut_]の連続区間になる。target_はorder_の走査位置なのでtarget_-1をこの区間と比較すれば同じ判定になる。DFS入出時刻の2配列を新規計算する必要はない。

最小差分: subtree-interval.patch。

## 同値性

- 候補order_とtarget_の走査・枝長算術・apply_spr・shape/visited_・rollbackを変更しない。
- NodeIdの番号順に依存しない。subtree_begin_はNodeId添字だが保存値はorder_の位置で、同じDFSから計算する。
- 重複葉ラベル、内部ラベル、度3のunrooted rootでも部分木の連続性は変わらない。
- default copyでinterval配列もコピーされ、active candidateではなくsource_だけに依存する。
- source_が今後可変になるならinterval更新が必須。この前提をコメントで維持する。

## 性能の期待と限界

cut毎の全N bool初期化と部分木DFS/stack割当を除去する。特にladderで大部分木を繰り返しcutする場合に期待。全候補走査のO(N^2)やshape処理、apply_spr中の祖先検証は残る。実推論は尤度支配なら効果が薄い。構築時O(N)の配列前処理と約8N bytes保持に置換し、packed vector<bool>の約N/8 bytesより約7.875N bytes増える。10000葉で約158KB増。prefixでは前処理コストが勝る可能性がある。

## 検証

既存spr_public_compatibilityは105個の5葉全樹、半径0/1/2/3/5/100、NodeId再割当、強制hash衝突、重複ラベル、copy/move/rollback、探索trace/score/budget/fit順序を厳密比較する。spr_stream_correctnessとcandidate_dp_correctnessも実行。

同一Release buildのbefore/afterを単独で交互反復し、aioi_spr_stream_benchmark stream {100,1000} {balanced,ladder} {0,2,5} {prefix,all} 7 で候補数・checksum完全一致、wall/RSSを比較。1000葉allは上限制御し、checksumコストが大きい場合は候補生成のみの補助測定も区別する。局所ベンチ改善を全推論改善として主張しない。採用時は同じCLI SPR入力・設定で推論反復と規定5手法比較が必要。
