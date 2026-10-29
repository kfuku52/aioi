"""Family-paired real-data summaries, intervals and point/box figures."""
import argparse
from collections import Counter
import csv
import hashlib
import itertools
import math
from pathlib import Path
import statistics

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.cbook import boxplot_stats
from matplotlib.ticker import PercentFormatter,MaxNLocator

from real_yeast_data import read,dump,sha,stamp
from real_yeast_run import METHODS
from latest_six_boxplots import whisker_limits

COLORS=('#A5ACB5','#647181','#0072B2','#56B4E9','#E87900','#009E73','#9865B8')
LABELS=('GeneRax\nDL','GeneRax\nDTL','aioi\nDL','aioi\nDLX','aioi\nDTL','aioi\nDTLX','IQ-TREE\nML')
SPECS={
 'pair_F1':('Synteny-reference ortholog F1','Higher agreement ↑','percent'),
 'heldout_delta':('Held-out log likelihood / site vs IQ-TREE','Higher prediction score ↑','signed'),
 'DCS_G':('Final G: mean DCS · multi-copy families','Greater species overlap ↑','percent'),
 'wall':('Full inference wall time (s)','Lower is better ↓','zero'),
 'rss_MiB':('Peak process memory (MiB)','Lower is better ↓','zero'),
 'reference_RF':('RF to synteny-derived reference','Lower disagreement ↓','percent'),
 'pair_precision':('Synteny-reference ortholog precision','Higher agreement ↑','percent'),
 'pair_recall':('Synteny-reference ortholog recall','Higher agreement ↑','percent'),
 'DCS_low_fraction':('Final G: fraction of DCS < 0.5','Low-overlap fraction (descriptive)','percent'),
 'sequence_instability_RF':('Instability: between CV-fold trees','Lower variation ↓','percent'),
 'initial_instability_RF':('Instability: alternative starting tree','Lower variation ↓','percent'),
 'taxon_instability_RF':('Instability: one species omitted','Lower variation ↓','percent'),
 'D':('Reported duplication events','Event count (descriptive)','zero'),
 'T':('Reported transfer events','Event count (descriptive)','zero'),
 'Lobs':('Reported observable loss boundaries','Boundary count (descriptive)','zero'),
 'X':('Reported X events','Event count (descriptive)','zero'),
 'reported_DCS':('Reported D: mean DCS · H for X models','Greater species overlap ↑','percent'),
 'common_DL_D':('Common final-G DL decoder: D count','Event count (descriptive)','zero')}
PANELS={'main':list(SPECS)[:6],'robustness':list(SPECS)[6:12],'events':list(SPECS)[12:]}


def weights(families,records,seed,draws):
    rng=np.random.default_rng(seed);groups=[[i for i,f in enumerate(families) if next(r['stratum'] for r in records if r['family']==f)==s] for s in ('single_copy','multi_copy')]
    ix=np.concatenate([rng.choice(g,size=(draws,len(g))) for g in groups],axis=1)
    w=np.zeros((draws,len(families)));np.add.at(w,(np.arange(draws)[:,None],ix),1.)
    # Resample contiguous blocks of20 positions in the original4065-pillar order.
    lookup=np.full(4065,-1,int)
    for i,f in enumerate(families):lookup[next(r['pillar'] for r in records if r['family']==f)]=i
    starts=rng.integers(0,4065,size=(draws,math.ceil(4065/20)))
    block=np.zeros_like(w)
    for k in range(20):
        at=lookup[(starts+k)%4065];rr,cc=np.nonzero(at>=0)
        valid=(cc*20+k)<4065
        np.add.at(block,(rr[valid],at[rr[valid],cc[valid]]),1.)
    return w,block,dict(seed=seed,draws=draws,family_order=families,indices_sha256=hashlib.sha256(ix.tobytes()).hexdigest(),
        strata=['single_copy','multi_copy'],block_scheme='Circular moving blocks of20 original consecutive pillar positions over4065 sites; unselected pillars contribute no scores')


def estimate(v,w,level=.95):
    good=np.isfinite(v)
    if not good.any():return dict(n=0,mean=None,ci=None)
    den=w@good.astype(float);num=w@np.nan_to_num(v,nan=0.)
    boot=np.divide(num,den,out=np.full(len(w),np.nan),where=den>0);bb=boot[np.isfinite(boot)]
    tail=(1-level)/2
    return dict(n=int(good.sum()),mean=float(np.mean(v[good])),ci=np.quantile(bb,[tail,1-tail]).tolist(),valid_bootstrap=len(bb))


def summarize(base):
    a=base/'analysis';proof=read(a/'validation.json');assert proof['status']=='passed'
    p=read(base/'protocol.json');rows=read(a/'family-metrics.json');families=sorted({r['family'] for r in rows});assert len(families)==200
    by={(r['family'],r['method']):r for r in rows};w,block,bmeta=weights(families,rows,p['design']['statistics']['seed'],10000)
    arrays={};eligibility={};stats=[];contrasts=[];values=[]
    for metric in SPECS:
        table=np.full((200,7),np.nan)
        for i,f in enumerate(families):
            for j,m in enumerate(METHODS):
                r=by[f,m]
                if metric=='heldout_delta':
                    x=r.get('heldout_per_site');ref=by[f,'IQTree_ML'].get('heldout_per_site');v=x-ref if x is not None and ref is not None else None
                elif metric=='rss_MiB':v=r['rss']/2**20 if r.get('rss') is not None else None
                elif metric in ('D','T','Lobs','X'):v=(r.get('reported_events') or {}).get(metric)
                else:v=r.get(metric)
                if v is not None:table[i,j]=v
        relevant=6 if metric in ('D','T','Lobs','X','reported_DCS') else 7
        common=np.isfinite(table[:,:relevant]).all(axis=1)
        # DCS support is undefined for no-overlap families, never zero-imputed.
        eligibility[metric]=[f for i,f in enumerate(families) if common[i]]
        table[~common,:]=np.nan;arrays[metric]=table
        for group in ('all','single_copy','multi_copy'):
            mask=np.array([group=='all' or by[f,METHODS[0]]['stratum']==group for f in families])
            for j,m in enumerate(METHODS):
                v=table[:,j].copy();v[~mask]=np.nan;stat=dict(group=group,metric=metric,method=m,**estimate(v,w))
                stat['block_ci95']=estimate(v,block)['ci'];stats.append(stat)
                for i,x in enumerate(v):
                    if np.isfinite(x):values.append(dict(group=group,metric=metric,method=m,family=families[i],value=float(x)))
        if metric in ('pair_F1','heldout_delta'):
            for first,second in p['design']['statistics']['primary_contrasts']:
                v=table[:,METHODS.index(first)]-table[:,METHODS.index(second)]
                contrasts.append(dict(metric=metric,first=first,second=second,delta_mean=estimate(v,w)['mean'],n=int(np.isfinite(v).sum()),
                    ci95=estimate(v,w)['ci'],ci99_1667=estimate(v,w,1-.05/6)['ci'],block_ci99_1667=estimate(v,block,1-.05/6)['ci']))
    dump(a/'point-estimates.json',stats);dump(a/'bootstrap.json',bmeta);dump(a/'contrasts.json',contrasts);dump(a/'eligibility.json',eligibility)
    with (a/'plot-values.csv').open('w',newline='') as stream:
        out=csv.DictWriter(stream,fieldnames=list(values[0]));out.writeheader();out.writerows(values)
    statuses={}
    for m in METHODS:
        rr=[r for r in rows if r['method']==m]
        statuses[m]=dict(full=dict(Counter(r['full_status'] for r in rr)),complete_heldout_families=sum(r['heldout_complete_folds']==5 for r in rr),
            defined_full_timing=sum(r['wall'] is not None for r in rr),planned=200)
    summary=dict(families=200,strata=dict(Counter(by[f,METHODS[0]]['stratum'] for f in families)),statuses=statuses,contrasts=contrasts,
        primary_scope='External synteny-reference agreement and held-out sequence prediction; not real-event truth',
        common_eligibility={k:len(v) for k,v in eligibility.items()},validation=proof)
    dump(a/'summary.json',summary)
    return stats,arrays,summary


def render(base,stats,arrays):
    output=base/'analysis/figures';output.mkdir(exist_ok=True);metadata=[];boxes=[]
    index={(r['group'],r['metric'],r['method']):r for r in stats}
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'svg.fonttype':'none'})
    for kind in ('point','box'):
        for panel,metrics in PANELS.items():
            fig,axes=plt.subplots(2,3,figsize=(15,10));fig.subplots_adjust(left=.065,right=.985,bottom=.18,top=.86,wspace=.33,hspace=.64)
            for ax,metric in zip(axes.flat,metrics):
                title,direction,unit=SPECS[metric];ss=[index['all',metric,m] for m in METHODS];data=[arrays[metric][:,j][np.isfinite(arrays[metric][:,j])].tolist() for j in range(7)]
                if kind=='box':limits=whisker_limits(data,percent=unit=='percent') if any(data) else (0,1)
                else:
                    ends=[v for r in ss if r['ci'] is not None for v in (*r['ci'],r['mean'])]
                    lo,hi=(min(ends),max(ends)) if ends else (0,1);pad=max((hi-lo)*.12,.005 if unit=='percent' else .001)
                    limits=(lo-pad,hi+pad)
                if unit=='zero':limits=(0,max(limits[1],.01))
                if unit=='percent':limits=(max(-.02,limits[0]),min(1.02,limits[1]))
                if unit=='signed':limits=(min(limits[0],-.0001),max(limits[1],.0001));ax.axhline(0,color='#98A2B3',linestyle='--',linewidth=.8)
                for j,(m,r,c,v) in enumerate(zip(METHODS,ss,COLORS,data),1):
                    if not v:ax.text(j,.45,'N/A',ha='center',transform=ax.get_xaxis_transform(),fontsize=8);continue
                    if kind=='point':
                        lo,hi=r['ci'];ax.vlines(j,lo,hi,color=c,linewidth=1.8);ax.hlines([lo,hi],j-.10,j+.10,color=c,linewidth=1.5);ax.plot(j,r['mean'],'o',color=c,markersize=6,markeredgecolor='#303845',markeredgewidth=.6)
                        assert limits[0]<=lo<=hi<=limits[1]
                    else:
                        art=ax.boxplot([v],positions=[j],widths=.56,patch_artist=True,showfliers=False,whis=1.5,manage_ticks=False,
                            boxprops=dict(facecolor=c,alpha=.72,edgecolor='#303845'),medianprops=dict(color='#17212C',linewidth=1.7))
                        assert not art['fliers'];s=boxplot_stats(v,whis=1.5)[0]
                        boxes.append(dict(metric=metric,method=m,n=len(v),q1=float(s['q1']),median=float(s['med']),q3=float(s['q3']),whislo=float(s['whislo']),whishi=float(s['whishi'])))
                ax.set_ylim(*limits);ax.set_xlim(.4,7.6);ax.set_xticks(range(1,8),[label+'\nn='+str(r['n']) for label,r in zip(LABELS,ss)],fontsize=8)
                ax.set_title(title,loc='left',weight='bold',fontsize=10.6,pad=9);ax.set_ylabel(direction,fontsize=9)
                ax.grid(axis='y',color='#DEE2E6',linewidth=.7);ax.set_axisbelow(True);ax.spines[['top','right']].set_visible(False);ax.yaxis.set_major_locator(MaxNLocator(nbins=5))
                if unit=='percent':ax.yaxis.set_major_formatter(PercentFormatter(1.))
                metadata.append(dict(kind=kind,metric=metric,limits=limits,scale=ax.get_yscale(),individual_points=0,outlier_markers=0))
            fig.suptitle('Real yeast · 200 families / 11 genomes · aioi 0.1.24-dev / GeneRax 2.1.3 / IQ-TREE 2.4.0',fontsize=14,weight='bold',y=.97)
            fig.text(.065,.91,'Common WAG model; one DTLX configuration. Synteny-reference agreement is external evidence, not complete event truth.',fontsize=10.5,color='#364152')
            notes=('Points = equal-weight family means; bars = 95% stratified family-bootstrap intervals (10,000 draws).' if kind=='point' else 'Median / middle 50%; whiskers = 1.5×IQR. Axes exclude hidden fliers; all observations remain in statistics.')
            fig.text(.065,.025,notes+'\nAll methods share eligible families per metric; denominators are displayed. Wall time = family median of3 measured full-data runs, linear from0.\n'
                'Final-G support uses one common min(D+L) root / DL decoder. Reported D is on H for X models; IQ-TREE has no reported event model.\n'
                'CV folds are aggregated within family. RF to the synteny reference is conditional on its species-tree / WGD assumptions.',fontsize=8.7,color='#364152',linespacing=1.45)
            for ext in ('png','svg'):fig.savefig(output/('real-yeast-20261027-v1-'+kind+'-'+panel+'.'+ext),dpi=180,facecolor='white')
            plt.close(fig)
    dump(base/'analysis/figure-validation.json',dict(status='passed',axes=metadata,all_point_intervals_visible=True,wall_linear_zero=True,
        files={p.name:sha(p) for p in output.iterdir()}));dump(base/'analysis/box-statistics.json',boxes)


def report(base,stats,summary):
    index={(r['group'],r['metric'],r['method']):r for r in stats}
    text=['# 酵母実データ：200家族・7手法の比較（2026-10-27）','',
        'POInT Browseに保存されたYGOB由来の11ゲノムのCDSとsynteny参照を用いた。単コピー100・複数コピー100家族を、入力QCと固定seedの順序だけで選んだ。異なるコピー数の家族を同数にした比較用標本であり、全遺伝子家族の頻度を代表しない。','',
        '[事前設計](real_yeast_benchmark_design_20261027.md)。完全なイベント真値はないため、以下のprecision/recall/F1はsynteny参照との一致度である。転移やXの真のrecall、全イベントFPRは算出しない。Xは原因を限定しないdiscordanceで、ILS検出数ではない。','',
        '全手法をWAG、同一入力、共通NJ初期樹、1 CPU・180秒上限で新規実行した。DTLXは標準ML・X罰則0・event companion OFFの1設定。上限はCPU消費量や尤度評価数を一致させる条件ではない。','',
        '| 手法 | full成功 / 200 | 5-fold採点検証 / 200 | ortholog F1 % | test ΔLL/site対IQ-TREE | 平均DCS % | wall平均 s | RSS平均 MiB |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for m in METHODS:
        s=summary['statuses'][m];vv=[]
        for metric in ('pair_F1','heldout_delta','DCS_G','wall','rss_MiB'):
            v=index['all',metric,m]['mean'];vv.append('N/A' if v is None else format(v*100 if metric in ('pair_F1','DCS_G') else v,'.5f' if metric=='heldout_delta' else '.2f'))
        text.append('| '+m+' | '+str(s['full'].get('success',0))+'/200 | '+str(s['complete_heldout_families'])+'/200 | '+' | '.join(vv)+' |')
    text+=['','平均は同じ有効家族を等重みで集計。wallは各家族の3計測の中央値を求めた後の家族間平均。DCSはDCS>0の最終G nodeを家族内で平均した値で、Dがない家族へ0点を与えない。対象nは図とCSVに示す。','',
        '## 今回の結果の読み方','',
        'aioi DLは、参照ortholog F1・保留サイトの平均予測スコア・最終Gの平均DCSが、この集合で記述的に最も高かった。GeneRax DLも近いF1で、実行時間は短かった。DL同士の優越性検定は事前の主要対比に含まれないため、順位だけで有意差を主張しない。','',
        '事前対比では、DLXはDLよりortholog F1と保留サイト予測が低く、6対比の多重性を補正した区間も0をまたがなかった。DTLX対DTL、およびaioi DTL対GeneRax DTLは、主評価の両方で補正区間が0をまたいだ。これは同等性の証明ではない。Xモデルの平均時間は対応する非Xモデルより長かった。','',
        '今回のWGD酵母と固定WAG条件では、モデルを拡張しただけでは外部整合性が上がらない。synteny参照はWGDと種樹に依存するため、D/Lで説明するモデルに有利な可能性もある。一方、配列予測にもDLXの低下があるので、参照バイアスだけでは結果を説明できない。転移数やX数の大小からイベントの正否を判定しない。','',
        '## コピー数による内訳','',
        '| 層 | 手法 | ortholog F1 % | test ΔLL/site対IQ-TREE | F1 / testの有効n |','|---|---|---:|---:|---:|']
    for group in ('single_copy','multi_copy'):
        for m in METHODS:
            f1,pred=index[group,'pair_F1',m],index[group,'heldout_delta',m]
            f1_text='N/A' if f1['mean'] is None else format(100*f1['mean'],'.2f')
            pred_text='N/A' if pred['mean'] is None else format(pred['mean'],'.5f')
            text.append('| '+group+' | '+m+' | '+f1_text+' | '+pred_text+' | '+str(f1['n'])+' / '+str(pred['n'])+' |')
    text+=['','層別値は記述的な内訳。単コピーであっても、古い重複と相互のlossによるhidden paralogyがありうるため、Dなしの負例とはみなさない。正式な主要対比は全200家族の共通有効集合で行う。','',
        '## 主要指標：point＋95%区間','',
        '![Main point plots](figures/real-yeast-20261027-v1-point-main.png)','',
        '配列予測は5つのtest foldのlog likelihoodを家族内で集計した。各手法のGの枝長は共通のIQ-TREE WAGでtrain上だけ最適化し、testでは固定した。testサイトで再最適化していないことを検証した。IQ-TREEとの差をpairedに表示し、家族ごとの情報量の違いを抑えた。','',
        '## 事前指定したpaired対比','',
        '| 指標 | first − second | n | 平均差 | 99.1667%区間 | pillar block区間 |','|---|---|---:|---:|---|---|']
    for c in summary['contrasts']:
        form=lambda x:'N/A' if x is None else '['+', '.join(format(v,'.6f') for v in x)+']'
        delta='N/A' if c['delta_mean'] is None else format(c['delta_mean'],'.6f')
        text.append('| '+c['metric']+' | '+c['first']+' − '+c['second']+' | '+str(c['n'])+' | '+delta+' | '+form(c['ci99_1667'])+' | '+form(c['block_ci99_1667'])+' |')
    text+=['','3対比×2主評価の6検定にBonferroni区間を用いた。block sensitivityは元4065 pillar上の連続20位置を再標本化し、選択家族の値を集計した。共有WGD・種樹などのモデル不確かさを全て表す区間ではない。','',
        '## 支持度・頑健性','', '![Robustness point plots](figures/real-yeast-20261027-v1-point-robustness.png)','',
        'ortholog判定には全7手法共通のminimum D+L rootingとLCA decoderを使い、根の選択に参照trackは使わない。参照樹自体が種樹とWGDを仮定して作られているため、参照RFは独立したgene-tree真値への誤差ではない。推定の安定性も正しさの保証ではない。','',
        '## 報告イベント：記述的比較','', '![Reported events](figures/real-yeast-20261027-v1-point-events.png)','',
        '各手法が報告したD/T/Lobs/Xと、共通G decoderのDを区別した。Xモデルの報告Dは潜在H上にある。Lobsは観測可能な境界であり、歴史上の全lossではない。配列のみのMLにはイベントモデルがないのでN/A。イベントが少ないことだけを改善とは呼ばない。報告Dの平均DCSは6手法すべてでDがある共通43家族に限る条件付き比較で、最終Gの複数コピー100家族の平均とは母数が異なる。','',
        '## Boxplot版','']
    for panel in PANELS:text+=['![Boxplot '+panel+'](figures/real-yeast-20261027-v1-box-'+panel+'.png)','']
    text+=['個別点・外れ値マーカーは非表示、範囲は1.5IQRのひげを基準とする。外れ値は統計には含めた。wall timeは線形0始まり。','',
        '## 完了率と限界','',
        '| 手法 | full status | timingが定義された家族 | 5-foldの厳密検証が通った家族 |','|---|---|---:|---:|']
    for m,s in summary['statuses'].items():text.append('| '+m+' | '+str(s['full'])+' | '+str(s['defined_full_timing'])+'/200 | '+str(s['complete_heldout_families'])+'/200 |')
    text+=['','全計測status: '+str(summary['validation']['measured_statuses'])+'。warmup: '+str(summary['validation']['warmup_statuses'])+'。test採点の厳密検査: '+str(summary['validation']['heldout_statuses'])+'。成功集合での指標と全予定家族の完了率を別に示す。','',
        '推定は予定15400件中15400件を取得し、failed・partial・timeout・late-output・output-error・missingは全て0件。採点側の厳密一致エラー9件とは区別する。wallは180秒whole-command上限で、CPU消費時間や尤度評価数を揃えた比較ではない。','',
        '参照はYGOB由来のsyntenyとPOInTのphasing推定であり、参照誤り・gene conversion・種樹誤りがありうる。旧BESTPROBのraw値を保存し、pairごとの真の確率とみなさない。WAG一様速度・この酵母集合での比較なので、別モデル・細菌のHGT・ILSの正確度への一般化はしない。共有ノードの負荷変動は残り、モデルのorigin・recipient制約・search/stoppingも実装間で異なる。','',
        '## 再現性と実行修正','',
        '入力は[POInTのYeastWGD公開データ](https://wgd.statgen.ncsu.edu/Downloads/YeastWGD/)から取得した。参照の作成方法と対象の制限は[提供元の説明](https://wgd.statgen.ncsu.edu/help.html)に従った。元CDS・参照表・取得hash・除外理由を保持し、選択順と全train/test・種maskを別途再構成して確認した。','',
        'pilotではnative Newickの引用符をIQ-TREEが別の名前と解釈したため採点が失敗した。全7手法へ同じsafe-unquote変換を適用し、node・label・枝長・child順が同一であることを検証した。旧protocolと失敗した採点は保存し、pilot推定はexact command/input/engine keyとinventoryが一致したものだけを再利用した。本計測は全て新規実行した。','',
        '[実行protocol](validation/real-yeast-20261027-v1/protocol.json)、[採点形式の修正記録](validation/real-yeast-20261027-v1/evaluator-amendment.json)、[入力の独立検証](validation/real-yeast-20261027-v1/input-verification.json)、[ジョブ履歴](validation/real-yeast-20261027-v1/execution-history.json)。推定のバイナリとnativeソースは直前の検証済み0.1.24から変更していない。','',
        '[家族別CSV](validation/real-yeast-20261027-v1/family-metrics.csv)、[集計](validation/real-yeast-20261027-v1/summary.json)、[区間](validation/real-yeast-20261027-v1/point-estimates.json)、[実行検証](validation/real-yeast-20261027-v1/validation.json)、[描画検証](validation/real-yeast-20261027-v1/figure-validation.json)。同名SVGも保存する。','']
    rounding=base/'analysis/heldout-rounding-audit.json'
    if rounding.exists():
        r=read(rounding)
        text+=['## 枝長の読み書き精度の追加監査','',
            '7000 foldのtrain/test採点プロセスは全て正常終了した。9 foldで、trainの枝長とtest出力の枝長の完全一致検査が失敗した。追加監査ではsplit集合は同一、差は枝長1本ずつの最大'+str(r['maximum_observed_branch_difference'])+'で、固定入力treeのhash、WAG、-blfix、testのsearch反復0、最初と最適の表示尤度が同じこと、site尤度の総和を確認した。読み書きの数値精度による差として記録する。','',
            '凍結した厳密検査は変更せず、9件を失敗のまま保持し、主図・正式区間は全手法共通の198家族で計算した。追加の200家族感度分析の平均差は以下。正式検定へ置き換えていない。','',
            '| 保留サイト予測の対比 | n | 平均差 |','|---|---:|---:|']
        for c in r['supplemental_200_family_contrasts']:
            text.append('| '+c['first']+' − '+c['second']+' | '+str(c['n'])+' | '+format(c['mean_difference'],'.6f')+' |')
        text+=['','[丸め差の全記録](validation/real-yeast-20261027-v1/heldout-rounding-audit.json)。198家族と200家族で平均差の方向は変わらない。','']
    verification=base/'analysis/independent-verification.json'
    if verification.exists():
        r=read(verification)
        text+=['## 独立検証と実行条件の確認','',
            '別実装のpostorder LCAで1400本の最終Gからpair分類・D/L数・平均DCS・参照RFを再計算し、一致した。家族bootstrapの'+str(r['independent_point_interval_checks'])+'区間、6主要対比、6 block対比、121 boxplot群も直接再標本化・scalar quartile計算と一致した。15400本のparsed Gのbyte hashは凍結出力inventoryに一致し、1400家族×手法の3反復で最終topologyは全て一致した。','',
            '200 allocationを確認し、node-895a5の1 CPUへ各家族をpinし、同時実行数は最大'+str(r['allocation_proof']['maximum_concurrent_families'])+'だった。観測実行期間は'+r['allocation_proof']['first_start']+'から'+r['allocation_proof']['last_finish']+'（UTC、後段採点を含む）。queue待ち・取得・alignment・build・追加採点は推定wall timeに含めない。共有ノードの負荷は完全には統制できない。','',
            '[独立検証](validation/real-yeast-20261027-v1/independent-verification.json)。native171 source hashは変更なしで、既存Linux binaryのnative71/71・reference91/91の検証証跡を継承した。この作業でnativeを再buildしていない。','']
    (base/'analysis/report.md').write_text('\n'.join(text))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--directory',type=Path,required=True);a=p.parse_args();base=a.directory.resolve()
    stats,arrays,summary=summarize(base);render(base,stats,arrays);report(base,stats,summary)
    print(dict(status='passed',families=200,summary_groups=len(stats),figures=6),flush=True)
