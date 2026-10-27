"""Audited research figures and transparent before/after report, no selection."""
import argparse
import csv
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
import fair_compare as f
from event_stability_study import BASE,METHODS
from event_improvement_readout import bins
from dlx_six_analysis import estimate,ratio_interval

LABELS=['GeneRax DL','GeneRax DTL','aioi DL','aioi DTL','DTLX ML','DTLX v1','DTLX v2 rejected','DTLX v3 stable']
COLORS=['#74828b','#74828b','#17628c','#29958b','#aa833c','#ac713f','#a0a0a0','#8550a0']
OUT=f.ROOT/'docs/validation/event-stability-20261027'

def fmt(x,d=3):
    if isinstance(x,dict):x=x.get('value')
    return '—' if x is None else f'{x:.{d}f}'

def interval(x,d=3):return f"{fmt(x,d)} [{fmt(x['ci95'][0],d)}, {fmt(x['ci95'][1],d)}]" if x['value'] is not None else '—'

def point(ax,x,y,color):
    if x['value'] is None:return
    lo,hi=x['ci95'];ax.errorbar(x['value'],y,xerr=[[max(0,x['value']-lo)],[max(0,hi-x['value'])]],fmt='o',color=color,capsize=3,ms=5,lw=1.3)

def save(fig,name):
    path=f.ROOT/'docs/figures'/name
    for ext in ('png','svg'):fig.savefig(path.with_suffix('.'+ext),dpi=180,bbox_inches='tight',facecolor='white')
    plt.close(fig)

def paired(rows,summary,panel,reference):
    first={}
    for r in sorted(rows,key=lambda r:r['repetition']):
        if r['status']=='success':first.setdefault((r['dataset'],r['method']),r)
    ids=sorted({r['dataset'] for r in rows if (panel=='all' or (r['regime']=='DCSstress')==(panel=='DCSstress')) and all((r['dataset'],m) in first for m in METHODS)})
    rng=np.random.default_rng(20261027);ix=rng.integers(len(ids),size=(5000,len(ids)));out={}
    for kind,metric in [('T2','F1'),('D','recall'),('X','recall')]:
        values=[];boots=[]
        for method in (reference,'aioi_DTLX_after'):
            rr=[first[d,method] for d in ids];tp,fp,fn=[np.array([r['events'][kind][k] for r in rr]) for k in ('TP','FP','FN')]
            num=2*tp if metric=='F1' else tp;den=2*tp+fp+fn if metric=='F1' else tp+fn
            values.append(num.sum()/den.sum() if den.sum() else None);dd=den[ix].sum(axis=1)
            boots.append(np.divide(num[ix].sum(axis=1),dd,out=np.full(len(ix),np.nan),where=dd>0))
        delta=boots[1]-boots[0];valid=np.isfinite(delta)
        out[kind+'_'+metric]=dict(value=values[1]-values[0] if None not in values else None,ci95=np.quantile(delta[valid],[.025,.975]).tolist() if any(valid) else None,valid_bootstrap=int(valid.sum()))
    def time_for(method):return [np.mean([r['wall'] for r in rows if r['dataset']==d and r['method']==method]) for d in ids]
    out['wall_ratio']=ratio_interval(time_for('aioi_DTLX_after'),time_for(reference))
    sel=summary['selectivity'][panel];a={x['family']:x['covariance'] for x in sel[reference]['families']};b={x['family']:x['covariance'] for x in sel['aioi_DTLX_after']['families']}
    out['selectivity_delta']=estimate([b[x]-a[x] for x in sorted(a.keys()&b.keys())]);return out


def render(base):
    summary=f.read(base/'confirmation/summary.json');selection=f.read(base/'selection.json');protocol=f.read(base/'confirmation/execution/protocol.json');rows=f.read(base/'confirmation/execution/parsed.json')
    if summary['audit']['status']!='passed' or summary['audit']['nondeterministic_successes']:raise ValueError('Invalid/nondeterministic confirmation')
    OUT.mkdir(exist_ok=True);plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    contrasts={panel:{ref:paired(rows,summary,panel,ref) for ref in ('aioi_DTLX_before','aioi_DTLX_ML')} for panel in ('IID','DCSstress','all')}
    f.dump(OUT/'paired-contrasts.json',contrasts)
    fig,axes=plt.subplots(2,5,figsize=(19,10.5),layout='constrained')
    for r,panel in enumerate(('IID','DCSstress')):
        methods=summary['panels'][panel]['methods'];den=summary['selectivity'][panel]['aioi_DTLX_before']['denominators']
        for i,m in enumerate(METHODS):
            metrics=[methods[m]['events']['T2']['F1'],methods[m]['events']['D']['recall'],methods[m]['events']['X']['recall'],summary['selectivity'][panel][m]['all_families'],methods[m]['wall']]
            for col,x in enumerate(metrics):point(axes[r,col],x,i,COLORS[i])
        for col,(title,label) in enumerate(zip(('Transfer F1','D recall','X recall','Low-DCS selectivity','Whole-command time'),('F1 (higher is better →)','Recall (higher is better →)','Recall (higher is better →)','Cov(removal, -DCS)\n(higher is better →)','Seconds (← lower is better)'))):
            ax=axes[r,col];ax.set_title(f"{panel} · {title}",loc='left',fontweight='bold');ax.set_yticks(range(len(METHODS)),LABELS if col==0 else []);ax.invert_yaxis();ax.grid(axis='x',alpha=.16);ax.set_xlabel(label)
            if col<3:ax.set_xlim(-.02,1.02);ax.xaxis.set_major_formatter(PercentFormatter(1))
            elif col==3:ax.axvline(0,color='#81888e',lw=.8)
            else:ax.set_xlim(left=0)
        axes[r,0].set_ylabel(f"{summary['panels'][panel]['families']} families",fontweight='bold')
        axes[r,3].set_title(f"{panel} · Low-DCS selectivity\n{den['baseline_D_nodes']} D nodes / {den['variable_DCS']} variable-DCS families",loc='left',fontweight='bold',fontsize=10)
    v=selection['selected'];fig.suptitle(f"Independent confirmation · D/T-protected sampled legal-history decoder\nλ={v['penalty']:g}, X β={v['x_beta']:g}, D/T margin={v['stability']:g}, 512 utility draws + 128 independent proposals",fontsize=15,fontweight='bold')
    fig.supxlabel('Family bootstrap 95% intervals; one alignment per family. JC, 1,000 sites, 8/16 species. One worker, 60 s ceiling, one warmup + three timed repeats.\nStructural X zeros are shown for DL/DTL. Equal wall ceilings do not imply equal consumed time or likelihood evaluations.',fontsize=9)
    save(fig,'event-stability-20261027-overview')
    fig,axes=plt.subplots(2,2,figsize=(13.8,9.4),layout='constrained')
    binned={}
    for col,panel in enumerate(('IID','DCSstress')):
        binned[panel]=bins(summary['selectivity'][panel]);ax=axes[0,col]
        for i,m in enumerate(METHODS):point(ax,summary['selectivity'][panel][m]['all_families'],i,COLORS[i])
        ax.set_yticks(range(len(METHODS)),LABELS);ax.invert_yaxis();ax.axvline(0,color='#81888e',lw=.8);ax.set_title(f'{panel} · low-DCS selectivity',loc='left',fontweight='bold');ax.set_xlabel('Cov(removal, -DCS) (higher is better →)');ax.grid(axis='x',alpha=.16)
        ax=axes[1,col]
        for j,m in enumerate(('GeneRax_DTL','aioi_DTLX_before','aioi_DTLX_after')):
            group=[x for x in binned[panel] if x['method']==m]
            for item in group:
                x=item['bin']+(j-1)*.22;y=item['removal'];color=COLORS[METHODS.index(m)];label=LABELS[METHODS.index(m)] if item['bin']==0 else None
                if y['value'] is None:
                    ax.text(x,.03,'n=0',rotation=90,ha='center',color=color,fontsize=8);continue
                if item['positive_families']>1:
                    lo,hi=y['ci95'];ax.errorbar(x,y['value'],yerr=[[max(0,y['value']-lo)],[max(0,hi-y['value'])]],fmt='o',color=color,capsize=3,label=label)
                else:ax.plot(x,y['value'],'o',color=color,mfc='none',label=label)
                ax.annotate(f"n={item['nodes']}",(x,y['value']),xytext=(0,8),textcoords='offset points',ha='center',fontsize=8)
        ax.set_ylim(-.05,1.15);ax.set_xticks(range(3),['0','(0, 0.5)','[0.5, 1]']);ax.set_ylabel('Removal fraction (↑ more removal)');ax.set_xlabel('Baseline DCS (low ← → high)');ax.set_title('Better selectivity: high on the left, low on the right',loc='left');ax.yaxis.set_major_formatter(PercentFormatter(1));ax.grid(axis='y',alpha=.16)
        # Explicit legend handles also cover empty first bins.
        from matplotlib.lines import Line2D
        ax.legend(handles=[Line2D([],[],marker='o',ls='',color=COLORS[METHODS.index(m)],label=LABELS[METHODS.index(m)]) for m in ('GeneRax_DTL','aioi_DTLX_before','aioi_DTLX_after')],loc='upper right',frameon=False,fontsize=9)
    fig.suptitle('Duplication selectivity · common aioi DTL baseline',fontsize=15,fontweight='bold')
    fig.supxlabel('95% family-bootstrap intervals. Empty bins have no estimate; open marks have only one contributing family and no informative interval.\nDeletion can include topology changes and event reclassification. High deletion is desirable specifically for low-DCS nodes, with high-DCS retention.',fontsize=9)
    save(fig,'event-stability-20261027-selectivity');f.dump(OUT/'bins.json',binned)
    # Export all metrics, including false positives and failures, not just the
    # selected headline outcomes. Repeated process times are not new families.
    metrics=[]
    for panel,part in summary['panels'].items():
        for method,t in part['methods'].items():
            for kind,e in t['events'].items():
                for metric in ('F1','precision','recall','FDR','event_accuracy','candidate_FPR','candidate_accuracy'):
                    x=e[metric];metrics.append(dict(panel=panel,families=part['families'],method=method,event=kind,metric=metric,value=x['value'],lower=x['ci95'][0] if x['ci95'] else None,upper=x['ci95'][1] if x['ci95'] else None,TP=e['counts']['TP'],FP=e['counts']['FP'],FN=e['counts']['FN']))
            for metric in ('wall','cpu','RSS_MiB'):
                x=t[metric];metrics.append(dict(panel=panel,families=part['families'],method=method,event='',metric=metric,value=x['value'],lower=x['ci95'][0] if x['ci95'] else None,upper=x['ci95'][1] if x['ci95'] else None,TP='',FP='',FN=''))
    with (OUT/'metrics.csv').open('w') as stream:
        w=csv.DictWriter(stream,fieldnames=list(metrics[0]));w.writeheader();w.writerows(metrics)
    # Preserve ratio numerators, denominators and out-of-universe FPs in CSV.
    first={}
    for row in sorted(rows,key=lambda row:row['repetition']):
        if row['status']=='success':first.setdefault((row['dataset'],row['method']),row)
    for item in metrics:
        for name in ('numerator','denominator','true_events','predicted_events','candidate_sites','candidate_negative_sites','FP_outside_candidates'):item[name]=''
        if not item['event']:continue
        panel,method,kind,metric=[item[k] for k in ('panel','method','event','metric')]
        rr=[row for (dataset,m),row in first.items() if m==method and (panel=='all' or (row['regime']=='DCSstress')==(panel=='DCSstress'))]
        sums={name:sum(row['events'][kind][name] for row in rr) for name in ('TP','FP','FN','true_events','predicted_events','candidate_sites','candidate_TP','candidate_TN','candidate_FP','candidate_negative_sites','FP_outside_candidates')}
        tp,fp,fn=[sums[k] for k in ('TP','FP','FN')]
        ratios=dict(F1=(2*tp,2*tp+fp+fn),precision=(tp,tp+fp),recall=(tp,tp+fn),FDR=(fp,tp+fp),event_accuracy=(tp,tp+fp+fn),candidate_FPR=(sums['candidate_FP'],sums['candidate_negative_sites']),candidate_accuracy=(sums['candidate_TP']+sums['candidate_TN'],sums['candidate_sites']))
        num,den=ratios[metric];expected=num/den if den else None
        if item['value']!=expected and (item['value'] is None or expected is None or abs(item['value']-expected)>1e-12):raise ValueError('CSV ratio identity differs')
        item.update(numerator=num,denominator=den,**{k:sums[k] for k in ('true_events','predicted_events','candidate_sites','candidate_negative_sites','FP_outside_candidates')})
    with (OUT/'metrics.csv').open('w') as stream:
        w=csv.DictWriter(stream,fieldnames=list(metrics[0]));w.writeheader();w.writerows(metrics)
    text=['# DTLXのX署名修正・D/T保護と独立追加確認（2026-10-27）','',
          '前回の弱点を受け、X支持度の署名不一致を修正し、独立な条件付き標本から合法履歴候補を追加した。通常MLの出力は維持する。以下は設定選択に使っていない新しい48家族の確認結果。','',
          '![独立確認](figures/event-stability-20261027-overview.png)','',
          '## 判明した原因と変更','',
          '前段の120家族では無制約v2が失敗した。その全結果を[別レポート](dtlx_decoder_improvement_20261027.md)に残す。今回のv3は、各根Viterbi候補のD/T posterior-Dice和が最大となる履歴を基準に、D・Tそれぞれの支持低下を指定margin内に制約してから、標本平均F-betaを最大化する。基準候補自体が制約を満たすため、候補を失敗時に別モデルへ差し替える処理はない。これは固定モデル内の推定支持を守る制約であり、未知の真イベントに対する再現率保証ではない。','',
          '- Xの最後のgene集合が、samplerと参照PGFでは潜在Hの残り枝、候補・出力ではouter Hから実際のG joinを除いた集合になっていた。旧確認120家族の正のX支持度428署名すべてが不一致、選択された43 Xすべてが支持度0として記録されていた。手計算反例G=((a,b),c), H=((a,c),b)の正しい署名はX({a,b,c},{a,c},{a,b},{c})。samplerと参照PGFを修正し、nativeの集合不変条件を追加した。過去の確認精度は出力履歴を採点した実測値として残すが、過去のX支持度検証は撤回する。',
          '- 各根1本のViterbi候補に、別のRNG領域で抽出した128本の合法履歴を追加。支持度用512標本とは独立。候補ごとのD2/T2/X特徴一致を確認し、選択履歴を独立replayする。隠れたcycleは抽出後の代表履歴でのみ除去し、標本を棄却しない。',
          '- 期待イベント数を分母にするDice近似から、標本ごとのF-betaの平均へ変更。D/Tはβ1、Xのβを校正で固定。joint event/total histogramから選択utilityを再計算可能。',
          '- 校正の再現率guardを主集団・stress・十分な真イベント数のある生成条件で個別に適用。旧opt-inと無罰則MLの良い方を基準にDは0.03、Xは0の低下許容。主集団/stressの選択性低下もguard対象。','',
          f"校正44家族・12方式528実行から固定した候補：`sampled`, λ={v['penalty']:g}, X β={v['x_beta']:g}, D/T支持margin={v['stability']:g}。校正guard適格：**{selection['qualified_on_calibration']}**。適格でない場合は最小違反の実験候補であり、既定採用の根拠とはしない。確認結果で再選択しない。",'']
    for panel in ('IID','DCSstress'):
        part=summary['panels'][panel];text+= [f"## {panel}（{part['families']}家族）",'', '| 方式 | 転移F1 | D再現率 | X再現率 | 選択性 | wall秒 |','|---|---:|---:|---:|---:|---:|']
        for i,m in enumerate(METHODS):
            t=part['methods'][m];text.append('| '+' | '.join([LABELS[i],fmt(t['events']['T2']['F1']),fmt(t['events']['D']['recall']),fmt(t['events']['X']['recall']),fmt(summary['selectivity'][panel][m]['all_families'],5),fmt(t['wall'])])+' |')
        text+=['','対応付き家族bootstrapによるv3差 [95% CI]：','', '| 基準 | 転移F1差 | D再現率差 | X再現率差 | 選択性差 | wall比 |','|---|---:|---:|---:|---:|---:|']
        for ref in ('aioi_DTLX_before','aioi_DTLX_ML'):
            c=contrasts[panel][ref];text.append('| '+LABELS[METHODS.index(ref)]+' | '+' | '.join(interval(c[k],4) for k in ('T2_F1','D_recall','X_recall','selectivity_delta','wall_ratio'))+' |')
        text+=['','イベント照合内訳（TP / FP / FN）：','', '| 方式 | D2 | T2 | X |','|---|---:|---:|---:|']
        for i,m in enumerate(METHODS):
            t=part['methods'][m]['events'];text.append('| '+LABELS[i]+' | '+' | '.join(' / '.join(str(t[k]['counts'][x]) for x in ('TP','FP','FN')) for k in ('D','T2','X'))+' |')
        den=summary['selectivity'][panel]['aioi_DTLX_before']['denominators'];text+=['',f"DCS分母：基準D {den['baseline_D_nodes']} node、Dあり{den['baseline_D_present']}家族、DCS可変{den['variable_DCS']}家族。低DCS優先の意味はCov(removed, −DCS)>0。全部保持・全部削除・Dなし・一定DCSは0を含む。",'']
    text+=['![DCS選択性](figures/event-stability-20261027-selectivity.png)','', '## 公平性、完了状況、限界','',
           f"確認は{summary['common_families']}/{summary['planned_families']}共通家族、測定{summary['audit']['planned_rows']}件。status={summary['audit']['statuses']}、warmup {summary['audit']['warmup_rows']}件={summary['audit']['warmup_statuses']}。反復間の科学出力不一致={len(summary['audit']['nondeterministic_successes'])}。失敗・partial・timeout・late-output・missingを除外して成功扱いしない。",'',
           '8方式すべてに同じspecies/alignment/mapping/NJ初期樹、JC、1 worker、SPR半径5、whole-command 60秒。nativeは同じ凍結共通sourceから本課題の変更だけを加えたbefore/after Release -O3 -DNDEBUG、GeneRaxも同じcompilerのRelease互換修正済み2.1.3。推定・履歴・支持度・候補抽出・選択をすべて計時。1 warmupと3反復、家族をまたいで順番を回転。各家族で8位置すべてを通す反復設計ではない。旧日のtimingは再利用しない。既存の別作業pid7913は維持し、idle hostとは称さない。','',
           '主集団は6生成条件×4家族、別にstress24家族。校正44・確認48は異なるseedとalignmentで、過去144入力・旧校正44・旧確認120・前段の校正44/確認120とのalignment hash重複0。確認開始前に選択とbinary/library hashを固定。確認48で再調整しない。','',
           'strict D2/T2/Xの位置・gene partition一致を採点。T2は観測された両側と方向も一致する転移。物理的な全イベントの回収率ではない。XのないDL/DTLのX recall=0は構造的。FPRは真Hから定義した有限候補負例宇宙に依存するため、TP/FP/FN・precision・recall・FDRもCSVに残す。','',
           '支持度は返された1つの非根付きG・固定fitパラメータに条件付き。パラメータ・非根付き樹形の不確実性は積分しない。候補集合は有限で大域Bayes最適性は保証しない。Xは原因非限定のdiscordanceで、ILSの同定ではない。今回の小規模8/16種、4–16gene、1,000sitesから大規模・実データ一般の改善を結論しない。','',
           '[全指標CSV](validation/event-stability-20261027/metrics.csv) · [対応付き差](validation/event-stability-20261027/paired-contrasts.json) · [旧署名の診断](validation/event-decoder-20261027/prior-signature-diagnosis.json) · [設計](../benchmarks/results/dtlx-stability-20261027/design.json) · [校正全候補](../benchmarks/results/dtlx-stability-20261027/selection.json) · [summary](../benchmarks/results/dtlx-stability-20261027/confirmation/summary.json)']
    text+=['','全測定status（方式ごと48家族×3反復=144予定、warmupは別48件）：','',
           '| 方式 | success | partial | failed | timeout | late-output | output-error | missing |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for i,m in enumerate(METHODS):
        st=summary['panels']['all']['methods'][m]['statuses'];text.append('| '+LABELS[i]+' | '+' | '.join(str(st.get(k,0)) for k in ('success','partial','failed','timeout','late-output','output-error','missing'))+' |')
    # Curated interpretation is appended without changing the frozen analysis.
    intro='今回の改善は限定的で、追加方式の既定採用は見送る。主集団の転移F1は0.250→0.333（TP3→4、FP10→9）、stressのX再現率は10/38→11/38となった。D再現率と低DCS選択性は両集団で旧v1と一致した。対応付き差の95%区間は0を含み、主集団も24家族のpilotである。低DCS選択性の改善は未達。'
    text.insert(2,intro)
    text+=['','DCSは共通基準aioi DTLの子種集合のJaccard係数。削除は同じgene child partitionのDが無くなったことを表し、厳密な種位置付きイベント照合とは分ける。低DCSの真D/偽Dと、それぞれの削除数も[診断JSON](validation/event-stability-20261027/diagnostics.json)に残す。','',
           '前段v2はη罰則の除去とutility変更を同時に含む。今回v3も罰則の復元とD/T制約を組み合わせた評価で、独立確認から個々の変更の因果的寄与は分離しない。校正・確認結果で再調整は行っていない。','',
           '確率モデルはツール間で同一ではない。nativeはincomparable recipient、GeneRaxはPARENTS制約でdescendant transferも許す。origin・率の単位・探索/収束規則も異なり、生の尤度や率をツール間で順位付けしない。生成機構はaioiに近く、任意の生物学的条件の優越性は示さない。今回揃えたのは入力と計算資源の条件である。','',
           '数学・実装検証：Release76/76、ASan/UBSanの関連5/5（このMacではLSan無効）、既存primary状態の36ケース比較、独立PGF支持度と選択utility、全48状態/658 rootsの独立尤度・重み確認が通過。最終binaryの共通5手法は560/560成功、112入力/20家族、reuse0。GeneRax224・native336・独立RF1120を確認した。','',
           '検証対象は保存した凍結binary/sourceである。実行中に別作業が共通header・sequence・optimizer等を更新したため、最後のsource照合は[凍結snapshot](../benchmarks/results/dtlx-stability-20261027/source-after/)で行った。今回の実装箇所は保持されており、CLIの共通部の差分は別作業のSequenceLikelihood初期化1行である。最新working tree全体をこの検証で認証したとは扱わない。[source差分記録](validation/event-stability-20261027/source-drift.json)。','',
           'この追加確認の主集団は24家族で、前段96家族より検出力が低い。均衡6生成条件の集団と、24家族の条件付きstressを別に扱う。遺伝子数等によるadmissionを受けた小規模コホートであり、未条件付けの母集団や最大規模へ一般化しない。']
    (f.ROOT/'docs/dtlx_event_stability_20261027.md').write_text('\n'.join(text)+'\n')
    print(dict(figures=2,csv_rows=len(metrics),contrasts=contrasts))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--directory',type=Path,default=BASE);o=p.parse_args();render(o.directory.resolve())
