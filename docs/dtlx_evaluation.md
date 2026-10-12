# DTLXとDTLの実装・性能比較（2026-10-12）

**DTLXの一般的な精度優位は確認できなかった。** 独立したILS条件と一部のDTL＋ILS条件では改善したが、X1生成条件では短い配列で悪化する例があり、計算時間は約2倍になった。目的関数の改善と正解樹の復元精度は別に評価した。

## 実装した変更

- D/T/L/ηを同時に動かすbounded simplexと、η=0/1を含むBrent更新。
- ηだけが変わる試行でDTLバックエンドを再利用。E・hidden system・ascertainmentはηから独立で、X適用済みFのキャッシュにはηのビット値を含める。
- η=0の境界解を候補に保持し、そこからのX探索と、元の入力樹・η=.2からの独立した探索を実施。全工程を同じ評価回数上限に含める。出力はη=0でもDTLXのままで、暗黙のモデル切替は行わない。
- 開発専用C++ツール `aioi_dtlx_profile` で、固定樹のT–η格子上でD/Lを局所的に再最適化する診断を追加。通常CLIのconditional slicesとは別で、信頼区間や大域最適性の証明ではない。
- 独立した前向きDTL→X1→G生成と、G上のJC配列生成。潜在Hは別保存し、精度の正解は常にG。

通常のC++20/CMakeビルドとCLIはPython、Rust、nwkitに依存しない。仕様のX1は変更しておらず、完全なILSモデルやILS率推定とは呼ばない。

## 比較条件とデータ

主比較はDTLとDTLXの両方でD/T/Lを自由に推定し、同じ初期樹、初期propensities (.1/.1/.2)、[0,20]の率境界、ρ=1、uniform origin、at-least-one ascertainment、JC、SPR radius 5、K=24、all-edge root searchを用いた。DLとの混同はない。各入力・各方法は1 worker、60秒、500,000 trial evaluations、各探索100 rounds。DTLXの準備探索と追加探索もこの上限に含む。

開発用22入力・62実行で実装を確認した後、ネイティブソース・バイナリ・手順を固定した。新しい主比較（seed **20261057**）は8つの独立DTL履歴、η=0/.05/.2/.5、8/16種、100/500/2000 sites、NJ/random初期樹、および8つの独立MSC genealogyからなる。**224入力・512実行、すべて正常終了**。500 sites/NJでのみ旧DTLXと既知ηも測定した。既知ηは追加情報を持つ診断であり、優越の主張には含めない。

X1チャネル自体は生成モデルと一致するが、Hのcopy数6..22/30を選ぶ条件は、nativeのat-least-one補正とは異なる。率推定値を生成値の不偏推定やILS率とは解釈しない。Xが実現した履歴だけを選ぶ操作は行っていない。η・配列prefix・初期樹を変えた入力は同じHを共有する。

独立ILSには [msprime 1.4.4](https://tskit.dev/msprime/docs/stable/ancestry.html) を使い、ploidy=1、recombination=0、各種1 sample、N=.05/.5を設定。配列はそのgenealogy上で生成した。

元の [MLMSC](https://github.com/QiuyiLi/MLMSC) commit `6efa679add6a429ae5fbe98c56f56366b0922449` は転送処理の引数不整合で失敗し、そのコホート全体を除外してログを保存した。更新版 [MLMSC-II](https://github.com/QiuyiLi/MLMSC-II) commit `d4b364521f1a3a67d02edda68a6209912afe6c9e` は動作したため、同じ固定ネイティブエンジンで別の追加比較（seed **20261061**）を実施。c=1/10各4ファミリー、8種、D/T/L time rates各.2、100/500 sites、NJ/randomの**32入力・64実行、すべて正常終了**。ネイティブ実装の再調整はしていない。両シミュレータは外部の開発環境に隔離し、製品へのコピー・翻訳・リンクは行わない。互換処理は削除されたTreeNode.deepcopyをcopy(deep=True)へ置き換えるだけ。

## 未根付き樹の精度と時間

RFは正規化した値で小さいほど良い。Δ=DTLX−DTL。括弧は10,000回のファミリー単位paired bootstrapの95%区間で、各prefixや初期樹を独立サンプルには数えない。すべて探索的な区間で、条件を混ぜた総合勝利や有意な優越を主張しない。

| 条件 | 入力ペア / 独立ファミリー | DTL RF | DTLX RF | Δ RF [95%区間] | X勝/同/負 | 時間比X/DTL中央値 |
|---|---:|---:|---:|---:|---:|---:|
| X1 eta=0 | 48 / 8 | 0.0257 | 0.0257 | +0.0000 [+0.0000, +0.0000] | 0/48/0 | 2.29× |
| X1 eta=0.05 | 48 / 8 | 0.0205 | 0.0344 | +0.0139 [+0.0000, +0.0417] | 0/46/2 | 2.22× |
| X1 eta=0.2 | 48 / 8 | 0.0170 | 0.0309 | +0.0139 [+0.0000, +0.0417] | 0/46/2 | 2.21× |
| X1 eta=0.5 | 48 / 8 | 0.0201 | 0.0330 | +0.0129 [-0.0052, +0.0428] | 1/44/3 | 2.17× |
| MSC N=0.05 | 16 / 4 | 0.1250 | 0.1250 | +0.0000 [+0.0000, +0.0000] | 0/16/0 | 2.06× |
| MSC N=0.5 | 16 / 4 | 0.3750 | 0.2750 | -0.1000 [-0.3000, +0.0000] | 4/12/0 | 1.99× |
| DTL+ILS c=1 | 16 / 4 | 0.3000 | 0.2736 | -0.0264 [-0.0528, +0.0000] | 3/13/0 | 2.19× |
| DTL+ILS c=10 | 16 / 4 | 0.1084 | 0.1292 | +0.0208 [+0.0000, +0.0625] | 0/14/2 | 2.13× |

**η=0の48入力では未根付きRFの悪化はなかった。** 正のηを設定した144入力ではXが1勝・136同等・7敗で、悪化7入力はすべて100 sites。6敗は同じ6-copyファミリーのη/.05/.2/.5とNJ/randomに集中した。別ファミリーのη=.5/randomではRF .1→0に改善した。この小標本からX1が常に無効とも、有効とも結論しない。

MSCの改善4入力は同じ高ILSファミリーのprefix・初期樹に対応する。N=.5全体では .375→.275、N=.05では同等、両群32入力の平均では .25→.20。MLMSC-IIではc=1で3入力改善、c=10で2入力悪化。いずれも区間に0を含み、改善は条件とファミリーに依存する。

主時間はserial end-to-end wall time。CPU検証・ビルド・profileを計測に重ねていない。native JSONのruntimeを用いた感度分析でも約2.19–2.43倍で、親processのwait粒度だけによる遅延ではない。ηバックエンド再利用の200試行診断はスコア和の差0だったが、追加探索全体の費用を相殺できていない。

![RF・根の精度・時間](figures/dtlx-comparison.png)

## 根・パラメータ・探索の診断

X1各ηでDTL→DTLXの根正解率は、η=0で50.0→50.0%、.05で31.25→41.67%、.2で37.5→37.5%、.5で0→2.08%。MSCとDTL＋ILSの各群では平均根正解率は同じだった。Reversible JCの配列尤度から根の位置を識別できず、根はreconciliation側に依存するため、未根付き樹の精度と別に扱った。

η=0推定はX1条件で147/192実行。実際にXブロックがある102実行でも63実行はηを0に推定した。これはコピー数選別、単一履歴、有限配列・局所探索・Tとの競合が混じる結果で、原因別の失敗率やηの不偏性を示すものではない。観測される両子を持つ真のTイベントがある192実行では、T≈0の推定はDTL/DTLXとも8実行。ただし事後の入力別照合で**正→0が6入力、0→正も6入力**あり、正→0は同じ6-copyファミリーの悪化6入力と一致した。総件数の一致は追加のTゼロ化がないことを示さず、以前の記述を訂正する。これはrate診断であり、イベントのprecision/recallではない。traceback/posteriorは未実装。

事前に指定した3つの返却樹でT–η格子を評価し、各点のD/Lを再最適化した。選択点のスコアを上回る格子点はなかった（差≤丸め誤差）。MSC例ではT=.1–.3、η=0–.2にlog likelihood差≤1の広い領域があり、単一家族での識別の弱さが残る。格子は局所診断で、尤度比の信頼区間やη=0の通常chi-square検定には使わない。

![固定樹のT–η診断](figures/dtlx-profiles.png)

16種の2入力（η=.05、random、100/500 sites）では、default DTLXがstandalone DTLより目的関数で1.3449/1.7035低かった。η=0準備が内部100,000上限で停止し、その後の任意のsequence basinも予算見積もりで省略されていた。DTLXの数学的なモデル包含が、限られた探索予算での到達値を保証するわけではない。

この2入力について完全なDTL解を初期候補にした**事後診断**では、default Xからの目的関数の改善は1.3449/2.8769。準備のDTL計算も含めて365,008/385,163 evaluations、6.96/11.15秒で、500,000/60秒内に収まった。未根付きRFは変化しなかった。既存heldout結果を差し替えず、一般的改善の証拠には数えない。

## 検証と残る改善案

Release CTest **7/7**、ASan/UBSan **7/7**、optional exact reference **8/8**、native model checks **67,561**。独立前向きX1は70条件・140万抽出でexact-rational参照分布を照合。msprimeは2条件・2万抽出でMSC tripletの理論確率を照合。MLMSC-IIはD/T/L=0の2条件・計1万抽出で4種MSC quartet確率を照合（観測.5568/.9886、理論.55312/.98779）。これはjoint DTL過程の全確率正規化の証明ではない。

主・追加比較の**576件のdense固定スコア再計算、576件の独立SciPy配列尤度、1,152件の独立RF照合**が通過。最大誤差はjoint score 1.10e-11、sequence 7.28e-11。DTLX η=0とDTLは全256照合で一致。全256 auto-X実行で保持した境界候補と共通予算を確認。格子12点と事後診断2件も再計算し、格子最大誤差4.55e-13。出力schema、global-best traceの単調性、入力・native source・binary不変性も確認した。

移動したインストールでPATH=/nonexistentのDTLX inferが成功。原本bundleの21 SHA-256項目と22 ZIP byte照合は不変。製品のdated、AA/codon、+R、MAP、traceback、resume、並列化、最大1000種/10000配列は今回も実装済みとは扱わない。

[追加の原因調査](dtlx_failure_causes.md)では、6葉の全105未根付き樹×9根位置、既知生成率、η固定、選別補正、根の条件付き重みを検証した。主な短配列の悪化は、誤答の調停尤度の利得が配列尤度の不利を上回り、XがTの説明を置き換える例だった。生成率を固定しても悪化が残り、最適化だけが原因ではない。根＋ηの同時変更を必要とする探索の谷も確認したが、その改善先も誤った未根付き樹だった。MLMSC-IIの悪化2入力はη=0で、追加探索が高スコアの別のDTL解を見つけた例だった。

次の優先課題は、η=0境界を考慮したモデル選択・明示的な正則化の校正、根候補内のηプロファイル、完全なDTL候補への予算配分、不確実性の出力。通常のchi-square検定や真のηを知った選択で勝ちを作らない。目的関数の到達値とRF改善を分け、手順固定後の独立データで評価する。現仕様のX1を密かに別モデルへ変えることはしない。

## 再現可能な成果物

- [主比較の生データ・protocol](../benchmarks/results/dtlx-heldout/evaluation-protocol.json)、[集計](../benchmarks/results/dtlx-heldout/analysis.json)、[検証](../benchmarks/results/dtlx-heldout/verification.json)、[source/binary provenance](../benchmarks/results/dtlx-heldout/provenance.json)。
- [DTL＋ILS追加比較](../benchmarks/results/dtlx-mlmsc2-heldout/biological-analysis.json)、[検証](../benchmarks/results/dtlx-mlmsc2-heldout/verification.json)、[simulator audit](../benchmarks/results/dtlx-mlmsc2-heldout/simulator-audit.json)。
- [完全なDTL解からの事後診断](../benchmarks/results/dtlx-heldout/full-DTL-seed-diagnostic/results.json)、[格子の再計算](../benchmarks/results/dtlx-heldout/profile-verification.json)。
- [実装状態](implementation_status.md)、[実行手順](../benchmarks/generax/README.md)、[モデル詳細](model.md)。新しい実行ファイルは `install-dtlx/bin/aioi`、SHA-256 `eb1d7fe36580ec3811119ceb732b2b1c9eab8809bd067857562f3fe24cd44c8d`。以前の凍結prefixは保持した。
