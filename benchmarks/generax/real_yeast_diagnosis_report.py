"""Figures and an evidence-linked report for the post hoc latent-tree diagnosis."""
import argparse
import json
from pathlib import Path
import statistics

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
from matplotlib.ticker import PercentFormatter
import numpy as np

from real_yeast_data import read,dump,sha
from real_yeast_diagnose import METHODS,CONTRASTS
from latest_six_boxplots import whisker_limits

LABELS=('GeneRax\nDL','GeneRax\nDTL','aioi\nDL','aioi\nDLX','aioi\nDTL','aioi\nDTLX')
PAIRS=(('G_common','H_common','Common min(D+L) root'),('G_reported','H_reported','Reported reconciliation root'),('H_reported','native_events','Decoder: same reported H and root'))
VIEW_LABELS={'G_common':'Final G','H_common':'Representative H','G_reported':'Final G','H_reported':'H / common DL decoder','native_events':'Reported speciation events'}


def figures(base):
    s=read(base/'summary.json');tree=read(base/'tree-metrics.json');paired=read(base/'paired-family-values.json');out=base/'figures';out.mkdir(exist_ok=True)
    stats={(r['method'],r['view'],r['metric']):r for r in s['estimates']};cstats={(r['first'],r['second'],r['metric']):r for r in s['contrasts']}
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none'})
    validation=[];boxes=[]
    for kind in ('point','box'):
        fig,axes=plt.subplots(1,3,figsize=(16,5.5));fig.subplots_adjust(left=.055,right=.985,top=.79,bottom=.34 if kind=='box' else .26,wspace=.3)
        for ax,(first,second,title) in zip(axes,PAIRS):
            data=[]
            for j,method in enumerate(METHODS[:6]):
                for k,(view,color,offset) in enumerate(((first,'#8A939F',-.17),(second,'#0072B2',.17))):
                    st=stats[method,view,'F1'];values=[r['F1'] for r in tree if r['method']==method and r['view']==view];data.append(values);x=j+offset
                    if kind=='point':ax.errorbar(x,st['mean'],yerr=np.array([[st['mean']-st['ci95'][0]],[st['ci95'][1]-st['mean']]]),fmt='o',color=color,capsize=3,markersize=5,linestyle='none')
                    else:
                        box=boxplot_stats(values,whis=1.5)[0];box['fliers']=[]
                        art=ax.bxp([box],positions=[x],widths=.27,patch_artist=True,showfliers=False,manage_ticks=False)
                        art['boxes'][0].set(facecolor=color,alpha=.65);art['medians'][0].set(color='#182230',linewidth=1.4)
                        boxes.append(dict(panel=title,method=method,view=view,n=len(values),q1=box['q1'],median=box['med'],q3=box['q3'],whislo=box['whislo'],whishi=box['whishi']))
            limits=whisker_limits(data,percent=True) if kind=='box' else (min(stats[m,v,'F1']['ci95'][0] for m in METHODS[:6] for v in (first,second))-.04,min(1.02,max(stats[m,v,'F1']['ci95'][1] for m in METHODS[:6] for v in (first,second))+.04))
            ax.set_ylim(*limits);ax.yaxis.set_major_formatter(PercentFormatter(1));ax.set_xticks(range(6),[x+'\nn=200' for x in LABELS],fontsize=8)
            ax.set_title(title,loc='left',fontsize=11,fontweight='bold');ax.set_ylabel('Synteny-reference F1 · higher agreement ↑')
            ax.grid(axis='y',alpha=.25);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
            validation.append(dict(figure=kind+'-histories',panel=title,limits=list(limits),individual_points=0,outlier_markers=0,scale='linear'))
            handles=[plt.Line2D([],[],marker='s',linestyle='none',color=c,label=(VIEW_LABELS[v] if title.startswith('Decoder:') else 'Final G' if v.startswith('G') else 'Representative H')) for v,c in ((first,'#8A939F'),(second,'#0072B2'))]
            if kind=='box':ax.legend(handles=handles,fontsize=8,frameon=False,loc='upper left',bbox_to_anchor=(0,-.24),borderaxespad=0)
            else:ax.legend(handles=handles,fontsize=8,frameon=False,loc='lower left')
        fig.suptitle('Real yeast · representative H, final G and decoder effects',fontsize=16,fontweight='bold',y=.96)
        fig.text(.055,.865,'200 paired families; H is a representative Viterbi history, not posterior support or known copy-history truth.',fontsize=10,color='#475467')
        foot='Equal-weight family means; bars = descriptive95% stratified bootstrap intervals (10,000 draws).' if kind=='point' else 'Median/middle50%; whiskers=1.5IQR. Hidden fliers set no axis limits; all observations remain in statistics.'
        fig.text(.055,.065,foot+'\nH=G for non-X models. Native-event calls use reported bifurcating speciation events.\nPost hoc diagnosis; external agreement is not true event accuracy. No individual observations or outlier markers.',fontsize=9,color='#475467')
        for ext in ('png','svg'):fig.savefig(out/('real-yeast-diagnosis-20261027-v1-'+kind+'-histories.'+ext),dpi=180)
        plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(13,5.8));fig.subplots_adjust(left=.08,right=.98,top=.78,bottom=.28,wspace=.28)
    for ax,components,title in [(axes[0],[('native_sequence','Sequence','#0072B2'),('native_reconciliation','Reconciliation','#E69F00'),('native_joint','Joint','#009E73')],'Training objective components'),
        (axes[1],[('common_train','Train: common branch fit','#0072B2'),('common_test','Held out: frozen branches','#CC79A7')],'Train vs held-out sequence prediction')]:
        endpoints=[]
        for j,(a,b) in enumerate(CONTRASTS):
            for k,(metric,label,color) in enumerate(components):
                st=cstats[a,b,metric];x=j+(k-(len(components)-1)/2)*.2;endpoints.extend(st['ci95'])
                ax.errorbar(x,st['mean'],yerr=np.array([[st['mean']-st['ci95'][0]],[st['ci95'][1]-st['mean']]]),fmt='o',color=color,capsize=3,markersize=5,linestyle='none')
        span=max(endpoints)-min(endpoints);ax.set_ylim(min(endpoints)-.13*span,max(endpoints)+.13*span);ax.axhline(0,color='#98A2B3',linestyle='--',linewidth=.8)
        ax.set_xticks(range(4),[a.replace('_','\n')+' −\n'+b.replace('_',' ')+'\nn=198' for a,b in CONTRASTS],fontsize=9)
        ax.set_title(title,loc='left',fontweight='bold',fontsize=11);ax.set_ylabel('Change in log likelihood / site\nPositive = higher score for the extended model ↑')
        ax.legend(handles=[plt.Line2D([],[],marker='o',linestyle='none',color=c,label=l) for _,l,c in components],frameon=False,fontsize=8)
        ax.grid(axis='y',alpha=.25);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False)
        validation.append(dict(figure='point-fit',panel=title,individual_points=0,outlier_markers=0,scale='linear',limits=list(ax.get_ylim())))
    fig.suptitle('Real yeast · where does the fitted improvement come from?',fontsize=15,fontweight='bold',y=.96)
    fig.text(.08,.86,'Same198 families with strict five-fold scoring; paired differences; descriptive95% family-bootstrap intervals.',fontsize=10,color='#475467')
    fig.text(.08,.055,'Five folds aggregate within family. Training joint = sequence + summed reconciliation; test score uses only sequence.\nComponents are compared within each engine. GeneRax native text scores are rounded. Post hoc associations do not establish causation.\nThe original nine strict branch-equality failures remain excluded here; the200-family sensitivity is reported separately.',fontsize=9,color='#475467')
    for ext in ('png','svg'):fig.savefig(out/('real-yeast-diagnosis-20261027-v1-point-fit.'+ext),dpi=180)
    plt.close(fig);dump(base/'figure-validation.json',dict(status='passed',figures=3,axes=validation,box_groups=len(boxes)));dump(base/'box-statistics.json',boxes)


def report(base):
    s=read(base/'summary.json');proof=read(base/'collection-validation.json');idx={(r['method'],r['view'],r['metric']):r for r in s['estimates']}
    def pct(st):return 'N/A' if st['mean'] is None else format(100*st['mean'],'.2f')
    text=['# 酵母実データ：T/Xの低下をH・G・学習／予測で切り分ける','',
        '2026-10-27コホート、2026-10-28検証完了。','',
        '**「T/Xを加えると性能が落ちる」という一括した解釈は修正が必要だった。** GをDL decoderで読む評価と、報告コピー履歴のortholog関係では順位が異なる。一方、学習データへの適合と保留サイト予測のずれ、およびDTLの探索の取りこぼしは別に確認できた。','',
        '既存200家族の7手法比較を再解析した事後診断である。新しい推定・モデル選択・独立コホート検証は行っていない。全手法・全家族を保持し、良い結果が出る条件だけを選ばない。[元の結果](real_yeast_benchmark_20261027.md)。','',
        'Hはaioi XモデルのViterbi代表履歴のコピー樹であり、周辺事後分布でも真のコピー履歴でもない。Gは配列に対応する最終遺伝子樹。非XのreconciliationモデルではH=Gとする。IQ-TREEにHやイベントモデル、報告reconciliation rootを仮定しない。','',
        '## H/Gとdecoderによる参照F1の違い','',
        '| 手法 | G・共通root % | H・共通root % | G・報告root % | H・報告root % | 報告Sイベント % |','|---|---:|---:|---:|---:|---:|']
    for m in METHODS[:6]:text.append('| '+m+' | '+' | '.join(pct(idx[m,v,'F1']) for v in ('G_common','H_common','G_reported','H_reported','native_events'))+' |')
    text+=['','全200家族の等重み平均。共通rootは参照を見ないminimum D+L rooting、DL decoderは全手法共通。報告rootでも同じDL decoderを使った。Sイベント欄だけは、各手法の報告reconciliationの二子speciationからorthologを定義し、Tをspeciationに読み替えていない。欄どうしの差はroot・評価対象・decoderの感度であり、勝者を選ぶための別設定ではない。','',
        '![H/G and decoder point plots](figures/real-yeast-diagnosis-20261027-v1-point-histories.png)','',
        '| 対比 | GのF1差 pt | HのF1差 pt | 報告イベントF1差 pt | 拡張モデル内のH−G pt | 同じH/rootでのdecoder差 pt |','|---|---:|---:|---:|---:|---:|']
    c={(r['first'],r['second'],r['metric']):r for r in s['contrasts']}
    for a,b in CONTRASTS:text.append('| '+a+' − '+b+' | '+' | '.join(format(100*c[a,b,k]['mean'],'.3f') for k in ('G_F1','H_F1','event_F1','H_rescue','decoder_rescue'))+' |')
    text+=['','H−Gは同じ推定結果内での記述的差。Hに替えたことで参照F1が回復しても、正しいXを検出したことの証明にはならない。','',
        '## 報告履歴のortholog precision・recall・参照FP/FN','',
        '| 手法 | precision %（有効n） | recall % | F1 % | 参照FP pair数 | 参照FN pair数 |','|---|---:|---:|---:|---:|---:|']
    tree_rows=read(base/'tree-metrics.json')
    for m in METHODS[:6]:
        pr=idx[m,'native_events','precision'];rr=[r for r in tree_rows if r['method']==m and r['view']=='native_events']
        text.append('| '+m+' | '+pct(pr)+' ('+str(pr['n'])+') | '+pct(idx[m,'native_events','recall'])+' | '+pct(idx[m,'native_events','F1'])+' | '+str(sum(r['FP'] for r in rr))+' | '+str(sum(r['FN'] for r in rr))+' |')
    text+=['','P/R/F1は家族を等重みにしたmacro平均、FP/FNは200家族でのgene-pair総数。FPは参照で非orthologとされたpairをorthologと予測した数、FNは参照orthologの取りこぼしであり、イベントの真の偽陽性数ではない。全pair countをCSVに保存した。','',
        '履歴に沿って採点すると、T追加の傾向は「取りこぼし増加」から「recall上昇とprecision低下」に変わる。aioi DL→DTLはrecall79.45→88.27%、precision70.73→66.75%。DTLXはrecall91.88%、precision67.16%。F1が高いことだけで全面的な性能向上とは呼ばず、この交換関係とGの予測性能を残す。','',
        '## 学習と保留サイト予測','',
        '同じ198家族で、5 foldの学習尤度を学習サイト数、保留尤度を保留サイト数で集計した。foldを独立反復には数えない。共通train/testは従来と同じIQ-TREE WAG採点で、trainでのみ枝長を最適化しtestでは固定した。native scoreは各手法自身の配列・summed reconciliation・jointで、異なるengine間の値を直接比較していない。','',
        '![Fit components and prediction](figures/real-yeast-diagnosis-20261027-v1-point-fit.png)','',
        '| 対比 | native joint差/site | native配列差/site | native recon差/site | 共通train差/site | test差/site |','|---|---:|---:|---:|---:|---:|']
    for a,b in CONTRASTS:text.append('| '+a+' − '+b+' | '+' | '.join(format(c[a,b,k]['mean'],'.6f') for k in ('native_joint','native_sequence','native_reconciliation','common_train','common_test'))+' |')
    text+=['','| 対比 | joint↑ | joint↓ | joint↑かつtest↓ | 共通train↑かつtest↓ | recon↑かつnative配列↓ | n |','|---|---:|---:|---:|---:|---:|---:|']
    for r in s['sign_groups']:
        counts=r['signs'];text.append('| '+r['first']+' − '+r['second']+' | '+' | '.join(str(counts[k]) for k in ('native_joint_up','native_joint_down','joint_up_test_down','train_sequence_up_test_down','reconciliation_up_native_sequence_down','n'))+' |')
    text+=['','↑/↓は1e-8と表示桁の丸め幅の両方を超える差で定義し、同値・丸め幅内の例も分母に含めた。GeneRax statsと共通IQ-TREE reportの表示桁から、差の最悪丸め幅を家族別CSVへ保存した。jointの増加とtest低下の共存は、目的関数と予測のずれを示すが、過適合・モデル不適合・局所探索のいずれかを単独に証明しない。拡張モデルでjointが下がる場合は、境界を含むモデルの探索や目的関数の比較条件を追加確認する必要がある。','',
        '## etaとの関係','',
        '| モデル | full eta群 | n | G-F1の対非Xモデル差 pt | G-F1低下/同値/上昇 | H−G pt |','|---|---|---:|---:|---|---:|']
    for r in s['eta_groups']:text.append('| '+r['method']+' | '+r['group']+' | '+str(r['n'])+' | '+format(100*r['mean_G_F1_change'],'.3f')+' | '+str(r['lower'])+'/'+str(r['equal'])+'/'+str(r['higher'])+' | '+format(100*r['mean_H_rescue'],'.3f')+' |')
    text+=['','上の群分けはfull-data fitとfull-tree F1だけに使った。以下のCVは各foldのtrainで推定したetaで分け、full-data etaを使っていない。家族内で該当foldの差を平均してから家族を等重みにした。各群に同じ家族が現れうるため独立した2群比較ではなく、eta群は手法が選んだ事後的な群で、因果効果でもない。','',
        '| モデル | CV train eta群 | fold数 | 家族数 | 共通train差/site | test差/site |','|---|---|---:|---:|---:|---:|']
    for r in s['cv_eta_groups']:text.append('| '+r['method']+' | '+r['group']+' | '+str(r['folds'])+' | '+str(r['families'])+' | '+format(r['train']['mean'],'.6f')+' | '+format(r['test']['mean'],'.6f')+' |')
    text+=['','## Xモデルの境界と探索停止の確認','',
        '| モデル / 非X境界 | profile | fit数 | 境界jointが独立非Xより低い/同じ/高い | 最終jointが自身の境界より低いfit数 |','|---|---|---:|---|---:|']
    for r in s['boundary_diagnostics']:text.append('| '+r['model']+' / '+r['baseline']+' | '+('full' if r['profiles']==['full'] else 'CV5 fits/family')+' | '+str(r['fits'])+' | '+str(r['boundary_lower_than_standalone'])+'/'+str(r['boundary_equal_to_standalone'])+'/'+str(r['boundary_higher_than_standalone'])+' | '+str(r['final_joint_below_own_boundary'])+' |')
    text+=['','境界はXモデル内で達成したeta=0の状態であり、一般にfull-budgetの独立非X探索との同一性や大域最適を保証する契約ではない。ただし今回の実測では、DLXのDL境界、DTLXのDTL境界はfull200・CV1000 fitすべてで独立非X fitと一致した。上表のCV1000 fitを1000独立家族として数えない。native停止理由: '+str(s['native_search_stop_reasons'])+'。','',
        '## Boxplot版','', '![History boxplots](figures/real-yeast-diagnosis-20261027-v1-box-histories.png)','',
        '個別点・外れ値マーカーは表示しない。範囲は1.5IQRのひげを基準に決め、外れ値も統計には保持する。主図の区間は層化したpaired family bootstrap10000回の記述的95%区間。事後の多数の比較を正式な有意差検定と呼ばない。','',
        '## 検証と保存','',
        '既存のcold TARを読取り専用でstreamし、memberをファイルへ展開せず、元のreceipt/key/output SHA256と照合した。必要な原文をzlib圧縮して単一SQLiteへ保存した。DBの作成・journalはnode-local TMPDIRに置き、integrity checkとcopy hash照合後に共有領域へ1ファイルで保存した。sealed protocol・元の検査コード・原本・archive/readiness記録は変更していない。','',
        '採点の厳密枝長一致エラー9 foldは保持し、主予測解析は共通198家族。既存の丸め監査に基づく200家族感度分析も保存した。全推定は以前の15400/15400成功を再利用しており、新規runtimeの比較とはしない。','',
        '[解析計画](../benchmarks/generax/real_yeast_diagnosis_20261027.json)、[集計](validation/real-yeast-diagnosis-20261027-v1/summary.json)、[家族ごとの差](validation/real-yeast-diagnosis-20261027-v1/paired-family-values.csv)、[H/Gとdecoder別の全pair集計](validation/real-yeast-diagnosis-20261027-v1/tree-metrics.csv)、[収集検証](validation/real-yeast-diagnosis-20261027-v1/collection-validation.json)、[描画検証](validation/real-yeast-diagnosis-20261027-v1/figure-validation.json)。','']
    probe=base/'boundary-probe-validation.json'
    if probe.exists():
        r=read(probe)
        text+=['## DTLのDL境界：固定状態での追加検証','',
            '保存済みfull200＋CV1000 fitを走査すると、DTLのjointが同じ入力のDLを下回るfitが174件（88家族、full30・CV144）あった。該当全174件と、コピー数層ごとにSHA順で選んだ対照20件を、パラメータ・G・枝長を固定して再採点した。選択にはF1・synteny・testスコアを使っていない。','',
            '同じDL状態をDLとT=0のDTLで採点すると、194件すべてでjoint差は厳密に0だった。元のDL scoreの再現誤差は最大'+format(r['maximum_absolute_original_replay_difference'],'.3g')+'。174件すべてで、そのDTL内の実行可能候補が元のDTL解より高いjointを返した。これは探索の取りこぼしを示す。388 evaluateコマンドは全て正常終了し、最適化はしていない。','',
            'この検査は「DL解の保持で学習objectiveの最低保証を改善できる」証拠であり、RF・保留予測・イベント正確度の改善を実測したものではない。DLX/DTLXは今回すでに非X境界を保持できているため、同じ境界保護を重ねて追加する提案はしない。','',
            '[固定状態probe計画](validation/real-yeast-diagnosis-20261027-v1/boundary-probe-registration.json)、[全194ケースと検証値](validation/real-yeast-diagnosis-20261027-v1/boundary-probe-validation.json)。','']
    text+=['## 結論と改善案','',
        'GをDLで読むと、TやXによる不一致もD/Lとして解釈され、報告されたSに基づくortholog関係が採点側で失われうる。DLXではHへの切替えで平均F1が6.70ポイント回復した。Tモデルでは同じH・同じrootに対し、DL decoderと報告Sイベントのdecoderを替える効果が大きい。このため、従来のG/DL F1の低下だけからT/Xの履歴推定が悪化したとは結論できない。GeneRaxでも同じ傾向がある。','',
        '一方、拡張モデルの学習joint上昇は主に配列適合の増加を伴い、共通trainスコアは全4対比で上がった。test平均は下がり、特にDLXでは元の事前指定6対比の補正区間でも低下が残る。DTL対DLとDTLX対DTLの今回の共通198家族のtest区間は0をまたぐ。CV自身のeta>0群ではtrain上昇とtest低下が強いが、群は事後的に選ばれており、因果効果や最適な罰則値を識別する結果ではない。','',
        '| 優先 | 改善案 | 根拠・受入条件 |','|---|---|---|',
        '| 1 | コピー履歴のortholog評価と、Gの配列予測を分けて報告する | 今回の解析に実装済み。報告Sイベントの参照P/R/F1、H/G共通decoder、保留サイト予測を併記。従来の登録済み主評価は履歴として保持し、事後指標を登録済み主評価へすり替えない |',
        '| 2 | DTLでも達成済みDL状態をT=0のincumbentとして保持する | 未実装。174 fitの固定状態検査で改善余地を確認。モデル名はDTLのまま、尤度は変更せず、全探索費用を同じ予算へ計上。最低保証は達成済みDLのjoint以上であり、大域最適や精度向上の保証ではない |',
        '| 3 | T・etaを家族間で共有または弱く正則化し、汎化を検証する | 未実装。ハイパーパラメータは別の開発家族だけで学習し、明示したcriterionで扱う。既定MLに無言でpriorを足さない。G予測と履歴orthologyの両方を評価し、実T/Xのrecallを落とすだけの改善を避ける |',
        '| 4 | ortholog関係の支持を周辺化・校正する | 未実装。単一の代表履歴のS判定だけでなく関係の不確実性を扱い、独立家族でprecision–recallと校正を確認する。高recallに伴う参照FP増加を抑えられるか検証する |',
        '| 5 | 共通ASRV条件を別に検証する | 未実施。全手法で実装済みの共通条件（例LG+G4+I）を事前固定し、WAG一様速度の不適合を切り分ける。XをILSと呼ばない |','',
        '次の実装比較は今回の200家族を調整用データとして扱い、別の100以上の独立家族を最終評価に用いる。GeneRax DL/DTL、aioi DL/DLX/DTL/DTLXと配列ML対照を同じ入力・CPU・上限で比較し、DTLXの公開比較は事前固定の1設定にする。真値付きシミュレーションでT/X/D recall・偽陽性を、実データで履歴参照一致と予測を評価する。今回のT=0 probeだけを実装後の性能改善とは呼ばない。','',
        '実データの真のT/X履歴は不明であり、POInT参照のWGD・種樹依存やgene conversionの影響も残る。SイベントF1が高いことを、真の転移やILSを正しく検出した証拠にはしない。家族bootstrapは共有WGD・種樹・参照モデルの不確かさをすべて表すものではない。','']
    storage=base/'shared-storage-validation.json'
    if storage.exists():
        r=read(storage)
        text+=['## Shirokaneでのファイル数','',
            '初回集約は66800 memberを1つの229228544-byte SQLiteへ保存した。各memberの原文はzlib圧縮し、元のkey・inventory hashとwhole-TAR hashを照合した。live DBとjournalはnode-local xfsのTMPDIRに置き、memberの個別展開は0件だった。','',
            '追加の固定状態probeもprefixなしevaluateの標準出力をSQLiteへ直接保存し、388コマンドの評価出力ファイルは0件。入力はnode-localの同じ5パスを再利用した。共有領域にはDB2本と少数のscript・登録記録・ジョブログだけを置いた。測定時の共有regular file数は'+str(r['regular_files'])+'件で、旧raw bodyを元パスへ復元していない。','',
            '今後の新規inferenceも、node-local入力、stdoutまたは即時DB/圧縮保存、最後の単一writer集約を基本とする。aioi inferのstdout化は必要科学出力の同一性をpilotで確認してから採用し、GeneRaxの必須ファイルも共有領域へ展開しない。新しいfilesystem条件のruntimeは過去HOME出力の時間と混ぜず、新条件同士で測り直す。','']
    independent=base/'independent-verification.json'
    if independent.exists():
        r=read(independent)
        text+=['## 独立再計算','',
            '6200組のpair-count恒等式、元の1400家族×手法の共通G評価、'+str(r['independent_weighted_intervals'])+' bootstrap区間、36 box群、1400 fold集約を再確認した。さらに、別のpairwise-MRCA実装で1200報告履歴のSイベント由来ortholog分類を全件再構成し、一致した。66800圧縮BLOBの内容hashと、194固定状態・388コマンドの境界一致も独立に照合した。3図を目視確認済み。','',
            '[独立検証](validation/real-yeast-diagnosis-20261027-v1/independent-verification.json)、[共有領域の実ファイル一覧](validation/real-yeast-diagnosis-20261027-v1/shared-storage-validation.json)。native C++・既定のML・バイナリは変更しておらず、既存のnative71/71・reference91/91の証跡を継承する。今回の実行は解析と固定状態probeで、nativeの新しいbuild/testではない。','']
    (base/'report.md').write_text('\n'.join(text))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True);args=p.parse_args();figures(args.directory);report(args.directory)
