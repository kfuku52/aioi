# DTLXの改善実装と新しい比較（2026-10-12）

[原因調査](dtlx_failure_causes.md)に基づき、根とηの同時探索、DTL候補への予算配分、明示的なη正則化、根の条件付き重みの出力を実装した。仕様X1の生成核・逆再帰と、配列／調停の重みは変更していない。

**探索の到達尤度は改善したが、DTLXの一般的な精度・速度の優位は確認できなかった。** 改善版は正のX1とjoint DTL＋ILSでDTLより平均RFが低い一方、MSCでは悪化した。強いη正則化は一部の悪化を抑えたが、真のX1での利点を失った。原本、旧インストールと旧比較結果を保持し、新しいprefix `install-dtlx-improved` にインストールした。

## 実装した変更

- auto-DTLXの現在樹の根候補で、D/T/Lを固定してηを再推定。0/.2/.5/1と現在値、Brentを用い、樹・η・スコアを一緒に保持する。候補試行と途中停止を同じ評価上限に含めた。`--root-eta-profile off`で探索の寄与を検証できる。
- η=0準備に内部sequence startも含め、予算は固定100,000ではなく全体の3/4までとした。未使用分はX探索へ渡す。追加開始の判定は、前の全探索の費用からmin(10,000,実測主探索費用)の最低pilotに変更。有望な開始点を過大な費用見積りで省かない。positive-η basinが得られた場合は重複するpositive開始を省く。
- `--x-penalty λ`で`−λη`を明示的に加える。通常のMLの既定値はλ=0。正のλは`penalized_joint_tree`と表示し、`log_parameter_prior`に寄与を分ける。D/T/L、η、根、枝、DNAパラメータの試行と最終再計算で同じ基準を使う。η=0になってもモデルはDTLXのまま。汎用MAPや暗黙のモデル切替は実装していない。
- `--root-support conditional`で返却未根付き樹の全根位置の重み、entropy、返却根の重みを出力する。D/T/L/ηは推定値に固定し、根候補を同等に扱う。パラメータ・樹形の不確実性を周辺化したposteriorやbootstrap supportではない。追加の診断回数と時間を明示し、`off`で省略できる。

目的関数の改善とRF改善は別に測る。完全な単独DTL探索や大域最適性は、有限の共通予算では保証しない。

## 開発時の検証

Release CTest **7/7**、ASan/UBSan＋optional exact reference **8/8**。根＋ηの反例の利得log(27/8)、正則化時の解析的なη最大点、途中停止時のηとスコアの一致、正則化を加えたパラメータ推定の予算・再計算を追加検証した。CLIは既存schemaの`penalized_joint_tree`名を使い、未対応指定は明示的に拒否する。

既知の短配列悪化2例では、根プロファイルによる目的関数の+1.2164を再現したが、未根付き樹は誤答のまま。校正したλ=64ではその2例のRFが1/3→0になった。既知の16種・random・100/500 sitesの予算不足例でも、準備工程が単独DTLの目的関数を保持することを確認し、500 sitesではXの目的関数がさらに改善した。これらは事後の回帰診断で、新しい優越の証拠に数えない。

ログは `docs/validation/dtlx-improved-{configure,build,ctest,check-configure,check-build,check-ctest,install,regressions}.log`。通常ビルド／CLIにPython、Rust、nwkitの依存は加えていない。前のコアarchive・インストールprefixは上書きしていない。

## 正則化の校正

以前の開発用DTL推定の4つのη=0樹を使い、それぞれ5個、計20個のJC配列を生成した。生成時の樹・枝長・mappingを固定する**条件付きparametric sequence bootstrap**であり、DTL過程全体の無条件bootstrapではない。

候補λ=0/4/16/64、正のηの閾値1e−4、20個中1個以下を基準と事前に定めた。λ=64を選び、RFを選択には使っていない。通常のχ²尤度比検定を使った有意性の主張でもない。校正は4つの樹に限られ、新しい分布で5%を保証しない。λ=64は実験設定として扱い、製品の既定値へ自動設定していない。

| λ | 正のη / 20配列 | 未根付き平均RF |
|---:|---:|---:|
| 0 | 5/20 | 0 |
| 4 | 3/20 | .02 |
| 16 | 3/20 | .02 |
| 64 | 0/20 | .02 |

**ηの偽陽性を抑える基準は、樹形の精度を最大化する基準と一致しなかった。** λ=0ではこの条件付き校正の未根付き樹はすべて正解で、正のηの一部は根・率の別の説明だった。校正の成功をRF改善と呼ばない。

schema名とpilot配分の開発修正前の実行は別archiveに保持し、最終版で校正を再実行した。pilot修正前に生成したコホートも、推論を1件も行わず全体を別archiveへ移した。以下の主比較は別seedを用い、同じコホートの良い部分を選び直していない。

## 新規比較の固定条件

seed **20261091**、**28独立ファミリー・208入力・予定832実行**。X1は12独立H、4つのD/T/L propensity条件、8/16種、短い／通常の内部枝、η=0/.2/.5。MSCは8独立genealogy、N=.05/.5/2。MLMSC-IIは8独立joint DTL＋ILSファミリー、c=1/10、timed D/T/L各.05/.2。100/500 sites、NJ/random。配列と精度の真値は常に観測G。

比較はDTL、旧DTLX、改善版DTLX、改善版＋校正λ。すべて同じ入力・初期樹、free D/T/L、境界[0,20]、JC、ρ=1、uniform origin、at-least-one、SPR5/K24/all根、1 thread、60秒、500,000評価、各探索100 rounds。方法順を入力ごとに回転し、serialで測定。新しい根重みの診断は主時間測定中にoffにして旧版と出力費用を合わせ、終了後に別途検算する。

全終了状態を残し、欠落樹にRFを補わない。prefix、η条件、初期樹は同じHを共有するため、区間はファミリー単位のpaired bootstrap。MSC/MLMSCの生成モデルとnative undatedモデルは一致せず、ηをILS率として解釈しない。copy数の選別とnative N≥1の補正の差も残る。

## 結果・限界

**832件すべてが最終樹を返した。820成功、12件は評価上限で停止**（新Xが5、新X＋λが7）。DTLと旧Xは208/208成功。12件はrandom開始のX1条件で、499,999〜500,000評価に達した追加sequence basin。時間切れ・数値失敗は0。未収束の樹もfull/dense再計算を通した。

以下は全入力に対して同じ予算内で得た最良樹を用いる。exit 6を除外して平均を有利にしない。RFは小さいほど良い。Δ=方法−DTL、括弧は10,000回のファミリーpaired bootstrapの探索的95%区間。初期樹・prefix・η条件を独立ファミリーには数えない。

| 条件 | 入力 / 独立H・genealogy | DTL RF | 改善X RF / 勝・同・負 | 改善X Δ RF [区間] | 改善X＋λ64 RF / 勝・同・負 |
|---|---:|---:|---:|---:|---:|
| X1 η=0 | 48 / 12 | .0643 | .0643 / 0・48・0 | .0000 [.0000, .0000] | .0643 / 0・48・0 |
| X1 η>0 | 96 / 12 | .0834 | .0685 / 9・85・2 | −.0148 [−.0329, .0000] | .0903 / 1・92・3 |
| MSC | 32 / 8 | .1298 | .1471 / 1・26・5 | +.0173 [.0000, +.0423] | .1298 / 0・32・0 |
| MLMSC-II | 32 / 8 | .1583 | .1359 / 3・29・0 | −.0223 [−.0670, .0000] | .1583 / 0・32・0 |

λ64の正のX1におけるΔは+.0069、区間[−.0014,+.0215]。MSCとMLMSC-IIではDTLと同じRFになり、悪化とともにXの改善も失った。**λ64を通常の精度改善策として推奨する根拠はない。** 既定値はλ=0のまま。

旧Xの平均RFは順に.0643/.0680/.1346/.1538。改善Xは旧Xに対して3改善・202同・3悪化で、MLMSC-IIで2改善する一方MSCで2悪化。旧Xに対する無条件の精度優位もない。ただし同じ208入力の生の`log_sequence+log_reconciliation`は36件改善、172同等、劣化0（1e−6閾値）。これは到達目的関数の改善であり、正解樹を見つける保証にはならない。正則化付きは別のcriterionなので、生尤度の劣化を通常MLとの勝利と扱わない。

改善Xの時間比／DTL中央値はη0/正のX1/MSC/MLMSC-IIで **2.50/2.29/2.53/2.42倍**。旧Xに対しても中央値1.11倍で、速度改善は確認できない。λ64もDTLの約2.32〜2.41倍。新しい根重みの出力はこの主時間から省いたため、通常の出力での費用はさらに別途必要になる。

![同じ全入力での予算内精度と時間](figures/dtlx-improved.png)

収束したペアだけの[別集計](../benchmarks/results/dtlx-improved-heldout/analysis.json)も保存した。部分実行を落とすと分母が方法ごとに異なり、η0の平均が見かけ上ずれる。その値を全入力のDTL平均と直接比べず、主表・主図は全208入力を共有する。[予算内の集計](../benchmarks/results/dtlx-improved-heldout/budget-analysis.json)はファミリーを再抽出して各clusterの実際の入力数も保持し、点推定と区間の対象を一致させる。

根正解数はX1の144入力でDTL58、旧X62、改善X55、λ64付き60。MSCは順に12/12/16/12、MLMSC-IIは8/8/8/8だった。未根付きRF、根、η回復を同じ成功指標にはしていない。

832件のdense固定スコア再計算（最大誤差1.82e−12）、832件の独立SciPy pruning（9.10e−12）、1,664件の独立DendroPy rooted/unrooted RFが通過。624件のX出力でη=0とDTLの固定評価が一致し、28独立ファミリーの根重みで全根列挙・総和1・条件付きの表示を確認した。全trial上限、traceの単調性、境界候補の保持、native source/binary/input不変性も検査した。集計ツールのDTL η=null処理だけを別の修正版で実行し、凍結した推論コードは変更していない。

深部不一致／MSCの新しい推論モデル、推定パラメータを周辺化したsupport、イベントposteriorは今回実装していない。次の校正ではηが正になること自体と、誤った樹形を選ぶことを区別する必要がある。現仕様X1の情報限界・copy数選別・起源の仮定も、最適化や強いη罰則だけで解消していない。改善案をすべて試し尽くしたという主張ではなく、今回実行した変更では全面的な優位には達していないという結果である。

成果物：[校正](../benchmarks/results/dtlx-improved-calibration/selection.json)、[既知例の回帰診断](../benchmarks/results/dtlx-improved-regressions/results.json)、[新規protocol](../benchmarks/results/dtlx-improved-heldout/evaluation-protocol.json)、[固定source/binary](../benchmarks/results/dtlx-improved-heldout/provenance.json)、[検算](../benchmarks/results/dtlx-improved-heldout/verification.json)、[独立RF](../benchmarks/results/dtlx-improved-heldout/independent-RF-verification.json)、[実行手順](../benchmarks/generax/README.md)。
