# 案10: SequenceLikelihood の topology frontier

判定: 有望だが今回の小差分採用からは保留。性能は未測定。

## 現状

- CandidateTreeView は UndatedDtl 専用 friend を持つ。SequenceLikelihood::evaluate は Tree のみ受ける。
- nni.cpp は reconciliation に view を渡す一方で sequence は evaluate(candidate) を呼ぶ。
- SequenceLikelihood には search_joint の branch_scope の長さ更新だけを信頼する差分準備がある。topology proposal は full sequence_postorder、全依存key検査、全buffer割当照合を通る。
- numeric partials 自体は node token で再利用済み。得られるのは主に preparation row 削減で、全面的な partial 再計算をなくす案ではない。
- HEAD は1000 taxa以上でshared-root native pathをopt-inできる。dirty作業版ではこのAPIと経路が削除されているため、dirty版だけへの追加は公開済みAPIを保存する実装にならない。

## 安全な実装に必要なもの

1. evaluate(CandidateTreeView)を追加し、公開Tree経路は従来どおり全検査。
2. ownerのweak_ptr、revision、tree pointer/root/size、model/workspace generationを記録。同一producerの同一revisionまたは直後のrevisionのみfrontierを使用。最初、skip、copy、interleave、例外、モデル更新、release_workspace、branch scope開始/終了は完全準備へ戻す。
3. NNI/SPRではleaf/internal区分とNodeIdは不変だが、root candidateでは初回のdegree-three suppressionでbuffer layoutが変わる。初回全構築を必須化。
4. CandidateTreeView.changedは現treeのpostorderで累積rollback/skipped編集の祖先を含む。NNIの親変更だけの子は含まれない場合があるがnode付属lengthは変わらず、親keyのchild token/lengthで反映できる。SPRのlength編集はtouchした6節点に含む。
5. HEADのnative shared-rootとBEAGLEの二つのcacheに別ready状態を持つ。片側だけの評価で他方まで準備済みにしてはいけない。
6. BEAGLEのscale_indicesは現tree全内部節点のpostorder順。前候補のリストを保持して加算すると浮動小数点加算順が変わり得る。既存契約のbit一致を要求するなら全postorderだけは維持するか、正確なordered postorder更新構造が別途必要。scale accumulation自体も全scale×site走査であり、frontier化だけでは全評価をO(frontier)にはできない。

## 検証と測定

- 新たにsequence向けNNI/SPR/root view vs public Treeのexact score/transition/partial counters検証。全plain call、同一view反復、skipped revisions、producer copy/move/destruction、workspace release、model変更、例外後回復を含める。
- uncached BEAGLE、独立pruning、HEAD shared-root nativeの三者照合。
- balanced/ladder、100/1000 taxa、DNA/AA/codonとpattern数を分け、short alignmentでprepareコストを測定。branch fittingを含む実探索を固定評価予算・同じ出力で反復比較。
- 既存candidate_dp_testsはreconciliation専用で、これだけではsequence frontierを検証できない。sequence_branch_tests、sequence_transaction_testsは参考だが新たなtopology provenanceを直接試す必要がある。

本体変更・build・性能測定はしていない。
