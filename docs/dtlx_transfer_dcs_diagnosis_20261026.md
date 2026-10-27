# DTLXの転移F1と低DCS選択性：原因診断と改善計画

> この結果は公開前の凍結0.1.8-devによる歴史的な実験であり、0.1.22-devの再実行結果ではない。生のrun・build・全source snapshotはローカルのignored成果物として保持し、ここではprotocol・summary・hash manifest・監査と図を公開する。公開版の配送検証は[公開チェック](event_inference_publication_20261027.md)を参照。

2026-10-26 JST。native推論実装・既定設定を変更せず、前回の凍結済みデータ・binaryを診断した。432保存状態（144入力×DTL/DTLX＋72 true-G controls×2）と228 native反実仮想計算を監査した。反例は出力差から選んだ事後診断であり、新しいheld-out精度検証ではない。

転移F1低下の点推定は、少数familyのη・根・潜在Hの交絡で説明できる。低DCS選択性が弱い主因は、DTLの段階で最低DCS候補が消えていることと、選択性を識別できるfamilyが2件しかないこと。Dの改善には真の重複の追加回復も寄与する。

![診断の概要](figures/dtlx-transfer-diagnosis-20261026.png)

## 1. 転移の偽陽性は減るが、正解転移も失う

| 方法 | TP | FP | FN | T2 F1 | precision | recall |
|---|---:|---:|---:|---:|---:|---:|
| DTL | 19 | 84 | 59 | 0.210 | 0.184 | 0.244 |
| DTLX | 14 | 64 | 64 | 0.179 | 0.179 | 0.179 |

差は−0.0305、対応付きfamily bootstrap95% CIは[−0.1612,+0.0851]（72 family、10000再標本）。前回の点推定の大小は正しいが、全般的な劣化が確定したとはいえない。真のT2は20 family・39イベントで、500/2000塩基を含む表の78件は独立78イベントではない。

生成条件別では、X=0のDTL条件でTPが11→6、FPが22→26へ悪化。一方DTLX条件ではTP8→8、FP40→32、pure-X条件では偽Tが8→0、DLX条件では10→2。X導入の利益と、真のTをXで説明する副作用が同時にある。

DTLで正解だったT2が7件消え、別の2件が回復した。消失7件はすべて潜在Hのgene joinの消失で、同じjoinの方向・種位置だけの変更ではない。6件はη=1かつ誤根を選んだ2 familyに集中し、残り1件は根が正しいままXがjoinを変えた。6件の相関を根単独の因果効果とは扱わない。

| 消失が起きたfamily | 入力 | 消失TP | η | Gの無根樹形 | 根 |
|---|---|---:|---:|---|---|
| DTL-004-s8 | 500/2000 | 2×2 | 1 | 正しい | DTLXで誤根 |
| DTL-006-s8 | 2000 | 1 | 0.07455 | 正しい | 正しい |
| DTLX-011-s16 | 500/2000 | 1×2 | 1 | 正しい | DTLXで誤根 |

## 2. ηと根の交絡は尤度上でも実在する

![ηと根のプロファイル](figures/dtlx-transfer-diagnosis-20261026-profiles.png)

4 familyの全root位置で枝長・率・ηを固定してnative評価し、さらに現在根／真の根でη gridとauto、DTL/DTLXの2つの率初期値から再最適化した。全228計算successで独立insideの尤度と1e-7以内で一致した。根だけを変えたsequence scoreの差は最大7.3e-12で、選択を変えたのはreconciliationである。

- **DTL-004（真のX=0）**：誤根・η=1のlog reconciliationは−12.7316。真の根で再推定するとη=0、−13.8334となり正解T2が2件戻る。しかし元の誤った解の目的値のほうが1.1018高い。η=1を固定した場合の真根の条件付き重みは1.39%。
- **DTL-006（真のX=0、根は正しい）**：η=0の−24.8346よりη≈0.07455の−24.7171が0.1175高く、代表履歴では正解T2が消える。小さな尤度差が大きなイベント分類差を作る。
- **DTLX-011（真のXあり）**：誤根・η=1は−21.0910、真根を再推定してもη=1・−21.8083。真根のほうが0.7173低い。同じηへのpenaltyだけでは、この2根の順位を直接変えられない。真根を与えても元の消失Tを必ず回復するわけではない。
- **DTLX-006（利益側の対照）**：η=1で正解T2を1件回復。η=0へ固定すると失う。ηを一律に小さくするだけでは、正しいXの利益も壊す。

全144入力の停止理由は両モデルともno-improving-tested-moveで、時間・評価上限による打切りではない。以上の反例では高尤度な誤解釈が存在し、単純な探索延長は第一の対策ではない。全樹形・全連続パラメータの大域最適性までは検証していない。

X1の根付近のNNIはGの根を変えても無根樹形を変えない場合があり、今回も無根RFだけではこの失敗を検出できなかった。今後はGの根・潜在H・T/Xラベルを分けて評価する。

## 3. 代表履歴と周辺的なイベント支持は異なる

特定のT2 gene partitionは1履歴に高々1回現れるため、当該イベントだけをz倍したpartition functionはzについて線形になる。P(T2|G,φ)=Z(2)/Z(1)−1を独立insideで計算し、z=3の線形性と別実装の条件付きsample2000回×4 familyでも確認した。これは推定済み率・η・根を固定した支持で、パラメータ不確実性を積分したposteriorではない。

| 対象 | DTLの特定真T支持 | DTLXの支持 | 含意 |
|---|---:|---:|---|
| DTL-004・外側T | 0.381 | 0 | 現在の根・ηで当該Tは表現できない |
| DTL-004・内側T | 0.744 | 0.0258 | X/根の選択で支持が大きく減る |
| DTL-006・消失T | 0.947 | 0.487 | 代表履歴にないが、T/Xはほぼ拮抗 |
| DTLX-011・消失T | 0.9996 | 0 | 現在の根・ηの下で支持0。単純な表示変更だけでは戻らない |
| DTLX-006・回復T | 0 | 0.898 | η=1が有益な例もある |

従ってposterior表示は曖昧さを可視化するが、それだけでF1改善を保証しない。0支持の事例では、根／η／潜在Hを決める推定側の改善も必要になる。

## 4. 低DCSの選択性は、評価可能な候補が少ない

η>0生成条件36 family・72入力のbaseline DTLでは、DCS=0のDノードが0件。DLにあった37件はDTLで同じjoinがSになった20件、join自体が消えた16件、Tになった1件で、最低confidence候補はXを加える前に残っていない。直接Tに変わったものが大半、という説明はデータに合わない。

| η>0条件の情報量 | 独立family数 |
|---|---:|
| 全体 | 36 |
| baseline Dが存在 | 17 |
| 同一入力内でDCSが変動 | 9 |
| DCSが変動し、一部だけ削除された | 2 |

選択性はCov(removed,mean(DCS)−DCS)。Dが1個、全Dが同じDCS、全削除／全保持では0になる。情報を持つのは4入力・2 familyのみ。36 familyのbootstrapで両方を引かない確率は(34/36)^36≈12.8%で、95%区間の下端0は自然な結果である。低DCSが優先されないと断定する根拠にはならない。

全144入力のD node変化は、新規18件（真12/偽6）、削除10件（真2/偽8）。TP148→158、FP52→50、予測D総数200→208だった。D-F1改善は低DCS削除だけでなく、Xによる潜在Hの変更で真のDを回復することにも依存する。削除10件はすべてDCS=0.5で、DCSの低さだけでは真偽を区別できなかった。

## 改善計画と採用条件

| 優先 | 実装・実験 | 対応する原因 | 検証と採用条件 |
|---|---|---|---|
| P0 | 根の条件付き重み・entropy、T/X/Dの周辺支持を追加出力し、現行Viterbi履歴も保持 | 単一の根・代表履歴が曖昧さを隠す | 固定状態のinside/outsideまたはmarkerをnative化。小木全列挙・sample照合・restore/schema互換を確認。支持が低いイベントは確定ラベルと区別し、abstention時のcoverageも報告 |
| P1 | η=0成分を許す疎なη事前／penaltyをopt-inで評価 | X=0でも小さなgainで偽Xやη=1が選ばれる | 現行ML既定値は維持。既存x-penaltyは診断用PoCに利用できるが、独立calibration cohortでnull bootstrapと真X陽性の両方を用いて固定。η境界・根探索を含む手順全体を再現する |
| P1 | 根を和で扱う実験モデルと構造を保つposterior decoderを別々にablation | rooted GとXの交絡、MAP履歴とイベント損失の不一致 | 全根で同じD/T/L/ηを共有し、rootを先にsumしてからパラメータfit。根ごとに別fitしたscoreのlog-sum-expは使わない。正規化・η=0境界・root prior/originの二重計上を全列挙で確認。改善は未実証 |
| P1 | DCS評価をFP削除／TP喪失／TP追加／位置修正へ分解 | 既存指標が候補不足と新規D回復を捉えきれない | 元のDCS選択性も維持。真のDのrecallを守り、DCSだけを使った強制削除は採用しない |
| P2 | 根・η・T率のmultistart、より広いjoint探索 | 局所解の残余可能性 | 上記尤度が誤解釈を優先する反例とは分離。共通予算で利益を示した場合だけ採用。まず探索上限を増やす方針にはしない |

### 校正用データと独立確認

1. 既存4反例はdebug回帰に固定し、改善の証明には使わない。DTLX-006の正しい回復Tも必須guardにする。
2. 新しいsuiteを事前登録する。η=0の真T陽性、η>0の真T/X共存、Xだけ、真D＋非対称loss、根近傍X／内部Xを層化し、true root/latent H/転移位置を保存。パラメータ選択用と確認用のseed・familyを分離する。
3. DCS stress panelでは、真値に基づくcopy-overlap/loss層と、事前定義したbaseline候補充足条件を記録する。conditional stress panelと無選別IID cohortを別々に報告し、候補不足familyを黙って除かない。情報を持つfamilyを少なくとも20〜30件確保できる設計をpilotで評価し、確認段階のNはpilotのpaired varianceから固定する。現状の頻度2/36のままなら20 informative familyの単純期待値だけでも約360 familyが必要。
4. 主評価は位置・方向を含む厳密T2 F1のcandidate−現行DTLX差とfamily CI。Xのない条件の偽X、X陽性条件のX F1、D recall、event count MAE、根誤り、支持の校正・coverageをguardrailにする。緩いgene-only scoreへの変更で改善を作らない。
5. criterion、事前／penalty、posterior threshold、Nと多重比較の扱いをcalibration終了時に固定。確認cohortでpaired CIが改善を支持し、真Xの利益とD recallを損なわないことを示すまで既定値は変更しない。
6. 実装変更後は、実new binaryで常設5手法を更新し、新規suiteではGeneRax DL/DTL・aioi DL/DLX/DTL/DTLXと事前登録したcandidateを全入力で比較。同じ入力・worker・wall上限・巡回順、全status/母数、実CPU/評価数を記録し、推論と追加出力を時間内に含める。

### 実施済みと限界

今回行ったのは診断コードと計画の策定であり、native likelihood・optimizer・既定推論設定は変更していない。したがって改善後のF1や速度は未実測。4 familyのcounterfactualは事後選択例で、母集団の改善率とはしない。root条件付き支持は率推定の不確実性を積分せず、全モデルの根本的な識別可能性も解決したとはしない。

[保存状態の診断](validation/dtlx-transfer-diagnosis-20261026-diagnosis.json) · [DCS変化の全行](validation/dtlx-transfer-diagnosis-20261026-duplication-context.json) · [228 counterfactuals](validation/dtlx-transfer-diagnosis-20261026-ablations.json) · [event支持とsample検証](validation/dtlx-transfer-diagnosis-20261026-posterior-probe.json) · [最終evidence](validation/dtlx-transfer-diagnosis-20261026-evidence.json)

```sh
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dtlx_transfer_diagnosis.py collect --directory NEW_DIAGNOSTIC_DIRECTORY
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dtlx_transfer_diagnosis.py summarize --directory NEW_DIAGNOSTIC_DIRECTORY
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dtlx_transfer_diagnosis.py duplications --directory NEW_DIAGNOSTIC_DIRECTORY
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dtlx_transfer_diagnosis.py ablate --directory NEW_DIAGNOSTIC_DIRECTORY --aioi build-dlx-20261025/aioi
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dtlx_event_posterior_probe.py --directory NEW_DIAGNOSTIC_DIRECTORY --draws 2000
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dtlx_transfer_diagnosis_tests.py
PYTHONPATH=.bench-deps/dtlx-python:.bench-deps/python "$BENCH_PYTHON" benchmarks/generax/dtlx_transfer_diagnosis_readout.py --directory NEW_DIAGNOSTIC_DIRECTORY
```
