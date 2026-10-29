# 酵母実データ：T/Xの低下をH・G・学習／予測で切り分ける

2026-10-27コホート、2026-10-28検証完了。

**「T/Xを加えると性能が落ちる」という一括した解釈は修正が必要だった。** GをDL decoderで読む評価と、報告コピー履歴のortholog関係では順位が異なる。一方、学習データへの適合と保留サイト予測のずれ、およびDTLの探索の取りこぼしは別に確認できた。

既存200家族の7手法比較を再解析した事後診断である。新しい推定・モデル選択・独立コホート検証は行っていない。全手法・全家族を保持し、良い結果が出る条件だけを選ばない。[元の結果](real_yeast_benchmark_20261027.md)。

Hはaioi XモデルのViterbi代表履歴のコピー樹であり、周辺事後分布でも真のコピー履歴でもない。Gは配列に対応する最終遺伝子樹。非XのreconciliationモデルではH=Gとする。IQ-TREEにHやイベントモデル、報告reconciliation rootを仮定しない。

## H/Gとdecoderによる参照F1の違い

| 手法 | G・共通root % | H・共通root % | G・報告root % | H・報告root % | 報告Sイベント % |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 70.47 | 70.47 | 70.47 | 70.47 | 70.47 |
| GeneRax_DTL | 60.27 | 60.27 | 54.01 | 54.01 | 74.00 |
| aioi_DL | 71.90 | 71.90 | 71.90 | 71.90 | 71.90 |
| aioi_DLX | 67.58 | 74.28 | 66.23 | 74.00 | 74.00 |
| aioi_DTL | 60.90 | 60.90 | 55.73 | 55.73 | 74.52 |
| aioi_DTLX | 60.50 | 63.00 | 56.50 | 59.83 | 76.23 |

全200家族の等重み平均。共通rootは参照を見ないminimum D+L rooting、DL decoderは全手法共通。報告rootでも同じDL decoderを使った。Sイベント欄だけは、各手法の報告reconciliationの二子speciationからorthologを定義し、Tをspeciationに読み替えていない。欄どうしの差はroot・評価対象・decoderの感度であり、勝者を選ぶための別設定ではない。

![H/G and decoder point plots](figures/real-yeast-diagnosis-20261027-v1-point-histories.png)

| 対比 | GのF1差 pt | HのF1差 pt | 報告イベントF1差 pt | 拡張モデル内のH−G pt | 同じH/rootでのdecoder差 pt |
|---|---:|---:|---:|---:|---:|
| GeneRax_DTL − GeneRax_DL | -10.206 | -10.206 | 3.525 | 0.000 | 19.984 |
| aioi_DTL − aioi_DL | -11.002 | -11.002 | 2.612 | 0.000 | 18.785 |
| aioi_DLX − aioi_DL | -4.321 | 2.378 | 2.095 | 6.699 | 0.000 |
| aioi_DTLX − aioi_DTL | -0.401 | 2.092 | 1.713 | 2.493 | 16.398 |

H−Gは同じ推定結果内での記述的差。Hに替えたことで参照F1が回復しても、正しいXを検出したことの証明にはならない。

## 報告履歴のortholog precision・recall・参照FP/FN

| 手法 | precision %（有効n） | recall % | F1 % | 参照FP pair数 | 参照FN pair数 |
|---|---:|---:|---:|---:|---:|
| GeneRax_DL | 70.31 (200) | 77.23 | 70.47 | 3538 | 2412 |
| GeneRax_DTL | 67.21 (200) | 86.53 | 74.00 | 4992 | 1477 |
| aioi_DL | 70.73 (200) | 79.45 | 71.90 | 3554 | 2198 |
| aioi_DLX | 70.26 (200) | 83.45 | 74.00 | 3741 | 1827 |
| aioi_DTL | 66.75 (200) | 88.27 | 74.52 | 5135 | 1347 |
| aioi_DTLX | 67.16 (200) | 91.88 | 76.23 | 5193 | 931 |

P/R/F1は家族を等重みにしたmacro平均、FP/FNは200家族でのgene-pair総数。FPは参照で非orthologとされたpairをorthologと予測した数、FNは参照orthologの取りこぼしであり、イベントの真の偽陽性数ではない。全pair countをCSVに保存した。

履歴に沿って採点すると、T追加の傾向は「取りこぼし増加」から「recall上昇とprecision低下」に変わる。aioi DL→DTLはrecall79.45→88.27%、precision70.73→66.75%。DTLXはrecall91.88%、precision67.16%。F1が高いことだけで全面的な性能向上とは呼ばず、この交換関係とGの予測性能を残す。

## 学習と保留サイト予測

同じ198家族で、5 foldの学習尤度を学習サイト数、保留尤度を保留サイト数で集計した。foldを独立反復には数えない。共通train/testは従来と同じIQ-TREE WAG採点で、trainでのみ枝長を最適化しtestでは固定した。native scoreは各手法自身の配列・summed reconciliation・jointで、異なるengine間の値を直接比較していない。

![Fit components and prediction](figures/real-yeast-diagnosis-20261027-v1-point-fit.png)

| 対比 | native joint差/site | native配列差/site | native recon差/site | 共通train差/site | test差/site |
|---|---:|---:|---:|---:|---:|
| GeneRax_DTL − GeneRax_DL | 0.015356 | 0.014209 | 0.001146 | 0.014249 | -0.002463 |
| aioi_DTL − aioi_DL | 0.013723 | 0.015205 | -0.001482 | 0.015205 | -0.002861 |
| aioi_DLX − aioi_DL | 0.010197 | 0.008206 | 0.001990 | 0.008206 | -0.004630 |
| aioi_DTLX − aioi_DTL | 0.004305 | 0.002817 | 0.001488 | 0.002817 | -0.002173 |

| 対比 | joint↑ | joint↓ | joint↑かつtest↓ | 共通train↑かつtest↓ | recon↑かつnative配列↓ | n |
|---|---:|---:|---:|---:|---:|---:|
| GeneRax_DTL − GeneRax_DL | 163 | 24 | 78 | 89 | 11 | 198 |
| aioi_DTL − aioi_DL | 165 | 19 | 88 | 100 | 9 | 198 |
| aioi_DLX − aioi_DL | 181 | 0 | 100 | 86 | 30 | 198 |
| aioi_DTLX − aioi_DTL | 161 | 0 | 86 | 74 | 27 | 198 |

↑/↓は1e-8と表示桁の丸め幅の両方を超える差で定義し、同値・丸め幅内の例も分母に含めた。GeneRax statsと共通IQ-TREE reportの表示桁から、差の最悪丸め幅を家族別CSVへ保存した。jointの増加とtest低下の共存は、目的関数と予測のずれを示すが、過適合・モデル不適合・局所探索のいずれかを単独に証明しない。拡張モデルでjointが下がる場合は、境界を含むモデルの探索や目的関数の比較条件を追加確認する必要がある。

## etaとの関係

| モデル | full eta群 | n | G-F1の対非Xモデル差 pt | G-F1低下/同値/上昇 | H−G pt |
|---|---|---:|---:|---|---:|
| aioi_DLX | eta_zero | 78 | 1.257 | 0/71/7 | 0.000 |
| aioi_DLX | eta_positive | 122 | -7.888 | 80/30/12 | 10.983 |
| aioi_DTLX | eta_zero | 99 | 0.039 | 0/98/1 | 0.000 |
| aioi_DTLX | eta_positive | 101 | -0.832 | 36/49/16 | 4.937 |

上の群分けはfull-data fitとfull-tree F1だけに使った。以下のCVは各foldのtrainで推定したetaで分け、full-data etaを使っていない。家族内で該当foldの差を平均してから家族を等重みにした。各群に同じ家族が現れうるため独立した2群比較ではなく、eta群は手法が選んだ事後的な群で、因果効果でもない。

| モデル | CV train eta群 | fold数 | 家族数 | 共通train差/site | test差/site |
|---|---|---:|---:|---:|---:|
| aioi_DLX | eta_zero | 369 | 138 | -0.001430 | 0.000386 |
| aioi_DLX | eta_positive | 621 | 175 | 0.013768 | -0.012438 |
| aioi_DTLX | eta_zero | 528 | 172 | -0.000282 | -0.000875 |
| aioi_DTLX | eta_positive | 462 | 158 | 0.006524 | -0.009810 |

## Xモデルの境界と探索停止の確認

| モデル / 非X境界 | profile | fit数 | 境界jointが独立非Xより低い/同じ/高い | 最終jointが自身の境界より低いfit数 |
|---|---|---:|---|---:|
| aioi_DLX / aioi_DL | full | 200 | 0/200/0 | 0 |
| aioi_DLX / aioi_DL | CV5 fits/family | 1000 | 0/1000/0 | 0 |
| aioi_DTLX / aioi_DTL | full | 200 | 0/200/0 | 0 |
| aioi_DTLX / aioi_DTL | CV5 fits/family | 1000 | 0/1000/0 | 0 |

境界はXモデル内で達成したeta=0の状態であり、一般にfull-budgetの独立非X探索との同一性や大域最適を保証する契約ではない。ただし今回の実測では、DLXのDL境界、DTLXのDTL境界はfull200・CV1000 fitすべてで独立非X fitと一致した。上表のCV1000 fitを1000独立家族として数えない。native停止理由: {'no-improving-tested-move': 4800}。

## Boxplot版

![History boxplots](figures/real-yeast-diagnosis-20261027-v1-box-histories.png)

個別点・外れ値マーカーは表示しない。範囲は1.5IQRのひげを基準に決め、外れ値も統計には保持する。主図の区間は層化したpaired family bootstrap10000回の記述的95%区間。事後の多数の比較を正式な有意差検定と呼ばない。

## 検証と保存

既存のcold TARを読取り専用でstreamし、memberをファイルへ展開せず、元のreceipt/key/output SHA256と照合した。必要な原文をzlib圧縮して単一SQLiteへ保存した。DBの作成・journalはnode-local TMPDIRに置き、integrity checkとcopy hash照合後に共有領域へ1ファイルで保存した。sealed protocol・元の検査コード・原本・archive/readiness記録は変更していない。

採点の厳密枝長一致エラー9 foldは保持し、主予測解析は共通198家族。既存の丸め監査に基づく200家族感度分析も保存した。全推定は以前の15400/15400成功を再利用しており、新規runtimeの比較とはしない。

[解析計画](../benchmarks/generax/real_yeast_diagnosis_20261027.json)、[集計](validation/real-yeast-diagnosis-20261027-v1/summary.json)、[家族ごとの差](validation/real-yeast-diagnosis-20261027-v1/paired-family-values.csv)、[H/Gとdecoder別の全pair集計](validation/real-yeast-diagnosis-20261027-v1/tree-metrics.csv)、[収集検証](validation/real-yeast-diagnosis-20261027-v1/collection-validation.json)、[描画検証](validation/real-yeast-diagnosis-20261027-v1/figure-validation.json)。

## DTLのDL境界：固定状態での追加検証

保存済みfull200＋CV1000 fitを走査すると、DTLのjointが同じ入力のDLを下回るfitが174件（88家族、full30・CV144）あった。該当全174件と、コピー数層ごとにSHA順で選んだ対照20件を、パラメータ・G・枝長を固定して再採点した。選択にはF1・synteny・testスコアを使っていない。

同じDL状態をDLとT=0のDTLで採点すると、194件すべてでjoint差は厳密に0だった。元のDL scoreの再現誤差は最大3.64e-12。174件すべてで、そのDTL内の実行可能候補が元のDTL解より高いjointを返した。これは探索の取りこぼしを示す。388 evaluateコマンドは全て正常終了し、最適化はしていない。

この検査は「DL解の保持で学習objectiveの最低保証を改善できる」証拠であり、RF・保留予測・イベント正確度の改善を実測したものではない。DLX/DTLXは今回すでに非X境界を保持できているため、同じ境界保護を重ねて追加する提案はしない。

[固定状態probe計画](validation/real-yeast-diagnosis-20261027-v1/boundary-probe-registration.json)、[全194ケースと検証値](validation/real-yeast-diagnosis-20261027-v1/boundary-probe-validation.json)。

## 結論と改善案

GをDLで読むと、TやXによる不一致もD/Lとして解釈され、報告されたSに基づくortholog関係が採点側で失われうる。DLXではHへの切替えで平均F1が6.70ポイント回復した。Tモデルでは同じH・同じrootに対し、DL decoderと報告Sイベントのdecoderを替える効果が大きい。このため、従来のG/DL F1の低下だけからT/Xの履歴推定が悪化したとは結論できない。GeneRaxでも同じ傾向がある。

一方、拡張モデルの学習joint上昇は主に配列適合の増加を伴い、共通trainスコアは全4対比で上がった。test平均は下がり、特にDLXでは元の事前指定6対比の補正区間でも低下が残る。DTL対DLとDTLX対DTLの今回の共通198家族のtest区間は0をまたぐ。CV自身のeta>0群ではtrain上昇とtest低下が強いが、群は事後的に選ばれており、因果効果や最適な罰則値を識別する結果ではない。

| 優先 | 改善案 | 根拠・受入条件 |
|---|---|---|
| 1 | コピー履歴のortholog評価と、Gの配列予測を分けて報告する | 今回の解析に実装済み。報告Sイベントの参照P/R/F1、H/G共通decoder、保留サイト予測を併記。従来の登録済み主評価は履歴として保持し、事後指標を登録済み主評価へすり替えない |
| 2 | DTLでも達成済みDL状態をT=0のincumbentとして保持する | 未実装。174 fitの固定状態検査で改善余地を確認。モデル名はDTLのまま、尤度は変更せず、全探索費用を同じ予算へ計上。最低保証は達成済みDLのjoint以上であり、大域最適や精度向上の保証ではない |
| 3 | T・etaを家族間で共有または弱く正則化し、汎化を検証する | 未実装。ハイパーパラメータは別の開発家族だけで学習し、明示したcriterionで扱う。既定MLに無言でpriorを足さない。G予測と履歴orthologyの両方を評価し、実T/Xのrecallを落とすだけの改善を避ける |
| 4 | ortholog関係の支持を周辺化・校正する | 未実装。単一の代表履歴のS判定だけでなく関係の不確実性を扱い、独立家族でprecision–recallと校正を確認する。高recallに伴う参照FP増加を抑えられるか検証する |
| 5 | 共通ASRV条件を別に検証する | 未実施。全手法で実装済みの共通条件（例LG+G4+I）を事前固定し、WAG一様速度の不適合を切り分ける。XをILSと呼ばない |

次の実装比較は今回の200家族を調整用データとして扱い、別の100以上の独立家族を最終評価に用いる。GeneRax DL/DTL、aioi DL/DLX/DTL/DTLXと配列ML対照を同じ入力・CPU・上限で比較し、DTLXの公開比較は事前固定の1設定にする。真値付きシミュレーションでT/X/D recall・偽陽性を、実データで履歴参照一致と予測を評価する。今回のT=0 probeだけを実装後の性能改善とは呼ばない。

実データの真のT/X履歴は不明であり、POInT参照のWGD・種樹依存やgene conversionの影響も残る。SイベントF1が高いことを、真の転移やILSを正しく検出した証拠にはしない。家族bootstrapは共有WGD・種樹・参照モデルの不確かさをすべて表すものではない。

## Shirokaneでのファイル数

初回集約は66800 memberを1つの229228544-byte SQLiteへ保存した。各memberの原文はzlib圧縮し、元のkey・inventory hashとwhole-TAR hashを照合した。live DBとjournalはnode-local xfsのTMPDIRに置き、memberの個別展開は0件だった。

追加の固定状態probeもprefixなしevaluateの標準出力をSQLiteへ直接保存し、388コマンドの評価出力ファイルは0件。入力はnode-localの同じ5パスを再利用した。共有領域にはDB2本と少数のscript・登録記録・ジョブログだけを置いた。測定時の共有regular file数は13件で、旧raw bodyを元パスへ復元していない。

今後の新規inferenceも、node-local入力、stdoutまたは即時DB/圧縮保存、最後の単一writer集約を基本とする。aioi inferのstdout化は必要科学出力の同一性をpilotで確認してから採用し、GeneRaxの必須ファイルも共有領域へ展開しない。新しいfilesystem条件のruntimeは過去HOME出力の時間と混ぜず、新条件同士で測り直す。

## 独立再計算

6200組のpair-count恒等式、元の1400家族×手法の共通G評価、149 bootstrap区間、36 box群、1400 fold集約を再確認した。さらに、別のpairwise-MRCA実装で1200報告履歴のSイベント由来ortholog分類を全件再構成し、一致した。66800圧縮BLOBの内容hashと、194固定状態・388コマンドの境界一致も独立に照合した。3図を目視確認済み。

[独立検証](validation/real-yeast-diagnosis-20261027-v1/independent-verification.json)、[共有領域の実ファイル一覧](validation/real-yeast-diagnosis-20261027-v1/shared-storage-validation.json)。native C++・既定のML・バイナリは変更しておらず、既存のnative71/71・reference91/91の証跡を継承する。今回の実行は解析と固定状態probeで、nativeの新しいbuild/testではない。
