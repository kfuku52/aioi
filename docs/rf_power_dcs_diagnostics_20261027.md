# Low-DCS removal selectivityの定義と今回の低値

現在の主比較は[推定D nodeの平均DCS](rf_power_mean_dcs_20261027.md)に更新した。このページは旧相対指標の診断記録として保存する。

この指標は今回のベンチ用の補助指標で、**aioi DTLが推定したD nodeを基準に、低DCSのnodeほど選択的に消えたか**を測る。DTL自身は自己比較なので、必ず0になる。DTLを他手法と同じ「高いほど良い」軸に並べるだけでは意味が伝わらないため、point plotではreferenceと明示した。

## 定義

各家族の基準D nodeについて、左右のgene child cladeに観測された種集合をA、Bとする。

$$c_i=\mathrm{DCS}_i=\frac{|A_i\cap B_i|}{|A_i\cup B_i|},\qquad
r_i=\begin{cases}1 & \text{比較手法のDに同じgene child partitionがない}\\0 & \text{ある}\end{cases}$$

その家族のスコアは

$$S_f=\operatorname{Cov}(r_i,-c_i)
=\frac1{n_f}\sum_i(r_i-\bar r)(\bar c-c_i).$$

図の点はこの値の120家族平均。表示は1000倍なので、DTLXの点4.516は生の共分散0.004516に対応する。DCSは種集合の重なりであり、duplicationが正しい事後確率ではない。

正なら低DCSのDほど消え、負なら高DCSのDほど消える。基準Dがない、DCSが一定、全保持、全削除の場合は0。species枝だけの移動は消失に数えず、gene partitionの変化を伴う樹形・根・潜在Hの変更は消失に含みうる。新たに追加されたDはこのスコアには入らない。

削除割合をpとし、削除群・保持群が両方あるときは、次のようにも書ける。

$$S_f=p_f(1-p_f)
\left(\overline{\mathrm{DCS}}_{\rm kept}-\overline{\mathrm{DCS}}_{\rm removed}\right).$$

したがって、削除されたnodeのDCSの差だけでなく、削除割合とDCS分散にも左右される。全削除でも0になるため、削除総数や正確度そのものを表す指標ではない。

## 観測結果の分解

| 条件 | 基準D node | Dなし家族 | Dあり・DCS一定 | DCSが変動する家族 |
|---|---:|---:|---:|---:|
| 50 sites | 254 | 49 | 31 | 40 |
| 100 sites | 253 | 50 | 30 | 40 |

両条件とも80/120家族は、モデルが何をしてもこの指標が0になる。残り40家族のうち、DTLXで選択的な削除が起こる家族は少ない。

| 条件 | 手法 | 120家族平均 | スコア非0の家族 | 非0家族だけの平均 | 消えた基準D node |
|---|---|---:|---:|---:|---:|
| 50 sites | aioi DTLX | 0.004516 | 6 | 0.090324 | 11 |
| 50 sites | aioi DLX | 0.019826 | 25 | 0.095165 | 55 |
| 100 sites | aioi DTLX | 0.010824 | 12 | 0.108235 | 15 |
| 100 sites | aioi DLX | 0.025400 | 25 | 0.121919 | 51 |

DTLXの平均値の低さは、**削除したときの選択性よりも、選択的な削除が起きる頻度の低さ**で主に説明される。平均＝非0頻度×非0群平均を対称に分解すると、DLX−DTLX差のうち頻度項は50 sitesで95.9%、100 sitesで85.5%。これは算術的な内訳であり、因果効果ではない。非0群は結果で定まるため、その条件付き平均を別の無作為比較として扱わない。

## なぜ変化する家族が少ないのか

観測上、DTLの段階ですでに低DCSのDが少ない。50 sitesでDCS<0.5のD nodeはaioi DLの81個に対しDTLは25個、DCS=0は30個に対し0個だった。100 sitesでもDCS<0.5は136対29、DCS=0は68対2。0.5は説明用の区切りであり、スコア計算には閾値を使わない。

DTLXではXが使われる家族もDLXより少ない。50 sitesでeta=0はDTLX 89/120、DLX 72/120、明示的Xを出す家族は29対47。100 sitesではeta=0が75対56、明示的Xを出す家族は42対63。Tが存在するモデルではTとXが不一致の説明を分け合う、という解釈と整合的だが、この集計だけで競合の因果を確定はできない。

実際、50 sitesでDを消したDTLXの6家族のうち2家族はeta=0で、Xも0だった。この2家族のスコア寄与は全体の35.7%。100 sitesでは12家族中1家族、寄与6.7%。樹形・根・パラメータ・代表reconciliationの探索差も含むので、スコア上昇をすべてD→Xへの置換と読めない。

実装のML目的関数は配列尤度＋summed reconciliation尤度（今回の罰則は0）で、DCSは目的関数に含まれない。[目的関数](../src/search/nni.cpp)、[今回の集計定義](../benchmarks/generax/rf_power_analyze.py)。T/X競合を切り分けるには、同じ樹・根・パラメータを使う対照でTを固定したeta尤度面を調べる必要がある。

## 高い値が正確なD削除を意味するわけではない

| 条件 | 手法 | 消えた基準FP | 消えた基準TP | 基準FP除去率 | 基準TP保持率 | 全D recall |
|---|---|---:|---:|---:|---:|---:|
| 50 sites | aioi DTLX | 10 | 1 | 12.5% | 99.4% | 64.7% |
| 50 sites | aioi DLX | 32 | 23 | 40.0% | 86.8% | 59.9% |
| 100 sites | aioi DTLX | 14 | 1 | 20.3% | 99.5% | 71.4% |
| 100 sites | aioi DLX | 25 | 26 | 36.2% | 85.9% | 62.5% |

基準TP/FPは、基準DTLのDについてgene partitionとspecies枝を真値に照合した分類。保持率は基準Dのpartitionが残った割合で、全D recallとは分母も意味も異なる。新規Dやspecies枝の移動は全D recall側には反映される。

DTLXは除去する数が少ない一方、基準の真Dを消すことも少ない。低DCSでも真Dは存在し、50 sitesの基準DでDCS<0.5の25個中11個は真Dだった。また、追加されたDをこの指標は罰しない。50 sitesのD総数はDTL 254、DTLX 257、DLX 290なので、高いselectivityをD総数の減少と同一視できない。

評価では、この補助指標と並べて**偽D除去率・真D保持率・新規偽D・全体precision/recall**を読むのが適切。今回の主な結論は「DTLは定義上0、DTLXは選択的な削除を起こす家族が少なく、削除に慎重」である。

## 再現用データ

[集計と検証](validation/rf-power-20261027-v1/dcs-diagnostics/summary.json)、[全1440行（120家族×2条件×6手法）の分解](validation/rf-power-20261027-v1/dcs-diagnostics/family-decomposition.csv)、[実行スクリプト](../benchmarks/generax/rf_power_dcs_diagnostics.py)。基礎は既存反復0の全6手法共通成功120家族、2つのpaired条件。これは事後の診断で、モデルの再推定や条件の選別は行っていない。全1440スコアの再現、共分散の分解恒等式、分母・D nodeの増減を照合した。
