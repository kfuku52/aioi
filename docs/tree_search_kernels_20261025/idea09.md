# 案09: 有限半径SPRの対象候補を局所列挙する

判定: 実測候補。ただし案02/04/06より変更範囲と追加領域が増えるため、統合後の追加効果が再現する場合に採用。

## 現状と差分

`SprCandidates::Impl::next()` は切断位置ごとにBFSで半径内距離を計算した後、全 `order_` を走査して半径外を捨てる。`source_` は不変なので、構築時に NodeId→postorder位置の配列を一度作り、BFSで到達した位置だけを収集し、昇順にsortすれば同じ対象順で局所列挙できる。`local-targets.patch` は本体から作った未適用案。

- 半径0は元の全対象順を使い、rank配列も確保しない。
- 全節点へ到達した場合、sortせず元の `order_` へ戻す。
- 半径1も元の距離定義を維持する。切断親pとpruned節点は従来どおりfilterする。
- `w==v` は親がgとなる処理をそのまま維持する。
- 重複除去、shape計算、rollback、NodeId再配置、iterator copyは不変。追加vectorはImplの通常copyに含まれる。
- 案04の区間判定と合わせる場合、候補位置は `target_-1` ではなくpatchの `position` を使う。

## 同値性

木上BFSはsource親pからの最短距離を計算し、初回到達時だけqueueへ追加する。距離radiusの節点を展開しないため、収集した集合は元コードの `distance_[w]<=radius_` と完全に一致する。元postorder位置の昇順は、全orderを元filterで通したときと同じ。したがってapply_sprに渡す順序とvisitedの初出順、候補木の順序も変わらない。

## 性能と領域

Rを半径内節点数、Nを節点数とすると、対象走査はO(N)からO(R log R + R)へ減る。固定半径で大きい木ほど有望。全到達時はsortを省く。一方、元のdistance_全fillとpruned_全fillが各切断で残るので、単独で総O(N²)解消とはいえない。rank配列8N bytesとtargets最大8N bytesの追加保持があり、10000葉で最大約320KB。prefixではrank構築負担が勝つ可能性がある。性能値は未測定。

## 検証と測定

既存 `spr_public_compatibility` は半径0/1/2/3/5/100、全105個の5葉樹形、NodeId再配置、重複ラベル、強制衝突、iterator copy/move/rollback、探索score/trace/counter/予算一致を比較する。`spr_stream_correctness` と `candidate_dp_correctness`、sanitizerも通す。

ベンチは同じRelease条件で64/100/1000葉、balanced/ladder、半径1/2/5/0、prefix/all、交互順の反復。候補数と全node checksum一致を検証する。新案前後の対象走査差を測るにはall条件が必要で、1000葉allのchecksumが重いと改善が隠れる。採用する場合はactual binaryを指定する規定五手法比較と、同じSPR CLIでの実推論効果/無悪化確認が必要。
