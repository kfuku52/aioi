# 酵母実データの7手法比較：事前設計（2026-10-27）

[設計JSON](../benchmarks/generax/real_yeast_20261027_design.json)を、手法の出力を見る前に記録した。これはシミュレーションとは別の新しいコホートであり、過去のGeneRax時間や結果を流用しない。

## 対象と参照の意味

入力は[POInT BrowseのYeastWGD公開データ](https://wgd.statgen.ncsu.edu/Downloads/YeastWGD/)。YGOBに由来する、WGD後の酵母11ゲノムの4065遺伝子家族（pillar）のCDS、syntenyに基づく2 trackへの割当て、種樹を使う。[データの説明](https://wgd.statgen.ncsu.edu/help.html)では、欠損の大きい家族が初めから対象外であること、参照gene treeが種樹とtrack割当てから構成されることが明記されている。したがって、これは全遺伝子・全生物を代表する標本でも、完全な遺伝子樹真値でもない。

YGOB本体は接続不能だったため、公開状態を確認できたこの保存データを使う。別の論文付属Figshareアーカイブも調べたが、必要な配列と対応表を同じ版で取得できるPOInTを採用した。失敗した接続先と取得物も保持する。

単コピー100家族・複数コピー100家族、計200家族を入力QCだけで選ぶ。これはコピー数で層化した比較用標本であり、母集団でのコピー数の割合を推定する標本ではない。各層のSHA256による固定順序から、CDS・配列長・曖昧文字・alignmentのQCを通過した最初の2家族を実行互換性pilotへ、続く100家族をconfirmationへ割り当てる。pilotとconfirmationは重複させない。手法のRF、DCS、尤度、勝敗で選び直さない。

CDSを標準核遺伝暗号で翻訳し、MAFFT7.526のL-INS-iで一度だけ共通alignmentを作る。50%以上の配列に残基がある列を残す。選択・除外理由、元ID、安全な短縮ID、source URLとhash、列maskを保存する。種の欠測やsingle-copyを「真のloss」「Dなし」の正解ラベルにはしない。

## 手法と公平性

GeneRax DL/DTL、aioi DL/DLX/DTL/DTLX、IQ-TREE2.4.0による配列のみのML推定の7手法。DTLXは標準ML、X罰則0、event companion OFFの1設定。全手法を同じWAG置換モデル、同じalignmentとAA Poisson距離NJ初期樹で比較する。WAGを今回の共通モデルとして固定し、familyごとの最適置換モデル選択は行わない。

shirokaneのGrid Engineで家族を並列化し、家族内の手法は直列。1 process=1 CPU、最大24家族、同じcompute node、180秒whole-command上限とする。上限はconsumed CPUや尤度評価数を一致させる条件ではない。full alignmentはwarmup1回と計測3回、正確度に相当する外部整合性は事前固定の反復0、runtimeは家族内の3回の中央値を使う。手法順を回転させる。

直前のLinux比較と同一のaioi0.1.24-devおよびGeneRax2.1.3バイナリ・共有ライブラリを検証して使う。新しい入力なので実行は全て新規。ソース・実行コード・入力・engine・ライブラリ・command・出力inventoryを凍結する。

## 主評価

1. **未使用サイトへの予測対数尤度/site**。alignmentをseed固定の5分割にし、各foldを除いた80%だけで樹を推定する。各手法の最終GをIQ-TREEの同一WAGモデルでtrain上だけ枝長最適化し、その枝長と全モデルパラメータを固定して残り20%を採点する。全サイトが一度ずつtestになる。testを再最適化しないことをbranch inventoryと実際の出力枝長で検証する。5 foldを独立家族として数えず、家族ごとにtest log likelihoodの総和をtestサイト数で割る。
2. **synteny参照とのortholog関係の一致**。全7手法の最終Gに、共通のminimum D+L rootingとLCA reconciliationを適用する。根はD+L最小、同点ならD最小、その後はgene labelの辞書順で決定し、参照trackを見ない。異なる種のgene pairを比較し、同じ参照trackのpairをorthologとしてprecision/recall/F1を求める。これは参照との一致度であり、全イベントの真の正確度ではない。各手法固有のreconciliationと、共通decoderによるG評価は分ける。

学習時のraw joint likelihoodの大きさを異なるモデル間の優劣には使わない。synteny参照もWGDモデル・種樹を仮定するため、gene conversion、参照誤り、種樹誤りが不一致を生む可能性がある。

実行互換性pilotでは224推定が全て成功したが、IQ-TREE2.4.0がnative Newickの冗長な引用符を遺伝子名の一部として読み、native4手法のtrain採点80件が失敗した。既存の`safe-unquote-v1`を全7手法の採点入力へ適用する実行修正を、confirmation前に記録した。変換前後のparsed node、child順、label、枝長が完全一致することを検証する。推定command・モデル・入力・上限は変えず、exact keyとinventoryを照合できるpilot推定のみ再利用し、採点は全手法で新規実行する。旧protocol・失敗した採点・初回解析は保持する。

本計測後の検証対象は347600出力ファイルになった。単一CPUを確保したまま、独立したファイル読取りの待ち時間を8 threadで重ねるpostprocessing修正を行った。全ファイルのhash・全key・全foldの枝長固定チェックを保持し、pilotの224推定・140 foldについて逐次版と全数値・全樹・検査件数が一致することを確認した。集約JSONも元の逐次mergeとbyte単位で照合する。計測済みの推定・入力・モデル・時間は変更しない。これは検証処理のI/O改善であり、推定手法の速度改善とは主張しない。

## 補助評価

- 最終Gを共通ルールで根付け、DCS>0のnodeの平均DCSを家族内で求め、同じ複数コピー100家族を等重みで比較する。DCS<0.5の割合、対象node数も示す。D=0は未定義。
- 報告D/T/Lobs/X数、報告Dの平均DCS。XモデルのDは潜在H上にあり、最終G上の値と混ぜない。配列のみのMLにはイベントモデルがないため、イベント数を0と偽らずN/Aとする。
- syntenyから構成した参照樹とのunrooted RF。参照樹は種樹を反映するため、独立した真のgene treeへの距離とは呼ばない。
- 5つのCV推定樹間の平均unrooted RF、別のrandom初期樹からの再推定とのRF、1種を固定seedで間引いて再推定した樹とのRF。比較するleaf集合を必ずそろえる。
- full inferenceのwall time、peak RSS、成功・partial・timeout・failed・missing件数。精度の共通成功集合と全予定家族の完了率を別々に示す。

古い2020年の参照BESTPROBファイルは最大0.5未満で、向きを持つtrack割当て1つの確率を記録している。酵母では全trackの同時交換が同じorthology partitionを表すが、これをpairごとの確率と解釈しない。高confidence参照の補助評価を行う場合は、global swapの対称性と確率の合算方法を別途確認し、raw値も保持する。

## 統計と図

家族を単位として、single/multi-copyで層化したpaired bootstrapを10000回行う。linkedな家族による影響をみるため、元のpillar順でblock length20のmoving-block bootstrapも行う。主要対比はDTLX対DTL、DLX対DL、aioi DTL対GeneRax DTLの3つ、主評価2指標の計6検定としてBonferroni区間を出す。周辺95%区間は記述的に示す。

point＋95% error barとboxplotを作る。個別観測点・外れ値マーカーは表示しない。boxplotの範囲は1.5IQRのひげから決め、外れ値を統計から除外しない。wall timeは0からの線形軸。DCSは支持の意味を表示し、正確度のbetter方向と混同しない。

Xは原因を特定しないdiscordanceであり、X recallやILS検出率は実データから捏造しない。この酵母セットだけで転移推定の正確度や細菌での性能は結論しない。
